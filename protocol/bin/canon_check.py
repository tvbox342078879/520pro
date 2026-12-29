#!/usr/bin/env python3
"""口径同源校验：各仓 core-8 的「交付动作受控词」段必须与 protocol/canon/M3.md 逐字一致
（把本方取值替换回 {{...}} 占位符后比较）。
用法: canon_check.py <工程 520|iAn> --repo <仓路径> [--core8 <相对路径>]
rc: 0 同源 / 2 不同源
"""
import hashlib, json, pathlib, re, sys, subprocess

HERE = pathlib.Path(__file__).resolve().parent
CANON = HERE.parent / "canon" / "M3.md"
VALUES = json.loads((HERE.parent / "canon" / "values.json").read_text(encoding="utf-8"))
CORE8 = {"520": ["通用层/rules/core-8.md", "boot/rules/core-8.md"],
         "iAn": ["boot/rules/core-8.md", "boot/judge/通用层/rules/core-8.md"]}

def arg(n, d=None):
    a = sys.argv
    return a[a.index(n) + 1] if n in a else d

def extract(text):
    i = text.find("**交付动作受控词")
    if i < 0:
        return None
    tail = text[i:]
    for stop in ("\n- **M4", "\n- **M5", "\n- **M3"):
        j = tail.find(stop)
        if j > 0:
            tail = tail[:j]
    return "\n".join(l.rstrip() for l in tail.rstrip().splitlines())

def main():
    proj = arg("--actor") or sys.argv[1]
    repo = pathlib.Path(arg("--repo", "."))
    names = VALUES[proj]
    canon = CANON.read_text(encoding="utf-8").rstrip()
    found = None
    for rel in CORE8[proj]:
        f = repo / rel
        if f.is_file():
            found = (rel, extract(f.read_text(encoding="utf-8"))); break
    if not found:
        print("FAIL 未找到 core-8"); return 2
    rel, block = found
    if block is None:
        print("FAIL 在 %s 里找不到「交付动作受控词」段" % rel); return 2
    norm = block
    for k, v in names.items():
        norm = norm.replace(v, "{{%s}}" % k)
    h = hashlib.sha256(norm.encode()).hexdigest()
    hc = hashlib.sha256(canon.encode()).hexdigest()
    print("PROJECT=%s FILE=%s" % (proj, rel))
    print("SHA=%s" % h)
    if norm == canon:
        print("VERDICT=PASS 口径同源（与 protocol/canon/M3.md 逐字一致）"); return 0
    a, b = norm.splitlines(), canon.splitlines()
    for i, (x, y) in enumerate(zip(a, b), 1):
        if x != y:
            print("VERDICT=FAIL 第 %d 行不同" % i)
            print("  本仓: %s" % x)
            print("  口径: %s" % y); return 2
    print("VERDICT=FAIL 行数不同：本仓 %d 行 / 口径 %d 行" % (len(a), len(b))); return 2

if __name__ == "__main__":
    sys.exit(main())
