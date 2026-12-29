#!/usr/bin/env bash
# protocol/bin/pull_instr.sh —— 施工方收令口（自举版，含 remote 自愈）
# INSTR-089 附录 A / INSTR-090 T1：收令依赖 hub pull 一次，开工只读本仓 docs/入单。
# B-05：token 只存在本地 .git/config（变量引用，不硬编码明文、不打印、不进日志）。
set -u
PROJ="${1:?用法: pull_instr.sh <proj> <仓根>}"; REPO="${2:-.}"
cd "$REPO" || exit 2
# remote 自愈：没有 hub remote 时，按 HUB_TOKEN 自动建；没有 token 就只提示（不阻断）
if ! git remote get-url hub >/dev/null 2>&1; then
  if [ -n "${HUB_TOKEN:-}" ]; then
    git remote add hub "https://${HUB_USER:-x-access-token}:${HUB_TOKEN}@github.com/tvbox342078879/delivery-hub.git"
    echo "  + 已按 HUB_TOKEN 自动建 hub remote（只做这一次）"
  else
    echo "  ⚠ 未配 hub remote。一条命令：HUB_TOKEN=<你的只读token> bash protocol/bin/pull_instr.sh $PROJ $REPO"
  fi
fi
git ls-remote hub refs/heads/main >/dev/null 2>&1 || {
  echo "  ✗ hub 读不到（token 缺失或无效）。重设：git remote set-url hub https://<账号>:<token>@github.com/tvbox342078879/delivery-hub.git"
  echo "  PULL_INSTR=FAIL rc=2"; exit 2; }
git fetch hub main -q || { echo "  PULL_INSTR=FAIL rc=2"; exit 2; }
mkdir -p docs/入单
git -c core.quotepath=false ls-tree -r --name-only FETCH_HEAD "inbox/$PROJ" 2>/dev/null \
 | sed "s#inbox/$PROJ/##" | grep -E '^(INSTR|NOTICE|RK)-' | while IFS= read -r f; do
   git -c core.quotepath=false show "FETCH_HEAD:inbox/$PROJ/$f" > "docs/入单/$f"
   echo "  + $f"
 done
echo "  docs/入单 现有 $(ls docs/入单 | wc -l | tr -d ' ') 份；未提交改动 $(git status --porcelain docs/入单 | wc -l | tr -d ' ') 个"
echo "PULL_INSTR=OK"
