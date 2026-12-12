#!/usr/bin/env bash
# git_push_safe.sh —— 推闸统一入口薄壳（090-T2 收敛 A-02）
# 正本已版本化进仓：protocol/bin/push.sh（新机 clone 即可复现，唯一真源 M1）。
# 解析顺序：本仓正本优先 → 用户级分发副本兜底（兼容尚未 install 的旧机）。
# 不再实现第二套推送逻辑（M1/M2）；install.sh 负责把本仓正本装到 ~/.codebuddy/push.sh。
# 用法: bash hooks/git_push_safe.sh [remote] [branch] [--status]
# 退出码: 0=PASS 1=FAIL 2=UNKNOWN（与 push.sh 一致，三态不折叠）
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$HERE/.." && pwd)"
CANON="$REPO_ROOT/protocol/bin/push.sh"
DIST="${HOME}/.codebuddy/push.sh"
if [ -f "$CANON" ]; then
  exec bash "$CANON" "$@"
elif [ -f "$DIST" ]; then
  echo "[push] ⚠ 本仓正本 $CANON 缺失，回退用户级副本（新机请先 run install.sh）" >&2
  exec bash "$DIST" "$@"
else
  echo "[push] ✗ 推闸正本与用户级副本均不存在，拒绝裸推（B-08 正门入口）" >&2
  exit 2
fi
