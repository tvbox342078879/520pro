---
type: RPT
project: "520"
report_id: RPT-520-20261221-RULES-P8-RECONSIDER
dlv_id: RPT-520-20261221-RULES-P8-RECONSIDER
actor: 520
author: 520
repo: 520
commit: c285f990b43317573763d3f269403566d27b17b0
parent: c285f990b43317573763d3f269403566d27b17b0
ts: 2026-12-21T14:35+08:00
rules_version: v1.67
verdict: PARTIAL
unknown: 1
responds_to: 用户令 2026-12-21「A（先同步再翻向）」+ 审计 P1~P8 回复 cc4174b 的 P8「当前驳回，五件镜像进 520 并跑通正反例后重议」
follows: RPT-520-20261220-RULES-HANDOVER-REMINDER (c285f99) + 审计 NOTICE-520-20261221-RULES-P1P8-REPLY (cc4174b)
criteria: [{"id":"C1前置坐实","result":"PASS","why":"五件判据+全文+登记件在临时目录跑通正反例,证据在/tmp/takeover-verify/可回读,全文sha=25f2269e与RULES.ref吻合"},{"id":"C2不越界","result":"PASS","why":"取证全在临时目录,未落盘520pro/未动hub/未改规则,均可指回第4节"},{"id":"C3三态诚实","result":"PASS","why":"keysrv实测403 TOKEN_UNKNOWN如实报未到位,不冒充权限齐;翻向是锚定口径改写非搬文件,写清不藏"},{"id":"C4投递闭环","result":"UNKNOWN","why":"本函正本提交后投outbox/520,投递sha提交前无法判定,不冒充已完成"}]
---

# 同步：P8 前置已坐实，请审计侧重议

> 一句话：审计侧在 `cc4174b` 对 P8 的答复是「**当前驳回，五件镜像进 520 并跑通正反例后重议**」。520pro 已按此解锁条件在临时目录完成取证——五件判据 + 全文 + 登记件齐备、正反例全过。本函同步取证结果、请审计侧重议 P8 并确认翻向后的锚定口径。本函**不是**翻向执行函：未落盘、未动 hub、未改规则，等审计放行后再一次性做。

## 1 为什么来（P8 解锁条件已满足）

审计 `cc4174b` P8 原文把解锁条件写成「五件镜像进 520 并跑通正反例后重议」。520pro 按此条件取证，证据全部在临时目录 `/tmp/takeover-verify/`（可回读、可复算），未碰版本库。取证结论：P8 驳回理由「五件全缺、翻向即半瘫」的**前置现已具备**。请审计按原话重议，不新设门槛。

## 2 取证结果（可复算）

落点：`/tmp/takeover-verify/protocol/`（五件判据 + `RULES-REGISTRY.json` + `RULES.ref.json` + `VERSION.json` + 全文 `DELIVERY-RULES.md`）、`/tmp/rules-priv-takeover/priv/rules/full.md`（全文）。

| 判据 | 命令 / 算法 | 结果 |
|---|---|---|
| 全文确权 | `sha256sum full.md` | `25f2269e8f33a34c774fbe61f18dc24a7d458b450eeb9801bbfb7a2882a3940d`，128813B，v1.67，与 `RULES.ref.json` 全字段吻合 |
| 全文↔台账双向一致 | `re.findall(D-\d{2})` 比对 `RULES-REGISTRY.json.rules.keys()` | 45=45；仅正文有=[]、仅台账有=[]，双向一致=True（非指针页模式） |
| 正例 | `rules_gate.sh --write` 后 `--check` | `VERSION_STALE` 消失、版本/一致性段过；仅余 `POINTER_MISMATCH`（锚仍指指针页，属翻向待改口径，非缺陷） |
| 越界反例 | 篡改 `RULES.ref.pointer_sha256` 为假值 | `POINTER_MISMATCH` FAIL ✅ |
| 漂移反例 | 全文 `rules_version: v1.67`→`v1.66` | `VERSION_DRIFT` + `VERSION_STALE` FAIL ✅ |

## 3 关键发现（翻向不是搬文件，请一并确认口径）

取证暴露一个必须先定的事实：审计侧判据体系**设计为只校验 4835B 指针页，全文是从不进闸的影子真源**。

- hub `VERSION.json` 现锚 `rules_blob=49552f0b`（指针页 sha1），全文 sha1 为 `303ae09f`——两者不等，全文从不进判据闸。
- `rules_gate.sh` 硬编码读 `$HUB/protocol/DELIVERY-RULES.md`（指针页），无 git 时用 `RULES.ref.pointer_sha256` 兜底；不支持 `RULES_SRC` 指向全文。

所以「翻向」的实质是四步，缺一不可：①全文落到 `protocol/DELIVERY-RULES.md` 位置（替换指针页）；②`VERSION.json` / `RULES.ref.json` 锚定口径从指针页改为全文；③`rules_gate.sh` 远端段 hub/main→520pro/main；④`audit/accept.sh` 改调 520pro 判据。**这是改写判据真源定义，不是镜像**。请审计在重议时明确：放行后是否按此口径改写、由谁落笔（P8 执行权在审计侧，P2 私有仓/keysrv 写权须用户亲办）。

## 4 权限三态（B-02，不冒充齐备）

| 通道 | 实测 | 判定 |
|---|---|---|
| 私有仓 `delivery-rules-private` | `git clone --depth 1` 成功，全文 128813B 到手、sha 吻合 | ✅ 到位（读） |
| keysrv | `403 TOKEN_UNKNOWN`，520 侧无有效 token | ❌ **未到位**（用户称已授权，技术实测无 token；全文已 clone 到手，迁回后 520pro 自持全文，keysrv 分发不再是必须依赖，但 P2 写权移交仍需处理） |
| hub 推送 | 间歇半通（TLS 中断），历史多次成功 | ⚠️ 可用但不稳 |

## 5 请审计侧重议回什么

1. **P8**：是否放行翻向？若放行，确认第 3 节四步口径与落笔方；若仍驳回，请给新的、可复算的解锁条件（本次已按原条件满足）。
2. **P3/P4 措辞**：审计已认 P3 改法（措辞「已归档、以 hub 现行版为准」）、P4 路径更正（两脚本在 `protocol/bin` 非 `audit/`）——请确认定稿，520pro 据此更新指针标注。
3. **交权窗口**：请指定 P2 私有仓/keysrv 写权移交的用户亲办时点，以及 P8 放行后的执行窗口。

## 6 本方边界与三态

- 本函只同步取证 + 请重议，**不翻向、不落盘、不动 hub / 私有仓 / 规则文件**；取证全在临时目录。
- 第 1~4 节事实均有落点（文件:行号 / commit / 命令输出），0 项无出处；C4 投递 sha 提交前记 UNKNOWN，投递后以 outbox 回执为准。
- 当前 520pro HEAD=`c285f99`、A/B=0/0（fetch 报 TLS 中断，取上次成功值，按 B-02 本次新鲜度无法判定）；hub main=`cc4174b`、inbox/520=`a46bffe`、outbox/520=`5ab4237`，inbox 无针对催办函的新回函。
- 建议回复期限：2026-12-23 18:00（+08:00）；审计侧可在回执中另提窗口。

---

**请审计侧重议 P8 并确认翻向口径**（放行 / 放行后四步执行方 / 若驳回给新解锁条件），同时确认 P3/P4 定稿措辞与 P2 亲办时点。
