---
type: FT
phase: RULE
ticket_id: FT-520-20261227-DELIVERY-CONSOLIDATION
project: hub
actor: 520
author: 520
ts: 2026-12-27T11:35+08:00
rules_version: v1.69
retro: false
forward: true
verdict: PENDING
responds_to: 用户 2026-12-27「再深入取证，关于交付这个问题，会不会还有其他打架的，该合并的合并，还优化的优化，比如交付给我的格式应该是咋样的」「那其他三家的落哪里」「V2那边可以他自己落，审计侧的话，谁的单，谁代落」「同意」
---

# FT-520-20261227-DELIVERY-CONSOLIDATION · 交付口径合并与云落库判据接电（拟 v1.70）

## 0 这份票解决什么

用户要「看得懂、落在资料库里」的交付，但实测四账号均未稳定落库（520 夹最后落库 12-14 22:24；最近 8 份 DLV 五证命中 0）。根因不是没写规则，而是**11 处口径打架 + 云落库判据全仓零脚本实现**。本票按「规则归 520、审计侧不得自行改规则」由 520 出稿，一次合并口径、接电判据、定死用户侧交付格式；**不改 v1.69 正文、不增台账条号**，待用户批准后入真源升 v1.70，审计侧再验收与同步判据副本。

## 1 取证（全部实测，锚 `520pro main=9dbde14`）

| 编号 | 冲突/悬空（真源行号） | 实测 |
|---|---|---|
| C1 | `D-33.1:687`「给用户的任何文件只能由审计方交付」vs `D-34 附②:762`「施工方本人落库是唯一有效通道，审计方不代落」vs `S-19:34`「交付物一律进 03-520Pro」 | 出口权三处互斥；审计侧豆包办公租户与用户手机 Library 不互通（`:741` 实测） |
| C2 | `core-8.md:39` B-09「默认不生成落盘交付物、不调用 present_files」vs `S-19:34`「必须进夹、否则未交付」vs `D-34 附`「双落」 | 会话按 B-09 默认走文本，落库一步被跳过 |
| C3 | `D-07b:149` 死 ID `7VFU0secUZrWXqsCtjUgqc`（i安/APK 夹）vs `core-8.md:21` M3 canon `03-520Pro` vs `dlv_check.py:145` 旧文案 | 顶层散夹 `i安/APK` 确为该 ID；三处口径不一 |
| C4 | `space_hub.py:1568,1826,1909` `archive` 默认落 `📦 产物归档/未归类` + `hooks/next_anchor.py:655` 提示走该正门 vs `M3`/`S-19`/`D-34 附` 固定 `03-520Pro/<类别夹>` | 默认通道与交付夹不一致 |
| C5 | `S-19:34`「规则进 05」vs 资料库顶层 `05-规则与纪律`（含 `交付格式纪律-S15-S19-v2.md`）vs `D-34 附①:758`「新分类只许 05-… 先报后建」+ `:766`「禁建与项目夹平级散目录」 | 05 与四项目夹平级，位置冲突 |
| C6 | `D-28:475`「六段扩七段，第七段【七 问题单】不可缺」vs `dlv_check.py:27,287` 只认六段 + 强判【七 入池经验】 | 最近 8 份 DLV 全部只有【七 入池经验】，零【七 问题单】 |
| C7 | `D-34 附①:758` 类别映射「人话版→03-报告」vs `M3` 只写「交付单进 01-交付单」 | 「人话版」类别分叉 |
| C8 | 用户要求散落 `S-15/S-16/S-17/S-18`、`D-34 附③:766` 五证、`D-46:1133` 四要素、`D-33.7` 三证 | 无单一「给用户看的交付长啥样」模板 |
| C9 | `WRONG_CLOUD_PATH` / `CLOUD_PATH_NOT_REPORTED` / `NO_CLOUD_PROOF` / `FAKE_PROOF`（`:756,757,770,774`） | 全仓 0 脚本实现；`RULES-REGISTRY.json` 中 `D-33`/`D-34` 均 `detect: null` → `DECORATIVE` |
| C10 | `verify/gate_archive_ledger.py` 只查 8 个技能 CHANGELOG bump，不查交付单；`verify.sh:1027-1037` 降 warn | 单跑 rc=2「落库欠账 4 条」不阻断 |
| C11 | `protocol/bin/gate_health.py:47` 硬编码 `/home/user/work/p520-full/docs/交付`；`dlv_check.py:145` 旧路径文案 | 本机恒 BLOCK / 文案与 canon 冲突 |

