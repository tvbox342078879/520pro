#!/usr/bin/env python3
# CI-002 复发预防闸：交付单格式门禁。把「提交前 dlv_check 必须 rc=0」变成机器强制。
# 根因背景：入池条目三轮不落位（front-matter→正文首段→仍错行），每轮回执都写"已归位"却没跑校验。
# 挂点：pre-commit 第①步之后——暂存区含 DLV-*.md 时强制跑，rc≠0 拒提交。
# 硬判据：① 入池条目行必须且仅在【七】段标题下一行 ② front-matter 无入池行
#         ③ criteria 单行 JSON 且 id/result 齐 ④ ts 为 YYYY-MM-DDTHH:MM+08:00（带冒号）
# rc：0 PASS / 2 BLOCK / 3 UNKNOWN(文件读不到)
import os
import re
import sys
import json


def check(path):
    try:
        with open(path, encoding="utf-8") as f:
            raw = f.read()
    except OSError as e:
        return 3, ["读不到文件: %s" % e]
    lines = raw.splitlines()
    errs = []
    m = re.match(r"(?s)^---\s*\n(.*?)\n---", raw)
    fm = m.group(1) if m else ""
    # ① front-matter 不得有入池行
    if re.search(r"^入池条目", fm, re.M):
        errs.append("入池条目误置 front-matter（attrib 检查判正文空→BLOCK）")
    # ② 入池行唯一且为【七】段标题下一行
    ent = [(i, ln) for i, ln in enumerate(lines) if re.match(r"^入池条目[：:]", ln)]
    if len(ent) != 1:
        errs.append("入池条目行数=%d（应=1）" % len(ent))
    else:
        i = ent[0][0]
        h7 = [j for j, ln in enumerate(lines) if ln.startswith("## 【七")]
        # 审计侧 8a5a555 代改版：标题(183) + 空行(184) + 入池(185)。
        # 判据取「标题后第一个非空行」，允许标题与入池之间空行，兼容审计代改口径。
        first_nonblank = None
        if h7:
            for j in range(h7[-1] + 1, len(lines)):
                if lines[j].strip():
                    first_nonblank = j
                    break
        if not h7 or i != first_nonblank:
            errs.append("入池条目在行%d，【七】标题后首个非空行在%s——必须为其" % (i + 1, (first_nonblank + 1) if first_nonblank is not None else "无"))
    # ③ criteria 单行 JSON、id/result 齐
    cm = re.search(r"^criteria:\s*(\[.*\])\s*$", raw, re.M)
    if not cm:
        errs.append("criteria 非单行 JSON")
    else:
        try:
            arr = json.loads(cm.group(1))
            if not arr or any("id" not in x or "result" not in x for x in arr):
                errs.append("criteria 项缺 id/result")
        except Exception as e:
            errs.append("criteria JSON 非法: %s" % e)
    # ④ ts 格式
    tm = re.search(r"^ts:\s*(\S+)\s*$", raw, re.M)
    if tm and not re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}[+-]\d{2}:\d{2}$", tm.group(1)):
        errs.append("ts='%s' 非 YYYY-MM-DDTHH:MM+08:00（缺冒号）" % tm.group(1))
    return (2 if errs else 0), errs


def selftest():
    import tempfile
    good = """---
dlv_id: X
---
# T
## 【七 入池经验】
入池条目：0
criteria: [{"id":"a","result":"PASS"}]
ts: 2026-12-11T16:20+08:00
"""
    bad = """---
dlv_id: X
入池条目：4
---
# T
入池条目：4
## 【七 入池经验】
criteria: [{"id":"a"}]
ts: 2026-12-11T1620+0800
"""
    with tempfile.TemporaryDirectory() as d:
        gp = os.path.join(d, "g.md")
        bp = os.path.join(d, "b.md")
        open(gp, "w", encoding="utf-8").write(good)
        open(bp, "w", encoding="utf-8").write(bad)
        grc, gerr = check(gp)
        brc, berr = check(bp)
    ok = grc == 0 and brc == 2
    print("DLV_ATTRIB_SELFTEST good_rc=%d bad_rc=%d verdict=%s" % (grc, brc, "PASS" if ok else "FAIL"))
    for e in berr:
        print("  bad caught: %s" % e)
    return 0 if ok else 2


def main():
    if "--selftest" in sys.argv:
        raise SystemExit(selftest())
    if len(sys.argv) < 2:
        print("用法: dlv_attrib_gate.py <DLV单.md>... | --selftest")
        raise SystemExit(2)
    worst = 0
    for p in sys.argv[1:]:
        if not p.endswith(".md"):
            continue
        rc, errs = check(p)
        if rc > worst:
            worst = rc
        tag = "PASS" if rc == 0 else ("BLOCK" if rc == 2 else "UNKNOWN")
        print("DLV_ATTRIB %s %s" % (tag, p))
        for e in errs:
            print("   ✗ %s" % e)
    raise SystemExit(worst)


if __name__ == "__main__":
    main()
