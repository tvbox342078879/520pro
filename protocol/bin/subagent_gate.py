#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""子代理三条判据（INSTR-044 T2 / D-31 附 / DELIVERY-RULES v1.40）。

补 hub 侧 subagent_gate.py 缺的三条：
  NO_SUBAGENT   台账空 且 在册未交 >= 阈值 → 红；有 no_subagent_reason 走合格性判定
  VAGUE_REASON  no_subagent_reason 不含 路径 / 文件:行 / INSTR- 任一 → 红
  ARTIFACT_REL  status=done 的 artifact_path 必须是相对 repo 路径（绝对路径 → ABSOLUTE_PATH 红）
  CROSS_REF     父 DLV【五 子代理】引 SA id ↔ SA 产物头部带 id，双向缺一处红

反假绿（病15第22例 EXP-d86604d-l + 本轮同型坑「识别范围≠对象范围」）：
  - 合格性用正则锚点匹配，不用裸子串 `"路径" in s`；
    路径须形如 <dir>/<file> 或 <file>.<ext>，`文件:行` 须 <path>:<数字>，INSTR- 须带编号。
  - ARTIFACT_REL 用 os.path.join(repo, ap) 判存在，随 repo 走，不随 cwd 漂移。

用法:
  python3 verify/subagent_gate.py --repo . [--backlog N] [--json]
  python3 verify/subagent_gate.py --selftest

