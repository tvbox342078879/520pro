#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""闸健康度检查（KI-008）。

问题：一条闸长期恒红或恒绿，就脱离了真实判定——
红到没人看（dlv_check 对 DLV 恒红四条，520 干脆绕道），
绿到等于没做（只 warn 不 BLOCK 的"强制"）。
两种形态结果一样：闸在，但没起作用。

做法：拿当前闸去重跑一批历史真实单据，按规则聚合红率。
某条规则在样本里几乎全红（≥阈值）或几乎不红，即判「疑似失效」。

⚠ 这不是判单据对错，是判闸本身是否还在区分好坏单。

用法：
  python3 protocol/bin/gate_health.py                    # 默认扫 520 仓 docs/交付
  python3 protocol/bin/gate_health.py --dir <目录> [--glob "*.md"]
  python3 protocol/bin/gate_health.py --min-samples 5 --threshold 0.9 --json

退出码：0 全部正常 / 2 存在疑似失效规则 / 3 样本不足
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent           # protocol/bin → repo root
DLV = HERE / "dlv_check.py"


def default_dir():
    """默认取 repo_map 里 520 的仓 + docs/交付。"""
    try:
        m = json.loads((ROOT / "repo_map.local.json").read_text(encoding="utf-8"))
    except Exception:
        m = {}
    base = None
    v = m.get("520")
    if isinstance(v, dict):
        base = v.get("path")
    elif isinstance(v, str):
        base = v
    base = base or os.environ.get("ZHIYUAN_REPO_520") or "/home/user/work/p520-full"
    return pathlib.Path(base) / "docs" / "交付"


def normalize(line):
    """把一条红项归一成规则名：英文码优先，中文项去掉引号/括号内容后取前缀。"""
    s = line.strip()
    s = re.sub(r"^[-*•\s]+", "", s)
    m = re.match(r"^([A-Z][A-Z0-9_]{3,})", s)
    if m:
        return m.group(1)
    s = re.sub(r"「[^」]*」", "", s)
    s = re.sub(r"（[^）]*）", "", s)
    s = re.sub(r"\s+", "", s)
    return s[:12] or "(空)"


def run_gate(path):
    """跑 dlv_check，返回红项列表。"""
    try:
        r = subprocess.run([sys.executable, str(DLV), str(path)],
                           capture_output=True, text=True, timeout=60)
        out = r.stdout or ""
    except subprocess.TimeoutExpired:
        return ["GATE_TIMEOUT"]
    items = []
    for ln in out.splitlines():
        t = ln.strip()
        if t.startswith("- "):                       # 汇总块下的红项
            items.append(normalize(t))
        elif t.startswith("BLOCK "):
            body = t[6:].strip()
            if re.match(r"^交付单不合格", body):      # 汇总行，跳过
                continue
            items.append(normalize("BLOCK " + body))
    # 去重（同一规则在同单只计一次）
    seen, uniq = set(), []
    for it in items:
        if it not in seen:
            seen.add(it)
            uniq.append(it)
    return uniq


BASE = """---
type: {type}
project: "520"
dlv_id: DLV-520-20261220-901
phase: DELIVERY
instr_id: INSTR-X
responds_to: INSTR-X
actor: 520
{repo}commit: 03dce1a
instr_sha: ef37588
parent: c0446fd
progress_ref: "docs/交付/PROGRESS.json:commit:03dce1a"
rollback_ref: rollback/x
verdict: PASS
unknown: 0
author: 520
rules_version: v1.65
ts: 2026-12-23T09:00+08:00
---

## 【一 取证】

$ echo ok
ok    rc=0

## 【二 判据】

$ echo ok
ok    rc=0

## 【三 改动】

无。

## 【四 未做与UNKNOWN】

无。

## 【五 回滚】

rollback/x。

## 【六 待拍板】

无。卡点：无。

## 【七 入池经验】

入池条目：0
"""

# 反向样本：(名字, 期望命中的标签, 生成函数)
REVERSE_CASES = [
    ("无 repo（ts≥12-22 应强制）", "CI006_NO_REPO",
     lambda: BASE.format(type="DLV", repo="")),
    ("repo 写全称", "CI006_BAD_REPO",
     lambda: BASE.format(type="DLV", repo="repo: delivery-hub\n")),
    ("type 不在白名单", "type 取值非法",
     lambda: BASE.format(type="XXX", repo="repo: 520\n")),
    ("缺段落【五 回滚】", "缺段落",
     lambda: BASE.format(type="DLV", repo="repo: 520\n").replace("## 【五 回滚】\n\nrollback/x。\n", "")),
    ("缺 front-matter", "缺 front-matter",
     lambda: "# 没有单头\n\n## 【一 取证】\n"),
]


