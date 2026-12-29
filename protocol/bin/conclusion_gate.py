#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""conclusion_gate.py —— 「结论取证四要素」判据稿附件（拟 D-46 / FT-520-20261226-D46-CONCLUSION-FOUR）

用法:
  python3 protocol/bin/conclusion_gate.py <结论文件.md> [--head <sha>] [--json]
  python3 protocol/bin/conclusion_gate.py --selftest

载体择一（同一文件只允许一种）：
  ① front-matter 内 source_head / commands / observed_output / minimal_repro
     （commands、observed_output 为 JSON 数组或 YAML "- " 列表）
  ② 正文内 ```conclusion 代码块，内容为一个 JSON 对象，含上述四个键
  ③ 文件整体为一个 JSON 对象，含上述四个键

退出码: 0 全绿 / 1 有红 / 2 输入不足无法判定
红标签:
  MISSING_SOURCE_HEAD / BAD_SOURCE_HEAD / STALE_HEAD
  MISSING_COMMANDS / MISSING_OBSERVED_OUTPUT / PAIR_MISMATCH / PLACEHOLDER
  MISSING_MINIMAL_REPRO / VAGUE_CLAIM / UNKNOWN_WITHOUT_PROOF / AMBIGUOUS_CARRIER
说明: 本脚本是 520 出稿的可执行判据附件，不是已生效规则；规则正文与台账待 FT 票获批后由 520 入真源升版，审计侧按真源落闸，不得自行改口径。
"""
import argparse
import json
import re
import sys

SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
FENCE_RE = re.compile(r"```conclusion\s*\n(.*?)\n```", re.S | re.M)
FM_RE = re.compile(r"\ufeff?---\s*\n(.*?)\n---", re.S | re.M)
PLACEHOLDERS = ("略", "TODO", "TBD", "待补", "同上", "...", "<", ">")
VAGUE = ("基本可用", "大体", "应该没问题", "差不多", "大概率", "已基本完成", "应该可以", "问题不大")
KEYS = ("source_head", "commands", "observed_output", "minimal_repro")


def _is_placeholder(v):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    return any(p in s for p in PLACEHOLDERS)


def _parse_list(v):
    """接受 JSON 数组或 YAML '- ' 多行列表；其余判非列表。"""
    if isinstance(v, list):
        return v
    if not isinstance(v, str):
        return None
    s = v.strip()
    if not s:
        return None
    if s.startswith("["):
        try:
            arr = json.loads(s)
            return arr if isinstance(arr, list) else None
        except Exception:
            return None
    lines = [ln.strip() for ln in s.splitlines() if ln.strip()]
    if lines and all(ln.startswith("- ") for ln in lines):
        return [ln[2:].strip() for ln in lines]
    return None


def _parse_fm(text):
    m = FM_RE.match(text)
    if not m:
        return {}
    d = {}
    for line in m.group(1).splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        d[k.strip()] = v.strip()
    return d


def _parse_conclusion_block(text):
    ms = FENCE_RE.findall(text)
    if len(ms) > 1:
        return None, "AMBIGUOUS_CARRIER"
    if len(ms) == 1:
        try:
            obj = json.loads(ms[0])
            return (obj if isinstance(obj, dict) else None), None
        except Exception:
            return None, "BAD_CONCLUSION_JSON"
    fm = _parse_fm(text)
    if any(k in fm for k in KEYS):
        return fm, None
    try:
        obj = json.loads(text.strip())
        if isinstance(obj, dict) and any(k in obj for k in KEYS):
            return obj, None
    except Exception:
        pass
    return None, "NO_CARRIER"


def check(text, head=None):
    """返回 (reds, verdict)；reds 为 (label, why) 列表。"""
    obj, err = _parse_conclusion_block(text or "")
    if err:
        return [(err, "结论四要素载体缺失或不唯一（须 front-matter 或单个 ```conclusion 块）")], "BLOCK"

    reds = []
    sh = obj.get("source_head")
    if sh is None or not str(sh).strip():
        reds.append(("MISSING_SOURCE_HEAD", "缺 source_head：结论未锁定观察面提交锚"))
    else:
        parts = [p.strip() for p in re.split(r"[,;\s]+", str(sh)) if p.strip()]
        bad = []
        for p in parts:
            s = p.split("@")[-1].split(":")[-1]
            if not SHA_RE.match(s):
                bad.append(p)
        if bad:
            reds.append(("BAD_SOURCE_HEAD", "source_head 非 7~40 位十六进制 commit sha：%s" % ",".join(bad[:3])))
        elif head and SHA_RE.match(head) and sha_matches(parts, head):
            reds.append(("STALE_HEAD", "source_head 与当前 HEAD %s 不一致（观察面过期）" % head[:7]))

    cmds = _parse_list(obj.get("commands"))
    outs = _parse_list(obj.get("observed_output"))
    if cmds is None or not cmds:
        reds.append(("MISSING_COMMANDS", "缺 commands[]：结论无可复跑命令原文"))
    elif any(_is_placeholder(c) for c in cmds):
        reds.append(("PLACEHOLDER", "commands[] 含占位符（略/TODO/.../<...>）"))
    if outs is None or not outs:
        reds.append(("MISSING_OBSERVED_OUTPUT", "缺 observed_output[]：结论无真实输出摘录"))
    elif any(_is_placeholder(o) for o in outs):
        reds.append(("PLACEHOLDER", "observed_output[] 含占位符（略/TODO/.../<...>）"))
    if cmds is not None and outs is not None and len(cmds) != len(outs):
        reds.append(("PAIR_MISMATCH", "commands[%d] 与 observed_output[%d] 条数不等" % (len(cmds), len(outs))))

    rep = obj.get("minimal_repro")
    if rep is None or not str(rep).strip() or len(str(rep).strip()) < 8 or _is_placeholder(rep):
        reds.append(("MISSING_MINIMAL_REPRO", "缺 minimal_repro：无最小复现步骤/判据落点"))

    body = text or ""
    if any(w in body for w in VAGUE) and "UNKNOWN" not in body.upper():
        reds.append(("VAGUE_CLAIM", "含模糊定性词且未声明 UNKNOWN（违反三态诚实）"))
    if "UNKNOWN" in body.upper() and (cmds is None or not cmds):
        reds.append(("UNKNOWN_WITHOUT_PROOF", "声明 UNKNOWN 但无 commands[]：客观不可测须给出尝试命令"))

    return reds, ("PASS" if not reds else "FAIL")


