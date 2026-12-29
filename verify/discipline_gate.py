#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""discipline_gate.py —— D-25/26/27/28 同源四条的机检（2026-12-09）

用法：
  python3 discipline_gate.py --check stale    --repo <路径> [--branch main] [--no-fetch] [--json]
  python3 discipline_gate.py --check platform --dlv <单.md> [--json]
  python3 discipline_gate.py --check claim    --file <md> [--json]
  python3 discipline_gate.py --check issue    --dlv <单.md> [--prev-dec <上轮DEC.md>] [--json]

退出码：0 全绿 / 1 有红 / 2 输入不足无法判定
标签：STALE_COPY / WORKTREE_READ / PLATFORM_ONLY / MEMORY_CLAIM / PATCH_INSTEAD / CARRY_OVER
"""
import argparse, json, os, re, subprocess, sys

RED = ("STALE_COPY", "WORKTREE_READ", "PLATFORM_ONLY", "MEMORY_CLAIM", "PATCH_INSTEAD", "CARRY_OVER")


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo] + list(args), capture_output=True, text=True)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def red(label, why, **kv):
    d = {"label": label, "why": why}
    d.update(kv)
    return d


def check_stale(repo, branch, do_fetch):
    if not os.path.isdir(repo):
        return [red("STALE_COPY", "repo 路径不存在", path=repo)], 2
    if do_fetch:
        rc, _, err = git(repo, "fetch", "--quiet", "origin")
        if rc != 0 and "could not" not in err:
            pass
    ref = "origin/%s" % branch
    rc, out, _ = git(repo, "rev-parse", "--verify", ref)
    if rc != 0:
        return [red("STALE_COPY", "无远端引用 %s（未 fetch 或分支不存在）" % ref)], 2
    rc, behind, _ = git(repo, "rev-list", "--count", "HEAD..%s" % ref)
    ahead = 0
    rc2, ahead, _ = git(repo, "rev-list", "--count", "%s..HEAD" % ref)
    n = int(behind or 0)
    if n > 0:
        return [red("STALE_COPY", "本地落后远端 %d 个提交，未判 merge 前禁开工" % n,
                    behind=n, ahead=int(ahead or 0))], 1
    return [], 0


def section(text, start_kw, end_kws):
    i = text.find(start_kw)
    if i < 0:
        return ""
    j = len(text)
    for k in end_kws:
        t = text.find(k, i + len(start_kw))
        if t > 0:
            j = min(j, t)
    return text[i:j]


PLATFORM_HINTS = ("my.feishu.cn", "feishu.cn/", "aka.doubaocdn.com", "larkoffice", "飞书", "对话里", "聊天里")
GIT_EVIDENCE = re.compile(r"git\s+(show|log|cat-file|rev-parse|ls-remote)|commit:\s*[0-9a-f]{7,}|`[^`]*:\d+`|^\s*\$ ", re.M)


def check_platform(dlv_path):
    if not os.path.exists(dlv_path):
        return [red("PLATFORM_ONLY", "单不存在", path=dlv_path)], 2
    text = open(dlv_path, encoding="utf-8").read()
    sec = section(text, "【一 取证】", ("【二", "## 【二"))
    if not sec:
        return [red("PLATFORM_ONLY", "缺【一 取证】段")], 2
    has_platform = any(h in sec for h in PLATFORM_HINTS)
    has_git = bool(GIT_EVIDENCE.search(sec))
    if has_platform and not has_git:
        hits = [h for h in PLATFORM_HINTS if h in sec]
        return [red("PLATFORM_ONLY", "取证只引平台副本、无 git 对象", hints=hits[:3])], 1
    return [], 0


ASSERT_KW = ("已查实", "现行", "最新", "已占号", "已验证")
FACT_RE = re.compile(r"\bv\d+\.\d+|条提交|条命中|\d+\s*行|sha\s*[:=]|T\d{2}:\d{2}|\d{4}-\d{2}-\d{2}T", re.I)
EVID = re.compile(r"commit:\s*[0-9a-f]{7,}|`[^`]+:\d+`|rc=\d|->\s*rc|\$ ")


def check_claim(path):
    if not os.path.exists(path):
        return [red("MEMORY_CLAIM", "文件不存在", path=path)], 2
    lines = open(path, encoding="utf-8").read().split("\n")
    out = []
    # 跳过 front-matter（元数据不是断言）与【四 未做与UNKNOWN】段（其内容本身就是"判不了"的说明）
    skip = set()
    if lines and lines[0].strip() == "---":
        for k in range(1, len(lines)):
            if lines[k].strip() == "---":
                skip.update(range(0, k + 1)); break
    u_start = None
    for k, ln in enumerate(lines):
        if "【四 未做与UNKNOWN】" in ln:
            u_start = k
        elif u_start is not None and ("【五" in ln):
            skip.update(range(u_start, k + 1)); u_start = None
    if u_start is not None:
        skip.update(range(u_start, len(lines)))
    for i, ln in enumerate(lines):
        if i in skip:
            continue
        if not ln.strip() or ln.lstrip().startswith(("|", "```")):
            continue
        hits = [k for k in ASSERT_KW if k in ln]
        if not hits and not FACT_RE.search(ln):
            continue
        ctx = "\n".join(lines[max(0, i - 1):i + 2])
        if not EVID.search(ctx):
            out.append(red("MEMORY_CLAIM", "断言无同段证据", line=i + 1, kw=hits or ["fact"], text=ln.strip()[:50]))
    return out, (1 if out else 0)


PATCH_KW = ("临时先这样", "后面再说", "先绕过", "下轮补", "先打个补丁", "暂时这样")
ISSUE_RE = re.compile(r"ISSUE-[A-Za-z0-9]+-\d{8}-\d{3}")


def _rules_version(text):
    m = re.search(r"rules_version:\s*(v\d+\.\d+)", text)
    return m.group(1) if m else None


def _version_ge(v, ref="v1.5"):
    if not v:
        return False
    try:
        a = tuple(int(x) for x in v.lstrip("v").split("."))
        b = tuple(int(x) for x in ref.lstrip("v").split("."))
        return a >= b
    except Exception:
        return False


def check_issue(dlv_path, prev_dec):
    if not os.path.exists(dlv_path):
        return [red("PATCH_INSTEAD", "单不存在", path=dlv_path)], 2
    text = open(dlv_path, encoding="utf-8").read()
    ver = _rules_version(text)
    if not _version_ge(ver):
        print("SKIP 历史单不追溯 rules_version=%s < v1.5（D-28 起新单适用）" % (ver or "缺"))
        return [], 0
    out = []
    has_issue_sec = "【七 问题单】" in text
    if not has_issue_sec:
        out.append(red("PATCH_INSTEAD", "缺【七 问题单】段"))
    for kw in PATCH_KW:
        if kw in text and not ISSUE_RE.search(text):
            out.append(red("PATCH_INSTEAD", "出现补丁语「%s」但无 ISSUE 编号" % kw))
            break
    if prev_dec and os.path.exists(prev_dec):
        prev = open(prev_dec, encoding="utf-8").read()
        for tn in sorted(set(re.findall(r"\bT-\d+\b", prev))):
            if tn not in text:
                out.append(red("CARRY_OVER", "上轮 %s 未在本轮回应" % tn))
    rc = 1 if out else 0
    return out, rc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", required=True, choices=["stale", "platform", "claim", "issue"])
    ap.add_argument("--repo"); ap.add_argument("--branch", default="main")
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--dlv"); ap.add_argument("--file"); ap.add_argument("--prev-dec")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if a.check == "stale":
        reds, rc = check_stale(a.repo or "", a.branch, not a.no_fetch)
    elif a.check == "platform":
        reds, rc = check_platform(a.dlv or "")
    elif a.check == "claim":
        reds, rc = check_claim(a.file or a.dlv or "")
    else:
        reds, rc = check_issue(a.dlv or "", a.prev_dec)

    if a.json:
        print(json.dumps({"check": a.check, "rc": rc, "reds": reds}, ensure_ascii=False, indent=1))
    else:
        for r in reds[:12]:
            extra = " ".join("%s=%s" % (k, v) for k, v in r.items() if k not in ("label", "why"))
            print("  %-14s %s %s" % (r["label"], r["why"], extra))
    print("%s %s offenders=%d" % (a.check.upper(), "PASS" if rc == 0 else ("UNKNOWN" if rc == 2 else "FAIL"), len(reds)))
    return rc


if __name__ == "__main__":
    sys.exit(main())
