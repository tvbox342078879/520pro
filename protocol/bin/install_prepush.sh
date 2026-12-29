#!/usr/bin/env bash
# ============================================================
#  520pro · CI-003 landing_gate 安装/自检器（幂等 + --check）
#  ------------------------------------------------------------
#  INSTR-089 §四 之后的口径：
#    · pre-push 只保留两条：禁非快进推 main + 明文凭证扫描（不含 landing 判定）
#    · landing 写单前硬调挂 hooks/commit-msg（--dlv-file，rc≠0 不出单）
#  职责：校验 hooks/pre-push（源）在位且与 git 实际执行的钩子目录（core.hooksPath，
#        INSTR-093 D5 单模型）下 pre-push 字节一致；landing_gate 在位；commit-msg 含硬调。
#  幂等：hooks/ 即真源，core.hooksPath 指向它；本脚本不再往 .git/hooks 复制（D5 单模型），
#        无参运行只做"缺则补齐 core.hooksPath + 权限"。--check 只校验不写。
# ============================================================
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SRC="$ROOT/hooks/pre-push"
CM="$ROOT/hooks/commit-msg"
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
  echo "  --check   只校验：pre-push 不含 landing 段 + commit-msg 有写单前硬调 + 安装态一致 + gate 存在"
}

# 校验安装态（不改文件）：按 089 §四 新口径
check_install() {
  local ok=1
  [ -f "$SRC" ] || { echo "✗ 源钩 hooks/pre-push 缺失"; ok=0; }
  if [ -f "$SRC" ] && grep -qF "$MARK" "$SRC" 2>/dev/null; then
    echo "✗ hooks/pre-push 仍含 landing 接线段（INSTR-089 §四：landing 判定不在 pre-push）"; ok=0
  fi
  [ -f "$GATE" ] || { echo "✗ protocol/bin/landing_gate.py 缺失"; ok=0; }
  if [ -f "$CM" ]; then
    grep -qF "landing_gate.py" "$CM" && grep -qF -- "--dlv-file" "$CM" \
      || { echo "✗ hooks/commit-msg 缺写单前硬调（landing_gate --dlv-file）"; ok=0; }
  else
    echo "✗ hooks/commit-msg 缺失"; ok=0
  fi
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
[ -f "$CM" ] && grep -qF -- "--dlv-file" "$CM" \
  || { echo "✗ hooks/commit-msg 未含写单前硬调（--dlv-file），先改源钩"; exit 3; }
if [ -z "$_HP" ]; then
  git -C "$ROOT" config core.hooksPath hooks && echo " · 已补 core.hooksPath=hooks"
fi
chmod +x "$SRC" 2>/dev/null || true
if check_install; then
  echo "✓ CI-003 装器自证通过（pre-push 两条 + commit-msg 写单前硬调，与源字节一致）：$DST"
  exit 0
else
  echo "✗ 安装后校验失败"; exit 3
fi
