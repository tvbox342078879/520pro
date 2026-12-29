#!/usr/bin/env bash
# preflight —— 开工第二条命令：把"这项做完要被什么检查"提前亮出来，先跑一次拿改前基线
# 用法: bash preflight.sh <plan.json> <项ID> [仓根]
set -u
# --verify：验收模式。cmd 类判据透传退出码（基线模式只记录 rc，恒 0 是设计）
VERIFY=0; _args=()
for _a in "$@"; do if [ "$_a" = "--verify" ]; then VERIFY=1; else _args+=("$_a"); fi; done
set -- ${_args[@]+"${_args[@]}"}
PLAN="${1:?用法: preflight.sh <plan.json> <项ID> [仓根] [--verify]}"
ITEM="${2:?用法: preflight.sh <plan.json> <项ID> [仓根]}"
REPO="${3:-$(dirname "$PLAN")/..}"

# ── 入口令龄闸（INSTR-092 重做版 · 2026-12-12）─────────────────────────────
# 为什么落在这里：092 原文点的 protocol/bin/dlv.sh 是 hub 侧路径，本仓从未跟踪该文件
# （DLV-092 因此被审计判「纸面 PASS，入口半是空的」）。preflight 是 AGENTS §二 的开工
# 第二条命令、每次开工必过，才是本仓真正存在的入口。
# 顺序固定：sync_guard --fetch（只告警，rc 恒 0）→ instr_intake_guard（只有 rc=2 才真拦）。
# PREFLIGHT_SKIP_INTAKE=1 是显式逃生阀（审计复核等场景用），用了要在回执里写明。
if [ "${PREFLIGHT_SKIP_INTAKE:-0}" != "1" ]; then
  _PR="$(cd "$REPO" 2>/dev/null && pwd || echo "$REPO")"
  # 调用方可能只传 plan+item（仓根取默认值 docs/…/..）；此时向上找 git 根兜底。
  if [ ! -f "$_PR/protocol/bin/sync_guard.py" ]; then
    _g="$(git -C "$_PR" rev-parse --show-toplevel 2>/dev/null || true)"
    [ -n "$_g" ] && _PR="$_g"
  fi
  if [ -f "$_PR/protocol/bin/sync_guard.py" ]; then
    echo "[preflight] [入口 1/2] sync_guard --fetch（无网/STALE 只告警，不阻断）"
    python3 "$_PR/protocol/bin/sync_guard.py" --repo "$_PR" --fetch 2>&1 | tail -1 | sed 's/^/[preflight]   /' || true
  fi
  if [ -f "$_PR/verify/instr_intake_guard.py" ]; then
    echo "[preflight] [入口 2/2] instr_intake_guard（超期未响应判 BLOCK）"
    _io="$(python3 "$_PR/verify/instr_intake_guard.py" --repo "$_PR" --hours "${INTAKE_MAX_HOURS:-24}" 2>&1)"
    _irc=$?
    printf '%s\n' "$_io" | sed 's/^/[preflight]   /'
    if [ "$_irc" -eq 2 ]; then
      echo "[preflight] ⛔ 令龄闸 BLOCK：docs/入单/ 有超期未响应令——先落 responds_to 回执再开工" >&2
      exit 2
    elif [ "$_irc" -eq 3 ]; then
      echo "[preflight] ⚠ 令龄闸 UNKNOWN（rc=3）——按 B-02 不判通过，手工复核后再开工" >&2
    fi
  fi
fi

eval "$(python3 - "$PLAN" "$ITEM" <<'PY'
import json,sys
p,i=sys.argv[1],sys.argv[2]
try:
    d=json.load(open(p,encoding='utf-8'))
except Exception as e:
    print('PF_ERR=2'); print('PF_EV=""; PF_ST=""'); print('[preflight] plan 读不到: %s' % e); sys.exit(0)
it=None
v=d.get('items')
if isinstance(v,dict):
    it=v.get(i)
    if it: it={'id':i,**it}
elif isinstance(v,list):
    it=next((x for x in v if x.get('id')==i),None)
