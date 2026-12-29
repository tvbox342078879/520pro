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
MIN_BODY_BYTES = 3000


def _is_pointer(path):
    """本机拿到的规则文件是不是指针页（v1.49 起施工方机器只有指针页，没有判据全文）"""
    try:
        txt = path.read_text(encoding="utf-8")
    except Exception:
        return False
    return POINTER_MARK in txt and len(txt) < 6000


def _rules_path():
    """正文选源并留痕（v1.71 · T1-A）：每个候选都要裁决，选错与选对必须长得不一样。

    原实现是 `for c in cands: if c.exists() and c.stat().st_size > 3000: return c`——
    「静默选一个」：选对和选错都只返回一个路径、都不说话。实锤：本机
    `~/work/rules-priv/DELIVERY-RULES.md`（v1.68 / 45 条 / 130601 B）过了 >3000 这道门，
    被当成正文去比 v1.71 的 47 条台账，报 REGISTRY_MISMATCH；而仓内那份其实全绿，
    从输出上完全看不出是选错了源。

    本版：逐个候选裁决，结论一律打到 stderr（不污染 stdout 既有输出契约）。
    选中项若不是仓内那份、而仓内那份同时存在，另打 SHADOWED——这一条是本次事故的真正解药：
    它把「你以为在比仓内正文，其实在比一份私人副本」当场点破。
    """
    in_repo = HUB / "protocol" / "DELIVERY-RULES.md"
    cands = []
    if os.environ.get("RULES_SRC"):
        cands.append((pathlib.Path(os.environ["RULES_SRC"]), "env:RULES_SRC"))
    cands.append((pathlib.Path(os.path.expanduser("~/work/rules-priv/DELIVERY-RULES.md")), "private"))
    cands.append((in_repo, "repo"))

    chosen, chosen_tag = None, None
    for c, tag in cands:
        if not c.exists():
            print("RULES_SRC_REJECT tag=%s reason=ABSENT path=%s" % (tag, c), file=sys.stderr)
            continue
        size = c.stat().st_size
        if size <= MIN_BODY_BYTES:
            print("RULES_SRC_REJECT tag=%s reason=TOO_SMALL bytes=%d" % (tag, size), file=sys.stderr)
            continue
        if _is_pointer(c):
            print("RULES_SRC_REJECT tag=%s reason=POINTER_PAGE_REJECT bytes=%d" % (tag, size), file=sys.stderr)
            continue
        if chosen is None:
            chosen, chosen_tag = c, tag
            print("RULES_SRC_RESOLVED tag=%s path=%s bytes=%d" % (tag, c, size), file=sys.stderr)

    if chosen is None:
        print("RULES_SRC_EMPTY NO_RULES_BODY 全部候选被拒（ABSENT / TOO_SMALL / POINTER_PAGE_REJECT），"
              "退回仓内路径但该文件不可用", file=sys.stderr)
        return in_repo

    if chosen_tag != "repo" and in_repo.exists():
        try:
            same = chosen.resolve() == in_repo.resolve()
        except Exception:
            same = False
        if not same:
            print("RULES_SRC_SHADOWED chosen=%s shadowed=%s —— 选中项不是仓内那份，仓内正文被遮蔽；"
                  "两者版本不同时，本结论只代表 %s" % (chosen, in_repo, chosen), file=sys.stderr)
    return chosen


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
            # v1.71 修静默：失败一律打印（quiet 只压成功播报，不压失败详情）
            print("RULES_AUDIT 一致性 FAIL REGISTRY_MISMATCH 指针页列了台账没有的条号：%s" % " ".join(extra),
                  file=sys.stderr)
            return False
        print("RULES_AUDIT 一致性 SKIP_POINTER 本机为指针页（无判据全文），双向一致由作者侧校验；指针页 %d 个条号 ⊆ 台账 %d 条，无越界" % (len(body_ids), len(reg_ids)), flush=True)
        return True
    body = RULES.read_text(encoding="utf-8")
    body_ids = set(re.findall(r"D-\d{2}(?!\.\d)", body))
    reg_ids = set(reg["rules"].keys())
    only_body = sorted(body_ids - reg_ids)
    only_reg = sorted(reg_ids - body_ids)
    ok = not only_body and not only_reg
    # v1.71 修静默：rules_gate.sh 用 --consistency（quiet）调，原来失败只剩 rc=5、看不到条号。
    # 现在成功播报仍受 quiet 控制，失败详情一律输出。
    if ok:
        if not quiet:
            print("RULES_AUDIT 一致性 PASS 正文 %d 条 == 台账 %d 条（双向对齐）" % (len(body_ids), len(reg_ids)))
    else:
        print("RULES_AUDIT 一致性 FAIL REGISTRY_MISMATCH 正文 %d 条 vs 台账 %d 条 源=%s"
              % (len(body_ids), len(reg_ids), RULES), file=sys.stderr)
        if only_body:
            print("  正文有、台账无：%s" % " ".join(only_body), file=sys.stderr)
        if only_reg:
            print("  台账有、正文无：%s" % " ".join(only_reg), file=sys.stderr)
    return ok

