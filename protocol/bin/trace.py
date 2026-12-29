#!/usr/bin/env python3
"""溯源台（trace）— 四层档案的唯一写入入口

用法：
  trace.py log       --type dispatch|deliver|verify|reject|revert --instr <令号> --repo <仓>
                     [--before <sha>] [--after <sha>] [--verdict PASS|BLOCK|COND|UNKNOWN]
                     [--actor audit] [--evidence <路径>] [--note <一句>]
  trace.py decide    --id D-YYYYMMDD-NN --who user|audit --question <问题>
                     --decision <结论> --reason <依据> [--scope a,b] [--reversible yes|no]
  trace.py lesson    --id L-NNN --title <标题> --symptom <现象> --root <根因>
                     --guard <防线> --source <出处> [--recur 1]
  trace.py verify    校验四层链条完整性，非零退出即断链
  trace.py list      最近 20 条事件 + 决策 + 经验卡

设计原则：
- 一坑一卡：同 id 再写是"复发+1"，不是新建
- 事件只追加，不改写（append-only）
- verify 必须能喊：断链时非零退出
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone, timedelta

CST = timezone(timedelta(hours=8))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AUDIT = os.path.join(ROOT, "audit")
EVENTS = os.path.join(AUDIT, "EVENTS.jsonl")
DECISIONS = os.path.join(AUDIT, "DECISIONS.jsonl")
LESSONS = os.path.join(AUDIT, "LESSONS")
SNAPSHOT = os.path.join(AUDIT, "SNAPSHOT", "manifest.json")

TYPES = ("dispatch", "deliver", "verify", "reject", "revert")
VERDICTS = ("PASS", "BLOCK", "COND", "UNKNOWN")


def now():
    return datetime.now(CST).strftime("%Y-%m-%dT%H:%M+08:00")


def append_jsonl(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False, sort_keys=False) + "\n")


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except Exception as e:
                raise SystemExit("[TRACE] %s 第 %d 行不是合法 JSON：%r" % (os.path.basename(path), i, e))
    return out


def cmd_log(a):
    if a.type not in TYPES:
        raise SystemExit("[TRACE] type 必须属于 %s，收到 %r" % (TYPES, a.type))
    if a.verdict and a.verdict not in VERDICTS:
        raise SystemExit("[TRACE] verdict 必须属于 %s，收到 %r" % (VERDICTS, a.verdict))
    ev = {
        "ts": now(),
        "actor": a.actor,
        "type": a.type,
        "instr": a.instr,
        "repo": a.repo,
        "before": a.before,
        "after": a.after,
        "verdict": a.verdict,
        "evidence": a.evidence,
        "note": a.note,
    }
    append_jsonl(EVENTS, ev)
    print("[TRACE] +%s %s %s %s" % (a.type, a.instr, a.repo, a.verdict or ""))


def cmd_decide(a):
    if not re.match(r"^(D|DEC)-\d{8}-\d{2}$", a.id):
        raise SystemExit(
            "[TRACE] 决策 id 必须形如 D-20261213-01 或 DEC-20261213-01，收到 %r"
            "（纯 D-NN 属规则编号空间，决策不得占用）" % a.id)
    if a.reversible not in ("yes", "no"):
        raise SystemExit("[TRACE] reversible 必须是 yes 或 no")
    for k in ("question", "decision", "reason"):
        if not getattr(a, k):
            raise SystemExit("[TRACE] 决策缺 %s（没有依据的决策等于没记）" % k)
    for d in read_jsonl(DECISIONS):
        if d.get("id") == a.id:
            raise SystemExit("[TRACE] 决策 %s 已存在，决策一 id 一条，不许覆盖" % a.id)
    append_jsonl(DECISIONS, {
        "id": a.id, "ts": now(), "who": a.who,
        "question": a.question, "decision": a.decision, "reason": a.reason,
        "scope": [s.strip() for s in a.scope.split(",") if s.strip()] if a.scope else [],
        "reversible": a.reversible, "evidence": a.evidence,
    })
    print("[TRACE] +decision %s" % a.id)


LESSON_TMPL = """---
id: {id}
title: {title}
first_seen: {ts}
last_recur: {ts}
recur: {recur}
guard_state: 已落地
source: {source}
---

