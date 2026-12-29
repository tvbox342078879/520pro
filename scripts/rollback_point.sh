#!/usr/bin/env bash
# rollback_point.sh — B-21 建点（总册 3.1①）
# 用法: rollback_point.sh <ticket_id> [需额外备份的文件...]
set -e
[ $# -ge 1 ] || { echo "✗ 缺 ticket_id"; exit 6; }
T="$HOME/.codebuddy/tickets/$1.json"; [ -f "$T" ] || { echo "✗ 无票 $1"; exit 7; }
P=$(jq -r .project_path "$T"); tag="wip/$1"
git -C "$P" rev-parse HEAD >/dev/null || { echo "✗ 非 git 仓 $P"; exit 6; }
git -C "$P" tag -f "$tag" >/dev/null
sha=$(git -C "$P" rev-parse "$tag^{commit}")
mkdir -p "$HOME/.codebuddy/backup/$1"
for f in "${@:2}"; do cp -a "$f" "$HOME/.codebuddy/backup/$1/$(basename "$f").bak"; done
jq --arg t "$tag" --arg s "$sha" --arg pp "$P" \
   '.rollback={ref:$t,sha:$s,restore:("git -C "+$pp+" reset --hard "+$t)}' \
   "$T" > "$T.tmp" && mv "$T.tmp" "$T"
git -C "$P" cat-file -e "$sha" && echo "✓ 回滚点可验证: $tag ($sha)"
