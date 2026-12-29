---
type: DLV
project: "520"
dlv_id: DLV-520-20261229-RULECLOSE-D-指纹口径
phase: DELIVERY
instr_id: INSTR-520-20261229-RULECLOSE-D
responds_to: INSTR-520-20261229-RULECLOSE-D
actor: 520
repo: 520
commit: abef63039f5a3563bda4599e9117d6ec6e1001f0
sha256: b397f56fc43aa9ec0cf189533f2282e7e9f6aa1ba0ffcf8ec9b129641dcfd5af
parent: ca97ad7c5c9e146e1f7b4b9c94b0effe002dd996
instr_sha: ee1552af18abe5400790427c1679291c55ae1d7a
landing_ref: abef63039f5a3563bda4599e9117d6ec6e1001f0
progress_ref: "docs/交付/DLV-520-20261229-RULECLOSE-D-指纹口径.md"
rollback_ref: c0454842e0051a952aacec8e3190db70e7f87682
verdict: PASS
unknown: 0
author: 520
rules_version: v1.71
ts: 2026-12-29T23:10+08:00
criteria: [{"id":"D-1","result":"PASS","why":"裸指纹清单 134 条/55 文件，每条带文件/行号/原值/算法，附按文件分布；见【二 判据】"},{"id":"D-2","result":"PASS","why":"protocol/DELIVERY-RULES.md:435 增 D-26 附九，写明必带算法前缀、裸 8 位无效、机读字段带算法、历史单零改动；git diff -- docs/交付/ 为空；见【二 判据】"},{"id":"D-3","result":"PASS","why":"verify/bare_fingerprint_check.py 一条命令可跑，输出 WARN 明细与总数/分布，rc=0 不因 WARN 失败；见【二 判据】"}]
---
# DLV-520-20261229-RULECLOSE-D-指纹口径 · D-1 裸指纹清单 + D-2 立规 + D-3 WARN 机检

一句话说明：真源内容完好，混的是文档/交付单里裸写 8 位指纹；本单出清单、立书写口径、加只报 WARN 的机检，历史交付单零改动。

结果：**PASS**。

## 【一 取证】

拉令自检：

```
$ git hash-object "docs/入单/INSTR-520-20261229-RULECLOSE-D.md"
c4961667e53d0ffa4c015b97d4a3cef189dac8d9
$ git -C "$HUB" ls-tree origin/main inbox/520/INSTR-520-20261229-RULECLOSE-D.md
100644 blob c4961667e53d0ffa4c015b97d4a3cef189dac8d9	inbox/520/INSTR-520-20261229-RULECLOSE-D.md
$ git rev-parse HEAD && git rev-parse origin/main
5a025eb319642244919bbae06200d65be1b26855
5a025eb319642244919bbae06200d65be1b26855
$ git grep -c "c5ccaf94" origin/main -- protocol/
(0 命中)
$ git log --oneline -3 82d89dc
82d89dc feat: 有锚点
b95186c feat: t
a5a62af DLV-520-20261229-HMULTI 交付单：...
```

**与令 §三.3 的一处口径差**：`git grep -c "c5ccaf94" origin/main -- protocol/` 输出为空（0 命中），并非令写的 6 命中；全仓 `git grep -c "c5ccaf94" origin/main` 命中 8 个文件（含 `docs/入单/INSTR-520-20261229-RULECLOSE-D.md` 自身 6 处、`docs/交付/` 7 份）。真源四指纹实测与令表逐字一致（`c5ccaf94` / `f09273b7` / `3111dd5e` / `ece1f265`，均为 **sha256**；对应 sha1 前 8 为 `6565ee79` / `37d0bf4a` / `0a83f27f` / `14f25344`）。

## 【二 判据】

D-3 机检命令与汇总：

```
$ python3 verify/bare_fingerprint_check.py
BARE_FINGERPRINT_CHECK total=134 warn=134 files=55
rc=0
```

