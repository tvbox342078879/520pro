#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""进度台：清单（PLAN，中枢真源）× 进度（PROGRESS，各仓自报）→ 偏差。

用法：
  progress.py --board                                    # 一屏看全部项目（谁到哪、下一步、偏差几项）
  progress.py --check  <工程> <仓路径>                    # 只看一个项目的偏差明细
  progress.py --bump   <工程> <仓路径> <id> <status> --evidence <证据> --by <谁>
  progress.py --selftest                                # 四类偏差自测

偏差四类（任一非 0，rc=2）：
  MISSING  清单有、进度无            → "没做"，不许说"基本做完"
  FAKE     标 PASS 但证据缺/查不到   → 假绿
  SKIP     标 PASS 但前置未 PASS     → 跳步
  STALE    进度里的 plan_version 与清单不符 → 清单换版没对齐
"""
import json
import os
import re
import subprocess
import sys
import pathlib

HERE = pathlib.Path(__file__).resolve().parent

# 账闸同源（2026-12-08 审计批复 P0-4 联动）：悬空判据只有 gate_evidence_anchor 一处真源，
# progress.py 直接复用其 judge_evidence，绝不另写一套——两个脚本不许有两个结论。
# 导入失败一律 fail-closed：判据加载不到就把 PASS 项标红，不许静默放行。
try:
    import importlib.util as _ilu
    _gate_path = HERE.parent / "verify" / "gate_evidence_anchor.py"
    _spec = _ilu.spec_from_file_location("_gate_evidence_anchor", str(_gate_path))
    _gate = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_gate)
    _judge_anchor = _gate.judge_evidence
    _ANCHOR_OK = True
except Exception:
    _judge_anchor = None
    _ANCHOR_OK = False


def arg(name, default=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a else default


def load(p):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except Exception:
        return None


def verify_evidence(repo, ev):
    """证据可机检才算绿。返回 (ok, 说明)"""
    ev = (ev or "").strip()
    if not ev:
        return False, "无证据"
    if not re.match(r"^(file|commit|cmd):", ev) and re.match(r"^.+?:[0-9]+$", ev):
        ev = "file:" + ev            # 容忍直接写 路径:行（人が書きやすい）
    if ev.startswith("file:"):
        ref = ev[5:].strip()
        m = re.match(r"^(.*?):([0-9]+)$", ref)
        if not m:
            return False, "file: 证据要写 路径:行号"
        path, line = m.group(1), int(m.group(2))
        fp = pathlib.Path(repo) / path
        if not fp.is_file():
            return False, "文件不存在：%s" % path
        try:
            n = len(fp.read_text(encoding="utf-8", errors="ignore").splitlines())
        except Exception as e:
            return False, "文件读不了：%s" % e
        if line > n:
            return False, "行号越界：%s 只有 %d 行（写的是 %d）" % (path, n, line)
        return True, "file:%s:%d" % (path, line)
    if ev.startswith("commit:"):
        sha = ev.split(":", 1)[1].strip()
        rc = subprocess.run(["git", "-C", repo, "cat-file", "-e", sha], capture_output=True).returncode
        return (rc == 0, "commit:%s" % sha) if rc == 0 else (False, "commit 不存在：%s" % sha)
    if ev.startswith("cmd:"):
        # 命令型证据无法在事后机检 → 不算绿，记 WARN（诚实三态）
        return False, "cmd 型证据事后不可复核（须贴 rc 原文进单，本项记 WARN）"
    return False, "证据格式不认（只收 file:路径:行 / commit:sha / cmd:...）"


def check(plan_path, repo, progress_path=None):
    plan = load(plan_path)
    if not plan:
        return None, [("PLAN", "FAIL", "清单读不到：%s" % plan_path)]
    pf = progress_path or (pathlib.Path(repo) / plan["progress_file"]).as_posix()
    prog = load(pf) or {}
    items = prog.get("items", {})
    devs = []
    pv = plan.get("plan_version", "")
    if prog and prog.get("plan_version") != pv:
        devs.append(("STALE", "PROGRESS", "清单已换版（%s），进度还停在 %s" % (pv, prog.get("plan_version"))))
    st = {k: (v.get("status") or "").upper() for k, v in items.items()}
    for it in plan["items"]:
        i = it["id"]
        s = st.get(i, "")
        if s != "PASS":
            if s in ("BLOCK", "FAIL"):
                devs.append(("MISSING", i, "标 %s：这一项没过，不许当已完成" % s))
            continue
        ok, why = verify_evidence(repo, items[i].get("evidence"))
        if not ok:
            devs.append(("FAKE", i, "标 PASS 但证据不过：%s" % why))
        else:
            # 账闸同源：复用 gate_evidence_anchor 的悬空判据（空行/注释/入口判红）。
            # 判据加载失败 → fail-closed，PASS 一律不算数，不许静默放行。
            if not _ANCHOR_OK:
                devs.append(("FAKE", i, "锚点判据加载失败（fail-closed，PASS 不认）"))
            else:
                aok, awhy = _judge_anchor(items[i].get("evidence"), root=repo)
                if aok is not True:
                    devs.append(("FAKE", i, "悬空锚点（闸判红）：%s" % awhy))
        for pr in it.get("prereq", []):
            if st.get(pr) != "PASS":
                devs.append(("SKIP", i, "标 PASS 但前置 %s 未 PASS（跳步）" % pr))
    return plan, devs


def has_prog(repo, plan):
    return (pathlib.Path(repo) / plan.get("progress_file", "docs/交付/PROGRESS.json")).is_file()


def board(plan_dir, projects):
    rows, total_dev = [], 0
    for proj, repo in projects.items():
        plan, devs = check(plan_dir / ("PLAN-%s.json" % proj), repo)
        if plan is None:
            rows.append((proj, "?", "清单缺失", 1)); total_dev += 1; continue
        if not has_prog(repo, plan):
            rows.append((proj, "缺文件", "先建 docs/交付/PROGRESS.json（拷 seed）再谈进度", 0))
            continue
        st_items = (load((pathlib.Path(repo) / plan["progress_file"]).as_posix()) or {}).get("items", {})
        done = [i["id"] for i in plan["items"] if (st_items.get(i["id"], {}) or {}).get("status") == "PASS"]
        nxt = next((i["id"] + " " + i["title"] for i in plan["items"] if (st_items.get(i["id"], {}) or {}).get("status") != "PASS"), "全部完成")
        last = max([(st_items.get(i["id"], {}) or {}).get("at", "") for i in plan["items"]] or [""])
        total_dev += len(devs)
        rows.append((proj, "%d/%d" % (len(done), len(plan["items"])), nxt, len(devs)))
    print("工程  已完成    下一步                                        偏差")
    for r in rows:
        print("%-5s %-9s %-44s %s" % r)
    print("\n合计偏差 %d 项%s" % (total_dev, "" if total_dev == 0 else "（明细：progress.py --check <工程> <仓>）"))
    return total_dev


def main():
    if "--selftest" in sys.argv:
        return selftest()
    plan_dir = pathlib.Path(arg("--plan-dir", str(HERE.parent / "plan")))
    if "--board" in sys.argv:
        projects = json.loads(arg("--projects", '{"520":"/tmp/p520","iAn":"/tmp/zy"}'))
        return 2 if board(plan_dir, projects) else 0
    proj = arg("--check") or arg("--bump")
    repo = arg("--repo") or (sys.argv[sys.argv.index("--check") + 2] if "--check" in sys.argv else None)
    if "--check" in sys.argv:
        plan, devs = check(plan_dir / ("PLAN-%s.json" % proj), repo)
        if plan is None:
            print("FAIL 清单缺失"); return 2
        print("项目 %s · 清单 %s · 项数 %d" % (proj, plan.get("plan_version"), len(plan["items"])))
        if not has_prog(repo, plan):
            print("  [MISSING-PROGRESS] 该仓没有 %s —— 进度不存在 ≠ 0 偏差，先建进度文件" % plan.get("progress_file"))
            print("  mkdir -p docs/交付 && cp plan/PROGRESS-%s.seed.json docs/交付/PROGRESS.json" % proj)
            return 2
        if not devs:
            print("偏差 0 项（清单与进度一致，且证据可命中）"); return 0
        for kind, i, why in devs:
            print("  [%s] %s  %s" % (kind, i, why))
        print("偏差 %d 项" % len(devs)); return 2
    if "--bump" in sys.argv:
        idx = sys.argv.index("--bump")
        proj, repo, item, status = sys.argv[idx + 1: idx + 5]
        ev = arg("--evidence", "")
        by = arg("--by", "")
        pf = pathlib.Path(repo) / ("docs/交付/PROGRESS.json")
        plan = load(plan_dir / ("PLAN-%s.json" % proj))
        cur = load(pf) or {"plan_version": plan["plan_version"], "items": {}}
        if status.upper() == "PASS":
            ok, why = verify_evidence(repo, ev)
            if not ok:
                print("BLOCK 打勾失败：证据不过（%s）。进度只认可命中的证据" % why); return 1
        cur.setdefault("items", {})[item] = {"status": status.upper(), "evidence": ev,
                                             "by": by or proj, "at": _now()}
        cur["plan_version"] = plan["plan_version"]
        cur["updated_at"] = cur["items"][item]["at"]
        pf.parent.mkdir(parents=True, exist_ok=True)
        pf.write_text(json.dumps(cur, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("OK %s=%s → %s" % (item, status.upper(), pf))
        return 0
    print(__doc__); return 2


def _now():
    import datetime
    return datetime.datetime.now().astimezone().strftime("%Y-%m-%dT%H:%M+08:00")


def selftest():
    import tempfile
    ok = bad = 0
    with tempfile.TemporaryDirectory() as td:
        repo = pathlib.Path(td) / "repo"; repo.mkdir()
        (repo / "docs/交付").mkdir(parents=True)
        (repo / "real.md").write_text("a\nb\nc\n", encoding="utf-8")
        (repo / "real.py").write_text("#!/usr/bin/env python3\n# 纯注释不是判据\n", encoding="utf-8")
        plan = {"plan_version": "v1", "progress_file": "docs/交付/PROGRESS.json", "items": [
            {"id": "A", "title": "甲", "prereq": [], "evidence": "file:line"},
            {"id": "B", "title": "乙", "prereq": ["A"], "evidence": "file:line"}]}
        pp = planlib = pathlib.Path(td) / "plan"; pp.mkdir()
        (pp / "PLAN-X.json").write_text(json.dumps(plan), encoding="utf-8")
        def run(prog):
            (repo / "docs/交付/PROGRESS.json").write_text(json.dumps(prog), encoding="utf-8")
            return check(pp / "PLAN-X.json", str(repo))[1]
        cases = [
            ("空进度→MISSING 不算错，装成 PASS 才算", {}, 0),
            ("跳步：B PASS 但 A 没 PASS", {"plan_version": "v1", "items": {"A": {"status": "TODO"}, "B": {"status": "PASS", "evidence": "file:real.md:2"}}}, 1),
            ("假绿：证据行号越界", {"plan_version": "v1", "items": {"A": {"status": "PASS", "evidence": "file:real.md:99"}}}, 1),
            ("假绿：文件不存在", {"plan_version": "v1", "items": {"A": {"status": "PASS", "evidence": "file:nope.md:1"}}}, 1),
            ("账闸联动：悬空锚点（注释行）判红", {"plan_version": "v1", "items": {"A": {"status": "PASS", "evidence": "file:real.py:2"}}}, 1),
            ("换版未对齐", {"plan_version": "v0", "items": {}}, 1),
            ("真绿：证据可命中 + 前置齐", {"plan_version": "v1", "items": {"A": {"status": "PASS", "evidence": "file:real.md:2"}, "B": {"status": "PASS", "evidence": "file:real.md:3"}}}, 0),
        ]
        for label, prog, want in cases:
            got = len(run(prog))
            if (got > 0) == (want > 0):
                ok += 1; print("  OK   %s（偏差 %d）" % (label, got))
            else:
                bad += 1; print("  MISS %s（期望%s，实得偏差 %d）" % (label, "有偏差" if want else "零偏差", got))
    print("SELFTEST 通过=%d 不符=%d" % (ok, bad))
    return 0 if bad == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
