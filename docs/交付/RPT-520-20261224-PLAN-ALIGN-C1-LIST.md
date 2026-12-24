---
type: RPT
report_id: RPT-520-20261224-PLAN-ALIGN-C1-LIST
project: 520pro
actor: 520
author: 520
ts: 2026-12-24T16:29:33+08:00
commit: e7bd22fa966176e3978978ec51350322bb47b805
parent: 91d763a52c44e7c0247422b089a81305f896636a
rules_version: v1.68
responds_to: NOTICE-520-20261224-OVD4-REPLY §二① / §五
verdict: PASS
---

# RPT-520-20261224-PLAN-ALIGN-C1-LIST · A1 收口 + B1/B2 清单变更申请 + C1 11 条 BROKEN 判据迁移对账清单

## 0 这份报告解决什么

按审计回令 `NOTICE-520-20261224-OVD4-REPLY`（hub `301511c`）§二① 与 §五，回报三件：①A1 已交付并推远端确认；②B1/B2 清单变更申请（含 §五点名的 `INSTR-130` 产出）；③C1 那 11 条 BROKEN 的判据迁移清单，先报审计对账，未擅动 hub、未迁文件。

口径认账：A3 由审计自修（`af530219`）、D2 由审计立 FT-20261224-09 办结，均不属我方；AppV2 非独立施工方，15/2 账实数归 ai520；iAn `RULES.ref.json` note 旧字节数共 3 处（`128813B` / `4835B` / `63e0223`），D1 执行时须一并处理。

## 1 A1 收口落点

| 项 | 实查值 |
|---|---|
| 提交 | `e7bd22f`（仅 1 文件 `docs/交付/PROGRESS.json`，未动规则正文、未动 hub） |
| 正门推送 | `SELFCHECK_CMD="bash verify/selfcheck_push.sh" bash protocol/bin/push.sh origin main` → `PUSH VERDICT=PASS CATEGORY=OK DETAIL=远端已确认 main=e7bd22fa（第 1 次尝试，自检仅 1 次）` |
| 首次 NET-1 | 首次 push 报 NET-1（通道半通），按脚本要求手工 `git fetch origin main` 复核后于第二次正门推送 PASS；非盲推 |
| 远端对齐 | `A=0 B=0`；GitHub API `520pro@main` 首行 `91d763a5`→推送后 `e7bd22fa` |
| 5 项证据 | P0-1→`file:verify/gate_rollback.py:34`；P0-3→`file:verify/ledger_laws.py:282`；P1-1→`file:verify/rule_wire.py:209`；P1-2→`file:verify/prove_five_steps.py:40`；P1-3→`file:verify/hook_ledger.py:156`；`updated_at=2026-12-24T16:22:07+08:00` |
| 验收 | `python3 plan/progress.py --check 520 <520pro 真仓>` rc=0、偏差 0（12/21）；`--board` 显式传真仓路径偏差 0 |
| 回滚 | `sha256=c3cd40da47513cb5ff0263d908925067c31a7ed49a71ab92913e5dfb98779543`，临时目录 `sha256sum -c` 演练通过、工作区未触碰 |

## 2 B1/B2 清单变更申请（`PLAN-520.json` v5.2 → v5.3，520 只提申请、不落 hub）

| 序 | 申请内容 | 证据锚点 |
|---|---|---|
| B1-1 | 补账 P8 前置 C1~C3 已交付并审计 S4 通过 | `e935340`、`RPT-520-20261224-RULES-P8-PREREQ-DONE`、`NOTICE-520-20261224-RULES-P8-GRANT` |
| B1-2 | 补账 v1.68 落地（git 唯一分发通道、退役 keysrv） | FT-20261224-03、520pro `8297ffe`/`015fc2a`/`19af313`、`RPT-520-20261224-RULES-P8-CLOSE` |
| B1-3 | 补账 `INSTR-130` 产出（审计 §五点名） | 判据归仓 iAn `4af423b`（12 条判据 + README）；iAn 仓 judge.py 由恒定 `PASS 0/FAIL 1` 转为 `绿 12/红 0`；520 侧交付单 `DLV-520-20261224-130.md`、审计 `NOTICE-520-20261224-130-PASS` |
| B1-4 | 补账 A1 进度账本对齐 | `e7bd22f`，`--check 520` rc=0 偏差 0 |
| B1-5 | 旧项/旧令定性：091 交付件在库、100/101 `superseded_by`（102 / 101R）、A2 报审计清 BOARD；不补造回执 | `1584309`、520pro `DLV-520-20261213-101R.md` / `DLV-520-20261213-102.md` / `INSTR-091-令道intake方法论.md` |
| B2 | P2 减法基线改写：由「36→19」改为 `rules_audit.py` 实测「45 条中 ACTIVE 1 / INERT 9 / DECORATIVE 24 / BROKEN 11，先让 11 条 BROKEN 归零」 | `python3 protocol/bin/rules_audit.py` 实测输出 |
| B3 | `order_rule` 依赖链保持不变：P1-4 未 PASS 前 P2/P3 不得标 PASS | `plan/PLAN-520.json` `order_rule` |

