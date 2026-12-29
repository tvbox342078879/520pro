# NOTICE-IDENTITY-20261215 · 开工首条必须自证身份（CI-014）

发出：2026-12-15 00:00 +08:00
affects: 520 / AppV2 / iAn 三家
背景：520Pro 会话自报「netdisk-app-dev / 知源·Android网盘助手 P0.39 / 非 git 仓 / PROGRESS.md / 交付 APK」，
      与 520 身份不符。该身份本是 iAn（知源 Android 网盘助手）的环境身份名，被 520 会话继承。

## 一 开工首条（未报即视为未开工，后续产出不予采信）

```
① pwd
② git rev-parse --show-toplevel 2>&1 ; git log --oneline -1 2>&1
③ ls -l <本单第一个要改的文件>
```

三条原文贴出。任一与下表不符 →

```
停手，报「环境错配」，不动文件、不 commit、不打包、不交单。
```

## 二 各家期望锚

| 项目 | 期望场地（git 仓） | ③ 应存在的文件 |
|---|---|---|
| 520 | 520 规则仓 | protocol/bin/landing_gate.py、hooks/pre-push |
| AppV2 | ai520 / app-v2 | k8-cli/ 或 panindex-cli/、tools/kt_toolchain.sh |
| iAn | zhiyuan-app | app/src/main/java/com/netdisk/app/ |

## 三 冻结与解冻

```
520 的 INSTR-520-20261215-090 现在冻结：等身份三锚通过再开工。
   若报"非 git 仓 / PROGRESS.md / /workspace/交付" → 一律判环境错配，不要自己修环境。
其它两单（AppV2 067、iAn 115/116）同样适用本首条，但不冻结。
```

## 四 口径

```
身份锚不是形式主义：它决定"你改的这份文件是不是这个项目的那一份"。
写不出 git 顶目录的，说明你不在能 commit 的地方——那就不许声称已交付。
```