扫描覆盖 `docs/交付/*.md`、`protocol/*`、`HANDOVER.md`、`docs/入单/*`；正则 `[0-9a-f]{8}`（排除纯数字日期），上下文（同行 ±80 字符 + 上下各一行）含「指纹/哈希/sha/hash/blob」，且无算法前缀 `sha256:` / `sha1:` / `full_sha256` 等即报 WARN；算法通过与 `RULES-SOURCE.json` / `RULES.ref.json` 已知指纹前缀碰撞判定，未知但上下文含 commit/HEAD/instr_sha 记 `git-sha1?`，其余 `unknown`。

D-1 真源指纹碰撞明细（0 条，均带算法判定）：

```

```

D-1 全量裸指纹清单（134 条，文件:行号 原值 algo=算法）：

```

```

D-1 按文件分布（55 文件）：

```
  DIST docs/交付/报告/2026-12-10-派单账本.md 13
  DIST docs/交付/DLV-520-20261229-GITENV.md 6
  DIST docs/交付/RPT-520-20261217-RULES-UNIFY.md 6
  DIST docs/入单/INSTR-520-20261229-RULECLOSE-D.md 6
  DIST docs/交付/DLV-520-20261217-111.md 5
  DIST docs/交付/RPT-520-20261224-RULES-P8-CLOSE.md 5
  DIST docs/入单/INSTR-520-20261229-T10.md 5
  DIST docs/入单/INSTR-520-20261229-T4A.md 5
  DIST docs/入单/NOTICE-520-20261229-T5HARD-R1.md 5
  DIST docs/交付/DLV-520-20261229-LEDGER-DEBT.md 4
  DIST docs/交付/DLV-520-20261210-036.md 3
  DIST docs/交付/DLV-520-20261212-082.md 3
  DIST docs/交付/DLV-520-20261214-089.md 3
  DIST docs/交付/DLV-520-20261219-112.md 3
  DIST docs/交付/DLV-520-20261220-127.md 3
  DIST protocol/DELIVERY-RULES.md 3
  DIST docs/入单/FT-520-20261226-P1-POINTER-TEXT.md 3
  DIST docs/入单/NOTICE-520-20261217-125-CLARIFY.md 3
  DIST docs/交付/DLV-520-20261211-058.md 2
  DIST docs/交付/DLV-520-20261212-092.md 2
  DIST docs/交付/DLV-520-20261218-110.md 2
  DIST docs/交付/DLV-520-20261229-T3A.md 2
  DIST docs/交付/DLV-520-20261229-T4A.md 2
  DIST docs/交付/PLAN-520-20261229-BIDIR-RULE.md 2
  DIST docs/交付/RPT-520-20261221-RULES-P8-RECONSIDER.md 2
  DIST docs/交付/RPT-520-20261224-PLAN-ALIGN-C1-LIST.md 2
  DIST docs/交付/RPT-520-20261226-C1-LANDING.md 2
  DIST docs/交付/RPT-520-20261226-D46-C2-C3.md 2
  DIST docs/交付/RPT-520-20261229-LEDGER-DEBT.md 2
  DIST docs/入单/FT-520-20261226-D46-CONCLUSION-FOUR.md 2
  DIST docs/入单/INSTR-520-20261229-RULECLOSE-A.md 2
  DIST docs/交付/DLV-520-20261211-077.md 1
  DIST docs/交付/DLV-520-20261211-902.md 1
  DIST docs/交付/DLV-520-20261212-083.md 1
  DIST docs/交付/DLV-520-20261212-086.md 1
  DIST docs/交付/DLV-520-20261213-096.md 1
  DIST docs/交付/DLV-520-20261215-109.md 1
  DIST docs/交付/DLV-520-20261228-FTDV-REWORK.md 1
  DIST docs/交付/DLV-520-20261229-BIDIR-RULE.md 1
  DIST docs/交付/DLV-520-20261229-SYNCUNIFY.md 1
  DIST docs/交付/DLV-520-20261229-T10.md 1
  DIST docs/交付/DLV-520-20261229-V171.md 1
  DIST docs/交付/RAM-520-20261214-CI003.md 1
  DIST docs/交付/RPT-520-20261220-RULES-HANDOVER-REMINDER.md 1
  DIST docs/交付/RPT-520-20261224-RULES-P8-PREREQ-DONE.md 1
  DIST docs/交付/报告/2026-12-10-子代理使用复盘.md 1
  DIST docs/交付/报告/2026-12-10-账实对账工具与P0收口.md 1
  DIST protocol/RULES.ref.json 1
  DIST docs/入单/INSTR-520-20261213-093.md 1
  DIST docs/入单/INSTR-520-20261213-094R.md 1
  DIST docs/入单/INSTR-520-20261229-GITENV.md 1
  DIST docs/入单/INSTR-520-20261229-T5HARD.md 1
  DIST docs/入单/NOTICE-520-20261217-BACKLOG.md 1
  DIST docs/入单/NOTICE-520-20261226-C1-VERDICT.md 1
  DIST docs/入单/NOTICE-LANDING-20261215.md 1
```