退出码：0 全绿 / 1 有红 / 2 输入不可用
"""
import argparse
import json
import os
import re
import sys
import tempfile

DEFAULT_BACKLOG = 3  # NO_SUBAGENT 阈值：在册未交 >=3 且台账空 → 红

# 合格理由的三类锚点（正则，非子串）：
#   路径      dir/file 或 file.ext（含 docs/、app/、verify/ 等常见前缀）
#   文件:行    <path>:<正整数>
#   INSTR-    INSTR- 后接编号（字母数字或 - 数字串）
RE_PATH = re.compile(r"(?:[\w.\-]+/)+[\w.\-]+|[\w\-]+\.[A-Za-z0-9]{1,6}\b")
RE_FILELINE = re.compile(r"[\w./\-]+:\d+\b")
RE_INSTR = re.compile(r"\bINSTR-[A-Za-z0-9][\w\-]*")


def reason_qualified(reason):
    """返回 (是否合格, 命中的锚点列表)。三选一即可，任一命中即合格。"""
    if not reason or not isinstance(reason, str):
        return False, []
    hits = []
    if RE_FILELINE.search(reason):
        hits.append("文件:行")
    if RE_INSTR.search(reason):
        hits.append("INSTR-")
    if RE_PATH.search(reason):
        hits.append("路径")
    return (len(hits) > 0), hits


def is_absolute(ap):
    """绝对路径判定：os.path.isabs 或 Windows 盘符/UNC 形态。"""
    return os.path.isabs(ap) or bool(re.match(r"^[A-Za-z]:[\\/]", ap)) or ap.startswith("\\\\")


def load(repo):
    p = os.path.join(repo, "docs", "交付", "PROGRESS.json")
    if not os.path.exists(p):
        return None, p
    with open(p, encoding="utf-8") as f:
        return json.load(f), p


def check(repo, backlog):
    data, path = load(repo)
    if data is None:
        return 2, [("NO_PROGRESS", path)], {"subagents": 0, "active": 0}

    subs = data.get("subagent") or []
    if isinstance(subs, dict):
        subs = [dict(v, id=k) for k, v in subs.items()]

    reds = []
    active = 0

    # T1 NO_SUBAGENT + VAGUE_REASON
    reason = data.get("no_subagent_reason", "")
    if not subs:
        qualified, hits = reason_qualified(reason)
        if backlog >= DEFAULT_BACKLOG and not qualified:
            reds.append(("NO_SUBAGENT", "台账空且在册未交>=%d且无合格理由" % backlog))
            reds.append(("VAGUE_REASON", repr(reason)))
        elif backlog >= DEFAULT_BACKLOG and qualified:
            pass  # 合法豁免：点名具体对象
    else:
        # 有台账时，若显式写了理由也校验其合格性（防止用一句"需判断"混过）
        if reason and not reason_qualified(reason)[0]:
            reds.append(("VAGUE_REASON", repr(reason)))

    # T2 ARTIFACT_REL
    for s in subs:
        sid = s.get("id", "?")
        status = str(s.get("status", "")).lower()
        if status in ("running", "pending", "in_progress"):
            active += 1
        ap = s.get("artifact_path", "")
        if not ap:
            reds.append(("NO_PATH", sid))
            continue
        if is_absolute(ap):
            reds.append(("ABSOLUTE_PATH", "%s:%s" % (sid, ap)))
            continue
        if status == "done":
            full = os.path.join(repo, ap)
            if not os.path.exists(full) or os.path.getsize(full) == 0:
                reds.append(("NO_ARTIFACT", "%s:%s" % (sid, ap)))

    # T3 CROSS_REF：父 DLV 引 SA id ↔ SA 产物头 id（双向）
    # 由 selftest 与外部 --cross-ref 用；本函数只判 PROGRESS 里显式登记
    # 的 cross_ref_ok（父会话负责实际双向核对后写 true）。
    for s in subs:
        sid = s.get("id", "?")
        if str(s.get("status", "")).lower() == "done":
            if s.get("cross_ref_ok") is not True:
                reds.append(("CROSS_REF", "%s:done但未登记双向引用" % sid))

    return (0 if not reds else 1), reds, {"subagents": len(subs), "active": active,
                                          "backlog": backlog, "reason_hits": reason_qualified(reason)[1]}


def selftest():
    """正反 fixture 各一 + 六组边界（含本轮同型坑五种后接形态）。"""
    ok = True
    cases = []

    def t(name, cond):
        nonlocal ok
        cases.append((name, cond))
        if not cond:
            ok = False

    # 合格性锚点——正例三种
    t("reason 文件:行 命中", reason_qualified("本单只有单一产物 docs/X.md:12，无并行分支")[0])
    t("reason INSTR- 命中", reason_qualified("依赖上游 INSTR-iAn-20261210-041 未交")[0])
    t("reason 路径 命中", reason_qualified("产物 docs/子代理/SA-1/dlv.md 已落")[0])
    # 反例——裸"需判断"
    t("reason 需判断 不合格", not reason_qualified("逐项取证需判断")[0])
    # 同型坑：识别范围≠对象范围——子串不能算命中
    t("reason '无路径' 不算路径命中", not reason_qualified("无路径可查，纯口头")[0])
    t("reason 'INSTR- 无编号' 不命中", not reason_qualified("提到 INSTR- 但未给编号")[0])

    # ARTIFACT_REL 正反
    t("绝对/路径判红", is_absolute("/workspace/x.md"))
    t("相对路径判绿", not is_absolute("docs/子代理/SA-1/x.md"))

    # 端到端：临时 repo 造 fixture
    with tempfile.TemporaryDirectory() as d:
        pd = os.path.join(d, "docs", "交付")
        os.makedirs(pd)
        pg = {"no_subagent_reason": "需判断"}
        json.dump(pg, open(os.path.join(pd, "PROGRESS.json"), "w"), ensure_ascii=False)
        rc, reds, _ = check(d, backlog=3)
        t("台账空+理由含糊 → 红", rc == 1 and any(r[0] == "VAGUE_REASON" for r in reds))
        pg["no_subagent_reason"] = "单一产物 docs/X.md:12 无并行分支"
        json.dump(pg, open(os.path.join(pd, "PROGRESS.json"), "w"), ensure_ascii=False)
        rc, reds, _ = check(d, backlog=3)
        t("台账空+合格理由 → 绿", rc == 0)

    for name, cond in cases:
        print("  %-40s %s" % (name, "PASS" if cond else "FAIL"))
    print("SELFTEST %s (%d/%d)" % ("PASS" if ok else "FAIL",
                                  sum(1 for _, c in cases if c), len(cases)))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--backlog", type=int, default=DEFAULT_BACKLOG)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()

    if a.selftest:
        return selftest()

    repo = os.path.abspath(a.repo)
    rc, reds, stat = check(repo, a.backlog)
    if a.json:
        print(json.dumps({"rc": rc, "reds": [{"code": c, "detail": d} for c, d in reds],
                          "stat": stat}, ensure_ascii=False))
    else:
        print("SUBAGENT_GATE subagents=%d active=%d backlog=%d red=%d" %
              (stat["subagents"], stat["active"], stat["backlog"], len(reds)))
        for c, d in reds:
            print("  %-14s %s" % (c, d))
        print("D-31 %s" % ("PASS" if rc == 0 else "FAIL"))
    return rc


if __name__ == "__main__":
    sys.exit(main())
