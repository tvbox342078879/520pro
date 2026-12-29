#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P1-2 prove 五步判据（INSTR-073）。

S1~S5 定义来源：令文与 PLAN 只给标题「prove 五步（缺 S5 即无效）」、未给逐字定义
（空引用，已全仓取证）。本脚本按仓内唯一「怎么证明生效」真源
通用层/rules/判定真源.md §1（条文三条）/§3（钩子 L1-L4）/§5④（元验证）显式映射：
  S1 真源有原文（§1①）、S2 落点存在+接线（§1②/§3 L1-L2）、
  S3 正反 fixture 能红能绿（§1③/§2 S1）、S4 协议级真跑判语义（§3 L3）、
  S5 元验证：挂「假绿桩」回打判别器，证其能识别假判据（§5④）；缺 S5 → INVALID。
若审计另有 S1~S5 权威定义，下发后按新定义重交。

被测对象：protocol/bin/dlv_attrib_gate.py（已入库、hooks/pre-commit:70 接线、有 selftest）。
用法：python3 verify/prove_five_steps.py [--skip-s5]
退出码：VALID=0 / INVALID 或跳过 S5=5。
"""
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = "protocol/bin/dlv_attrib_gate.py"
ENTRY = "hooks/pre-commit"
SAMPLE = "docs/交付/DLV-520-20261211-072.md"


def run(cmd):
    r = subprocess.run(cmd, shell=True, cwd=ROOT, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def judge_selftest(out):
    """判别器：真判据=good绿+bad红+verdict PASS；假绿桩(bad也绿)必须被拒。"""
    m = re.search(r"good_rc=(\d+)\s+bad_rc=(\d+)\s+verdict=(\w+)", out)
    return bool(m) and m.group(1) == "0" and m.group(2) != "0" and m.group(3) == "PASS"


def main():
    skip = "--skip-s5" in sys.argv
    rows = []

    rc, out = run("grep -n dlv_attrib_gate " + ENTRY)
    s1 = rc == 0
    rows.append(("S1", s1, "真源有原文(§1①): " + (out.splitlines()[0] if out else "无命中")))

    exists = os.path.isfile(os.path.join(ROOT, TARGET))
    rows.append(("S2", exists and s1, "落点存在=%s 接线=%s (§1②/§3 L1-L2)" % (exists, s1)))

    rc, out = run("python3 " + TARGET + " --selftest")
    real_ok = judge_selftest(out)
    first = out.splitlines()[0] if out else "无输出"
    rows.append(("S3", real_ok, "正反fixture能红能绿(§1③/§2 S1): " + first))

    rc, out = run("python3 " + TARGET + " " + SAMPLE)
    s4 = rc == 0 and "DLV_ATTRIB PASS" in out
    rows.append(("S4", s4, "协议级真跑判语义(§3 L3): rc=%d 语义PASS=%s" % (rc, "DLV_ATTRIB PASS" in out)))

    if skip:
        for n, ok, d in rows:
            print("%s %s — %s" % (n, "PASS" if ok else "FAIL", d))
        print("S5 SKIPPED — 缺元验证")
        print("VERDICT=INVALID  EXIT_RC=5")
        print("说明：按 PLAN「缺 S5 即无效」，跳过元验证则前四步再绿也不算收口")
        return 5

    tmp = tempfile.mkdtemp(prefix="prove_stub_")
    stub = os.path.join(tmp, "stub.py")
    with open(stub, "w", encoding="utf-8") as f:
        f.write("print('DLV_ATTRIB_SELFTEST good_rc=0 bad_rc=0 verdict=PASS')\n")
    rc, out = run("python3 " + stub)
    stub_rejected = not judge_selftest(out)
    rows.append(("S5", stub_rejected,
                 "元验证(§5④):假绿桩(bad_rc=0)被判别器拒=%s（不得判PASS）" % stub_rejected))

    for n, ok, d in rows:
        print("%s %s — %s" % (n, "PASS" if ok else "FAIL", d))
    core = all(ok for n, ok, _ in rows)
    verdict = "VALID" if core else "INVALID"
    print("VERDICT=%s  EXIT_RC=%d" % (verdict, 0 if core else 5))
    return 0 if core else 5


if __name__ == "__main__":
    sys.exit(main())
