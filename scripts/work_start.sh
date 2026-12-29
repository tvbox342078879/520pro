#!/usr/bin/env bash
# work_start.sh — B-21 票据最小版（总册 3.2）
# 用法: work_start.sh <ticket_id> <project_path> [scope_csv] [must_not_touch_csv] [negative_tests_csv] [parallel_slot]
set -e
[ $# -ge 2 ] || { echo "用法: work_start.sh <ticket_id> <project_path> [scope_csv] [must_not_touch_csv] [negative_tests_csv] [parallel_slot]"; exit 6; }
ID="$1"; P="$2"
SCOPE="${3:-}"; MNT="${4:-}"; NEG="${5:-}"; SLOT="${6:-1}"
TDIR="$HOME/.codebuddy/tickets"
mkdir -p "$TDIR"
T="$TDIR/$ID.json"
[ -e "$T" ] && { echo "✗ 票已存在 $T（B-10：换票号，禁止覆盖）"; exit 7; }
git -C "$P" rev-parse HEAD >/dev/null || { echo "✗ 非 git 仓 $P"; exit 6; }
BASE=$(git -C "$P" rev-parse HEAD)
NOW=$(date --iso-8601=seconds)
jq -n \
  --arg id "$ID" --arg created "$NOW" --arg pp "$P" --arg base "$BASE" \
  --arg scope "$SCOPE" --arg mnt "$MNT" --arg neg "$NEG" --argjson slot "$SLOT" \
  '{ticket:$id, created:$created, project_path:$pp, base_sha:$base,
    scope:($scope|split(",")|map(select(length>0))),
    must_not_touch:($mnt|split(",")|map(select(length>0))),
    negative_tests:($neg|split(",")|map(select(length>0))),
    rollback:null, rollback_drill:null,
    irreversible_approvals:[],
    parallel_slot:$slot}' > "$T"
# P0-2【3】：写「活动票」state——闸只读此处，不接受命令行 --b21-approved 开关。
# 同一时刻只有一张活动票（B-04 同 state 串行）；收工时由 gate_rollback 清场。
SDIR="$HOME/.codebuddy/.520_state"
mkdir -p "$SDIR"
jq -n --arg t "$ID" '{ticket:$t, at:now|strftime("%Y-%m-%dT%H:%M:%SZ")}' > "$SDIR/active_ticket.json.tmp"
mv "$SDIR/active_ticket.json.tmp" "$SDIR/active_ticket.json"
echo "✓ 票已建: $T (base=$BASE, scope=$SCOPE)；活动票=$ID"
