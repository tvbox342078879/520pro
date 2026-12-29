#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""规则适用性检验（v1.38 · 挂 D-28 附 / D-26 附二，不新增条号）

回答三个问题：
  ① 规则正文与身份证台账是否双向一致（防"个人各写个人的"）
  ② 每条规则有没有机检（没机检 = 只有文字 = 装饰）
  ③ 有脚本的，近 30 天有没有真实命中（命中 0 = 装了没触发 = 惰性）

用法：
  python3 protocol/bin/rules_audit.py                    # 全检（默认）
  python3 protocol/bin/rules_audit.py --consistency      # 只检一致性（给 rules_gate 用）
  python3 protocol/bin/rules_audit.py --repo <仓根>      # 指定扫描仓（默认本仓）

退出码：0=健康 ｜ 5=一致性失败（REGISTRY_MISMATCH）
"""
import re, json, sys, os, subprocess, datetime, pathlib

HUB = pathlib.Path(__file__).resolve().parents[2]


def _rules_path():
    """正文优先顺序：RULES_SRC > 私有仓本地副本 > 仓内文件（v1.49 起仓内是指针页）"""
    cands = []
    if os.environ.get("RULES_SRC"):
        cands.append(pathlib.Path(os.environ["RULES_SRC"]))
    cands.append(pathlib.Path(os.path.expanduser("~/work/rules-priv/DELIVERY-RULES.md")))
    cands.append(HUB / "protocol" / "DELIVERY-RULES.md")
    for c in cands:
        if c.exists() and c.stat().st_size > 3000:
            return c
    return HUB / "protocol" / "DELIVERY-RULES.md"


RULES = _rules_path()
REG = HUB / "protocol" / "RULES-REGISTRY.json"

# 判定码映射：该条被真实触发时，交付单/台账里会出现的码
HIT_CODES = {
    "D-01": ["NO_RECEIPT"],
    "D-17": ["NO_ACK"],
    "D-24": ["EMPTY_PAYLOAD", "DLV_BLOCK"],
    "D-26": ["STALE_RULES", "VERSION_DRIFT", "VERSION_STALE"],
    "D-29": ["FORCE_PUSH"],
    "D-30": ["INBOX_BLIND", "NO_FETCH"],
    "D-31": ["NO_SUBAGENT", "SELF_QUEUE", "NO_ARTIFACT"],
    "D-32": ["NO_BOARD"],
    "D-35": ["BOOTSTRAP_FAIL"],
}

def sh(cmd, cwd=None):
    try:
        r = subprocess.run(cmd, shell=True, cwd=str(cwd or HUB), capture_output=True, text=True, timeout=25)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:
        return 99, str(e)

def load_registry():
    if not REG.exists():
        print("RULES_AUDIT FAIL NO_REGISTRY 缺 protocol/RULES-REGISTRY.json")
        sys.exit(5)
    return json.load(open(REG, encoding="utf-8"))

POINTER_MARK = "正文不在这里"


def _is_pointer(path):
    """本机拿到的规则文件是不是指针页（v1.49 起施工方机器只有指针页，没有判据全文）"""
    try:
        txt = path.read_text(encoding="utf-8")
    except Exception:
        return False
    return POINTER_MARK in txt and len(txt) < 6000


def consistency(reg, quiet=False):
    # v1.52 双模（挂 D-28 附，不新增条号）：施工方机器无全文，一致性无法在本机判定。
    # 指针页模式只做「条号不越界」的轻校验，正文↔台账双向一致由作者侧（有全文时）负责。
    if _is_pointer(RULES):
        body = RULES.read_text(encoding="utf-8")
        body_ids = set(re.findall(r"D-\d{2}(?!\.\d)", body))
        reg_ids = set(reg["rules"].keys())
        extra = sorted(body_ids - reg_ids)
        if extra:
            if not quiet:
                print("RULES_AUDIT 一致性 FAIL REGISTRY_MISMATCH 指针页列了台账没有的条号：%s" % " ".join(extra))
            return False
        print("RULES_AUDIT 一致性 SKIP_POINTER 本机为指针页（无判据全文），双向一致由作者侧校验；指针页 %d 个条号 ⊆ 台账 %d 条，无越界" % (len(body_ids), len(reg_ids)), flush=True)
        return True
    body = RULES.read_text(encoding="utf-8")
    body_ids = set(re.findall(r"D-\d{2}(?!\.\d)", body))
    reg_ids = set(reg["rules"].keys())
    only_body = sorted(body_ids - reg_ids)
    only_reg = sorted(reg_ids - body_ids)
    ok = not only_body and not only_reg
    if not quiet:
        if ok:
            print("RULES_AUDIT 一致性 PASS 正文 %d 条 == 台账 %d 条（双向对齐）" % (len(body_ids), len(reg_ids)))
        else:
            print("RULES_AUDIT 一致性 FAIL REGISTRY_MISMATCH")
            if only_body: print("  正文有、台账无：%s" % " ".join(only_body))
            if only_reg:  print("  台账有、正文无：%s" % " ".join(only_reg))
    return ok

def gate_runs(repo):
    """读闸留痕：protocol/gates/runlog.jsonl → {rule: {runs, fails, last}}"""
    import json
    f = pathlib.Path(repo) / 'protocol' / 'gates' / 'runlog.jsonl'
    out = {}
    if not f.exists():
        return out
    for ln in f.read_text(encoding='utf-8').splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            d = json.loads(ln)
        except Exception:
            continue
        r = d.get('rule')
        if not r:
            continue
        a = out.setdefault(r, {'runs': 0, 'fails': 0, 'last': ''})
        a['runs'] += 1
        if int(d.get('rc', 1)) != 0:
            a['fails'] += 1
        a['last'] = d.get('ts', '')
    return out


def audit(reg, repo):
    R = reg["rules"]
    stats = {"ACTIVE": 0, "INERT": 0, "DECORATIVE": 0, "BROKEN": 0}
    rows = []
    since = (datetime.date.today() - datetime.timedelta(days=30)).isoformat()
    for rid in sorted(R, key=lambda x: int(x.split("-")[1])):
        e = R[rid]
        if e.get("state") == "retired":
            rows.append((rid, "RETIRED", e.get("detect") or "-", "退役：" + str(e.get("retire_reason") or ""), 0, 0))
            continue
        det = e.get("detect")
        refs = 0
        hits = 0
        rc, out = sh("git -C %s log --since=%s --oneline | grep -c '%s'" % (repo, since, rid))
        try: refs = int((out or "0").strip().splitlines()[0])
        except Exception: refs = 0
        for code in HIT_CODES.get(rid, []):
            rc2, o2 = sh("git -C %s log --since=%s --oneline | grep -ci '%s'" % (repo, since, code))
            try: hits += int((o2 or "0").strip().splitlines()[0])
            except Exception: pass
        G = gate_runs(repo)
        gr = G.get(rid, {})
        if gr.get('runs'):
            hits = max(hits, gr['runs'])   # v1.42：闸跑过即计活性（P-027 尺子修正）
        if not det:
            state = "DECORATIVE"
            note = "无脚本：只有文字约束"
        else:
            # v1.41：detect 支持多判据（逗号分隔），逐条验存在
            dets = [x.strip() for x in re.split(r"[,]", det) if x.strip()]
            missing = [x for x in dets if not (HUB / x).exists()]
            if missing:
                state = "BROKEN"; note = "脚本缺失 %s" % ",".join(missing)
            elif hits == 0:
                state = "INERT"; note = "有机检但近30天 0 命中（装了没触发或判据假）"
            else:
                state = "ACTIVE"; note = "近30天命中 %d 次" % hits
        stats[state] = stats.get(state, 0) + 1
        rows.append((rid, state, det or "-", note, refs, hits))

    total = sum(1 for k in R if R[k].get("state") != "retired")
    print("RULES_AUDIT 共 %d 条在效 ｜ ACTIVE %d ｜ INERT %d ｜ DECORATIVE %d ｜ BROKEN %d" % (
        total, stats["ACTIVE"], stats["INERT"], stats["DECORATIVE"], stats["BROKEN"]))
    print("  说明：DECORATIVE=没机检；INERT=有机检但30天0命中；ACTIVE=红码命中或留痕跑过（v1.42 起读 gates/runlog.jsonl）")
    print("%-6s %-10s %-32s %s" % ("条号", "状态", "机检", "说明/30天引用"))
    for rid, state, det, note, refs, hits in rows:
        print("%-6s %-10s %-32s %s(引用%d)" % (rid, state, det, note, refs))
    return stats

if __name__ == "__main__":
    repo = str(HUB)
    if "--repo" in sys.argv:
        repo = sys.argv[sys.argv.index("--repo") + 1]
    reg = load_registry()
    ok = consistency(reg, quiet=("--consistency" in sys.argv))
    if "--consistency" in sys.argv:
        sys.exit(0 if ok else 5)
    print()
    audit(reg, repo)
    sys.exit(0 if ok else 5)