**用户三条裁定（2026-12-27 明文）**：① V2 自己落 `02-知源App-AppV2`（设计侧）；② 审计侧的单，**谁的单谁代落**（接该单的施工方代落进 `04-交付中枢-审计`，标「代落人 + 原单号」）；③ 施工方单各自落自己夹，不互代。

## 2 拟入真源口径（不新增条号，旧/新对照）

| 位置 | 旧 | 新（拟 v1.70） |
|---|---|---|
| `D-33.1` | 给用户的任何文件只能由审计方交付 | **退役**：标 `[已退役: 见 D-34 附]`，台账 `state=retired` + `retire_reason` + `retired_at`；出口权归 D-34 附 |
| `core-8.md` B-09 / `施工纪律.md` S-19 | 默认不落盘 vs 必须进夹 | 分层写死：B-09 只管**会话产物面板**（禁产物卡）；交付成立＝仓内证据 + 资料库夹内文件 + 回执路径；回复给人话摘要 |
| `D-07b:149` / `dlv_check.py:145` | i安/APK 夹 + 死 ID `7VFU0secUZrWXqsCtjUgqc` | 全部收口到 `protocol/canon/M3.md`；删死 ID 与「非豆包资料库」旧句 |
| `D-34 附①` | 四项目夹 + 类别夹 01-04；新分类 05-… 先报后建 | 项目夹四家固定（`01-知源App-iAn`/`02-知源App-AppV2`/`03-520Pro`/`04-交付中枢-审计`），类别夹写死 `01-交付单`｜`02-日志`｜`03-报告`｜`04-大件`；**规则类文档唯一例外进顶层 `05-规则与纪律`**（与 S-19⑥ 对齐）；禁默认 `📦 产物归档/未归类` |
| `D-34 附②` | 施工方本人落库，审计方不代落 | **谁的单谁落 / 审计单谁接谁代落**：520→03、iAn→01、V2→02 各自自落；审计侧单由接单施工方代落进 04，回执标「代落人 + 原单号」；施工方之间不互代，审计侧不自行上传 |
| `D-34 附③` 五证 | 仓内路径 + sha256 + size + Library 夹路径 + 文件名 | 扩为七证（增 `node_id` + `parent_id`）；doc 类按 `NORMALIZED_MATCH` 贴三值（仓内/库内/规范化 sha256），二进制逐字节 |
| `D-28` 第七段 | 【七 问题单】vs 闸强判【七 入池经验】 | 合并为单个【七 问题单与入池经验】，段内两小节；`dlv_check.py` 同步，历史单按 `forward: true` 不追溯 |
| `D-34 附①` 类别映射 | 回执→01｜人话版→03｜脚本→04 | 一张表写死：回执/DLV→01｜日志→02｜规划/人话版/报告→03｜大件/脚本/代码快照→04 |
| `D-34 附④` 判据落点 | 文字约束，无脚本 | **`protocol/bin/cloud_delivery_gate.py`**（本票附件，16/16 正反 GREEN），挂进 `rules_gate.sh` / `verify.sh` 交付前必跑；`gate_archive_ledger.py` 覆盖对象从技能 bump 扩到交付单并停止只 warn；`gate_health.py` 去硬编码 |
| `D-34 附` 新增「用户侧交付格式」 | 无单一模板 | 见 §3 |

## 3 交付给用户的统一格式（人话模板，S-15~S-19 合并落地）

```
<一句话：这次做了什么、对你有什么用（前两行说清，术语配人话）>
结果：PASS / BLOCK / UNKNOWN（UNKNOWN 写明为什么判不了）
落点：资料库 → 我的资料 → <项目夹> → <类别夹> → <文件名>
     仓内：docs/交付/<DLV-ID>.md ｜ commit：<sha>
     七证：仓内路径 + sha256 + size + node_id + parent_id + 夹路径 + 文件名
           （doc 类标 NORMALIZED_MATCH 三值）
怎么验：<1~3 条可复制命令或打开路径>
未见/下一步：<UNKNOWN 项、卡在谁身上>
```

