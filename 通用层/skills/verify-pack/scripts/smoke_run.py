#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""冒烟用例：模板生成 + 回执对账（不假装能自动点 UI）

能力边界（写死在文档里，避免误判）：
  - 能自动：装包、冷启动、抓 logcat FATAL、包身份、资产/判据对账（见 verify_pack.py）
  - 不能自动：逐条 UI 点击。用例 owner=device 的必须由人按 id 回执。
  - 无设备：输出 SKIPPED 并在结论里显式写「真机未验 N 项」，绝不计入通过。

用法：
  python3 verify/smoke_run.py --instr INSTR-AppV2-20270102-LICENSE            # 出回执模板
  python3 verify/smoke_run.py --instr ... --receipt docs/交付/receipt-x.json  # 对账
退出码：
  0 = 全部用例有回执且 blocks 用例通过
  2 = 有 blocks 用例 FAIL
  4 = 回执不全 / id 集合不一致 / 状态非法（判 PARTIAL，不许当通过）
"""
import argparse
import json
import os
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
ALLOWED = {"PASS", "FAIL", "SKIPPED", "UNVERIFIED"}


def load_spec(instr):
    for name in (f"{instr}.smoke.yaml", f"{instr}.yaml"):
        p = os.path.join(ROOT, "verify", "smoke", name)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                return p, yaml.safe_load(f)
    return None, None


def template(instr, spec):
    rows = []
    for c in spec["cases"]:
        blocks = "【阻断】" if c.get("blocks") else ""
        rows.append(
            f"| {c['id']} | {c['name']} {blocks} | {c.get('entry','')} → {c.get('action','')} "
            f"| {c.get('expect','')} | PASS / FAIL / UNVERIFIED |  |"
        )
    return "\n".join(
        [
            f"# 真机回执 · {instr}",
            "",
            "> 按 id 回执，一条一行；「挂」写现象+截图。SKIPPED 与 UNVERIFIED 都不算过。",
            "",
            "| id | 用例 | 怎么点 | 期望 | 结果 | 证据 |",
            "|---|---|---|---|---|---|",
            *rows,
            "",
            "## 还原确认",
            "- ops.json 已还原（rev=____），重开 App 正常：是 / 否",
            "",
            "## 回执人 / 时间 / 设备号",
            "- ",
        ]
    )


def reconcile(instr, spec, receipt_path):
    with open(receipt_path, encoding="utf-8") as f:
        rc = json.load(f)
    spec_ids = [c["id"] for c in spec["cases"]]
    got = rc.get("cases", {})
    problems = []

    if rc.get("instr") and rc["instr"] != instr:
        problems.append(f"回执单号不符: {rc['instr']} != {instr}")
    miss = [i for i in spec_ids if i not in got]
    extra = [i for i in got if i not in spec_ids]
    if miss:
        problems.append(f"缺回执 {len(miss)} 条: {','.join(miss)}")
    if extra:
        problems.append(f"多余 id: {','.join(extra)}")

    bad = []
    for cid, v in got.items():
        st = (v.get("status") if isinstance(v, dict) else v) or ""
        if st not in ALLOWED:
            bad.append(f"{cid}={st}")
        if st == "PASS" and isinstance(v, dict) and not v.get("evidence"):
            if rc.get("source") == "author":
                print(f"  ! {cid} 作者口述判 PASS，未附截图")
            else:
                problems.append(f"{cid} 判 PASS 但无证据（施工方自填必须带证据）")
    if bad:
        problems.append(f"非法状态: {','.join(bad)}")

    # 只有判 FAIL 才算阻断失败；UNVERIFIED / SKIPPED / 缺回执 = 未验，走 PARTIAL（不计通过，但也不当失败）
    block_fail = [c["id"] for c in spec["cases"]
                  if c.get("blocks") and (got.get(c["id"], {}) or {}).get("status") == "FAIL"]
    unver_block = [c["id"] for c in spec["cases"]
                   if c.get("blocks") and (got.get(c["id"], {}) or {}).get("status") in (None, "UNVERIFIED", "SKIPPED")]
    if unver_block:
        problems.append("阻断用例未验：%s（未验不等于失败，但不能计入通过）" % ",".join(unver_block))

    print(f"SMOKE_RECONCILE={instr}")
    for c in spec["cases"]:
        v = got.get(c["id"], {})
        st = v.get("status", "UNVERIFIED") if isinstance(v, dict) else v
        print(f"  {c['id']}  {st:<11} {c['name']}")
    for p in problems:
        print("  ! " + p)

    if block_fail:
        print(f"SMOKE_RESULT=FAIL 阻断用例未通过: {','.join(block_fail)}")
        return 2
    if problems:
        print("SMOKE_RESULT=PARTIAL 回执不全或不合规，不得计入通过")
        return 4
    print("SMOKE_RESULT=PASS")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instr", required=True)
    ap.add_argument("--repo", help="项目根（默认从 cwd 向上找 verify/pack.config.json）")
    ap.add_argument("--receipt")
    ap.add_argument("--write-template")
    a = ap.parse_args()

    path, spec = load_spec(a.instr)
    if not spec:
        print(f"NO_SMOKE_SPEC: verify/smoke/{a.instr}.smoke.yaml 不存在")
        return 4
    print(f"SPEC={os.path.relpath(path, ROOT)} cases={len(spec['cases'])}")

    if a.receipt:
        rp = a.receipt if os.path.isabs(a.receipt) else os.path.join(ROOT, a.receipt)
        return reconcile(a.instr, spec, rp)

    body = template(a.instr, spec)
    out = a.write_template or os.path.join(ROOT, "docs", "验包", f"{a.instr}.receipt-template.md")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(body + "\n")
    print("TEMPLATE=" + os.path.relpath(out, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
