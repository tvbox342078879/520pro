#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""receipt_gate.py —— D-24 交付单机检五子条（2026-12-09）

用法：
  python3 protocol/bin/receipt_gate.py --project iAn --repo <施工仓> --hub <hub仓> \
        [--hub-ref inbox/iAn] [--since 2026-12-08] [--relay] [--json]

退出码：0 全绿 / 1 有红 / 2 无法判定
红标签：NO_RECEIPT / COPY_DRIFT / DANGLING_COMMIT / EMPTY_PAYLOAD / BACKDATED
带 --relay 时，未覆盖提交记 PENDING_RELAY（D-24.R 代收出口）。
"""
import argparse, json, os, re, subprocess, sys

LABELS = ("NO_RECEIPT", "COPY_DRIFT", "DANGLING_COMMIT", "EMPTY_PAYLOAD", "BACKDATED")


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def read_blob(repo, ref, path):
    rc, out, _ = git(repo, "show", "%s:%s" % (ref, path))
    return out if rc == 0 else None


def parse_fm(text):
    """极简 front-matter：--- 之间 key: value"""
    d = {}
    if not text:
        return d
    m = re.match(r"\ufeff?---\s*\n(.*?)\n---", text, re.S)
    if not m:
        return d
    for line in m.group(1).split("\n"):
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            d[k.strip()] = v.strip().strip('"').strip("'")
    return d


def parse_ts(ts):
    if not ts:
        return None
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2})(?::(\d{2}))?)?", ts)
    if not m:
        return None
    import datetime
    y, mo, d, h, mi, s = (int(x or 0) for x in m.groups())
    return datetime.datetime(y, mo, d, h, mi, s, tzinfo=datetime.timezone.utc).timestamp()


def collect_dlv(hub, hub_ref, project, files):
    """返回 [{path, fm, text}]"""
    out = []
    for p in files:
        text = read_blob(hub, hub_ref, p) if hub_ref else open(os.path.join(hub, p), encoding="utf-8").read()
        if not text:
            continue
        out.append({"path": p, "fm": parse_fm(text), "text": text})
    return out


def list_dlv_paths(hub, hub_ref, project):
    if hub_ref:
        rc, out, _ = git(hub, "ls-tree", "-r", "--name-only", hub_ref)
    else:
        return []
    if rc != 0:
        return []
    return [l for l in out.split("\n") if l.endswith(".md") and "inbox/%s/" % project in l and "/DLV-" in l]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--hub", required=True)
    ap.add_argument("--hub-ref", default=None)
    ap.add_argument("--branch", default="main")
    ap.add_argument("--since", default="2026-12-01")
    ap.add_argument("--relay", action="store_true")
    ap.add_argument("--no-self-trailer", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if not os.path.isdir(os.path.join(a.repo, ".git")) and not os.path.isdir(a.repo):
        print("ERR repo 不存在: %s" % a.repo); return 2

    dlvs = collect_dlv(a.hub, a.hub_ref, a.project, list_dlv_paths(a.hub, a.hub_ref, a.project)) if a.hub_ref else []
    if not a.hub_ref:
        base = os.path.join(a.hub, "inbox", a.project)
        paths = []
        if os.path.isdir(base):
            paths = ["inbox/%s/%s" % (a.project, f) for f in os.listdir(base) if f.startswith("DLV-") and f.endswith(".md")]
        dlvs = collect_dlv(a.hub, None, a.project, paths)

    reds = []

    # D-24.3 实体 + D-24.4 有料 + D-24.5 时点
    covered_shas, parents = set(), set()
    for d in dlvs:
        fm, text = d["fm"], d["text"]
        c = fm.get("commit", "")
        # 实体
        rc = 1
        if c:
            rc = git(a.hub, "cat-file", "-e", c + "^{commit}")[0]
            if rc != 0:
                rc = git(a.repo, "cat-file", "-e", c + "^{commit}")[0]
        if rc != 0:
            reds.append({"label": "DANGLING_COMMIT", "dlv": d["path"], "commit": c or "(空)"})
        else:
            if c: covered_shas.add(c.lower())
        if fm.get("parent"):
            parents.add(fm["parent"].lower())
        # 有料
        has_sec = "【三 改动】" in text or "## 【三 改动】" in text
        rows = re.findall(r"`[^`]+:\d+`", text)
        if not has_sec or not rows:
            if fm.get("verdict", "").upper() == "PASS":
                reds.append({"label": "EMPTY_PAYLOAD", "dlv": d["path"], "why": "缺【三 改动】表或 path:line 却判 PASS"})
        # 时点
        ts = parse_ts(fm.get("ts", ""))
        if ts and c:
            rc2, out, _ = git(a.repo, "log", "-1", "--pretty=%ct", c)
            if rc2 == 0 and out.strip().isdigit():
                if ts < int(out.strip()) - 300:
                    reds.append({"label": "BACKDATED", "dlv": d["path"], "why": "ts 早于 commit %d 秒" % (int(out.strip()) - ts)})

    # D-24.1 覆盖
    rc, out, _ = git(a.repo, "log", a.branch, "--since=%s" % a.since, "--no-merges", "--pretty=%H\t%ct\t%s")
    commits = [l.split("\t") for l in out.split("\n") if l.strip()]
    selftrailers = []

    def _dlv_only(h):
        rc3, out3, _ = git(a.repo, "-c", "core.quotepath=false", "show", "--pretty=format:", "--name-only", h)
        files = [f.strip() for f in out3.split("\n") if f.strip()]
        if not files:
            return False
        return all(re.match(r"^(inbox/[^/]+/|docs/交付/)DLV-[^/]+\.md$", f) for f in files)

    uncovered = []
    for h, ct, msg in commits:
        ok = False
        for c in covered_shas:
            if h.lower().startswith(c) or c.startswith(h.lower()):
                ok = True; break
        if not ok:
            for c in covered_shas:
                if git(a.repo, "merge-base", "--is-ancestor", h, c)[0] == 0:
                    ok = True; break
        if ok:
            for p in parents:
                if git(a.repo, "merge-base", "--is-ancestor", p, h)[0] == 0:
                    continue
        if not ok:
            if not a.no_self_trailer and _dlv_only(h):
                selftrailers.append({"commit": h[:9], "msg": msg[:50]})
                continue
            uncovered.append({"commit": h[:9], "ts": int(ct), "msg": msg[:60]})
    for u in uncovered:
        label = "PENDING_RELAY" if a.relay else "NO_RECEIPT"
        reds.append({"label": label, "commit": u["commit"], "msg": u["msg"]})

    # D-24.2 同点
    local = os.path.join(a.repo, "docs", "交付")
    if os.path.isdir(local):
        import hashlib
        for f in os.listdir(local):
            if not (f.startswith("DLV-") and f.endswith(".md")):
                continue
            lh = hashlib.sha256(open(os.path.join(local, f), "rb").read()).hexdigest()
            hp = "inbox/%s/%s" % (a.project, f)
            htext = read_blob(a.hub, a.hub_ref, hp) if a.hub_ref else (
                open(os.path.join(a.hub, hp), encoding="utf-8").read() if os.path.exists(os.path.join(a.hub, hp)) else None)
            if htext is None:
                reds.append({"label": "COPY_DRIFT", "file": f, "why": "hub 无同名文件"})
            else:
                hh = hashlib.sha256(htext.encode("utf-8")).hexdigest()
                if lh != hh:
                    reds.append({"label": "COPY_DRIFT", "file": f, "why": "sha256 不一致"})

    blocks = [r for r in reds if r["label"] not in ("PENDING_RELAY",)]
    rc = 0 if not reds else 1
    n_ok = len(commits) - len([r for r in reds if r["label"] == "NO_RECEIPT"])
    if len(commits) and n_ok < 0:
        n_ok = 0

    if a.json:
        print(json.dumps({"project": a.project, "commits": len(commits), "dlv": len(dlvs),
                          "reds": reds, "blocks": len(blocks), "rc": rc,
                          "self_trailers": selftrailers}, ensure_ascii=False, indent=1))
    else:
        print("GATE %s commits=%d dlv=%d red=%d" % (a.project, len(commits), len(dlvs), len(reds)))
        for r in reds[:20]:
            print("  %-16s %s" % (r.get("label"), r.get("dlv") or r.get("commit") or r.get("file")))
        if len(reds) > 20:
            print("  ... 共 %d 条" % len(reds))
        if selftrailers:
            print("  SELF_TRAILER %d 条（仅改 DLV 单本体，D-24.6 豁免，不阻断）：%s"
                  % (len(selftrailers), ", ".join(s["commit"] for s in selftrailers[:6])))
    print("%s %s %s" % ("D-24", "PASS" if rc == 0 else "FAIL", "offenders=%d" % len(blocks)))
    return rc if commits or dlvs else 2


if __name__ == "__main__":
    sys.exit(main())
