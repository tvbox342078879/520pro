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


POINTER_MARK = "正文不在这里"


def _is_pointer(path):
    """本机拿到的规则文件是不是指针页（v1.49 起施工方机器只有指针页，没有判据全文）"""
    try:
        txt = path.read_text(encoding="utf-8")
    except Exception:
        return False
    return POINTER_MARK in txt and len(txt) < 6000


def _rules_path(trace=True):
    """正文优先顺序：RULES_SRC > 私有仓本地副本 > 仓内文件（v1.49 起仓内是指针页）

    v1.71（D-26 附八）：**选文件这件事必须留痕**。v1.70 的写法是
        `for c in cands: if c.exists() and c.stat().st_size > 3000: return c`
    选错了和选对了长得一模一样，都是"静默返回一个路径"。2026-12-29 实证：
    本机 `~/work/rules-priv/DELIVERY-RULES.md` 存着 v1.68 旧全文（45 条、130601 字节），
    它过得了 >3000 那道门，于是被当成真源；一致性校验拿 45 条比 v1.71 的 47 条台账，
    报 REGISTRY_MISMATCH（quiet 模式下连报都不报，直接 rc=5），查了半天以为台账错。
    它还是唯一真源吗？不是——它只是本机一份**旧副本**。

    现在改成三条：
      ① 命中 → stderr 打 `RULES_SRC_RESOLVED tag=<来源> path=<路径> bytes=<大小>`，任何调用都看得见用的是哪份。
      ② 指针页（只有目录没有正文）→ 打 `RULES_SRC_REJECT ... reason=POINTER_PAGE_REJECT`，不收。
         治的是施工方机器：指针页 6833 字节也过得了 >3000 的门，被当正文比，必然对不上。
      ③ 一个都没选上 → 打 `RULES_SRC_EMPTY NO_RULES_BODY` 并退回仓内路径，让上层 FAIL 而不是拿个空壳继续跑。
    另：选中的不是仓内那份、而仓内文件也在时，打 `RULES_SRC_SHADOWED` 提醒"比对基准不是仓内那份"。
    """
    def _emit(msg):
        if trace:
            print(msg, file=sys.stderr, flush=True)

    repo_rules = HUB / "protocol" / "DELIVERY-RULES.md"
    cands = []
    if os.environ.get("RULES_SRC"):
        cands.append(("RULES_SRC", pathlib.Path(os.environ["RULES_SRC"])))
    cands.append(("private", pathlib.Path(os.path.expanduser("~/work/rules-priv/DELIVERY-RULES.md"))))
    cands.append(("repo", repo_rules))

    rejects = []
    for tag, c in cands:
        # 每个候选的裁决当场打，不攒到最后：
        # 攒着的话，只要有一个候选成功就 return 了，前面被拒的全都不留痕——
        # 而"RULES_SRC 指了个不存在的路径"这种错，恰恰只有在留痕里才看得出来。
        why = None
        if not c.exists():
            why = "ABSENT"
        elif c.stat().st_size <= 3000:
            why = "TOO_SMALL"
        elif _is_pointer(c):
            why = "POINTER_PAGE_REJECT"
        if why:
            rejects.append((tag, c, why))
            _emit("RULES_SRC_REJECT tag=%s path=%s reason=%s" % (tag, c, why))
            continue
        _emit("RULES_SRC_RESOLVED tag=%s path=%s bytes=%d" % (tag, c, c.stat().st_size))
        # 只有"确实不是同一份文件"才算遮蔽。RULES_SRC 指到仓内那份时路径不同、文件相同，报了就成噪音。
        try:
            same = c.resolve() == repo_rules.resolve()
        except Exception:
            same = False
        if tag != "repo" and repo_rules.exists() and not same:
            _emit("RULES_SRC_SHADOWED tag=%s 仓内正文被遮蔽，本次比对基准不是仓内那份" % tag)
        return c

    _emit("RULES_SRC_EMPTY NO_RULES_BODY 无可用正文，退回 %s（上层应据此 FAIL）" % repo_rules)
    return repo_rules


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

def consistency(reg, quiet=False):
    # v1.52 双模（挂 D-28 附，不新增条号）：施工方机器无全文，一致性无法在本机判定。
    # 指针页模式只做「条号不越界」的轻校验，正文↔台账双向一致由作者侧（有全文时）负责。
    if _is_pointer(RULES):
        body = RULES.read_text(encoding="utf-8")
        body_ids = set(re.findall(r"D-\d{2}(?!\.\d)", body))
        reg_ids = set(reg["rules"].keys())
        extra = sorted(body_ids - reg_ids)
        if extra:
            # v1.71（D-26 附八）：这里原来套着 `if not quiet:`，
            # 而 rules_gate.sh 正是用 --consistency（quiet）调的 → 失败被静默吞掉，
            # 只剩一个 rc=5 和一句笼统的 REGISTRY_MISMATCH，看不出是哪个条号越界。判据不许静默。
            print("RULES_AUDIT 一致性 FAIL REGISTRY_MISMATCH 指针页列了台账没有的条号：%s（正文=%s）"
                  % (" ".join(extra), RULES), flush=True)
            return False
        print("RULES_AUDIT 一致性 SKIP_POINTER 本机为指针页（无判据全文），双向一致由作者侧校验；指针页 %d 个条号 ⊆ 台账 %d 条，无越界" % (len(body_ids), len(reg_ids)), flush=True)
        return True
    body = RULES.read_text(encoding="utf-8")
    body_ids = set(re.findall(r"D-\d{2}(?!\.\d)", body))
    reg_ids = set(reg["rules"].keys())
    only_body = sorted(body_ids - reg_ids)
    only_reg = sorted(reg_ids - body_ids)
    ok = not only_body and not only_reg
    # v1.71（D-26 附八）：失败一律报，不受 quiet 约束。
    # 原来整块套 `if not quiet:`，而 rules_gate.sh 正是用 --consistency（quiet）调 →
    # 只有一句笼统的 REGISTRY_MISMATCH，看不出缺的是哪条，只能人肉 diff 47 条台账。判据不许静默。
    if not ok:
        print("RULES_AUDIT 一致性 FAIL REGISTRY_MISMATCH（正文=%s，%d 条）" % (RULES, len(body_ids)), flush=True)
        if only_body: print("  正文有、台账无：%s" % " ".join(only_body), flush=True)
        if only_reg:  print("  台账有、正文无：%s" % " ".join(only_reg), flush=True)
    elif not quiet:
        print("RULES_AUDIT 一致性 PASS 正文 %d 条 == 台账 %d 条（双向对齐）" % (len(body_ids), len(reg_ids)))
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
