#!/usr/bin/env bash
# push.sh —— 统一推闸（520 与 iAn 共用同一份，禁各自改）
# 三段式：① 探活+对象+自检（各只做一次） → ② 重试推送（--no-verify，不再跑自检） → ③ 终验三态
# 用法: bash push.sh [remote] [branch]      # 默认 origin / 当前分支
#       bash push.sh --status               # 查最近一次结论（不发起推送）
# 环境变量:
#   GIT_PUSH_RETRIES=4              重试次数
#   GIT_PUSH_ATTEMPT_TIMEOUT=180    单次推送限时（秒）
#   SELFCHECK_CMD="bash verify.sh --repo-only"   推前自检命令（必填；空=拒绝推送 GATE-0，090-T1）
#   GIT_PROBE_URL=https://github.com             网络探活目标（测试可覆盖）
# 退出码: 0=PASS(远端已确认) 1=FAIL(有明确原因) 2=UNKNOWN(无法判定)
# 输出末行固定格式: PUSH VERDICT=PASS|FAIL|UNKNOWN CATEGORY=<类> DETAIL=<一句话>
# PUSH_GATE_VERSION=20261229-DLVANCHOR（版本戳，与文件字节无关，避免自指）
set -uo pipefail

LOG="${HOME}/.codebuddy/push-last.log"; mkdir -p "$(dirname "$LOG")"
say() { echo "[push] $*" | tee -a "$LOG" >&2; }

# DLVANCHOR E1：升级后再分发——仓内正本与 ~/.codebuddy/push.sh 字节不一致时明确告警
# 并给一行修复命令；只告警不阻断推送（老机器不得被锁死）。
push_gate_sync_warn() {
  local _root _src _dst _s _d
  _root="$(git rev-parse --show-toplevel 2>/dev/null || true)"
  _src="${_root:+$_root/protocol/bin/push.sh}"
  _dst="$HOME/.codebuddy/push.sh"
  [ -n "$_src" ] && [ -f "$_src" ] && [ -f "$_dst" ] || return 0
  _s="$(sha256sum "$_src" | cut -d' ' -f1)"
  _d="$(sha256sum "$_dst" | cut -d' ' -f1)"
  if [ "$_s" != "$_d" ]; then
    say "⚠ 本机安装态：推闸升级后再分发待执行（仓内 ${_s:0:12} ≠ 家目录 ${_d:0:12}）；修复命令：bash $_root/install.sh --sync-push（只告警不阻断）"
  fi
}
push_gate_sync_warn
verdict() { # verdict <PASS|FAIL|UNKNOWN> <CATEGORY> <detail>
  say "结论：VERDICT=$1 CATEGORY=$2 DETAIL=$3"
  echo "PUSH VERDICT=$1 CATEGORY=$2 DETAIL=$3"
  case "$1" in PASS) exit 0;; UNKNOWN) exit 2;; *) exit 1;; esac
}

if [ "${1:-}" = "--status" ]; then
  [ -f "$LOG" ] || { echo "PUSH VERDICT=UNKNOWN CATEGORY=NO-RECORD DETAIL=尚无推送记录"; exit 2; }
  last="$(grep -E '结论：VERDICT=' "$LOG" | tail -1)"
  if [ -n "$last" ]; then echo "$last"; else
    echo "PUSH VERDICT=UNKNOWN CATEGORY=NO-VERDICT DETAIL=日志无结论行（上次推送中断/进行中），尾部过程："
    tail -3 "$LOG"
  fi
  exit 0
fi

REMOTE="${1:-origin}"
BRANCH="${2:-$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo '')}"
RETRIES="${GIT_PUSH_RETRIES:-4}"
TIMEOUT="${GIT_PUSH_ATTEMPT_TIMEOUT:-180}"
BRANCH_GUARD="${BRANCH_GUARD:-}"
if [ -n "$BRANCH_GUARD" ]; then
  case "$BRANCH" in
    $BRANCH_GUARD) say "分支守卫 OK（$BRANCH 允许）" ;;
    *) verdict FAIL CONF-1 "分支越界：$BRANCH 不在自己的白名单（$BRANCH_GUARD）。一人一分支是结构隔离，越界即违规" ;;
  esac
fi
PROBE_URL="${GIT_PROBE_URL:-https://github.com}"
PROBE_TIMEOUT="${GIT_PROBE_TIMEOUT:-30}"
SELFCHECK_CMD="${SELFCHECK_CMD:-}"
: >"$LOG"

