#!/usr/bin/env bash
# pull_rules —— 规则新鲜度验真器（v1.71 · T1-0 全量下放）
#
# 概念边界（T1-0）：验真器，非分发器。下脚本，不下全文。
# 本仓是全文仓，正文 protocol/DELIVERY-RULES.md 随仓分发；本脚本只回答一个问题：
#   本地正文、RULES.ref.json 记录的基准、git 真源 main 上的正文 —— 三者是不是同一份。
#
# 三方比对（任一不等即 STALE_RULES，rc=5）：
#   ① 本地 sha256(protocol/DELIVERY-RULES.md) vs RULES.ref.full_sha256
#   ② 远端 sha256(raw.githubusercontent 取 source_repo/source_branch/source_path) vs full_sha256
#
# 退出码：0=新鲜 ｜ 5=STALE_RULES（本地或远端与基准不符）｜ 6=UNREACHABLE（真源取不到）
# 用法：bash protocol/bin/pull_rules.sh [--quiet]
#   --quiet 只输出结论行，供 next_anchor / install / preflight 调用
set -u

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
REF="$ROOT/protocol/RULES.ref.json"
LOCAL="$ROOT/protocol/DELIVERY-RULES.md"
QUIET=0
for a in "$@"; do [ "$a" = "--quiet" ] && QUIET=1; done
say() { [ "$QUIET" = 1 ] || echo "$@"; }

[ -f "$REF" ] || { echo "RULES FAIL NO_REF 缺 protocol/RULES.ref.json（开工包不完整，重取开工包）"; exit 5; }
if [ ! -f "$LOCAL" ]; then
  echo "RULES FAIL NO_LOCAL 本仓无 protocol/DELIVERY-RULES.md——本仓是全文仓，正文应随仓分发，缺失说明开工包不完整，不要手抄一份补进来"
  exit 5
fi

eval "$(python3 - "$REF" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding='utf-8'))
def q(k, dv=''):
    v = d.get(k, dv)
    return str(v).replace("'", "")
print("WANT='%s'" % q('full_sha256'))
print("SEMVER='%s'" % q('semver'))
print("SREPO='%s'" % q('source_repo'))
print("SBR='%s'" % q('source_branch', 'main'))
print("SPATH='%s'" % q('source_path', 'protocol/DELIVERY-RULES.md'))
PY
)"
[ -z "${WANT:-}" ] && { echo "RULES FAIL NO_WANT RULES.ref 缺 full_sha256（基准值缺失，判 STALE_RULES）"; exit 5; }
[ -z "${SREPO:-}" ] && { echo "RULES FAIL NO_SOURCE RULES.ref 缺 source_repo（v1.68 起分发走 git 真源）"; exit 5; }

GOT_LOCAL="$(sha256sum "$LOCAL" 2>/dev/null | cut -d' ' -f1)"
BYTES_LOCAL="$(wc -c < "$LOCAL" | tr -d ' ')"

RAW="https://raw.githubusercontent.com/${SREPO}/${SBR}/${SPATH}"
TMP="$(mktemp -t rfull.XXXXXX)"
code="$(curl -sL -m 20 -o "$TMP" -w '%{http_code}' "$RAW" 2>/dev/null || echo 000)"
if [ "$code" != "200" ] || [ ! -s "$TMP" ]; then
  echo "RULES FAIL UNREACHABLE http=$code（git 真源取不到：${SREPO}/${SBR}/${SPATH}）"
  say "  → 判 KEY_UNREACHABLE，不得拿本地旧本开工；网络恢复后重跑本脚本"
  rm -f "$TMP"
  exit 6
fi
GOT_REMOTE="$(sha256sum "$TMP" 2>/dev/null | cut -d' ' -f1)"
BYTES_REMOTE="$(wc -c < "$TMP" | tr -d ' ')"
rm -f "$TMP"

# ① 远端领先于基准：ref 落后，真源已发新版
if [ "$GOT_REMOTE" != "$WANT" ]; then
  echo "RULES FAIL STALE_RULES(REF_BEHIND) 远端真源 ${GOT_REMOTE:0:12}(${BYTES_REMOTE}B) != ref 记录 ${WANT:0:12}"
  say "  → 真源已升版但 RULES.ref.json 没跟：那是 ref 更新链的问题，不是本机副本的问题"
  say "  → 处置：先 git pull 取回最新 ref 与正文，重跑本脚本；不要手改 ref 里的 full_*"
  exit 5
fi

# ② 本地落后于基准：副本需要拉新
if [ "$GOT_LOCAL" != "$WANT" ]; then
  echo "RULES FAIL STALE_RULES(LOCAL_BEHIND) 本地正文 ${GOT_LOCAL:0:12}(${BYTES_LOCAL}B) != ref 记录 ${WANT:0:12}"
  say "  → 本机副本落后于真源：git pull 取回正文后重跑；不要用 --write 把本地正文盖章成新版"
  exit 5
fi

echo "RULES PASS semver=${SEMVER} bytes=${BYTES_LOCAL} sha=${WANT:0:12} ｜ 本地=基准=远端真源（${SREPO}/${SBR}）"
exit 0
