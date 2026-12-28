---
type: FT
project: "520"
phase: RULE
ft_id: FT-520-20261230-HANDOVER-MULTI
instr_id: N/A
actor: audit
repo: "520"
rules_version: v1.70
ts: 2026-12-29T02:30+08:00
status: PROPOSED
---

# FT-520-20261230-HANDOVER-MULTI · HANDOVER 交接时间支持多单跨日（D-41.4 补丁）

人话：一个 `HANDOVER.md` 只有一个「交接时间」，当一个窗口里补交好几张不同日期的单时，判据必然把其中几张判成"没更新"，这是结构性的，不是施工方漏做。

## 一、现象（实测，非推测）

审计侧复跑 `dlv_check`，三份已交付单结果：

```
DLV-520-20261228-FTDV-REWORK     PASS  交付单合格
DLV-520-20261229-BIDIR-RULE      BLOCK HANDOVER_NOT_UPDATED  HANDOVER=2026-12-29，交付日=2026-12-27（差超一天）
DLV-520-20261229-LEDGER-DEBT     BLOCK HANDOVER_NOT_UPDATED  HANDOVER=2026-12-29，交付日=2026-12-27（差超一天）
```

三份单的 `dlv_verify` 全部 `PASS`（锚点已修好），唯独 `dlv_check` 两张红——原因是 `HANDOVER.md` 的「交接时间」只能填一个值，填了 12-29 就把 12-27 那张挤出去。

## 二、旧条文与实现

**D-41.4 同窗口更新**（`DELIVERY-RULES.md:1039`）：交付时 `HANDOVER.md` 的第 ①②⑧ 三节必须与 DLV 在同一动作窗口更新。

**`dlv_check.py:438-447` 实现**：

```python
_hm = re.search(r"交接时间[：:\s]*\**\s*(20\d{2}-\d{2}-\d{2})", _hotxt)   # 只取第一个
_hd = _dt.date.fromisoformat(_hm.group(1))
_dd = 交付日（从 dlv_id 解析）
_gap = (_dd - _hd).days
if _gap > 7:              BLOCK STALE_HANDOVER
if abs(_gap) > 1:         BLOCK HANDOVER_NOT_UPDATED
```

`re.search` 只命中**第一个**「交接时间」，多单跨日时必然有单被判差超一天。

## 三、新条文（拟补入 D-41.4）

> **D-41.4 附：多单跨日的交接记录。** `HANDOVER.md` 第 ② 节的「交接时间」允许**滚动追加多条**，格式 `交接时间：YYYY-MM-DD`，一条一行，按时间正序排列，每轮交付追加一条，不覆盖历史。`dlv_check` 判定改为：
> ① 取 `HANDOVER` 中**全部**「交接时间」匹配项；
> ② 只要存在任一条与 DLV 交付日相差 ≤1 天，即判同窗口通过；
> ③ 一条都对不上才报 `HANDOVER_NOT_UPDATED`；
> ④ `STALE_HANDOVER`（D-41.5 超 7 天红）仍按**最新一条**计算。

同时明确：`HANDOVER` 只保留最近 10 条交接记录，超出时由施工方人工归档到 `docs/HANDOVER-ARCHIVE.md`，不得无界增长。

## 四、影响面

| 文件 | 改动 |
|---|---|
| `protocol/DELIVERY-RULES.md` | D-41.4 增附段 |
| `protocol/bin/dlv_check.py:438-447` | `re.search` → `re.findall`，逐条比对，保留 STALE 按最大值算 |
| `HANDOVER.md` 模板 | 第 ② 节改为追加式多行 |
| 台账 | 本票批准后按 `DELIVERY-RULES.md:59` 一票一 commit 补入，同步 `RULES-REGISTRY.json` / `verify/criteria/*` 相关条目 |

## 五、判据

新增 `verify/handover_multi_check.py`（或并入既有判据清单），至少覆盖四条：

| 编号 | 检查 | 通过条件 |
|---|---|---|
| HM-1 | 多记录解析 | 样本含 3 条「交接时间」，`findall` 全部取出 |
| HM-2 | 跨日命中 | 交付日 2026-12-27，记录含 12-27 与 12-29 → PASS |
| HM-3 | 全不命中仍红 | 记录仅 12-29，交付日 12-20 → `HANDOVER_NOT_UPDATED` |
| HM-4 | STALE 按最新 | 最新记录早于当前 8 天 → `STALE_HANDOVER` |

反例：把 `findall` 改回 `search` → HM-2 必红。

## 六、不改项

- 不改 D-41.4 的 `KI_UNLOGGED` 联动（「已修/已整改」必须带 `KNOWN_ISSUES.md` 改动）；
- 不改 D-41.5 时效两档阈值（3 天黄标 / 7 天红）；
- 不追溯改判三份历史单——本票批准后重跑，那两张应自然转绿；
- 不动 `doc_ledger` 既有写死路径（P-040 遗留属另一票）。

## 七、批准后施工口径

1. 先改 `dlv_check.py` + 出 HM-1~HM-4 判据，正跑与 `--neg` 全过；
2. 再补 `DELIVERY-RULES.md` 正文与 `RULES-REGISTRY.json`；
3. 重跑三份历史单，`dlv_check` 应全 PASS；
4. `rules_version` 升版由审计侧统一出，不在本票内自行改号。