def sha_matches(parts, head):
    h = head.lower()
    return not any(str(p).lower().endswith(h) or h in str(p).lower() for p in parts)


def selftest():
    good = {
        "source_head": "fb97ca6",
        "commands": ["git log --oneline -1", "python3 protocol/bin/identity-gate.sh audit . --json"],
        "observed_output": ["fb97ca6 feat(handoff)", '{"result":"PASS"} rc=0'],
        "minimal_repro": "干净 clone 后跑 identity-gate audit . --json，应 PASS rc=0",
    }
    cases = []
    cases.append(("正例-标准", json.dumps(good, ensure_ascii=False), None, False))

    multi = dict(good, source_head="origin/main:fb97ca6fe0d1a2b3, origin/outbox/520:565f4e1aabbccdd")
    cases.append(("正例-多仓锚", "```conclusion\n" + json.dumps(multi, ensure_ascii=False) + "\n```", None, False))

    unk = dict(good, commands=["timeout 20 curl -sS https://api.example.com/progress"],
               observed_output=["HTTP 433 rc=0"],
               minimal_repro="云函数 op=list 超时复现，客观不可测")
    cases.append(("正例-UNKNOWN有命令", "```conclusion\n" + json.dumps(unk, ensure_ascii=False) + "\n```\nUNKNOWN", None, False))

    fm = "---\n" + "\n".join([
        "source_head: fb97ca6",
        "commands: " + json.dumps(good["commands"], ensure_ascii=False),
        "observed_output: " + json.dumps(good["observed_output"], ensure_ascii=False),
        "minimal_repro: " + good["minimal_repro"],
    ]) + "\n---\n\n正文"
    cases.append(("正例-front-matter", fm, None, False))

    cases.append(("正例-Head一致", "```conclusion\n" + json.dumps(good, ensure_ascii=False) + "\n```", "fb97ca6", False))
    cases.append(("反例-Head过期", "```conclusion\n" + json.dumps(good, ensure_ascii=False) + "\n```", "4a7e8f0abcdef1234567890abcdef1234567890", True))
    cases.append(("反例-缺source_head", "```conclusion\n" + json.dumps({k: v for k, v in good.items() if k != "source_head"}, ensure_ascii=False) + "\n```", None, True))
    cases.append(("反例-坏source_head", "```conclusion\n" + json.dumps(dict(good, source_head="main"), ensure_ascii=False) + "\n```", None, True))
    cases.append(("反例-缺commands", "```conclusion\n" + json.dumps({k: v for k, v in good.items() if k != "commands"}, ensure_ascii=False) + "\n```", None, True))
    cases.append(("反例-占位符", "```conclusion\n" + json.dumps(dict(good, observed_output=["略"]), ensure_ascii=False) + "\n```", None, True))
    cases.append(("反例-条数不等", "```conclusion\n" + json.dumps(dict(good, observed_output=["只一条"]), ensure_ascii=False) + "\n```", None, True))
    cases.append(("反例-缺minimal_repro", "```conclusion\n" + json.dumps({k: v for k, v in good.items() if k != "minimal_repro"}, ensure_ascii=False) + "\n```", None, True))
    cases.append(("反例-模糊定性", "```conclusion\n" + json.dumps(good, ensure_ascii=False) + "\n```\n大体没问题", None, True))
    cases.append(("反例-UNKNOWN无命令", "```conclusion\n" + json.dumps(dict(good, commands=[]), ensure_ascii=False) + "\n```\nUNKNOWN", None, True))
    cases.append(("反例-无载体", "结论：一切正常。", None, True))
    cases.append(("反例-双载体", "```conclusion\n" + json.dumps(good, ensure_ascii=False) + "\n```\n```conclusion\n{}\n```", None, True))

    ok = 0
    for name, txt, hd, expect_red in cases:
        reds, _ = check(txt, hd)
        is_red = bool(reds)
        passed = is_red == expect_red
        ok += int(passed)
        print("%s %-22s reds=%s" % ("✓" if passed else "✗", name, ",".join(r[0] for r in reds) or "0"))
    print("RESULT %d/%d %s" % (ok, len(cases), "GREEN" if ok == len(cases) else "RED"))
    return 0 if ok == len(cases) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--head")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.file:
        print("BLOCK 未给结论文件")
        return 2
    try:
        txt = open(a.file, encoding="utf-8", errors="replace").read()
    except OSError as e:
        print("BLOCK 文件不可读：%s" % e)
        return 2
    reds, verdict = check(txt, a.head)
    if a.json:
        print(json.dumps({"verdict": verdict, "reds": [{"label": l, "why": w} for l, w in reds]}, ensure_ascii=False))
    else:
        print("CONCLUSION-FOUR %s" % verdict)
        for l, w in reds:
            print("  ✗ %s: %s" % (l, w))
    return 1 if reds else 0


if __name__ == "__main__":
    sys.exit(main())
