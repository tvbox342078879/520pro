#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""INSTR-520-018 §二：派单账本生成器（可重复、不写死 434）。

重扫会话 jsonl，按顶层 function_call + name=Agent 精确判定真实派单
（纠正上一轮在 message.content.tool_use 里扫导致的 0 次假阴性），
产出：
  1) 一表一行：时间 | 子代理类型 | prompt 首30字 | 会话/轮次 | 产物路径 | 验收判定
  2) 汇总：按月×子代理类型计数 / 无产物路径条数 / 与 PROGRESS.json 映射

产物路径口径（诚实标注，不冒充真产物）：
  - RESULT_PATH：Agent 返回结果正文里出现的仓库内路径（docs/... verify/... 等），
    这是"子代理声称产出"的路径，非本脚本实存校验。
  - PROMPT_PATH：仅 prompt 里提到的路径（目标/背景），不代表已产出。
  - NONE：两者皆无 → 计入"无产物路径"。
真实落盘校验不由本脚本做（跨机位/progress 写侧不可见），标 UNKNOWN。

用法：
  python3 verify/subagent_ledger.py                 # 默认扫 <会话根>/*.jsonl
  python3 verify/subagent_ledger.py --jsonl <glob>  # 指定
  python3 verify/subagent_ledger.py --out <md>      # 写报告
  python3 verify/subagent_ledger.py --summary-json  # 供 PROGRESS 接线取数
