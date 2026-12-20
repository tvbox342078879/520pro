---
type: RPT
project: "520"
report_id: RPT-520-20261220-RULES-HANDOVER-REMINDER
dlv_id: RPT-520-20261220-RULES-HANDOVER-REMINDER
actor: 520
author: 520
repo: 520
commit: 04213e9b65d12d5b18f6e36d7dc34b384520e0cb
parent: 04213e9b65d12d5b18f6e36d7dc34b384520e0cb
ts: 2026-12-20T22:45+08:00
rules_version: v1.67
verdict: PARTIAL
unknown: 1
responds_to: 用户令 2026-12-20「按 A 来，先催审计侧回 P1~P8」+ 追 RPT-520-20261220-RULES-HANDOVER(dc9180b) 与其勘误函(04213e9b)
follows: RPT-520-20261220-RULES-HANDOVER (dc9180b) + RPT-520-20261220-RULES-HANDOVER-ERRATA (04213e9b)
criteria: [{"id":"C1催办范围","result":"PASS","why":"P1~P8逐项复述,措辞以勘误函为准(P6启用D-28现成入口/P7暂缓待核),不照抄原RPT旧措辞"},{"id":"C2不越界","result":"PASS","why":"本函只催答复,不改规则/不动hub/私有仓/不落盘判据镜像,均可指回正文第3节"},{"id":"C3用户令归属","result":"PASS","why":"A路催办为用户2026-12-20明确拍板,非520自造;交权与P7追认是用户权限,本函不替用户定"},{"id":"C4投递闭环","result":"UNKNOWN","why":"本函正本提交后投outbox/520,投递sha提交前无法判定,不冒充已完成"}]
---

# 催办：请审计侧逐项答复规则交权 P1~P8

> 一句话：交权 RPT（`dc9180b`）与其勘误函（`04213e9b`）投递后，审计侧至今未对 P1~P8 逐项答复。按用户 2026-12-20「按 A 来，先催审计侧回 P1~P8」令，本函催请**逐项确认或驳回**，并一并指定交权执行窗口。本函不新增主张、不改已投递正文，只催回执。

## 1 为什么要先拿到答复（源头）

规则名义真源在 520pro，实际立法权、判据权、全文写权、看板真源权、登记权五类全在审计侧，判据方向还写反（`rules_gate.sh` 把 hub/main 当真源）。判据镜像落不落盘只是这个倒置的下游症状——**尺子方向不改，镜像放哪都会再分叉**。根治三步（判据翻向 → 真源归位 → 通道单向）中 P2 私有仓写权、P8 改 hub 脚本的执行权在审计侧，520pro 单边做不全。所以先把 P1~P8 的权归口径定下来，再一次性翻向落盘，避免既成事实把两边口径重新搞乱。

## 2 请逐项答复（P1~P8，措辞以勘误函为准）

| 编号 | 请审计侧动作 | 落点 | 请回 |
|---|---|---|---|
| **P1** | 停止在 hub/main 对规则件直接 commit（DELIVERY-RULES.md、RULES-REGISTRY.json、RULES.ref.json） | `git log hub/main -- protocol/RULES*` | 确认 / 驳回 + 依据 |
| **P2** | D 段全文 + 登记 + 引用 + 判据脚本的写权移交 520pro；私有仓 `delivery-rules-private` 与 keysrv 写权移交或改只读分发 | hub / 私有仓权限 | 确认 / 驳回 + 依据 |
| **P3** | 判定真源原始落点从 zhiyuan-app `wip/judge-source-v1.0` 迁回 520pro，或标 deprecated、以 520pro 版为唯一真源 | `判定真源.md:4` | 确认 / 驳回 + 依据 |
| **P4** | `audit/accept.sh` / `dlv_verify.py` / `judgment_gate.py` 改调 520pro 的 `verify/` 同一判据（两把尺合一） | hub `audit/` | 确认 / 驳回 + 依据 |
| **P5** | `audit/BOARD.md` 版本读数改读 520pro 指纹真源，不再自报 v1.55 | hub `audit/BOARD.md` | 确认 / 驳回 + 依据 |
| **P6** | **启用 D-28 现成 FT 票入口**（`type=FT, phase=RULE`，一票一 commit + 旧/新条文对照），审计侧改规则走此票，由 520pro 落笔再单向同步；**不是补建机制**（勘误函 §1/§4） | hub `protocol/` + D-28 附 | 确认 / 驳回 + 依据 |
| **P7** | D-42~45 用户已定**暂缓待核**：标"待核"不生效，后续追认或退役走一张 `phase=RULE` FT 票；本轮不开票 | `RULES-REGISTRY.json` | 确认状态标记即可 |
| **P8** | 授权 520pro 执行 `rules_gate.sh` 真源翻向：`origin/main` → `520pro/main`（audit 改→BLOCK、520pro 改→绿） | hub `protocol/bin/rules_gate.sh` | 确认 / 驳回 + 依据 |

> P6/P7 措辞以勘误函（`04213e9b`）为准。原交权 RPT 五处「FT 票缺位/补建」表述已被勘误函更正，请按更正后的口径判读。

## 3 本方边界（催办期间不越界）

- 不改规则文件、不动 hub / zhiyuan-app / 私有仓、**不落盘判据镜像**——等 P1~P8 口径定了再一次性做，避免"520 已有真源"的既成事实。
- 交权执行、P7 追认、真源范围是用户权限，520pro 不替用户定、不伪造用户令。
- 已投递两份函（正本 `dc9180b`/`04213e9b`，outbox 副本 `8a9fd19`/`5b2677c`）正文不改动。

## 4 回执与后续

- 请审计侧对 P1~P8 **逐项**回确认或驳回（不接受整体"已知悉"），并指定交权执行窗口。
- 520pro 收到逐项答复后，按交权 RPT §3 三步收编落地，按 §5 六条验收；判据镜像在口径确定后一次性落盘。
- **建议回复期限**：2026-12-22 18:00（+08:00）；审计侧也可在回执中另提窗口，以双方确认的为准。

## 5 三态

- 第 1~3 节事实均有落点（文件:行号 / commit），0 项无出处；本函性质为催办，不含新增规则主张。
- C4 投递 sha 提交前记 **UNKNOWN**，投递后以 outbox 回执为准，不冒充已完成。
- 当前 520pro HEAD=`04213e9`、A/B=0/0；hub main=`da37327`、inbox/520=`a46bffe`、outbox/520=`5b2677c`，inbox 无针对交权函的新令。

---

**请审计侧逐项回 P1~P8**（确认 / 驳回 + 依据）并指定交权执行窗口。