if not it:
    print('PF_ERR=1'); print('PF_EV=""; PF_ST=""'); sys.exit(0)
st=it.get('status') or it.get('state') or '?'
ev=it.get('evidence') or it.get('evidence_cmd') or it.get('ev') or ''
print('PF_ERR=0')
print('PF_ST=%s' % json.dumps(st,ensure_ascii=False))
print('PF_EV=%s' % json.dumps(ev,ensure_ascii=False))
PY
)"

if [ "${PF_ERR:-1}" = "2" ]; then
  echo "[preflight] plan 文件不存在或不是 JSON —— 先确认路径"; exit 4
fi
if [ "${PF_ERR:-1}" = "1" ]; then
  echo "[preflight] 找不到项 ${ITEM} —— 先确认 plan 路径与项 ID，别猜"; exit 4
fi
echo "[preflight] 项=${ITEM} 现状=${PF_ST}"
if [ "$PF_ST" = "PASS" ] || [ "$PF_ST" = "DONE" ]; then
  echo "[preflight] 这项已经 PASS，不必再开工；要做的是核对它的证据还在不在（D-33.7 三证）"; exit 0
fi
echo "[preflight] 判据原文= ${PF_EV}"

# 判据分两类：cmd: 可执行；file:line / path:line 打印那一行代码
case "$PF_EV" in
  cmd:*)
    CMD="${PF_EV#cmd:}"
    CMD="${CMD%%->*}"                                  # 去掉 "-> rc=0" 尾巴
    CMD="$(echo "$CMD" | sed 's/[[:space:]]*rc=[0-9][0-9]*[[:space:]]*/ /g;s/[[:space:]]\{2,\}/ /g;s/[[:space:]]*$//')"  # 去掉串里所有 "rc=N" 注记
    CMD="$(echo "$CMD" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
    echo "[preflight] 执行: $CMD"
    ( cd "$REPO" && timeout 180 bash -c "$CMD" ) ; RC=$?
    echo "[preflight] ====== 改前 rc=${RC} （这个数先记下来，改完再跑一次对比）"
    [ "$RC" -eq 0 ] && echo "[preflight] 现在已经是绿的：要么这项早做完，要么判据是摆设——先查这个，别直接开工"
    if [ "$VERIFY" = "1" ]; then
      if [ "$RC" -ne 0 ]; then
        echo "[preflight] FAIL CMD_NOT_PASS 判据命令 rc=$RC（--verify 模式要求 rc=0 才算通过）"; exit 5
      else
        echo "[preflight] VERIFY PASS cmd rc=0"
      fi
    fi
    ;;
  *:*)
    F="${PF_EV%%:*}"; L="${PF_EV##*:}"
    case "$L" in ''|*[!0-9]*)
      echo "[preflight] 判据没落到具体位置（evidence= ${PF_EV} 只是占位）—— 先补成 file:行号 或 cmd:命令，否则等于没判据（NO_EVIDENCE）"; exit 5 ;;
    esac
    # D-27 附（v1.39）：证据锚必须真存在。格式对但行号是编的，等于没有判据。
    if [ ! -f "$REPO/$F" ] && [ ! -f "$F" ]; then
      echo "[preflight] FAIL EVIDENCE_PHANTOM 文件不存在：$F —— 判据指了一个不存在的文件"; exit 5
    fi
    AROOT="$REPO/$F"; [ -f "$AROOT" ] || AROOT="$F"
    TOTAL=$(wc -l < "$AROOT" 2>/dev/null || echo 0)
    if [ "$L" -gt "$TOTAL" ]; then
      echo "[preflight] FAIL EVIDENCE_PHANTOM 行号超界：$F 共 ${TOTAL} 行，判据指 ${L} —— 编的行号不是判据"; exit 5
    fi
    if [ -z "$(sed -n "${L}p" "$AROOT" | tr -d '[:space:]')" ]; then
      echo "[preflight] WARN EVIDENCE_BLANK $F:${L} 是空行，锚点落空"
    fi
    echo "[preflight] 人工判据：看这一行代码本身就是判据"
    ( cd "$REPO" && sed -n "$((L>2?L-1:1)),$((L+1))p" "$F" 2>/dev/null | nl -ba -v $((L>2?L-1:1)) ) || echo "[preflight] 文件读不到：$F"
    ;;
  "")
    echo "[preflight] 本项 evidence 为空 —— 判据没写清就不许开工（NO_EVIDENCE），先补判据"; exit 5
    ;;
  *)
    echo "[preflight] 判据格式不认识：${PF_EV}"; exit 5
    ;;