# ── ① 探活 / 对象 / 自检（各一次；探活失败不判死，交 fetch 判真实原因）──
git rev-parse --git-dir >/dev/null 2>&1 || verdict FAIL ENV-1 "不是 git 仓"

[ "$BRANCH" = "HEAD" ] && verdict FAIL OBJ-4 "detached HEAD：先切到真实分支再推"

# ★ 2026-12-13（#3 探活硬阻断）：旧版 curl 首页、8s、一次不成就 NET-1 判死。
#   实测 GitHub 首页被限速（rc=28 / HTTP=000）而 git 端点正常，12 次推送无一次进入推送阶段；
#   且探活排在 fetch 之前，真正的「落后 B=n 该 merge」被压成「网断」——诊断错误。
#   现：① ls-remote 打真实端点（不是网页）；② 失败最多 3 次、不判死；
#       ③ 探活失败继续走 fetch：fetch 通 → 报 OBJ-2 真实原因；双失败才 NET-1。
probe_ok=0
for _pi in 1 2 3; do
  if timeout "$PROBE_TIMEOUT" git ls-remote --heads "$REMOTE" "$BRANCH" >/dev/null 2>&1; then
    probe_ok=1; break
  fi
  [ "$_pi" -lt 3 ] && sleep 2
done
if [ "$probe_ok" = "1" ]; then
  say "探活 OK（git ls-remote $REMOTE refs/heads/$BRANCH rc=0，限时 ${PROBE_TIMEOUT}s）"
else
  _pcode=$(curl -sS -o /dev/null -w '%{http_code}' --max-time 8 "$PROBE_URL" 2>/dev/null); _prc=$?
  say "探活未通（ls-remote 3 次 rc≠0；参考 curl $PROBE_URL rc=$_prc HTTP=${_pcode:-000}）——不判死，交 fetch 判真实原因"
fi

shallow=$(git rev-parse --is-shallow-repository 2>/dev/null)
[ "$shallow" = "true" ] && verdict FAIL OBJ-1 "shallow 仓：先 git fetch --unshallow，否则推送/计数不可信"
say "对象 OK（非 shallow）"

if [ "${SKIP_PREFLIGHT:-0}" = "1" ]; then
  say "对账 SKIP（SKIP_PREFLIGHT=1）"
elif timeout 20 git -c http.version=HTTP/1.1 fetch --quiet "$REMOTE" "$BRANCH" 2>/dev/null; then
  A=$(git rev-list --count "$REMOTE/$BRANCH"..HEAD 2>/dev/null || echo '?')
  B=$(git rev-list --count "HEAD..$REMOTE/$BRANCH" 2>/dev/null || echo '?')
  say "对账：领先=$A 落后=$B"
  if [ "$B" != "0" ] && [ "$B" != "?" ]; then verdict FAIL OBJ-2 "落后 $B 个提交：先 merge，禁直接推"; fi
else
  if [ "$probe_ok" = "1" ]; then
    verdict FAIL NET-1 "ls-remote 通但 fetch 失败（通道半通）：手工 git fetch $REMOTE $BRANCH 复核，不盲推"
  else
    verdict FAIL NET-1 "ls-remote 与 fetch 双失败：通道不可达（非 merge 问题），查凭据/DNS/代理"
  fi
fi

# 090-T1：SELFCHECK_CMD 为空禁止推（原静默 SKIP 是 A-02 的静默过闸）。
# 必须显式设置推前自检命令，且不得以 --no-verify 绕过提交闸。
if [ -z "$SELFCHECK_CMD" ]; then
  verdict FAIL GATE-0 "推前自检未配置（SELFCHECK_CMD 为空）——禁止静默 SKIP 推送；请显式设置 SELFCHECK_CMD=\"bash verify.sh --repo-only\" 后重试"
fi
say "自检（本次仅跑一次）：$SELFCHECK_CMD"
if ! eval "$SELFCHECK_CMD" >>"$LOG" 2>&1; then
  verdict FAIL GATE-1 "推前自检未通过：见日志 $LOG 中 ✗ 行（改代码或改判据，禁 --no-verify 硬推）"
fi
say "自检 OK（SELFCHECK_ONCE=ok，后续重试不再跑）"

