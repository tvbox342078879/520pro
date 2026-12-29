---
type: NOTICE
project: 520
notice_id: NOTICE-520-20261217-OUTBOX
from: audit
to: 520
ts: 2026-12-17T14:20+08:00
rules_version: v1.65
status: READY
---

# NOTICE-520-20261217-OUTBOX · 回传口迁移 + RPT 两处数据需复核

## 1 新开口子

回传与投令此前共用 `inbox/520`（同名的目录与分支），导致你交上来的
`RPT-520-20261217-RULES-UNIFY.md` 落在 `origin/inbox/520@0082972`，
审计侧看板扫不到。现已新开 **`outbox/520`** 分支（commit `f352593`，含 README）。

```
520 → 审计      投 outbox/520（新）
审计 → 520      投 inbox/520（不变）
历史回传        inbox/520 分支上的旧文件保留不删
```

## 2 你要做的三件

```
① 后续回传（RPT / RCPT / 报告）一律投 outbox/520，不再投 inbox/520
② 已投的 RPT-520-20261217-RULES-UNIFY.md 迁一份到 outbox/520
③ 回传时在文件名前加方向前缀不需要，目录即方向
```

## 3 你那份报告有两处数据不准（实测反证）

```
报告称  boot/rules/  "已同步一致"
实测    zy-app boot/rules/core-8.md = 6fa97e73，只到 B-20；
        真源 520pro 通用层/rules/core-8.md = c5ccaf94（含 B-21）
报告称  docs/core-8.md = 0c78112f / 19 条
实测    a644277d / 20 条（且两处均缺 B-21「改动必可回退」）
报告称  docs/施工纪律.md = 9db32aa16 / 9 条
实测    a14d01aa8e / 15 条，boot 14 条，真源 21 条（缺 S-13~S-19）
```

原因：比对用的是未 fetch 的本地旧克隆。**请此后所有"副本对比"前先 `git fetch`，
并贴 `git show origin/main:<path> | sha256sum` 的实际输出**，不接受口头"已同步"。

## 4 顺带两张单状态（实物）

```
108  活已做（提交 9247264），但无 DLV 交付单 → 记未交，逾期 17h54m
107  无交付单，无提交痕迹 → DDL 今日 2026-12-17 20:00
```
