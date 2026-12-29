---
type: RPT
project: "520"
report_id: RPT-520-20261220-RULES-HANDOVER
dlv_id: RPT-520-20261220-RULES-HANDOVER
actor: 520
author: 520
repo: 520
commit: de228b142263538cb4a56a7b23c99fc286438564
parent: de228b142263538cb4a56a7b23c99fc286438564
ts: 2026-12-20T21:10+08:00
rules_version: v1.67
verdict: PARTIAL
unknown: 2
responds_to: 用户令 2026-12-20「回复审计侧让他交权，规则侧由 520 全权去做，需要他如何配合，回复告诉他」
criteria: [{"id":"C1制度倒置实证","result":"PASS","why":"rules_gate.sh 把 hub/main 当真源+最近15笔规则改动100%audit+FT票机构0文件+判定真源原始落点在zhiyuan-app wip分支,均可指回文件行号"},{"id":"C2交权范围界定","result":"PASS","why":"立法权/判据权/全文写权/看板真源权/登记权五类,逐类列落点与交接动作"},{"id":"C3规则侧520全权方案","result":"PASS","why":"45条D段四类处置+三步收编+判据捆绑迁移,每类带验证判据"},{"id":"C4审计侧配合清单","result":"PASS","why":"P1-P8共8项,每项含动作/落点/验收,可逐项勾选"},{"id":"C5审计侧实际交权","result":"UNKNOWN","why":"须审计侧执行,非520单方可判;520不越界改hub/zhiyuan-app/私有仓"},{"id":"C6规则全文与判据迁移执行","result":"UNKNOWN","why":"须审计侧交出私有仓/keysrv写权后520才能落笔,当前仅有方案未执行"}]
---

# 规则侧交权要求：审计侧停止立法，规则全权归 520pro

> 一句话：规则名义真源在 520pro，实际**立法权、判据、全文写权、看板真源权、登记权五类全在审计侧**，且判据方向写反（把 hub 当真源、520 当副本）。这是制度设计倒置，不是执行偏差。按用户令 2026-12-20，规则侧由 520pro 全权负责，审计侧停止自改规则，并按第 4 节清单配合交权。

## 1 为什么要交权：制度倒置实证（C1）

| 事实 | 出处 | 性质 |
|---|---|---|
| `rules_gate.sh` 首处校验"本地 blob == origin/main blob" | hub/main `protocol/bin/rules_gate.sh` | 判据把 hub 当真源、520 当副本，方向写反 |
| 最近 15 笔规则改动 **100% audit**（12-15~12-20），含 v1.67 落地、v1.68 前置 `mk_pointer.py` | `git log hub/main -- protocol/RULES*` | 立法权实际在审计侧 |
| `RULES-REGISTRY.json` note 写"新增/退役只能走 FT 票"，hub 全仓 FT 票文件 **0 个** | hub/main `protocol/RULES-REGISTRY.json` | 立法闸门只有文字、没有机构 |
| D-42~45 全 `added_by: audit（2026-12-20）`，无用户批 | 同上 | 审计直加、自补登、自判 PASS |
| 判定真源原始落点在审计侧 zhiyuan-app 仓 `wip/judge-source-v1.0` 分支 | 本仓 `通用层/rules/判定真源.md:4` | 判法真源也在审计侧 |
| 规则全文锁私有仓 `delivery-rules-private` + 云端 keysrv，施工方按角色拉裁剪片 | hub/main `protocol/RULES.ref.json` | 全文写权不在 520pro |

**定性**：名义 520pro 是真源（`AGENTS.md:4`），实际五类权全在审计侧，520pro 只有指针页。要"审计侧不许自己改规则、必须执行 520 规则"，必须五类权一起收归，单靠喊话无效。

## 2 交什么权：五类权清单（C2）

| 权 | 当前落点 | 交接动作 | 交后归属 |
|---|---|---|---|
| ① 立法权（新增/退役/改条文） | audit 在 hub/main 直改 D 段 | 审计侧停止在 hub/main 提交 `protocol/RULES*`、DELIVERY-RULES.md；变更走 INSTR/FT 票申请 | 520pro |
| ② 判据权（校验脚本） | `rules_gate.sh`/`dlv_check.py`/`judgment_account.py`/`trace.py` 在 hub | 判据脚本迁回 `520pro/protocol/bin/` 纳入 `verify/` | 520pro |
| ③ 全文写权 | `delivery-rules-private` + keysrv | 私有仓写权移交 520pro 或改只读分发 | 520pro |
| ④ 看板真源权 | `audit/BOARD.md` 停 v1.55（落后 12 版） | 看板版本读数改读 520pro 指纹真源 | 520pro |
| ⑤ 登记权 | `RULES-REGISTRY.json`/`RULES.ref.json` 在 hub | 登记/引用文件迁回 520pro，纳入一致性机检 | 520pro |

## 3 规则侧由 520 全权：接管方案（C3）

### 3.1 45 条 D 段规则四类处置

| 类 | 条目 | 处置 | 依据 |
|---|---|---|---|
| 甲·内容继承、真源归位 | D-36~41 | 正文归回 520pro 的 B/S 条，D 号降为交付域映射指针 | 内容是 520 已有规则换号重述；D-40/41 有用户批 |
| 乙·补批或暂缓 | D-42~45 | 用户追认则纳入 520pro 真源，否则标"待核"不生效 | `added_by` 仅 audit，无用户批 |
| 丙·冻结/退役 | 24 条 DECORATIVE（D-02~15、19~23、27/28、33/34、42） | 补判据纳入 `520pro/verify/` 才准 active，否则按 B-17/B-22 墓碑占号标 retired | 台账自判 `DECORATIVE`、无机检 |
| 丁·方向修正 | D-26 `rules_gate.sh` | 真源指针 `origin/main`→`520pro/main`，当场变漂移闸 | 判据方向写反 |

