#!/usr/bin/env bash
# 推前自检唯一入口（INSTR-520-20261217-110 C1）
# ------------------------------------------------------------------
# 两闸同尺：commit 闸（hooks/pre-commit ④）与本入口都调 precommit_baseline.py --check，
# 判据单一真源（M1）。禁止把裸 `bash verify.sh --repo-only` 直接当推前自检：
# 那是另一把尺（baseline.json 7 条，不含当前存量红），会把存量红判"基线外新增"
# → rc=2 误锁推送，造成"commit 能过、push 被同一批红拦住"（110 §1 缺口）。
set -uo pipefail
ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "selfcheck_push UNKNOWN 非 git 仓"; exit 2; }
exec python3 "$ROOT/verify/precommit_baseline.py" --target "$ROOT" --check
