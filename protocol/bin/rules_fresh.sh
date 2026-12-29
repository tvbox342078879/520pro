#!/usr/bin/env bash
# 规则新鲜度闸（v1.71 · 挂 D-26 附八，不新增条号）
#
# 回答一个问题：本机装的三件规则，还跟得上真源吗？
#
#   rc=0  FRESH   三件字节一致
#   rc=1  BEHIND  落后（装机目录不存在 / 装机缺件 / 内容不同）
#   rc=2  CANNOT  无法判定（真源目录不存在 / 真源缺件）——**不退化 BEHIND**
#
# 为什么 rc=2 不退化 BEHIND：真源探不到时，「本机是否落后」根本无从判断。
# 若记成 BEHIND，等于把「网络断了」记账成「规则旧了」，behind_streak 被污染，
# 之后修好了也说不清。探不到就记探不到（B-02 三态不折叠）。
#
# streak 落在 protocol/gates/.rules_fresh.streak：
#   rc=1 累加、rc=0 归零、rc=2 原样不动。
# 连续 5 条 rc=1 由 rules_audit.py --gate-stuck 报 RULES_BEHIND_STUCK（见附八②）。
set -uo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
HUB="$(cd "$HERE/../.." && pwd)"
SRC_DIR="$HUB/通用层/rules"
DST_DIR="${RULES_DIR:-$HOME/.codebuddy/rules}"
STREAK_FILE="$HUB/protocol/gates/.rules_fresh.streak"
FILES=(core-8.md 施工纪律.md 判定真源.md)

read_streak() {
  local v=0
  if [ -f "$STREAK_FILE" ]; then
    v="$(cat "$STREAK_FILE" 2>/dev/null || echo 0)"
  fi
  case "$v" in ''|*[!0-9]*) v=0 ;; esac
  printf '%s' "$v"
}

write_streak() {
  mkdir -p "$(dirname "$STREAK_FILE")" 2>/dev/null || true
  printf '%s\n' "$1" > "$STREAK_FILE" 2>/dev/null || true
}

log_gate() {   # log_gate <rc> <note>
  if [ -f "$HERE/_gate_log.py" ] && command -v python3 >/dev/null 2>&1; then
    python3 "$HERE/_gate_log.py" D-26 rules_fresh.sh "$1" "$2" >/dev/null 2>&1 || true
  fi
}

cannot() {     # cannot <原因>
  local s
  s="$(read_streak)"
  echo "RULES_FRESH CANNOT $1（behind_streak=$s 不变）"
  log_gate 2 "behind_streak=$s"
  exit 2
}

# —— 真源侧：缺失即 CANNOT，不退化 ——
[ -d "$SRC_DIR" ] || cannot "真源目录不存在：$SRC_DIR"
for f in "${FILES[@]}"; do
  [ -f "$SRC_DIR/$f" ] || cannot "真源缺件：$f"
done

# —— 装机侧：缺失 / 不同即 BEHIND ——
diffs=()
if [ ! -d "$DST_DIR" ]; then
  diffs+=("装机目录不存在：$DST_DIR")
else
  for f in "${FILES[@]}"; do
    if [ ! -f "$DST_DIR/$f" ]; then
      diffs+=("装机缺件：$f")
    elif ! cmp -s "$SRC_DIR/$f" "$DST_DIR/$f"; then
      diffs+=("内容不同：$f")
    fi
  done
fi

if [ ${#diffs[@]} -eq 0 ]; then
  write_streak 0
  echo "RULES_FRESH FRESH 三件规则与真源一致（behind_streak=0）"
  log_gate 0 "behind_streak=0"
  exit 0
fi

s="$(read_streak)"
s=$((s + 1))
write_streak "$s"
printf 'RULES_FRESH BEHIND 落后 %d 项：%s（behind_streak=%d，连续 5 条报 RULES_BEHIND_STUCK）\n' \
  "${#diffs[@]}" "$(IFS='、'; echo "${diffs[*]}")" "$s"
log_gate 1 "behind_streak=$s"
exit 1