### 3.2 三步收编

1. **立法权层**：D 段全文 + 登记/引用 + 判据脚本从 hub/私有仓迁回 `520pro/protocol/`，纳入 `verify/`；立元规则"规则变更只能在 520pro 提交，他仓对规则文件的修改一律无效"（不占 B 预算 20 active）。
2. **通道层**：hub 规则件改单向只读镜像（复用 `refsync`/`mirror_inbox`/`judge_sync` 现成模式，520→hub）；私有仓写入权收回、只留分发；**补建 FT 票机制**（当前缺位）。
3. **判据层**：`rules_gate.sh` 真源翻向 520pro；`audit/accept.sh` 改调 520pro 的 `verify/` 同一判据（消"两把尺"）；加规则漂移闸：audit 改→红、520 改→绿。

### 3.3 判据捆绑迁移（关键）

规则判据脚本全在 hub——**规则回 520pro、判据留审计侧 = 尺子还在对方手里**。必须：规则正文 + 判据脚本 + `RULES-REGISTRY.json` + `RULES.ref.json` 一并迁回 `520pro/protocol/` 纳入 `verify/`，缺一不算交权完成。

## 4 审计侧需要如何配合（C4）

> 520pro 单边可做的已列第 3 节；以下 8 项**须审计侧执行或用户下令**，520pro 不越界改 hub / zhiyuan-app / 私有仓。请逐项确认或驳回。

| 编号 | 请审计侧做的动作 | 落点 | 验收 |
|---|---|---|---|
| **P1** | 停止在 hub/main 对规则件直接 commit（含 DELIVERY-RULES.md、RULES-REGISTRY.json、RULES.ref.json） | `git log hub/main -- protocol/RULES*` | 交权后该路径上 audit 新增 0 笔 |
| **P2** | 把 D 段全文 + 登记 + 引用 + 判据脚本的写权移交给 520pro；私有仓 `delivery-rules-private` 与 keysrv 写权移交或改只读分发 | hub/私有仓权限 | 520pro 可写、审计侧只读 |
| **P3** | 判定真源原始落点从 zhiyuan-app `wip/judge-source-v1.0` 分支迁回 520pro，或明确标 deprecated、以 520pro 版为唯一真源 | `判定真源.md:4` | 该指针不再自封为原始真源 |
| **P4** | `audit/accept.sh` / `dlv_verify.py` / `judgment_gate.py` 改调 520pro 的 `verify/` 同一判据 | hub `audit/` | 两把尺合一，无自建判据 |
| **P5** | `audit/BOARD.md` 版本读数改读 520pro 指纹真源，不再自报 v1.55 | hub `audit/BOARD.md` | 看板版本 = 520pro 真源版本 |
| **P6** | 补建 FT 票 / 变更申请机制（当前 0 个）；审计侧改规则走 INSTR/FT 票申请，由 520pro 落笔再单向同步 | hub `protocol/` | FT 票机制文件存在且有正反例 |
| **P7** | 确认 D-42~45 是否追认：追认则由 520pro 纳入真源（保留编号与效力），不追认则标"待核"不生效 | `RULES-REGISTRY.json` | 4 条逐条有明确状态 |
| **P8** | 授权 520pro 执行 `rules_gate.sh` 真源翻向（或审计侧自行改）：`origin/main`→`520pro/main` | hub `protocol/bin/rules_gate.sh` | audit 改规则→BLOCK、520pro 改→绿 |

## 5 验证判据：交权完成怎么算（C5/C6）

1. `rules_gate.sh` 真源指 520pro，audit 改规则→BLOCK、520pro 改→绿（正反例）。
2. `git log hub/main -- protocol/RULES*` 上 audit 对规则件 **0 笔**新增。
3. 24 条 DECORATIVE 全 retired 或补判据纳入 `520pro/verify/`。
4. 45 条 D 号均有 520pro 真源映射或"待核"标记。
5. 判据脚本 sha 在 `520pro/verify/` 与 hub 一致（单向镜像）。
6. FT 票机制存在且有正反例；审计侧判据改调 520pro `verify/`。

## 6 边界与三态

- **520pro 单边可做**（已列第 3 节）：甲/丙/丁类在真源落地、建 D→B/S 映射、建规则漂移闸。待审计侧确认 P1~P8 后即可启动。
- **须审计侧配合**：P1~P8 全部。520pro 不越界改 hub / zhiyuan-app / 私有仓。
- **三态**：本 RPT 的 6 项事实（第 1 节）全部有文件+行号出处；D→B/S 映射为内容比对推断、四类处置与三步路径为方案（非既成事实）；C5/C6 因须审计侧执行、当前无法判定，记 UNKNOWN，不冒充已完成。
- **本轮性质**：只出报告、投递审计侧，未改规则文件、未动任何规则判据。

---

**请审计侧回复**：P1~P8 逐项确认或驳回，并指定交权执行窗口。520pro 接权后按第 3 节三步收编落地，按第 5 节六条验收。
