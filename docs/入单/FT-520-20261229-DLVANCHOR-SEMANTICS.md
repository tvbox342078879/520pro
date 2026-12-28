---
type: FT
project: "520"
phase: RULE
ft_id: FT-520-20261229-DLVANCHOR-SEMANTICS
instr_id: INSTR-520-20261229-DLVANCHOR
actor: 520
repo: 520
rules_version: v1.70
ts: 2026-12-29T01:30+08:00
status: PROPOSED
---

# FT-520-20261229-DLVANCHOR-SEMANTICS · `commit` / `landing_ref` 字段语义对齐（A5-3）

人话：两份判据对交付单头 `commit` 的含义各说各话，本票把口径统一并写进规则正文；本单只出票、不改规则正文（INSTR-520-20261229-DLVANCHOR §4.7）。

## 旧条文（冲突源）

- `protocol/bin/landing_gate.py:119-143`：落点对象优先 `landing_ref`，其次 `progress_ref` 里的 sha，最后 `commit`；明写「commit 字段允许写工作期提交，只要 landing_ref/progress_ref 给了真落点」。
- `protocol/bin/dlv_verify.py:77-106`（修前）：把 `commit` 当「本单提交或证据提交」去核，要求 `commit` 是本单文件的直接父或本单所在提交本身。

结果：施工方按 `landing_gate` 口径填工作期 `commit` + 显式 `landing_ref`，被 `dlv_verify` 判 `NO-ANCHOR`；两闸对同一字段定义未统一。

## 新条文（拟补入 `protocol/DELIVERY-RULES.md` 对应条款，待审计批准）

> **交付单头 `commit` / `landing_ref` 语义（DLVANCHOR A5）**：`commit` = 提交标识，允许写工作期提交，只作可达性参考；`landing_ref` = 产物真实落点，优先于 `progress_ref` 与 `commit`；锚点判定一律按单文件实际路径 `os.path.relpath(p, repo)` 反查，不按 `dlv_id` 拼文件名、不由字段互推。落点应是产物所在提交；指向证据提交（产物所在提交的直接父）视为自指悖论下的合法锚，指向更远祖先记 `WEAK-ANCHOR` 并要求勘误，与 `NO-ANCHOR`（查不到）分开计数。`dlv_id` 是受 `DLV_ID_RE` 约束的语义代号（禁连字符），允许与单文件名不同。

对应实现落在 `dlv_verify.py` 与 `landing_gate.py` 注释（同一句话），规则正文按 `DELIVERY-RULES.md:59` 待本票批准后一票一 commit 补入并同步台账。

## 影响面与不改项

- 影响：`dlv_verify.py`、`landing_gate.py`、`dlv_check.py`（退码语义不变：bad→1，弱锚/无锚→2，PARTIAL 总闸不变）、`install.sh` 推闸分发。
- 不改：`DLV_ID_RE` 连字符禁令；`PARTIAL` 总闸；`cloud_delivery_gate.py` 19901 锁行为；三份历史单的 `commit` 合法锚（仅 LEDGER-DEBT / FTDV-REWORK 单头按 B/F 组勘误）。
- 判据：`verify/criteria/dlvanchor.json`（审计侧建，本单只读不改），机检 `verify/dlvanchor_check.py` 支持正跑与 `--neg` 逐个变红。