## 现象

{symptom}

## 根因

{root}

## 防线（改了什么机制，让这个错以后喊得出来）

{guard}

## 复发

{recur} 次
"""


def cmd_lesson(a):
    if not re.match(r"^L-\d{3}$", a.id):
        raise SystemExit("[TRACE] 经验卡 id 必须形如 L-001")
    os.makedirs(LESSONS, exist_ok=True)
    hits = [f for f in os.listdir(LESSONS) if f.startswith(a.id + "-") or f.startswith(a.id + ".")
            or f.startswith(a.id + "_")]
    if hits:
        path = os.path.join(LESSONS, hits[0])
        text = open(path, encoding="utf-8").read()
        m = re.search(r"^recur: (\d+)$", text, re.M)
        old = int(m.group(1)) if m else 0
        new = old + 1
        text = re.sub(r"^recur: \d+$", "recur: %d" % new, text, count=1, flags=re.M)
        text = re.sub(r"^last_recur: .*$", "last_recur: %s" % now(), text, count=1, flags=re.M)
        open(path, "w", encoding="utf-8").write(text)
        print("[TRACE] ~%s 复发+1 → %d（未新建）" % (a.id, new))
        return
    for k in ("symptom", "root", "guard"):
        if not getattr(a, k):
            raise SystemExit("[TRACE] 经验卡缺 %s —— 没有防线的卡不算经验" % k)
    slug = re.sub(r"[^\w\u4e00-\u9fa5]+", "-", a.title).strip("-")[:40]
    path = os.path.join(LESSONS, "%s-%s.md" % (a.id, slug))
    open(path, "w", encoding="utf-8").write(LESSON_TMPL.format(
        id=a.id, title=a.title, ts=now(), recur=a.recur, source=a.source or "-",
        symptom=a.symptom, root=a.root, guard=a.guard))
    print("[TRACE] +lesson %s %s" % (a.id, os.path.basename(path)))


def cmd_verify(a):
    bad = []
    # 0 空档案不算通过：条数为 0 时 PASS 是假绿（除非显式 --allow-empty，用于新建仓自检）
    evs0 = read_jsonl(EVENTS)
    decs0 = read_jsonl(DECISIONS)
    n_l0 = len([f for f in os.listdir(LESSONS) if f.endswith(".md")]) if os.path.isdir(LESSONS) else 0
    if not a.allow_empty and (len(evs0) == 0 or len(decs0) == 0 or n_l0 == 0):
        bad.append("EMPTY: events=%d decisions=%d lessons=%d 至少一层为空 → 不许判 PASS（新建仓请加 --allow-empty）"
                   % (len(evs0), len(decs0), n_l0))
    # 1 events 可解析
    evs = evs0
    # 2 每条 dispatch 有 instr
    for e in evs:
        if e.get("type") == "dispatch" and not e.get("instr"):
            bad.append("EVENTS: dispatch 无令号 → %r" % (e.get("ts"),))
    # 3 每条 verify 有 before/after 或 UNKNOWN 说明
    for e in evs:
        if e.get("type") == "verify" and not (e.get("before") and e.get("after")):
            if e.get("verdict") != "UNKNOWN":
                bad.append("EVENTS: verify 无 sha 对 → %r" % (e.get("instr"),))
    # 4 决策完整性
    for d in decs0:
        for k in ("id", "question", "decision", "reason", "scope", "reversible"):
            if not d.get(k):
                bad.append("DECISIONS: %s 缺 %s" % (d.get("id", "?"), k))
        # 4b 编号空间隔离：决策不得占用规则编号 D-NN（纯两位）
        _id = str(d.get("id", ""))
        if re.match(r"^D-\d{2}$", _id):
            bad.append(
                "DECISIONS: %s 占用规则编号空间（D-NN 属规则），"
                "决策须用 D-YYYYMMDD-NN 或 DEC-YYYYMMDD-NN" % _id)
        elif not re.match(r"^(D-\d{8}-\d+|DEC-\d{8}-\d+)$", _id):
            bad.append(
                "DECISIONS: %s 编号格式不合规，"
                "须为 D-YYYYMMDD-NN 或 DEC-YYYYMMDD-NN" % _id)
    # 5 经验卡四段齐全
    n_lesson = 0
    if os.path.isdir(LESSONS):
        for f in sorted(os.listdir(LESSONS)):
            if not f.endswith(".md"):
                continue
            n_lesson += 1
            t = open(os.path.join(LESSONS, f), encoding="utf-8").read()
            if f.startswith("FAMILY-"):
                # 族卡：不要求四段，但必须声明成员与共性
                for seg in ("family:", "name:", "members:", "## 共同形态", "## 通用防线"):
                    if seg not in t:
                        bad.append("FAMILY: %s 缺「%s」" % (f, seg))
                continue
            for seg in ("## 现象", "## 根因", "## 防线", "recur:"):
                if seg not in t:
                    bad.append("LESSONS: %s 缺「%s」" % (f, seg))
    # 6 SNAPSHOT
    if not os.path.exists(SNAPSHOT):
        bad.append("SNAPSHOT: 缺 manifest.json")
    else:
        try:
            m = json.load(open(SNAPSHOT, encoding="utf-8"))
            for k in ("repo", "outside", "verify"):
                if k not in m:
                    bad.append("SNAPSHOT: manifest 缺 %s" % k)
        except Exception as e:
            bad.append("SNAPSHOT: manifest 不是合法 JSON %r" % (e,))

    n_dec = len(decs0)
    print("[TRACE] events=%d decisions=%d lessons=%d" % (len(evs), n_dec, n_lesson))
    if bad:
        for b in bad:
            print("[TRACE] FAIL %s" % b)
        raise SystemExit(2)
    print("[TRACE] verify PASS 四层链条完整")
    return 0


def cmd_list(a):
    evs = read_jsonl(EVENTS)[-20:]
    print("== EVENTS 最近 %d ==" % len(evs))
    for e in evs:
        print("  %s %-8s %-28s %-6s %s" % (e.get("ts", "")[:16], e.get("type"),
                                           e.get("instr") or "-", e.get("verdict") or "",
                                           e.get("note") or ""))
    decs = read_jsonl(DECISIONS)
    print("== DECISIONS %d ==" % len(decs))
    for d in decs:
        print("  %s %s" % (d.get("id"), d.get("decision", "")[:60]))
    if os.path.isdir(LESSONS):
        print("== LESSONS ==")
        for f in sorted(os.listdir(LESSONS)):
            if f.endswith(".md"):
                t = open(os.path.join(LESSONS, f), encoding="utf-8").read()
                m = re.search(r"^recur: (\d+)$", t, re.M)
                print("  %-6s 复发%s" % (f.split("-")[0] + "-" + f.split("-")[1], m.group(1) if m else "?"))


def main():
    p = argparse.ArgumentParser(prog="trace")
    sub = p.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("log")
    g.add_argument("--type", required=True)
    g.add_argument("--instr")
    g.add_argument("--repo")
    g.add_argument("--before")
    g.add_argument("--after")
    g.add_argument("--verdict")
    g.add_argument("--actor", default="audit")
    g.add_argument("--evidence")
    g.add_argument("--note")
    g.set_defaults(fn=cmd_log)

    g = sub.add_parser("decide")
    g.add_argument("--id", required=True)
    g.add_argument("--who", default="user")
    g.add_argument("--question", required=True)
    g.add_argument("--decision", required=True)
    g.add_argument("--reason", required=True)
    g.add_argument("--scope")
    g.add_argument("--reversible", default="yes")
    g.add_argument("--evidence")
    g.set_defaults(fn=cmd_decide)

    g = sub.add_parser("lesson")
    g.add_argument("--id", required=True)
    g.add_argument("--title")
    g.add_argument("--symptom")
    g.add_argument("--root")
    g.add_argument("--guard")
    g.add_argument("--source")
    g.add_argument("--recur", type=int, default=1)
    g.set_defaults(fn=cmd_lesson)

    g = sub.add_parser("verify")
    g.add_argument("--allow-empty", action="store_true")
    g.set_defaults(fn=cmd_verify)
    g = sub.add_parser("list")
    g.set_defaults(fn=cmd_list)

    a = p.parse_args()
    rc = a.fn(a)
    raise SystemExit(rc or 0)


if __name__ == "__main__":
    main()