esac

echo "[preflight] 下一步固定三条：① 一句话复述"做完什么算完" ② 报产物路径 ③ 才开始改"

# ---------- 交付三件（v1.24，D-32.7 附二①′，不依赖 plan 是否写 artifacts）----------
echo "[preflight] ---- 交付三件（答不出即停 NO_DELIVERY_PLAN）----"
echo "[preflight]   通道：Library/我的资料/<项目夹>/04-大件 + LibraryUpload（不是 COS / GitHub / 百度网盘）"
echo "[preflight]   格式：APK 必须打成 zip（apk + SHA256SUMS.txt + 本版 RELEASES 行）；裸 apk 拒，改后缀不算"
echo "[preflight]   命名：<用途>-<YYYYMMDDTHHMM>.<ext>；禁中文名 / 禁版本号混进文件名 / 禁空格"

python3 - "$PLAN" <<'PY' || exit 5
import json, re, sys
p = sys.argv[1]
try:
    d = json.load(open(p, encoding='utf-8'))
except Exception:
    sys.exit(0)
pat = re.compile(r'^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?-[0-9]{8}T[0-9]{4}\.(apk|zip|txt|md|json|log)$')
bad = []

def take(v):
    if isinstance(v, list):
        return v
    return [v] if v else []

def name_of(a):
    if isinstance(a, str):
        return a.split('/')[-1]
    if isinstance(a, dict):
        return str(a.get('path') or a.get('name') or '').split('/')[-1]
    return ''

def walk(x):
    if isinstance(x, dict):
        for k, v in x.items():
            if k in ('artifacts', 'artifact_path', 'artifact_paths', 'artifacts_path'):
                for a in take(v):
                    n = name_of(a)
                    if n and not pat.match(n):
                        bad.append((k, n))
            walk(v)
    elif isinstance(x, list):
        for i in x:
            walk(i)

walk(d)
if bad:
    for k, n in bad:
        print('[preflight]   x 交付件命名不合规: %s (%s) -> NO_DELIVERY_PLAN' % (n, k))
    print('[preflight] 停手：改 plan 里的交付件命名，或说明该件不走 Library 通道')
    sys.exit(9)
print('[preflight]   命名检查：plan 内交付件合规（或 plan 未声明交付件）')
PY
echo "[preflight] ---- 交付三件检查完毕 ----"

# ---- 规则新鲜度（v1.71 · T1-0 挂点③，交付前自检，rc=5）--------------------
# 码位 5 与 pull_rules 同义：规则不新鲜，不得交付。
# 为什么不挂 dlv_check：那是纯离线的交付单格式校验（front-matter / 六段 / 结论词），
# 联网查规则新鲜会让格式校验变慢，也把"单子格式对不对"和"规则新不新"搅成一件事。
PF_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
if [ -f "$PF_ROOT/protocol/bin/pull_rules.sh" ]; then
  if _pr_out="$(bash "$PF_ROOT/protocol/bin/pull_rules.sh" --quiet 2>&1)"; then
    echo "[preflight] 规则新鲜度：$_pr_out"
  else
    _pr_rc=$?
    echo "[preflight]   x 规则不新鲜（rc=$_pr_rc）——不得交付"
    printf '%s\n' "$_pr_out" | sed 's/^/[preflight]     /'
    echo "[preflight] 停手：git pull 取回最新正文与 RULES.ref.json 后重跑；不要跑 --write 把本地正文盖章成新版"
    exit 5
  fi
else
  echo "[preflight]   x 缺 protocol/bin/pull_rules.sh——开工包不完整，重取开工包"
  exit 5
fi
echo "[preflight] ---- 规则新鲜度检查完毕 ----"