# ── ② 重试推送：只推，不跑自检，不看退出码下结论 ───────────────────────
adhoc() { echo "$1" | grep -qiE 'non-fast-forward|fetch first|rejected|behind its remote'; }
autherr() { echo "$1" | grep -qiE 'authentication failed|permission denied|403|invalid username|terminal prompts disabled|support for password'; }
transient() { echo "$1" | grep -qiE 'Could not (resolve|connect)|Connection (reset|timed out|refused)|port 443|SSL_|GnuTLS|RPC failed|early EOF|index-pack|hung up|HTTP (429|503)|returned error: (429|503)|rate limit|i/o timeout|attempt timeout|Empty reply|connection closed|124'; }

attempt=1; delay=2; err=""
while [ "$attempt" -le "$RETRIES" ]; do
  [ "$attempt" -gt 1 ] && { j=$(python3 -c 'import random;print(round(random.uniform(0,1.5),2))'); say "第 $attempt 次前等待 ${delay}s+jitter ${j}s"; sleep "$delay"; sleep "$j"; delay=$((delay*2)); }
  err=$(env GIT_HTTP_LOW_SPEED_LIMIT=0 timeout "$TIMEOUT" \
        git -c http.version=HTTP/1.1 push --no-verify "$REMOTE" "$BRANCH" 2>&1); rc=$?
  [ "$rc" -eq 124 ] && err="$err Exit 124(attempt timeout)"
  say "第 $attempt 次：rc=$rc"

  if adhoc "$err"; then verdict FAIL OBJ-3 "非快进被拒：远端已前进，先 fetch+merge 再推"; fi
  if autherr "$err"; then say "认证类错误，不重试"; verdict FAIL AUTH-1 "认证/权限类失败：查 token 与 credential.helper（下列原文）$(echo "$err" | grep -im1 'fatal')"; fi

  if [ "$rc" -eq 0 ] && [ -z "$(echo "$err" | grep -E '^fatal|^error')" ]; then
    # 用 FETCH_HEAD 取远端值：兼容 remote 是名字(origin) 与 URL/路径 两种写法
    if ! timeout 20 git -c http.version=HTTP/1.1 fetch --quiet "$REMOTE" "$BRANCH" 2>/dev/null; then
      # 终验通道 1（fetch）抖动：改用 ls-remote 直查远端 ref。
      # 2026-12-12 实测（DLV-092R）：push rc=0 已成功，但 fetch 通道反复 TLS 中断 →
      # 旧逻辑 continue 重推，3 次后判 NET-3 FAIL——把"成功但验不了"写成"失败"，
      # 既误导又白推三遍。现改为：ls-remote 能确认就 PASS，两通道都失败记 UNKNOWN
      # 并**停止重推**（push 已 rc=0，重推不会改变结论）。
      _lr=$(timeout 20 git ls-remote "$REMOTE" "refs/heads/$BRANCH" 2>/dev/null | awk '{print $1}')
      _lh=$(git rev-parse "refs/heads/$BRANCH" 2>/dev/null)
      if [ -n "$_lr" ] && [ -n "$_lh" ] && [ "$_lr" = "$_lh" ]; then
        verdict PASS OK "远端已确认 ${BRANCH}=$(echo "$_lh" | cut -c1-8)（ls-remote 终验；fetch 通道抖动，第 $attempt 次）"
      fi
      say "终验 fetch 与 ls-remote 均未确认远端——push 已 rc=0，记 UNKNOWN 不重推"
      verdict UNKNOWN NET-4 "push rc=0 但终验两通道均失败：远端是否已更新无法判定，手工 ls-remote 复核（不重推）"
    fi
    L=$(git rev-parse "refs/heads/$BRANCH" 2>/dev/null); R=$(git rev-parse FETCH_HEAD 2>/dev/null)
    if [ -n "$L" ] && [ "$L" = "$R" ]; then
      verdict PASS OK "远端已确认 ${BRANCH}=$(echo "$L" | cut -c1-8)（第 $attempt 次尝试，自检仅 1 次）"
    fi
    say "推送无报错但远端未确认，按瞬时处理"; err="remote mismatch after silent push"
  fi

  if ! transient "$err"; then
    verdict FAIL NET-2 "非瞬时错误且无匹配分类：原文 → $(echo "$err" | grep -E '^fatal|^error|124' | head -2 | tr '\n' ' ')"
  fi
  attempt=$((attempt+1))
done

verdict FAIL NET-3 "重试 $RETRIES 次仍失败（末次原文 → $(echo "$err" | grep -E '^fatal|^error|124' | head -1)）"