def run_reverse():
    """反向样本：故意造坏单，验证每条规则真的会响。

    一条从不触发的规则无法自证活着——这就是 KI-008 要的第二半。
    """
    import tempfile
    print("闸反向样本自检（每条规则都必须能被撞红）\n")
    fails = []
    with tempfile.TemporaryDirectory() as td:
        for name, expect, make in REVERSE_CASES:
            p = pathlib.Path(td) / "t.md"
            p.write_text(make(), encoding="utf-8")
            try:
                r = subprocess.run([sys.executable, str(DLV), str(p)],
                                   capture_output=True, text=True, timeout=60)
                out = (r.stdout or "") + (r.stderr or "")
            except subprocess.TimeoutExpired:
                out = "GATE_TIMEOUT"
            ok = expect in out
            print("  %s %-28s 期望命中 %s" % ("✓" if ok else "✗", name, expect))
            if not ok:
                fails.append(name)
                tail = "\n".join(out.strip().splitlines()[-4:])
                print("      实际输出尾部：\n        " + tail.replace("\n", "\n        "))
    print("\n结果：%s" % ("全部通过" if not fails else "%d 条未命中：%s" % (len(fails), ",".join(fails))))
    return 0 if not fails else 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=None)
    ap.add_argument("--glob", default="*.md")
    ap.add_argument("--min-samples", type=int, default=5)
    ap.add_argument("--threshold", type=float, default=0.9)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--max", type=int, default=0, help="只抽样最近 N 张（0=全量）；巡查用 8 保持轻量")
    ap.add_argument("--reverse", action="store_true", help="跑反向样本，验证规则能被撞红")
    a = ap.parse_args()

    if a.reverse:
        return run_reverse()

    d = pathlib.Path(a.dir) if a.dir else default_dir()
    if not d.is_dir():
        print("BLOCK 目录不存在：%s" % d)
        return 1

    files = sorted(p for p in d.glob(a.glob) if p.is_file())
    # 只跑交付类单（DLV/RPT/RCA 等 front-matter 带 type 的），跳过别的东西
    picked = []
    _max = None
    for p in files:
        try:
            head = p.read_text(encoding="utf-8", errors="ignore")[:400]
        except Exception:
            continue
        m = re.search(r"(?m)^type:\s*(\S+)", head)
        if m and m.group(1) in {"DLV", "RPT", "RCA", "FT", "HANDOFF", "ONBOARD", "AUTHZ", "RV"}:
            picked.append(p)

    if a.max and len(picked) > a.max:
        # 均匀抽样，覆盖全历史。
        # 只取最近 N 张会全是好单 → 健康度永远"无恒红"，又变成恒绿。
        step = len(picked) / float(a.max)
        picked = [picked[int(i * step)] for i in range(a.max)]
    n = len(picked)
    if n == 0:
        print("样本不足：%s 下没有可跑的单据（glob=%s）" % (d, a.glob))
        return 3

    stat = {}       # rule -> [红次数]
    for p in picked:
        for it in run_gate(p):
            stat.setdefault(it, 0)
            stat[it] += 1

    rows = []
    for rule, cnt in sorted(stat.items(), key=lambda kv: -kv[1]):
        rate = cnt / n
        verdict = "OK"
        bad = False
        if n >= a.min_samples:
            if rate >= a.threshold:
                verdict = "疑似恒红：对几乎全部单都报"
                bad = True
            elif cnt <= 1 and n >= 10:
                # 低频不等于形同虚设：可能是真没坏单。
                # 但一条从不触发的规则无法自证活着，必须靠"故意撞红"的反向样本证明。
                verdict = "低频：需反向样本自证有效"
        rows.append({"rule": rule, "hits": cnt, "samples": n, "rate": round(rate, 3),
                     "verdict": verdict, "bad": bad})

    if a.json:
        print(json.dumps({"dir": str(d), "samples": n, "rows": rows}, ensure_ascii=False, indent=2))
    else:
        print("闸健康度 ｜ 目录：%s ｜ 样本：%d 张单\n" % (d, n))
        print("%-34s %7s %8s  %s" % ("规则", "红次数", "红率", "判定"))
        print("-" * 86)
        for r in rows:
            print("%-34s %5s/%-2s %7.1f%%  %s" % (r["rule"], r["hits"], n, r["rate"] * 100, r["verdict"]))
        if n < a.min_samples:
            print("\n样本 %d < %d，不下单边判定（避免小样本误报）" % (n, a.min_samples))

    bad = [r for r in rows if r["bad"]]
    if n < a.min_samples:
        return 3
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
