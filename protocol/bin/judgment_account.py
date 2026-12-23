#!/usr/bin/env python3
"""判罚入账闸（沈-38 / D-38）：非 PASS 的判定必须把红项写进 criteria_failed。
留一笔（COND-PASS 带瑕疵）也进账，否则 ATTRIB 矩阵看不见劣化点。
用法: judgment_account.py [JUDGMENTS.jsonl]
rc: 0 全入账 / 2 有未入账（RETURN|FAIL 空 criteria）/ 3 仅 COND-PASS 空 criteria（提示）
"""
import sys, json, pathlib

def main():
    p = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else \
        pathlib.Path(__file__).resolve().parent.parent.parent / "audit" / "JUDGMENTS.jsonl"
    hard, soft = [], []
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        d = json.loads(line)
        v = d.get("verdict", "")
        cf = d.get("criteria_failed") or []
        if v in ("RETURN", "FAIL") and not cf:
            hard.append((d.get("j_id"), v))
        elif v == "COND-PASS" and not cf:
            b = (d.get("basis") or "")
            if any(k in b for k in ("瑕疵", "留一笔", "未过", "条件", "不计", "保留")):
                soft.append((d.get("j_id"), v))
    for j, v in hard:
        print("%s 未入账：判 %s 但 criteria_failed 为空（留一笔必须写进账）" % (j, v))
    for j, v in soft:
        print("%s 提示：COND-PASS 带条件但未列 criteria_failed" % j)
    print("合计：硬缺 %d / 软提示 %d" % (len(hard), len(soft)))
    return 2 if hard else (3 if soft else 0)

if __name__ == "__main__":
    sys.exit(main())
