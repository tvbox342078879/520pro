#!/usr/bin/env bash
# push-safe 正门薄壳（v0.8.92）：转调 ~/.codebuddy/push.sh（统一推闸 v2）。
# 不重复实现重试/终验/分类（M1 单一真源）；本路径是技能入口，逻辑只有一份。
set -u
exec bash "${HOME}/.codebuddy/push.sh" "$@"