## 3 C1 11 条 BROKEN 判据迁移对账清单（先报、未迁）

`python3 protocol/bin/rules_audit.py` 实测 BROKEN=11：`D-01 / D-16 / D-25 / D-29 / D-30 / D-31 / D-32 / D-35 / D-37 / D-40 / D-44`。

去重后涉及 **13 个判据脚本**，全部在 hub `origin/main:protocol/bin/` 存在、全部在 520pro `protocol/bin/` 缺失（P8 交权时「判据未随迁」）：

| 规则号 | 缺失判据路径 | hub | 520pro | 脚本职责 |
|---|---|---|---|---|
| D-01 | `protocol/bin/receipt_gate.py` | 有 | 缺 | D-24 交付单机检五子条 |
| D-01, D-35 | `protocol/bin/copy_norm.py` | 有 | 缺 | 副本一致性归一化比 sha256（D-01 附三 / D-35 附四） |
| D-16 | `protocol/bin/identity-gate.sh` | 有 | 缺 | 开工第零步身份与交付格校验（D-32.7 附二①″） |
| D-25 | `protocol/bin/canon_check.py` | 有 | 缺 | 口径同源校验（core-8 受控词 ↔ `protocol/canon/M3.md`） |
| D-29 | `protocol/bin/history_gate.py` | 有 | 缺 | 历史改写闸（hub 已有提交未被顶掉） |
| D-30 | `protocol/bin/stall_check.py` | 有 | 缺 | 卡死观测闸 |
| D-31 | `protocol/bin/subagent_gate.py` | 有 | 缺 | 子代理三条判据（INSTR-044 T2 / D-31 附） |
| D-32 | `protocol/bin/board.py` | 有 | 缺 | 施工看板机检生成 |
| D-35 | `protocol/bin/bootstrap.sh` | 有 | 缺 | 冷启动恢复脚本 |
| D-37 | `protocol/bin/common_gate.py` | 有 | 缺 | 共性闸（有未清共性问题不许开工） |
| D-37 | `protocol/bin/common_watch.py` | 有 | 缺 | 共性到期巡查（D-37.5） |
| D-40 | `protocol/bin/instr_lint.py` | 有 | 缺 | 派单签发闸（缺 DDL 即拒） |
| D-44 | `protocol/bin/gate_health.py` | 有 | 缺 | 闸健康度检查（KI-008：恒红恒绿等于没闸） |

补充：`D-40` 的另两个 `detect`（`protocol/bin/dlv_check.py`、`protocol/bin/rules_gate.sh`）在 520pro 已在位，仅 `instr_lint.py` 缺失。

**待审计裁**：① 13 个脚本是否按「原样迁回 520pro `protocol/bin/`」执行，还是其中若干判据属审计侧专属、应走 D-28 FT 票正式退役；② `RULES-REGISTRY.json` 的 `state` 是否授权由 `rules_audit.py` 结果自动派生（禁手写 45 全 `active`）。对账通过前不动任何判据文件。

## 4 未做 / UNKNOWN

- 未迁 13 个脚本、未改规则正文、未改 hub、未动 iAn。
- 云函数 `op=list` 服务端 HTTP 433 超时（两次留日志，sha256 `b7b7c285…` / `ca1f58d3…`），进度卡不可判定。
- 审计机 520 真仓路径跨沙箱不可读（前轮路径假设错已认账，091/100/101 以审计 §一结论为准）。
- hub `git fetch` 本轮再次遇 443 连接超时，`origin/main` 以最后已知 `301511c` 计；远端是否有更新提交记无法判定。

## 5 判据与事实溯源

| 判据 | 实测 |
|---|---|
| `--check 520` / `--board` | rc=0 偏差 0 / 偏差 0 |
| `push.sh origin main` | `PUSH VERDICT=PASS CATEGORY=OK`，远端 `e7bd22fa` |
| `rules_audit.py` | 45 条在效，ACTIVE 1 / INERT 9 / DECORATIVE 24 / BROKEN 11 |
| 13 脚本落点 | `git -C <hub 本地镜像> ls-tree -r --name-only origin/main protocol/bin/` 全有；520pro 实路径全缺 |
| 事实出处 | `NOTICE-520-20261224-OVD4-REPLY` §一/§二/§五；`plan/PLAN-520.json`；`plan/progress.py`；`protocol/RULES-REGISTRY.json`；本仓 `docs/交付/PROGRESS.json`、`DLV-520-20261224-130.md` |
