#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""改动↔用例反查：这轮代码改了哪个界面，就必须有用例点回来

补的是 smoke_cover_check 抓不住的那类漏：单和用例自己长得齐，但**这轮实际改动的界面
压根没进清单**（改了 A 没人点 A）。

做法：取交付 commit 的 `git diff --name-only`，挑出界面/交互相关文件（Activity / Dialog /
Panel / Bar / Adapter / Fragment / ui 包 / MainActivity），逐个要求被至少一条冒烟用例的
`files:` 字段覆盖；没覆盖即红。非界面文件（core/、data/、util/）只列出，不要求。

用例 yaml 增补字段（可选，缺则告警）：
    files:
      - app/src/main/java/com/tsy/tidy/MainActivity.kt
      - app/src/main/java/com/tsy/tidy/ui/

用法：
  python3 verify/change_cover_check.py --instr INSTR-... [--commit <sha>]
  python3 verify/change_cover_check.py --selftest
退出码：0=全绿 2=有界面改动没被用例覆盖
"""
import argparse
import json
import os
import re
import subprocess
import sys

try:
    import yaml
except ImportError:
    sys.stderr.write("需要 pyyaml\n")
    sys.exit(9)

def _detect_root():
    """项目根：--repo > 环境 VERIFY_PACK_REPO > 从 cwd 向上找 verify/pack.config.json"""
    av = sys.argv
    for i, a in enumerate(av):
        if a == "--repo" and i + 1 < len(av):
            return os.path.abspath(av[i + 1])
        if a.startswith("--repo="):
            return os.path.abspath(a.split("=", 1)[1])
    env = os.environ.get("VERIFY_PACK_REPO")
    if env:
        return os.path.abspath(env)
    p = os.path.abspath(os.getcwd())
    while True:
        if os.path.isfile(os.path.join(p, "verify", "pack.config.json")):
            return p
        np = os.path.dirname(p)
        if np == p:
            return os.path.abspath(os.getcwd())
        p = np


ROOT = _detect_root()
SKILL_SCRIPTS = os.path.dirname(os.path.abspath(__file__))

CFG = {}
_p = os.path.join(ROOT, "verify", "pack.config.json")
if os.path.exists(_p):
    CFG = json.load(open(_p, encoding="utf-8"))

UI_RE = re.compile(CFG.get("ui_pattern",
    r"app/src/main/java/.*(?:/ui/|MainActivity\.kt$|Activity\.kt$|Dialog\.kt$|Panel\.kt$|Bar\.kt$"
    r"|Adapter\.kt$|Fragment\.kt$|View\.kt$)"))


def git(args):
    p = subprocess.run(["git"] + args, cwd=ROOT, capture_output=True, text=True)
    return p.returncode, (p.stdout or "").strip()


def changed_files(commit):
    for base in (commit + "^", commit + "~1"):
        rc, out = git(["diff", "--name-only", base, commit])
        if rc == 0 and out:
            return out.splitlines()
    rc, out = git(["show", "--name-only", "--pretty=", commit])
    return out.splitlines() if rc == 0 else []


def cover(diff_files, cases, only_ui=True):
    """返回 (uncovered, covered, skipped)。cases 为 [{id, files:[...]}]"""
    missing_field = [c["id"] for c in cases if not c.get("files")]
    ui = [f for f in diff_files if UI_RE.search(f)] if only_ui else list(diff_files)
    other = [f for f in diff_files if f not in ui]
    covered, uncovered = {}, []
    for f in ui:
        hit = None
        for c in cases:
            for pref in (c.get("files") or []):
                if f == pref or f.startswith(pref) or pref in f:
                    hit = c["id"]
                    break
            if hit:
                break
        if hit:
            covered.setdefault(hit, []).append(f)
        else:
            uncovered.append(f)
    return uncovered, covered, other, missing_field


def load(instr):
    doc = os.path.join(ROOT, "verify", "smoke", f"{instr}.smoke.yaml")
    return yaml.safe_load(open(doc, encoding="utf-8")) if os.path.exists(doc) else None


def find_commit(instr):
    key = instr.replace("INSTR-AppV2-", "").replace("INSTR-ai520-", "")
    d = os.path.join(ROOT, "docs", "交付")
    for f in sorted(os.listdir(d), reverse=True):
        if f.startswith("DLV-") and key in f:
            txt = open(os.path.join(d, f), encoding="utf-8").read()
            m = re.search(r"^commit:\s*([0-9a-f]{7,40})", txt, re.M)
            if m:
                return m.group(1), f
    return None, None


def selftest():
    cases = [
        {"id": "SM-01", "files": ["app/src/main/java/com/tsy/tidy/MainActivity.kt"]},
        {"id": "SM-02", "files": ["app/src/main/java/com/tsy/tidy/ui/GateActivity.kt"]},
    ]
    ok = True
    u, c, o, _ = cover(["app/src/main/java/com/tsy/tidy/MainActivity.kt",
                        "app/src/main/java/com/tsy/tidy/ui/GateActivity.kt",
                        "app/src/main/java/com/tsy/tidy/core/SecureGate.kt"], cases)
    c1 = not u and c.get("SM-01") and c.get("SM-02") and len(o) == 1
    print("  ✓ 界面改动全被覆盖、core 不要求" if c1 else f"  ✗ 正样本误判 u={u} c={c} o={o}")
    ok &= bool(c1)

    u2, _, _, _ = cover(["app/src/main/java/com/tsy/tidy/ui/NewPageActivity.kt"], cases)
    c2 = u2 == ["app/src/main/java/com/tsy/tidy/ui/NewPageActivity.kt"]
    print("  ✓ 新增界面没有用例点回来被抓" if c2 else f"  ✗ 漏判 {u2}")
    ok &= c2

    _, _, _, mf = cover([], [{"id": "SM-09"}])
    c3 = mf == ["SM-09"]
    print("  ✓ 用例缺 files 字段被点名" if c3 else "  ✗ 缺字段没点名")
    ok &= c3

    print("CHANGE_COVER_SELFTEST=" + ("PASS 3/3" if ok else "FAIL"))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instr")
    ap.add_argument("--repo", help="项目根（默认从 cwd 向上找 verify/pack.config.json）")
    ap.add_argument("--commit")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.instr:
        ap.error("需要 --instr 或 --selftest")
    spec = load(a.instr)
    if not spec:
        print(f"无用例文件 verify/smoke/{a.instr}.smoke.yaml")
        return 2
    commit, dlv = (a.commit, "(指定)") if a.commit else find_commit(a.instr)
    if not commit:
        print("找不到交付 commit（DLV 未出或未写 commit 字段），本轮无法反查")
        return 2
    diff = changed_files(commit)
    u, c, o, mf = cover(diff, spec.get("cases", []))
    print(f"CHANGE_COVER={a.instr}  commit={commit[:8]}  DLV={dlv}")
    print(f"  改动文件 {len(diff)} 个：界面 {len([f for f in diff if UI_RE.search(f)])} / 其它 {len(o)}")
    for cid, fs in c.items():
        print(f"  · {cid} 覆盖 {len(fs)} 个界面文件")
    for f in u:
        print(f"  ✗ 改了但没有任何用例点回来：{f}")
    if mf:
        print(f"  ! 用例缺 files 字段：{','.join(mf)}（改判据后请补，否则只能靠人工看）")
    verdict = "PASS" if not u else "FAIL"
    print(f"CHANGE_COVER_CHECK={verdict} 未覆盖 {len(u)}/{len([f for f in diff if UI_RE.search(f)])}")
    return 0 if not u else 2


if __name__ == "__main__":
    sys.exit(main())