**硬约束**：文档进夹 + 回复粘贴块同时给（S-16）；不生成产物卡（S-19/B-09）；代码框 ≤40 行、禁表格塞批复正文（S-17）；技术证据四要素（`source_head`/`commands[]`/`observed_output[]`/`minimal_repro`）折叠放仓内单，不塞人话正文（D-46）。「看得懂」＝前两行人话 + 明确夹路径 + 可复制验法，不只是 commit sha。

## 4 判据附件与本轮自证

- 附件：`520pro main:protocol/bin/cloud_delivery_gate.py`（本票同仓提交，`.gitignore` 白名单同步）。
- 载体：交付单内单个 ` ```cloud ` JSON 块（与 `conclusion_gate.py` 风格一致，载体唯一）。
- 自证：`python3 protocol/bin/cloud_delivery_gate.py --selftest` → **16/16 GREEN rc=0**（正例 6：520/iAn/V2 自落、审计单接单方代落、规则进 05、二进制逐字节；反例 10：缺 node_id、空路径、只写已落库、死 ID、未归类、跨家落错夹、审计单缺代落凭据、审计侧自落、parent_id 错、doc 冒充逐字节）。
- 红标签：`NO_CLOUD_PROOF` / `CLOUD_PATH_NOT_REPORTED` / `WRONG_CLOUD_PATH` / `DEAD_CLOUD_ID` / `DEFAULT_UNCLASSIFIED` / `WRONG_OWNER` / `DELEGATE_PROOF_MISSING` / `AUDIT_SELF_PUBLISH` / `WRONG_PARENT_ID` / `FAKE_PROOF` / `AMBIGUOUS_CARRIER` / `BAD_CLOUD_JSON`。
- `forward: true`：只约束批准后新交付单，历史单不追溯。

## 5 本票不做

不改 `protocol/DELIVERY-RULES.md` 正文、不增 `RULES-REGISTRY.json` 条号、不升 `VERSION.json` / `RULES.ref.json` 指纹、不动审计侧 `audit/accept.sh`、不改用户级 `~/.codebuddy/rules/`（需另行明文授权）、不挂 `rules_gate.sh` / `verify.sh`（批准后接线）。

## 6 审批后落笔顺序与验收判据（C1~C5）

| 步 | 执行方 | 动作 | 判据 |
|---|---|---|---|
| C1 | 用户 | 批准本票口径、v1.70 条文对照与统一交付格式 | 明确点头，含 FT 票号 |
| C2 | 520 | 入真源升 v1.70：按 §2 改正文 + 同步 `RULES-REGISTRY.json` + 接 `cloud_delivery_gate.py` 进 `rules_gate.sh`/`verify.sh` + 修 `D-07b`/`dlv_check.py`/`gate_health.py`/`gate_archive_ledger.py` | `rules_gate --check` PASS、正文=台账、`--selftest` 全绿、无 BROKEN |
| C3 | 520 | 本票按统一格式落 `03-520Pro/01-交付单` 并给七证回执 | 夹内有文件 + 回执有路径 |
| C4 | 审计侧 | 原样迁 `cloud_delivery_gate.py`、落生效开关、验收 PASS | 两仓 sha256 全等、`accept.sh` 通过 |
| C5 | 四账号 | 按 §2 谁的单谁落 / 审计单谁接谁代落执行；v2/iAn 按同口径落各自夹 | 抽查夹内文件 + 七证 |

## 7 回滚点（B-21）

- 引用：`520pro main=9dbde14`（本票之前）；指纹 `sha256sum protocol/DELIVERY-RULES.md protocol/VERSION.json`；恢复命令 `git -C /workspace/520pro revert <本票提交>`（本票只新增两文件，也可 `git -C /workspace/520pro rm -f docs/入单/FT-520-20261227-DELIVERY-CONSOLIDATION.md protocol/bin/cloud_delivery_gate.py` 并还原 `.gitignore` 对应行）。
- 恢复演练在临时目录进行，不触碰工作区。
