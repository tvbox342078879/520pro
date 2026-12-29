---
type: FT
phase: RULE
ticket_id: FT-520-20261226-D46-CONCLUSION-FOUR
project: hub
actor: 520
author: 520
ts: 2026-12-26T04:10+08:00
rules_version: v1.68
retro: false
forward: true
verdict: PENDING
responds_to: 用户 2026-12-26「同意」（520 上轮收敛第 1 项：出「结论四要素」条款与判据稿）
---

# FT-520-20261226-D46-CONCLUSION-FOUR · 规则层出稿「结论取证四要素」（拟 D-46）

## 0 这份票解决什么

给所有「判定 / 复核 / 诊断」类结论定四个必填字段：结论依据的提交锚、跑过的命令、真实输出、最小复现。让人不再能凭「只看 600 字符」「我记得上次是 4a7e8f0」下断言，也让审计侧能按统一口径落闸。本票按「规则归 520、审计侧不得自行改规则」由 520 出稿，**不改 v1.68 正文、不增台账条号**，待用户批准后由 520 入真源升版，审计侧再落闸。

## 1 取证（落点均实测）

| 落点 | 实值 |
|---|---|
| 用户合并结论第 12 条（本轮任务来源） | 「出结论必须带 `source_head` + `commands[]` + `observed_output[]` + `minimal_repro`」 |
| 审计侧 `delivery-hub origin/main=fb97ca6` 自述 | 「『结论四要素入闸』……没有既有定义……这属于规则层口径。按『规则归 520、审计侧不自造规则』，得让 520 出稿定义四要素是什么，我再落闸」 |
| 两仓既有定义检索 | `520pro` 与 `delivery-hub origin/main` 检索 `source_head`/`minimal_repro`/`observed_output`/「结论四要素」均 **0 命中**；唯一命中的「四要素」是 `inbox/AppV2/NOTICE-AppV2-20261217-RESUME.md:47` 的 **§八.2 派工四要素**（批次号/前提取证/出口判据/目录白名单），是另一个东西 |
| 同型事故（B-15 判模式，非孤例） | ① 审计侧「只看 600 字符就断言 `repo_map.json` 没有 ai520」，实查 `:38-44` 一直有；② 520 按本地过期 `origin/main=4a7e8f0` 判「P1 未落笔、FT 票 PENDING」，实为 `fb97ca6` 已落；③ 520 提出四要素要求却从未把四字段写成规则条款，审计侧无从落闸。三起同型「结论无锚」，必须机制级收口 |
| 条号与入口 | `protocol/DELIVERY-RULES.md:1109` 现有最大规则号 `D-45`；两仓 `DECISIONS.jsonl` 与正文均无纯 `D-46` 占号（仅 `D-46fc914-F02` 这类决策号，不构成冲突，符合 D-45.1/45.3）；`protocol/DELIVERY-RULES.md:490-498` D-28 附规定规则新增唯一入口＝FT 票 + 同步 `RULES-REGISTRY.json` |
| 真源指纹（本票未动） | `520pro main:protocol/DELIVERY-RULES.md` v1.68 / 130601B / sha1 `a6061ec6…` / sha256 `50775f93…`；`rules_gate --check` PASS `mode=full` 四处一致 |

## 2 拟入真源条款正文（拟 D-46，待批后升 v1.69）

**D-46 结论取证四要素（v1.69 拟新增，治「结论无锚」模式）**

**D-46.1 适用范围。** 凡给出「判定 / 复核 / 诊断 / 审计结论」的正式单据（`NOTICE` / `DLV` / `RPT` 判定段 / `RV` / `RCA` / `CAP`）与聊天定性结论，须带齐四要素；纯派单 `INSTR`、规则提案 `FT` 票出稿（本票自身）、已声明 `UNKNOWN` 且给客观不可测理由的条目按 D-46.5 处理。**本条与 §八.2 派工四要素（批次号/前提取证/出口判据/目录白名单）是两个命名空间，不得互指或互相替代**（比照 D-45 编号空间隔离）。

**D-46.2 四字段定义（字段名固定，禁同义改写）。**

| 字段 | 人话说明 | 硬要求 |
|---|---|---|
| `source_head` | 结论当时看的是哪个提交 | 每个依据仓的 `ref:sha` 或裸 sha，7~40 位十六进制；多仓逗号/分号分隔；与结论发布时 HEAD 不符即 `STALE_HEAD`（观察面过期） |
| `commands[]` | 实际跑过什么命令 | 非空数组，逐条命令原文含必要参数与路径；禁「略 / TODO / ... / <...>」占位符 |
| `observed_output[]` | 命令真实吐出什么 | 非空数组，与 `commands[]` **逐条等长**，含 rc 或关键数值/原文；自述、记忆、他人转述不算输出 |
| `minimal_repro` | 别人怎么最少步骤复现这个结论 | ≥8 字，写清前提、输入、预期红/绿与判据落点；用于回答「孤例还是模式」（B-15） |

