#!/usr/bin/env bash
# ============================================================
#  520pro · CI-003 landing_gate 安装器（幂等 + --check）
#  ------------------------------------------------------------
#  职责：校验 hooks/pre-push（源，已含 CI-003 接线段）在位、且 git 实际执行的
#        钩子目录（core.hooksPath，INSTR-093 D5 起单模型）下 pre-push 与源字节一致，
#        使 push 前对最新 DLV 单跑四件事机检（单入库 / commit 可达 / 落点 contains /
#        instr_sha 可达），rc!=0 拒推。
#  幂等：hooks/ 即真源，core.hooksPath 指向它；本脚本不再往 .git/hooks 复制（D5 单模型），
#        无参运行只做"缺则补齐 core.hooksPath + 权限"。--check 只校验不写。
#  标准：同 AppV2 018 / iAn 099——装法统一走本脚本，不在钩子内联判断。
# ============================================================
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SRC="$ROOT/hooks/pre-push"
_HP="$(git -C "$ROOT" config --get core.hooksPath 2>/dev/null || true)"
case "$_HP" in
  "")   _HDIR="$ROOT/.git/hooks" ;;
  /*)   _HDIR="$_HP" ;;
  *)    _HDIR="$ROOT/$_HP" ;;
esac
DST="$_HDIR/pre-push"
GATE="$ROOT/protocol/bin/landing_gate.py"
MARK="# >>> CI-003 landing_gate >>>"

usage() {
  echo "用法: bash protocol/bin/install_prepush.sh [--check]"
  echo "  （无参）  幂等补齐：core.hooksPath=hooks（D5 单模型），钩子即源 hooks/"
  echo "  --check   只校验：源钩含接线 + 安装态与源字节一致 + gate 存在"
}

# 校验安装态（不改文件）：源含标记、gate 在、安装态与源一致
check_install() {
  local ok=1
  [ -f "$SRC" ] && grep -qF "$MARK" "$SRC" 2>/dev/null || { echo "✗ 源钩 hooks/pre-push 缺 CI-003 接线段"; ok=0; }
  [ -f "$GATE" ] || { echo "✗ protocol/bin/landing_gate.py 缺失"; ok=0; }
  [ -f "$DST" ] || { echo "✗ 钩子目录下的 pre-push 缺失（core.hooksPath=${_HP:-未设}）"; ok=0; }
  if [ -f "$SRC" ] && [ -f "$DST" ] && ! cmp -s "$SRC" "$DST"; then
    echo "✗ $DST 与源 hooks/pre-push 不一致（重装）"; ok=0
  fi
  return $((1-ok))
}

if [ "${1:-}" = "--check" ]; then
  if check_install; then echo "CI003-PREPUSH-CHECK=OK"; exit 0; else echo "CI003-PREPUSH-CHECK=FAIL"; exit 1; fi
fi
if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then usage; exit 0; fi

# 幂等：D5 单模型——钩子即源（core.hooksPath=hooks），不再复制；只在未设时补配置与权限
[ -f "$SRC" ] || { echo "✗ 源钩 $SRC 不存在"; exit 3; }
grep -qF "$MARK" "$SRC" || { echo "✗ 源钩未含 CI-003 接线段，先改源钩"; exit 3; }
if [ -z "$_HP" ]; then
  git -C "$ROOT" config core.hooksPath hooks && echo " · 已补 core.hooksPath=hooks"
fi
chmod +x "$SRC" 2>/dev/null || true
if check_install; then
  echo "✓ CI-003 pre-push 已装（幂等，与源字节一致）：$DST"
  exit 0
else
  echo "✗ 安装后校验失败"; exit 3
fi