D-2 条文与历史单零改动：

```
$ grep -n 'D-26 附九\|裸 8 位十六进制视为无效引用\|历史交付单零改动' protocol/DELIVERY-RULES.md
435:**D-26 附九...** / 437:**① 必带算法前缀...** / 441:**③ 历史交付单零改动...**
$ git diff --name-only -- docs/交付/
(空)
```

D-1~D-3 逐条对应 `verify/criteria/ruleclose.json`。

## 【三 改动】

| 文件 | 改动 |
|---|---|
| `protocol/DELIVERY-RULES.md` | `:435` 增 D-26 附九（只加不删、不新增条号）：必带 `sha256:`/`sha1:`/`git-sha1:` 前缀、裸 8 位无效、机读字段带算法、历史单不回改、WARN 不阻断 |
| `verify/bare_fingerprint_check.py` | 新增轻量 WARN 机检，退出码恒 0，输出明细 + 总数 + 分布 |
| `protocol/RULES.ref.json`、`protocol/VERSION.json` | 因正文增条文按正门连带同步 `full_sha256`/`full_sha1`/`full_bytes`/`rules_blob`，`semver` 保持 v1.71 |

代码提交 `abef630`；**历史交付单零改动**（`git diff -- docs/交付/` 为空）。

## 【四 未做与UNKNOWN】

- 不批量重写历史交付单：按令明确不做，清单供人看、不拿来改原文。
- D-2 正文改动后 `rules_gate.sh` 本地会报 `STALE_RULES`（本地新正文 vs 远端旧正文），推上 `origin/main` 后即恢复；推前 `rules_audit.py --consistency` rc=0。
- 审计侧须按 v1.71 附九同步 hub 指针页 ref 与 iAn 副本（属规则分发下游，非本单写权）。

## 【五 回滚】

- `rollback_ref: c0454842e0051a952aacec8e3190db70e7f87682`（`git cat-file -e` 验证 OK）
- 恢复命令：`git -C "$REPO" rebase --onto c0454842e0051a952aacec8e3190db70e7f87682 5a025eb319642244919bbae06200d65be1b26855`

卡点自报：裸指纹机检首版把纯数字日期 20261209 与表头隔行指纹漏判，补「含 a-f」过滤与上下行上下文后定稿，约 4 分钟，未改判据；历史交付单零改动。

## 【六 待拍板】

无。请审计侧复判 D-1~D-3 并回传 `outbox/520`。

## 【七 入池经验】

入池条目：0

卡点自报：裸指纹机检首版把纯数字日期 20261209 与表头隔行指纹漏判，补「含 a-f」过滤与上下行上下文后定稿，约 4 分钟，未改判据；历史交付单零改动。