# —— 闸恒红 / 规则落后 两档（v1.71 · 挂 D-26 附八）——
BENIGN_GATES = {"rules_fresh.sh"}   # 落后态闸：rc=1 不是「闸坏」，点名制，不参与 GATE_STUCK
GATE_STUCK_LIMIT = 3                # 同一脚本同日连续 3 条 rc≠0 → GATE_STUCK
BEHIND_STUCK_LIMIT = 5              # rules_fresh.sh 连续 5 条 rc=1 → RULES_BEHIND_STUCK
NOTE_STREAK_RE = re.compile(r"behind_streak=(\d+)")


def read_runlog(repo):
    """读闸留痕原始行（protocol/gates/runlog.jsonl），坏行跳过不炸。"""
    f = pathlib.Path(repo) / "protocol" / "gates" / "runlog.jsonl"
    rows = []
    if not f.exists():
        return rows
    for ln in f.read_text(encoding="utf-8", errors="replace").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            d = json.loads(ln)
        except Exception:
            continue
        if d.get("gate"):
            rows.append(d)
    return rows


def check_gate_stuck(rows, limit=None, behind_limit=None):
    """两档分开判，不得合并。

    ① BENIGN_GATES（目前只有 rules_fresh.sh）走 behind 分支：
       rc=1 累加 streak，rc=0 归零，rc=2（无法判定）**既不清零也不累加**——
       探不到既不能算「修好了」也不能算「更坏了」。streak 优先取 note 里的
       behind_streak=N（那是闸自己的累计，最准），取不到才自己数。
    ② 其他闸走 stuck 分支：同一脚本**同日**连续 N 条 rc≠0 才算恒红；
       跨日断、rc=0 断，同一串只报一次（否则一坏就天天刷）。
    """
    limit = GATE_STUCK_LIMIT if limit is None else limit
    behind_limit = BEHIND_STUCK_LIMIT if behind_limit is None else behind_limit
    stuck, behind = [], []
    by_gate = {}
    for r in rows:
        by_gate.setdefault(r["gate"], []).append(r)

    for gate in sorted(by_gate):
        items = sorted(by_gate[gate], key=lambda d: str(d.get("ts", "")))
        if gate in BENIGN_GATES:
            streak = 0
            for d in items:
                try:
                    rc = int(d.get("rc", 1))
                except (TypeError, ValueError):
                    rc = 1
                if rc == 2:
                    continue
                if rc == 0:
                    streak = 0
                    continue
                m = NOTE_STREAK_RE.search(str(d.get("note", "")))
                streak = int(m.group(1)) if m else streak + 1
            if streak >= behind_limit:
                behind.append({"gate": gate, "behind_streak": streak})
        else:
            day, count, reported = None, 0, False
            for d in items:
                ts = str(d.get("ts", ""))
                cur = ts[:10]
                try:
                    rc = int(d.get("rc", 1))
                except (TypeError, ValueError):
                    rc = 1
                if cur != day:
                    day, count, reported = cur, 0, False
                if rc == 0:
                    count = 0
                    continue
                count += 1
                if count >= limit and not reported:
                    stuck.append({"gate": gate, "day": cur, "count": count})
                    reported = True
    return stuck, behind


def report_gate_stuck(repo=None):
    """--gate-stuck 入口：rc=0 干净 / rc=5 有恒红或有长期落后。"""
    repo = str(repo or HUB)
    stuck, behind = check_gate_stuck(read_runlog(repo))
    for s_ in stuck:
        print("GATE_STUCK gate=%s day=%s 连续%d条rc≠0（闸恒红：查环境或判据，勿当业务红）"
              % (s_["gate"], s_["day"], s_["count"]))
    for b in behind:
        print("RULES_BEHIND_STUCK gate=%s behind_streak=%d（规则长期落后真源：拉新，非闸坏）"
              % (b["gate"], b["behind_streak"]))
    if not stuck and not behind:
        print("GATE_STUCK OK 无恒红闸、无长期落后")
    return 5 if (stuck or behind) else 0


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
    # v1.71：闸健康度入口，只读 runlog，不需要台账（故在 load_registry 之前分流）
    if "--gate-stuck" in sys.argv:
        sys.exit(report_gate_stuck(repo))
    reg = load_registry()
    ok = consistency(reg, quiet=("--consistency" in sys.argv))
    if "--consistency" in sys.argv:
        sys.exit(0 if ok else 5)
    print()
    audit(reg, repo)
    sys.exit(0 if ok else 5)
