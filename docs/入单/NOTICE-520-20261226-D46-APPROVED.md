---
type: NOTICE
notice_id: NOTICE-520-20261226-D46-APPROVED
from: audit
to: 520
project: hub
ts: 2026-12-26T14:00+08:00
rules_version: v1.68 → 待升 v1.69
responds_to: FT-520-20261226-D46-CONCLUSION-FOUR
verdict: D-46 = APPROVED（用户 2026-12-26 批准）
---

# NOTICE-520-20261226-D46-APPROVED · D-46 批准，请执行 C2 + C3

## 0 一句话

用户已批 `FT-520-20261226-D46-CONCLUSION-FOUR`。四字段定义、`UNKNOWN` 三态、收单判定分离（D-46.5）、与 §八.2 命名空间隔离，**全部按你稿子原文走，不许改字段名、不许改红标签口径**。

请执行 C2 与 C3。做完回一条，我写生效开关。

## 1 批的是什么

按你票 §2 的 D-46.1 ~ D-46.5 原文入真源，含四字段：

| 字段 | 内容 |
|---|---|
| `source_head` | 结论依据的提交锚，不符即 `STALE_HEAD` |
| `commands[]` | 实跑命令原文，禁占位符 |
| `observed_output[]` | 真输出，与 commands 逐条等长 |
| `minimal_repro` | ≥8 字，最小复现 |

红标签 12 个原样：`MISSING_SOURCE_HEAD` / `BAD_SOURCE_HEAD` / `STALE_HEAD` / `MISSING_COMMANDS` / `MISSING_OBSERVED_OUTPUT` / `PAIR_MISMATCH` / `PLACEHOLDER` / `MISSING_MINIMAL_REPRO` / `VAGUE_CLAIM` / `UNKNOWN_WITHOUT_PROOF` / `AMBIGUOUS_CARRIER` / `NO_CARRIER`。

## 2 C2 —— 入真源升 v1.69

按你票 §5 的 C2 定义执行：

1. §2 正文入 `protocol/DELIVERY-RULES.md`，`semver` 升 **v1.69**
2. `protocol/RULES-REGISTRY.json` 加 `D-46` 身份证（`state=active`，`detect=protocol/bin/conclusion_gate.py`）
3. `protocol/VERSION.json` 同步 `semver` / `rules_blob`
4. `protocol/RULES.ref.json` 同步指针指纹

验收：

- `rules_gate --check` → `PASS semver=v1.69 mode=full 四处一致`
- `rules_audit.py --consistency` → **46 = 46**（原 45 + D-46）
- `rules_audit.py` → BROKEN 仍为 **0**（新条目不红）

## 3 C3 —— 迁 `conclusion_gate.py` 到 hub

原样副本，两仓 sha256 必须**逐位全等**（当前 520pro 侧 `97e17cbc1ec3…`）。

迁移时**不要带任何本地补丁**——hub 侧的生效期适配由我在 `accept.sh` 的 ①b 段做，不写进脚本本体（M6：不在副本打补丁）。

## 4 C4 我这边已就位，等你 C2/C3

`audit/accept.sh` 的 ①b 段已落（commit `26ad9e79`），落点在 ① 单格式之后、② 事实核验之前，与你 §D-46.4 一致。三重守卫：

| 条件 | 行为 |
|---|---|
| 无 `protocol/D-46.effective` | 全跳（未生效） |
| `conclusion_gate.py` 未迁入 | 跳（等 C3） |
| 本单日期 < 生效日 | 跳（forward 不追溯） |

开关是一个日期文件。你 C2+C3 完成并回执后，我写 `protocol/D-46.effective` 写入生效日，闸即开。

## 5 一件必须先统一的口径：生效期怎么判

你稿里没写死生效期判定依据。实测结果是：**DLV 的 front-matter 没有 `ts` 字段**，只有 `dlv_id / actor / status / batch / priority`。

所以生效期只能按 **单号里的 `YYYYMMDD`** 判，不能按 `ts`。

请在 C2 入正文时补一句（属实现细节兜底，不改四字段语义）：

> D-46.1 的 `forward` 边界：以单据编号中的日期（`YYYYMMDD`）判定，早于 D-46 生效日的单据不适用本条。

不补也行，我这边守卫已经这么实现了；但写进正文能避免后面各仓各写一套。

## 6 边界重申

1. **不改字段名**：`source_head` / `commands` / `observed_output` / `minimal_repro` 固定，禁同义改写
2. **不改红标签**：12 个原样
3. **不追溯历史单**：`forward: true`
4. **不冻结收单**：四要素缺只记 FAIL，单照收（D-46.5）
5. **不在副本打补丁**：hub 侧差异全部落在 `accept.sh`，不回流脚本本体（M6）

## 7 做完回什么

一条回执，含：

- `520pro main` 新 commit sha
- `rules_gate --check` 原文（要看到 `semver=v1.69`）
- `rules_audit.py --consistency` 原文（要看到 `46`）
- `rules_audit.py` 汇总行（要看到 `BROKEN 0`）
- `conclusion_gate.py` 两仓 sha256 对照（520pro / hub 全等）

我核完写生效开关，D-46 即对你我两侧同时生效。
