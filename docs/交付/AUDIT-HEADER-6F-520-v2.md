---
type: AUDIT
project: 520
responds_to: INSTR-520-20261213-097
generated_by: scripts/audit_delivery_headers.py --rev HEAD
total_files: 74
dlv_files: 33
dlv_clean: 12
dlv_incomplete: 21
---

# 本仓 docs/交付 全量清单（机器生成 · INSTR-097 §3.1）

> 生成命令：`python3 scripts/audit_delivery_headers.py --rev HEAD --out <本文件>`
> 条数口径：`git ls-tree -r --name-only HEAD -- docs/交付/ | wc -l` = **74**，与本表行数逐一相等（脚本内断言）。
> 每行落表前 `git cat-file -e HEAD:<path>` 验存在；本表不含工作区未入库文件。
> 六字段：`dlv_id / project / responds_to / ts / verdict / commit`（字面量，commit 允许 `none`）。

## 一 汇总

| 项 | 数 |
|---|---|
| 全量文件 | 74 |
| 其中交付单（DLV-*.md） | 33 |
| 六字段齐 | 12 |
| 不合格 | 21 |
| 非交付单 | 41 |

## 二 交付单逐行

| # | 文件 | 有头部 | dlv_id | project | responds_to | ts | verdict | commit | 缺什么 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | DLV-520-20261208-007.md | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | responds_to |
| 2 | DLV-520-20261208-008.md | ✓ | ✓ | ✓ | ✗ | ✓ | ✗ | ✓ | responds_to、verdict(值非法:PARTIAL) |
| 3 | DLV-520-20261209-009.md | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | responds_to |
| 4 | DLV-520-20261209-010.md | ✓ | ✓ | ✓ | ✗ | ✓ | ✗ | ✓ | responds_to、verdict(值非法:PARTIAL) |
| 5 | DLV-520-20261209-011.md | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | responds_to |
| 6 | DLV-520-20261210-036.md | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| 7 | DLV-520-20261210-901-md5对照表.md | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | ✗ | dlv_id、project、responds_to、ts、verdict、commit |
| 8 | DLV-520-20261210-901.md | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | verdict(值非法:PARTIAL) |
| 9 | DLV-520-20261211-058.md | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| 10 | DLV-520-20261211-063.md | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | verdict(值非法:PARTIAL) |
| 11 | DLV-520-20261211-069.md | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | verdict(值非法:PARTIAL) |
| 12 | DLV-520-20261211-070.md | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | verdict(值非法:PARTIAL) |
| 13 | DLV-520-20261211-071.md | ✓ | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | verdict(值非法:PARTIAL) |
| 14 | DLV-520-20261211-072.md | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| 15 | DLV-520-20261211-074.md | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| 16 | DLV-520-20261211-077.md | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| 17 | DLV-520-20261211-078.md | ✓ | ✓ | ✓ | ✗ | ✓ | ✗ | ✓ | responds_to、verdict(值非法:PARTIAL) |
| 18 | DLV-520-20261211-079.md | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | responds_to |
| 19 | DLV-520-20261211-902.md | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| 20 | DLV-520-20261212-080.md | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | responds_to |
| 21 | DLV-520-20261212-082.md | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | responds_to |
| 22 | DLV-520-20261212-083.md | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | responds_to |
| 23 | DLV-520-20261212-084.md | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | responds_to |
| 24 | DLV-520-20261212-085-088.md | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | responds_to |
| 25 | DLV-520-20261212-085.md | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | responds_to |
| 26 | DLV-520-20261212-086.md | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | responds_to |
| 27 | DLV-520-20261212-092.md | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| 28 | DLV-520-20261212-092R.md | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| 29 | DLV-520-20261213-093.md | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| 30 | DLV-520-20261213-094.md | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| 31 | DLV-520-20261213-094R.md | ✓ | ✓ | ✓ | ✓ | ✗ | ✓ | ✓ | ts |
| 32 | DLV-520-20261213-095.md | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — |
| 33 | DLV-520-20261213-096.md | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | — |

## 三 非交付单逐行

| # | 文件 | 说明 |
|---|---|---|
| 1 | AUDIT-HEADER-6F-520.md | 非交付单 |
| 2 | COMMIT-BACKFILL.md | 非交付单 |
| 3 | DRAFT-RULES-HEADER-6F.md | 非交付单 |
| 4 | INSTR-085-088-方法论.md | 非交付单 |
| 5 | INSTR-086-生态入口方法论.md | 非交付单 |
| 6 | INSTR-091-令道intake方法论.md | 非交付单 |
| 7 | L-011_评分恒60.md | 非交付单 |
| 8 | L-012_上云假绿.md | 非交付单 |
| 9 | L-013_删除会复活.md | 非交付单 |
| 10 | L-014_存活只看主页.md | 非交付单 |
| 11 | L-015_黑名单按次数判死.md | 非交付单 |
| 12 | L-016_412归因错位.md | 非交付单 |
| 13 | L-017_探针自己判自己.md | 非交付单 |
| 14 | L-018_外部self_test假绿.md | 非交付单 |
| 15 | README.md | 非交付单 |
| 16 | PROGRESS.json | 非交付单 |
| 17 | RCA-520-20261211-001.md | 非交付单 |
| 18 | RCA-520-20261211-003.md | 非交付单 |
| 19 | RCA-520-20261212-004.md | 非交付单 |
| 20 | dlv_520.pub | 非交付单 |
| 21 | SHA256SUMS.txt | 非交付单 |
| 22 | ledger_laws.txt | 非交付单 |
| 23 | selftest.txt | 非交付单 |
| 24 | terminology.txt | 非交付单 |
| 25 | SHA256SUMS.txt | 非交付单 |
| 26 | judge_all.txt | 非交付单 |
| 27 | ledger_laws.txt | 非交付单 |
| 28 | plan_entry_main.txt | 非交付单 |
| 29 | plan_entry_selftest.txt | 非交付单 |
| 30 | terminology.txt | 非交付单 |
| 31 | SHA256SUMS.txt | 非交付单 |
| 32 | SHA256SUMS.txt | 非交付单 |
| 33 | SHA256SUMS.txt | 非交付单 |
| 34 | SHA256SUMS.txt | 非交付单 |
| 35 | SHA256SUMS.txt | 非交付单 |
| 36 | progress-sync-pending.json | 非交付单 |
| 37 | 2026-12-10-INSTR016-全历史子代理与沙箱重置取证.md | 非交付单 |
| 38 | 2026-12-10-INSTR017-018-开工改造与账本回执.md | 非交付单 |
| 39 | 2026-12-10-子代理使用复盘.md | 非交付单 |
| 40 | 2026-12-10-派单账本.md | 非交付单 |
| 41 | 2026-12-10-账实对账工具与P0收口.md | 非交付单 |