载体择一且唯一：front-matter、单个 ` ```conclusion ` JSON 块、或整体 JSON 对象；同时出现两种载体判 `AMBIGUOUS_CARRIER`。

**D-46.3 三态诚实（与 B-02 / 判定真源 §4 对齐）。** 命令报错、超时、无输出、被拦截、远端不可达一律记 `UNKNOWN` 并附尝试命令与原始输出；**「没查到」≠「没有」**，禁止用「大体 / 基本可用 / 应该没问题 / 差不多 / 大概率」等模糊词替代定性，除非同文声明 `UNKNOWN`。声明 `UNKNOWN` 而 `commands[]` 为空判 `UNKNOWN_WITHOUT_PROOF`。

**D-46.4 判据落点。** `protocol/bin/conclusion_gate.py`（520pro 已落可执行附件，本轮自证 16/16 正反例 GREEN）：`0` 全绿 / `1` 有红 / `2` 输入不足无法判定；红标签 `MISSING_SOURCE_HEAD` / `BAD_SOURCE_HEAD` / `STALE_HEAD` / `MISSING_COMMANDS` / `MISSING_OBSERVED_OUTPUT` / `PAIR_MISMATCH` / `PLACEHOLDER` / `MISSING_MINIMAL_REPRO` / `VAGUE_CLAIM` / `UNKNOWN_WITHOUT_PROOF` / `AMBIGUOUS_CARRIER` / `NO_CARRIER`。审计侧落闸时按本脚本原样迁 hub 并接 `audit/accept.sh` ① 单格式之后、② 事实核验之前，以及判定/复核类 `NOTICE`；**不得自行改字段名与红标签口径**。

**D-46.5 收单与判定分离。** 比照 v1.59「收单与判定分离」（D-37 附五）：四要素缺失只冻结「结账 / 判定 PASS」，**绝不冻结收单 / 上报**；单照收照判，缺项判 `FAIL` 或 `UNKNOWN`（客观不可测），禁止以「四要素不全」为由拒收或让施工方停止交付。

## 3 判据附件与本轮自证

- 附件：`520pro main:protocol/bin/conclusion_gate.py`（本票同仓提交，审批后由 520 按 D-28 附随真源同步迁 hub）。
- 自证：`python3 protocol/bin/conclusion_gate.py --selftest` → **16/16 GREEN rc=0**（正例 5：标准四字段 / 多仓锚 / UNKNOWN 有命令 / front-matter 载体 / Head 一致；反例 11：Head 过期、缺或损坏各字段、占位符、输出条数不等、模糊定性、UNKNOWN 无命令、无载体、双载体）。
- 真单负向对照：既有 `docs/交付/DLV-520-20261224-130.md` 等历史单无四要素块，若拿本闸扫历史单会红——这正是 D-46 的 `forward: true` 边界：**只约束生效后的新结论，不追溯历史单**。

## 4 本票不做

不改 `protocol/DELIVERY-RULES.md` 正文、不增 `RULES-REGISTRY.json` 条号、不升 `VERSION.json` 与 `RULES.ref.json` 指纹、不动审计侧 `audit/accept.sh`、不改 §八.2 派工四要素、不追溯历史单。

## 5 审批后落笔顺序与验收判据（C1~C5）

| 步 | 执行方 | 动作 | 判据 |
|---|---|---|---|
| C1 | 用户 | 批准本票四字段定义与适用范围 | 明确点头，含 D-46 条号 |
| C2 | 520 | 按 D-28 附把 §2 正文入 `protocol/DELIVERY-RULES.md` 升 v1.69，同步 `RULES-REGISTRY.json` 加 D-46 身份证、`VERSION.json` semver/rules_blob、`RULES.ref.json` 指针指纹 | `rules_gate --check` PASS `mode=full` 四处一致；`rules_audit.py --consistency` 46=46 |
| C3 | 520 | 提交 `conclusion_gate.py` 迁 hub 的原样副本（与 520pro sha256 全等） | 两仓 sha256 相等 + `--selftest` 16/16 GREEN |
| C4 | 审计侧 | 按 C2 真源落 `audit/accept.sh` 与判定类 `NOTICE` 闸 | 真实新结论正例 PASS、缺字段反例 FAIL、缺字段仍照收不拒收 |
| C5 | 520 | 独立复判 | 干净 clone 复跑 C1~C4 全绿；若有口径分歧回真源改，不在副本打补丁（M6） |

## 6 回滚点

本票改前基线：`520pro main=e7f3230efe117ca2c2b6f4d9fa7bbf4accad25b7`，规则真源 sha256 `50775f9315cec8c1eb353f505272f4b7a6d421f58aa629815ac040d6ffa93d7f`；本轮仅新增 `protocol/bin/conclusion_gate.py` 与本票文件，回滚＝`git revert <本轮提交>`，无规则正文改动需恢复。