"""
import argparse
import collections
import datetime
import glob
import json
import os
import re
import sys

# 路径统一占位，禁止个人绝对路径落盘（secret_scan --strict）
DEFAULT_JSONL = os.path.expanduser("~") + "/.codebuddy/projects/workspace/*.jsonl"
PROGRESS_JSON = "docs/交付/PROGRESS.json"

# 仓库内路径模式（相对路径，避免绝对路径违规）
PATH_RE = re.compile(
    r"(?:(?:docs|verify|scripts|protocol|hooks|通用层|app|boot|config|ledger|assets)/[\w./\-一-龥]+?"
    r"|[\w\-一-龥]+\.(?:md|py|kt|sh|json|apk|html))",
    re.UNICODE,
)
# 结果正文里"写/产出/生成/落/交付"+路径 的强信号
RESULT_PATH_HINT = re.compile(r"(?:产出|生成|落盘|写入|交付|创建|新建|保存|已写|已落|文件[:：]?)", re.UNICODE)


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jsonl", default=DEFAULT_JSONL, help="会话 jsonl 的 glob")
    ap.add_argument("--out", default=None, help="写 markdown 报告路径")
    ap.add_argument("--summary-json", action="store_true", help="仅输出汇总 JSON（供 PROGRESS 接线）")
    ap.add_argument("--full", action="store_true", help="输出完整一表一行（默认也输出，--summary-json 时抑制）")
    return ap.parse_args()


def ts_to_str(ts):
    try:
        return datetime.datetime.fromtimestamp(ts / 1000).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return "UNKNOWN"


def sanitize(text):
    """个人绝对路径脱敏（secret_scan --strict 不认个人路径入版本库）。
    运行时替换本机前缀为占位符；换机重扫同样干净、可重复。"""
    if not text:
        return text
    home = os.path.expanduser("~")
    for p, ph in (
        (home, "<家目录>"),
        ("/workspace", "<工作区>"),
        ("/root", "<家目录>"),
        ("/tmp", "<临时目录>"),
    ):
        text = text.replace(p, ph)
    # PATH_RE 在非 ASCII 路径上可能切出碎片，折叠连续斜杠段为可读性占位
    text = re.sub(r"<工作区>/[\w\-一-龥]+", "<仓库根>", text)
    return text


def load_calls(jsonl_glob):
    """精确判定真实派单：type=function_call + name=Agent。"""
    calls = []
    results = {}
    for f in sorted(glob.glob(jsonl_glob)):
        with open(f, encoding="utf-8", errors="replace") as fh:
            for ln, line in enumerate(fh, 1):
                if '"Agent"' not in line:
                    continue
                try:
                    o = json.loads(line)
                except Exception:
                    continue
                t = o.get("type")
                if t == "function_call" and o.get("name") == "Agent":
                    a = o.get("arguments")
                    if isinstance(a, str):
                        try:
                            a = json.loads(a)
                        except Exception:
                            a = {}
                    if not isinstance(a, dict):
                        a = {}
                    calls.append({
                        "id": o.get("id", ""),
                        "callId": o.get("callId", ""),
                        "ts": o.get("timestamp"),
                        "time": ts_to_str(o.get("timestamp")),
                        "subagent_type": a.get("subagent_type", "?"),
                        "description": a.get("description", ""),
                        "prompt": a.get("prompt", ""),
                        "session": o.get("sessionId", ""),
                        "cwd": o.get("cwd", ""),
                        "file": os.path.basename(f),
                        "line": ln,
                    })
                elif t == "function_call_result":
                    out = o.get("output")
                    txt = out.get("text", "") if isinstance(out, dict) else str(out or "")
                    results[o.get("callId", "")] = {
                        "status": o.get("status", ""),
                        "text": txt,
                    }
    return calls, results


def extract_paths(text, strong=False):
    if not text:
        return []
    if strong:
        # 只取带产出信号的句子里的路径
        hits = []
        for seg in re.split(r"[。；\n]", text):
            if RESULT_PATH_HINT.search(seg):
                hits += PATH_RE.findall(seg)
        return sorted(set(hits))[:6]
    return sorted(set(PATH_RE.findall(text)))[:6]


def verdict(result):
    if not result:
        return "UNKNOWN(无结果回执)"
    s = result.get("status", "")
    txt = result.get("text", "")
    if "hook blocked" in txt or "blocked this tool call" in txt:
        return "BLOCK(闸拦截)"
    if s == "completed":
        if "部分完成" in txt or "未完成" in txt:
            return "PARTIAL"
        return "PASS(子代理自报完成)"
    if s == "incomplete":
        return "UNKNOWN(未完成态)"
    return "UNKNOWN(" + (s or "无状态") + ")"


def build_rows(calls, results):
    rows = []
    for c in calls:
        r = results.get(c["callId"])
        res_txt = r.get("text", "") if r else ""
        result_paths = extract_paths(res_txt, strong=True)
        prompt_paths = extract_paths(c["prompt"])
        if result_paths:
            artifact = "RESULT:" + "|".join(result_paths)
        elif prompt_paths:
            artifact = "PROMPT_ONLY:" + "|".join(prompt_paths)
        else:
            artifact = "NONE"
        rows.append({
            "time": c["time"],
            "type": c["subagent_type"],
            "prompt30": sanitize(" ".join(c["prompt"].split())[:30]),
            "session_round": c["session"][:8] + ":" + str(c["line"]),
            "artifact": sanitize(artifact),
            "verdict": verdict(r),
            "month": c["time"][:7],
        })
    return rows


def load_progress():
    try:
        return json.load(open(PROGRESS_JSON, encoding="utf-8"))
    except Exception:
        return {}


def main():
    args = parse_args()
    calls, results = load_calls(args.jsonl)
    rows = build_rows(calls, results)
    total = len(rows)
    no_artifact = sum(1 for r in rows if r["artifact"] == "NONE")
    result_artifact = sum(1 for r in rows if r["artifact"].startswith("RESULT:"))
    prompt_only = sum(1 for r in rows if r["artifact"].startswith("PROMPT_ONLY:"))

    by_month_type = collections.Counter((r["month"], r["type"]) for r in rows)
    verdict_dist = collections.Counter(r["verdict"] for r in rows)

    prog = load_progress()
    items = prog.get("items", {}) if isinstance(prog, dict) else {}
    # 映射口径：prompt 首30字里的项目阶段号（P0-xx / v0.x.x）是否命中 PROGRESS item key
    mapped, unmapped = 0, 0
    map_detail = []
    for r in rows:
        hit = [k for k in items if k in r["prompt30"]]
        if hit:
            mapped += 1
            map_detail.append((r["session_round"], hit[0]))
        else:
            unmapped += 1

    summary = {
        "subagent_calls_total": total,
        "subagent_calls_no_artifact": no_artifact,
        "artifact_result": result_artifact,
        "artifact_prompt_only": prompt_only,
        "by_month_type": {f"{m}|{t}": c for (m, t), c in sorted(by_month_type.items())},
        "verdict_dist": dict(verdict_dist),
        "progress_mapped": mapped,
        "progress_unmapped": unmapped,
        "data_source": "重扫会话 jsonl（顶层 function_call + name=Agent 精确判定），未写死任何计数",
    }

    if args.summary_json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return

    out = []
    out.append("# 派单账本（INSTR-520-018 §二 · 自动重扫生成）\n")
    out.append("> 生成脚本：`verify/subagent_ledger.py`（不写死 434，每次重扫会话 jsonl）。")
    out.append("> 真实派单判定：顶层 `type=function_call` + `name=Agent`（纠正上一轮 message.content.tool_use 结构错配导致的 0 次假阴性）。")
    out.append("> 产物路径口径：`RESULT:`=子代理返回正文带产出信号的路径（自报，非实存校验）；`PROMPT_ONLY:`=仅 prompt 提到（目标/背景，非已产出）；`NONE`=两者皆无，计入「派了没人收」。验收判定为子代理自报态，跨机位真实落盘 UNKNOWN。\n")
    out.append("## 汇总\n")
    out.append(f"- 真实派单总数：**{total}**")
    out.append(f"- 有结果路径（RESULT:）：{result_artifact} · 仅 prompt 路径（PROMPT_ONLY:）：{prompt_only} · **无产物路径（NONE）：{no_artifact}**")
    out.append(f"- 验收判定分布：" + "、".join(f"{k}={v}" for k, v in verdict_dist.most_common()))
    out.append(f"- 与 PROGRESS items 映射：对上 {mapped} / 对不上 {unmapped}（口径：prompt 首30字含 P0-xx/v0.x.x 阶段号且命中 PROGRESS item key）\n")
    out.append("## 按月 × 子代理类型计数\n")
    out.append("| 月份 | 子代理类型 | 次数 |\n|---|---|---|")
    for (m, t), c in sorted(by_month_type.items()):
        out.append(f"| {m} | {t} | {c} |")
    out.append("\n## 逐笔账本（时间 | 类型 | prompt首30字 | 会话:轮次 | 产物路径 | 验收判定）\n")
    out.append("| 时间 | 子代理类型 | prompt 首30字 | 会话/轮次 | 产物路径 | 验收判定 |\n|---|---|---|---|---|---|")
    for r in rows:
        art = r["artifact"].replace("|", "/")
        out.append(f"| {r['time']} | {r['type']} | {r['prompt30']} | {r['session_round']} | {art} | {r['verdict']} |")
    text = "\n".join(out) + "\n"

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"报告已写 {args.out}（{len(out)} 行）")
    else:
        print(text)


if __name__ == "__main__":
    main()
