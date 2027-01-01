# 交接摘要（handoff_latest）

> **用途**：换模型 / 新会话 / 换设备接手时，**先读这三项再动手**（core-8 `B-07`）。施工令只读本仓 `docs/入单/`，不再 fetch 或 show 外部 `delivery-hub`；外部 clone 不是开工硬依赖。
> **纪律**：三项缺一 = 交接不完整；本文件由**当前主线负责人**在每次阶段收尾时更新，不写历史流水账。
> **机检**：`verify/tests/test_handoff.py` 查三项齐全 + 版本号与 `VERSION` 一致（过期即红）+ 第 4 段账目三齐（B-14）+ **三通道接手条款在位**（core-8 / 薄壳 / 手机指令各有一句"先读本文件"的动作）。

## 1. 当前主线（三句：现状 / 下一步 / 卡点）

**现状**（快照 2027-01-01；身份 env_id=520pro-main，据 ENV_ID.json；机检三元组 `fails=2/unknowns=2/verdict=FAIL env=520pro-main snap=2027-01-01T10:03:52+08:00 host=e7735c4fc8f8`，本机真值跨机不可比 CI-023）：VERSION=0.8.92-dev（release=false），规则真源 **v1.72**（147136B / sha256:`f0097df278e5` / sha1:`2fd82e88`）；HEAD=origin/main=`6165288`、A=0 B=0（开工已 stash→rebase 追平 B=5）；在办 `INSTR-520-20270101-HANDOVER-AUDIT`（回传口取证与补齐）。四版落点（均只加不删、既有正文一字不动）：

- **v1.69**（2026-12-26 用户批）：D-46「结论取证四要素」——`protocol/DELIVERY-RULES.md:1176`，落闸 `protocol/bin/conclusion_gate.py`（16/16 正反例 GREEN）；派单 `FT-520-20261226-D46-CONCLUSION-FOUR`、批件 `NOTICE-520-20261226-D46-APPROVED`。
- **v1.70**（2026-12-27 用户批）：D-47「覆盖率闸」——`DELIVERY-RULES.md:1201`，`coverage = 有判据模块数 / declared 模块数`，<100% BLOCK、下降即拒，落 `dlv_check`；与判据健康严格分离（D-47.7）。
- **v1.71**（2026-12-29 用户批）：D-26 附八「规则落后态与闸坏态分流」——`DELIVERY-RULES.md:412` + `protocol/bin/rules_fresh.sh`（0 FRESH / 1 BEHIND / 2 CANNOT，不折叠三态）；D-26 附九「指纹书写口径」——`DELIVERY-RULES.md:436` + `verify/bare_fingerprint_check.py`（指纹必带算法前缀、裸 8 位无效、历史单零改动）；交付单 `DLV-520-20261229-RULECLOSE-D-指纹口径`。
- **v1.72**（2026-12-30 用户批）：D-26 附十「版本标识即内容身份」——`DELIVERY-RULES.md:446`（`full_*` 是内容指纹、`semver` 是内容身份，不得互替）；`VERSION.json` 由 `rules_gate.sh --write` 写、`RULES.ref.json` 由 `sync_ref.py --write` 刷四字段，双闸全绿；交付单 `DLV-520-20261230-RULESEMVER`（S-1~S-7 全 PASS）。本轮另补 `sync_ref.py` 指针页仓裸 `--write` 护栏（`is_pointer_page` 四道判据，rc=4）与 `verify/tests/test_sync_ref_pointer_guard.py`（10✓/0✗）。

**下一步**：按 `INSTR-520-20270101-HANDOVER-AUDIT`（P0，ddl 2027-01-03 18:00）做回传口取证与补齐——Q1~Q3 三问必答、补推 `DLV-520-20261229-T5HARD-R1.md`、覆盖三份旧版、机检落点 `verify/outbox_delivery_check.py`、冒烟 yaml，出 `DLV-520-20270101-HANDOVER-AUDIT.md` 并回传 `outbox/520`。

**卡点**：无在办卡点；本机 `verify.sh --summary-json` 真值 fails=2/unknowns=2（存量红：`技能契约 6 项失败`、`test_env_anchor`；交接摘要自身两项为摘要自指、由摘要刷新解除），三元组由 `verify/gen_handoff_triplet.py` 生成、禁手写洗绿；`outbox/520` 历史缺口按本单 HB-1/HB-2 补齐。

> 历史流水（095~128、P8、v1.60~v1.68 等原 §1 现状快照）见本文件末「§5 历史流水」，保留不删、不作现行口径。

## 2. 版本与位置

- 仓库根：当前 clone 目录（用 `pwd -P` 确认，不在本文件写死绝对路径）
- 施工令入口：本仓 `docs/入单/`（随仓检出；开工不得改为 fetch 外部 hub）
- 版本：0.8.92-dev
- 远端：核对口径是 `git rev-parse HEAD` 与 `gh api repos/tvbox342078879/520pro/commits/main --jq .sha` **两值相等**——本文件不写死 sha，因为任何一次收尾提交都会让写死值过期（写方法不过期）；`ls-remote` 常因网络抖动超时，超时记「无法判定」不算通过
- 推送一律走 `~/.codebuddy/push.sh`（推闸 v2 唯一正门；hooks/git_push_safe.sh 与 push-safe 薄壳均为转调），不裸 push；**开工入口唯一是仓根 `AGENTS.md`**
- 当前主线自检口径：`bash verify.sh --summary-json` 落真值到 `.git/verify_summary.json`，再 `python3 verify/gen_handoff_triplet.py` **生成** `fails=X/unknowns=Y/verdict=Z env=<ENV_ID> snap=<快照ts> host=<机器>` 贴进 §1 现状（INSTR-125 C4 机检生成 + NOTICE-125-RETURN P1 环境指纹，禁手写、跨机不可比 CI-023；生成器正反例 `verify/tests/test_triplet_generator.py` 10✓含指纹三向）；`python3 verify/skill_contract_check.py --require-mirror` 应无 ✗（体积项允许 ⚠）

## 3. 习惯快照指针（只指，不抄）

| 习惯 | 真源 |
|---|---|
| 二十二条通用铁律 + 七条元规则 | `通用层/rules/core-8.md`（B-01…B-22 / M1–M7；B-17 退役墓碑占号） |
| 判定真源（怎么判） | `通用层/rules/判定真源.md`（v1.0，与 core-8 同目录加载；§0 四问 / §1 三层 / §2 闸 / §3 钩子 / §4 三态） |
| 规则↔验证器映射（哪条怎么查） | `verify/rule_map.json` |
| 台账四律判据（状态/指纹/幂等/退出码） | `verify/ledger_laws.py` + `verify/tests/test_ledger_laws.py` |
| 手机指令云端副本（nodeId/sha/条数） | `docs/手机指令云端副本.json`；写它的是 `sync_phone_directive.py`，判它的是 `verify.sh` |
| 旧生态规则去向（193 条） | `docs/规则迁移映射_193条.md` |
| 通病病历（反复犯的错） | `docs/通病台账.md`（与 `docs/遗留登记.md` 分工：病历 vs 待办） |
| 技能契约（版本四处对账 / 描述五组 / 样本 / 体积） | `verify/skill_contracts.json` |
| 施工纪律 S-01…S-19（S-01…S-12 + S-15…S-19；S-13/S-14 审计侧占号无条文；新增自包含/双形态/代码框≤40行/术语带人话/S-19 产物区禁落令 520 版） | `通用层/rules/施工纪律.md`（用户级真源，S 段自登记；17 条；手机硬轨对账 `verify/build_rail_check.py`） |

> 不要在本文件里复制条文全文——抄一份就多一个会腐烂的副本（M2）。

## 4. 待办账目（三齐）

**级别**：`P0` 主线推进（**全表至多 1 条**，超了就是主次不分，`test_handoff.py` 直接红）；`P1` 有 due 且会阻断功能；`P2` 杂务/习惯，不阻断。`Next:` 必须对应那条 P0。

| 级别 | 事项 | owner | next | due |
|---|---|---|---|---|
| P0 | **无我方在办：P8 已收口**（审计 FT-20261224-01 / hub `076bd9c` 已执行 C4 hub 锚定翻向、S4 独立验收通过；我侧按票 §5 纠正 `pointer_*` 错填、加固空 blob 假红误报，收口报告 `RPT-520-20261224-RULES-P8-CLOSE` 已出；**FT-20261224-03（用户批）已落地 v1.68**：520pro 远端 8297ffe/015fc2a/19af313、hub 603234c/726d782，规则分发退役 keysrv 改 git 唯一通道、许可留云端，本仓已 rebase 对齐 A/B=0/0 并同步 `RULES.ref.json` note 与 `RULES-REGISTRY.json` 三处（与 hub 语义全等），`rules_gate --check` PASS mode=full / `rules_audit` 45=45；余 V6 三家副本由审计另单，不属我方）；**历史基线（无在办状态时）**：2026-12-20 19:42 对账 hub 三分支真值：origin/main=782d67c 与本地 HEAD 相等；hub/main=4e1b4eb 较本地多两笔巡查勘误、hub/inbox/520=8c6dd95 多一笔 RULES-167-R1 勘误、hub/outbox/520=0b1d2b7 与本地相等，均已取回）。历史单全 PASS：110/111/112、126 整单、125（复判 PASS / CI-005 RESOLVED）、**127 单头标仓与 129 三笔账均审计 PASS**——127 C1 走 B 路（repo 由 `gen_handoff_triplet.py` 出单自动注入 + `test_gen_doc_repo.py` 10 项机检，我侧无独立模板），`NOTICE-520-20261220-127-PASS`；129 三笔账（D-41 两档 `KNOWN_ISSUES.md` 9 条六字段 + `HANDOVER.md` 八节、DLV-127 commit 锚 `03dce1a`、回滚点远端 tag），`NOTICE-520-20261220-129-PASS`（一条取证瑕疵留痕不阻断：贴 `ls-remote` 占位符未贴原始输出，审计要求下批起远端取证贴原始行；`rollback_ref` 全类型查询判据下批定）。**规则 v1.67 已拉版对齐**（`NOTICE-...-RULES-167`，INFO 非派单）：全文从 hub/main `protocol/DELIVERY-RULES.md` 取，自查三件过（rules_version=v1.67 / sha256=25f2269e8f33 / 45 条唯一 D- 编号 / 128813 bytes，与 `RULES.ref.json` 全字段吻合），全文留 `/tmp/rules-part.md` 不进仓（通知明不用回执、下张交付单单头写 `rules_version: v1.67` 即对齐证明；仓内保持 v1.60 指针页——全文进仓会带入 6 个审计侧跨仓引用断链污染本仓机检，基线对比实证新增 0 条已恢复）。**R1 勘误已核**（`NOTICE-520-20261220-RULES-167-R1`，19:42 取回）：审计自认原单把副本版本写错（v1.66 → 实为 v1.60 指针页 5015B，落后 5 版非 1 版），本条 INFO 非派单、不回执；D-41 双档 129 A 笔已交审计判过，无需补；四件自查全文模式 ①v1.67 ②128813B ③25f2269e8f33 全过，④`grep -c '^## D-'`=12≠45 系通知检查命令与全文排版不符（标题层级 `##`/`###` 混用），按唯一 D 编号=45 实质验过——按 R1「任一不符报回来、别自己改」如实落账，不改规则正文、不改判据；本机指针页 sha256=d993201c=官方 `pointer_sha256`，本就是官方 v1.67 配套指针页，无需 `--sync-ptr`；正门 `protocol/bin/pull_rules.sh` 本机仍缺（历史 v1.54c 移出防全文泄漏），按通知「或等价入口」从 hub/main 取全文自查。**RULES-167 收口（2026-12-20 20:07，`NOTICE-...-RULES-167-RECAP` 为唯一有效单）**：RECAP 作废原单+R1（原单版本错、R1 指向不存在的 `pull_rules.sh`），R2 有效；两个动作均 INFO 非派单、不需回执、不阻断在途。①**换 v1.67 指针页已做**：从 hub/main 取 `RULES-POINTER-v1.67.md`（=inbox 投递页，两来源 sha 同为 `63e02235989b`）覆盖 `protocol/DELIVERY-RULES.md`，四项自查全过（sha256=63e0223…/4835B/rules_version=v1.67/目录 37 条>老页 24 条）；换页前后跨机不可比，本机自比 fails=7→5、四红项测试脚本均不引用规则文档（grep=0）、`precommit_baseline --check` 基线 12 新增 0 rc=0、无跨仓断链新增；回滚点 `rollback/DELIVERY-RULES.v1.60.bak`（sha256=d993201c）可 `cp` 还原。此前 handoff 记「本机 v1.60 页=官方 v1.67 配套指针页、无需换」系 R1 口径，被 RECAP 撤回，本轮已纠正。②**身份钩子未装**：`INSTALL-agent-identity.sh` 与本仓四字段 `commit-msg` 冲突（安装器 rc=5 不覆盖），通知明示可选不阻断；dry-run 另报源路径 `//hooks/commit-msg` 不存在（`$HUB` 未解析），不装、不动本仓核心闸。**hub 三分支新锚点**：main=528dcdf、inbox/520=9ae7482、outbox/520=0b1d2b7（本轮已 fetch）。全文仍留 `/tmp/rules-part.md` 不进仓 | 我 | 等审计新派单；下张交付单单头写 `rules_version: v1.68`；128-C0 两缺陷修复随下批提交；archive 两条真欠通道未开、不开专单；test_rule_wire 挂账不阻断；身份钩子若审计坚持再谈合并方案 | **规则交权 RPT 已出（2026-12-20 21:10，`RPT-520-20261220-RULES-HANDOVER.md`，正本 docs/交付/ + 副本 hub/outbox/520）**：按用户令要求审计侧停止自改规则、规则全权归 520pro，列五类权（立法/判据/全文写权/看板真源/登记）+45条D段四类处置（甲D36~41归位/乙D42~45补批/丙24条DECORATIVE退役/丁D26翻闸）+审计侧配合 P1~P8；报告类 RPT 不走 dlv_check 七段（两份历史 RPT 先例均未过该闸但审计 PASS），criteria 六项 C1~C4 PASS/C5~C6 UNKNOWN（须审计侧执行、非520单方可判）；待审计逐项回 P1~P8 + 交权窗口 | 2026-12-20 21:32 出勘误函 RPT-520-20261220-RULES-HANDOVER-ERRATA(纠正原RPT五处FT票缺位错述:机制现成D-28附v1.38从未启用,全仓phase=RULE命中0;P6改启用现成入口非补建;核伪审计侧两条断言均半对;P7用户已定暂缓待核本轮不开票;不改五类权主张/P1~P8其余项);未改规则/未开票/未越界 | **催办函已出（2026-12-20 22:45，`RPT-520-20261220-RULES-HANDOVER-REMINDER.md`，正本 docs/交付/ + 副本 hub/outbox/520）**：按用户令 2026-12-20「按 A 来，先催审计侧回 P1~P8」催逐项答复；P1~P8 措辞以勘误函为准（P6=启用现成 D-28、P7=暂缓待核），不照抄旧版；不改规则/不动 hub/私有仓/不落盘判据镜像；建议回复期限 2026-12-22 18:00；criteria C1~C3 PASS/C4投递 UNKNOWN | 等审计侧逐项回 P1~P8 + 交权窗口；收到后按交权 RPT §3 三步收编、判据镜像一次性落盘 |
| ~~P0（已完成）~~ | 099 / 101R / 102 三单已交付：099 COND-PASS（`fac2e7f`）、101R PASS（`b79a576`）、102 PASS（`6252710`） | 我 | 已收口，见本文件历史 P0 段 | ✅ 2026-12-15 |
| ~~P0（已完成 2026-12-12）~~ | 096 exp-cover 不适用 + 镜像验戳自证 + 入口声明：提交 e5ab164/90f9ef3/8e17879，fresh clone install rc=0、镜像反例 rc=3、sync 戳==HEAD，已推 `main=bb9df6c`，DLV 归档 node `whCiCc9qFqwaquVPFA7bKX` | 我 | 已收口，交审计复核 | ✅ 2026-12-12 |
| ~~P0（已完成 2026-12-12）~~ | 095 溯源三件（8 卡 / 六字段草案 / 72 文件清单）：已推 main=0b530ae、A/B=0/0、DLV 归档 node A8xjuHvrIyCOowq7t476Pg | 我 | 交审计复核 095 + D-24 四条报审请求待裁决 | 2026-12-15 12:00 |
| ~~P0（已完成 2026-12-12）~~ | 090/092/089 六项（治理件入仓 / 令龄双接 / 推闸加固 / 稀疏清单 / quotepath / 收令口）：已推 main=d96ad3d，DLV-092 归档 node g3GUmMpKYPnJvxfnw7kwiD | 我 | 已收口 | ✅ 2026-12-12 |
| P1 | INSTR-085~088 审计整改：085 已完成并推送；086 worker 观察缺日志/账本；087/088 缺 718 仓 | 我 | 向审计取得四张令正文、718 仓路径与 worker 运行账本后补证 | 2026-12-13 12:00 |
| P1 | 全生态统一入口/唯一真源收敛：审计已判 BLOCK，见 DLV-520-20261212-086 | 我 | 等审计拍板收敛顺序后，先消除开工令双入口，再版本化推闸、修稀疏清单与进度 schema | 审计侧拍板后 |
| ~~P0（已完成）~~ | 经验闭环 v3 全局化（用户 2026-11-18「从学习资料延伸到全局」+ 五条遗漏表 + 「纳入」防过期闸）；机制已装用户级、数据/判据仍锁 520pro、硬闸软提示靠自觉；步骤 0 实测判定「不共享」；步骤 1 误报治理四机制已实现（27→40 判据）；步骤 2 能力封 skill+触发词已实现并装用户级（ad-audit/push-safe，test_skill_entry 6/0，契约 114✓/0✗）；步骤 3 真源搬家已实现并装用户级（用户级优先读写、去 last_repo、46 判据）；步骤 4 硬闸接电已实现并装用户级（落点完备性闸 gate_target/audit_landings 去 guard_rules 前置门槛修病15+G7/G8 补落点、B-19 硬条款非自报、rule_map/T4/T7/impl-reconcile/手机硬轨全同步，test_guard_cmd 102/0，verify 0✗）；步骤 5 闭环判据已实现（修发记账真源分叉 15/16→写侧用户级优先与读侧同真源 test_guard_cmd 106/0；新建 exp_closure.py seal/plateau 停增三态——count+events 双读交叉、重复封盘拒重置、倒退/损坏折叠 unknown；verify.sh 接电；exp_closure selftest 10/0 + test_exp_closure 10/0；T4/T7 7✓、gate_scan 0红）；步骤 6 已完成（登记项全绿无需补、install.sh --user-skill 自检 rc=0、全量 verify 全部通过、工作区干净）；新增「达标可晋升入口+同步」已完成（gate_experience --list 读用户级真源病15=17、复用药门槛3、产仿手机指令可复制粘贴区含晋升命令，修 _live_rec 分叉；test_promote_list 13/0 含端到端粘贴命令真跑生成候选；verify 接电 0✗） | 我 | 无（经验闭环 v3 六步 + 达标入口 + P2 waived 欠账清零均收口 2026-11-21） | 六步全收口 + 达标入口可同步 + 防过期闸在位 + 同一 symptom 复发计数停增判据在位 + verify 0✗ + install 自检 0✗ + 远端 main=HEAD |
| ~~P0（已完成）~~ | 熔铸司 W8-B1：元技能三件套按拍板分流，照搬=空架子实证后改吸收原则到换机司/foundry SKILL.md + 撤销过度 bump + W8-A 派生 F02 waive；已推送 `d6262dd` | 我 | 已收口，见上方 W8-B1 段与远端确认 | 已完成 |
| ~~P0（已完成）~~ | 熔铸司 W8-B2 晋升环：promote() 从复发病号生成带真实教训技能骨架 + 正反向 selftest + 真病15 独立机检绿；踩坑根因五缺陷已查清；已推送 `68f6aea`，远端 main = HEAD | 我 | 已收口，见上方 W8-B2 段与远端确认 | ✅ 2026-11-16 远端确认 |
| ~~P0（已完成）~~ | 换机司 machine-bootstrap 环境体检正门 `通用层/skills/machine-bootstrap/scripts/check-env.sh`：三态链路审计 + 技能安装边界 + 版本对账；`--selftest` 7/7 绿、契约 97✓/0✗；已推送 `f97af98`，远端 main = HEAD | 我 | 已收口，见上方 W8-B1 段与远端确认 | ✅ 2026-11-16 远端确认 |
| ~~P0（已完成）~~ | 熔铸司 W8-A：REA 24 工具名册 + 65 外部工具 token 弱明细落库 + rea_ok/tokens_ok 判据 + cap 检索 | 我 | **已闭环**：`c1fd64d` 推送完成，远端 main = HEAD = `c1fd64d`，AHEAD/BEHIND 0/0，verify 0✗/0⚠，`cap rea`/`cap tokens` 回读绿；派生 D-c1fd64d-F02 显式 waive 至 2027-02-04 | ✅ 2026-11-16 远端确认 |
| ~~P0（已完成）~~ | 熔铸司 W7 阶段B 收口：63 域 349 正文从本机 APK 解仓落库 + body_ok 逐条对账 + ghost-port 防线 + 两类机检模式级修复 + commit-msg 中文路径修复 | 我 | **已闭环**：`7b1769d` 主体 + `7fcc8fc` 欠账豁免推送，远端 main = HEAD = `7fcc8fc`，AHEAD/BEHIND 0/0，工作区干净，verify 0✗/0⚠，`foundry.py cap apk-reverse` 回读 13 正文在册 + sha，body_ok selftest 全绿 | ✅ 2026-11-16 远端确认 + 交付报告 |
| P2 | 重采链路批量跑（123 个存活仓库）**挂起**：熔铸司施工期间不并行，原 P0 未收敛不删除 | 我 | W5 收口后由用户决定是否恢复：先跑 10 仓质量复核通过再放全量，成品库留入库回执 | W5 收口后用户重新批准批量 |
| P2 | 云端收件箱 2 个测试库待删 | 用户 | 在资料库 App 内手动点删 | 用户确认删除即完 |
| ~~P2（已清零 2026-11-21）~~ | 26 条内容流旧账 + 内容流欠账真补（原 waived 至 2026-12-31，共 56 条）已全部真补核销：经 `--reopen` 正门解除豁免 → space-hub archive 真补落库 → scan 机器核销，终态 open 0 / closed 177 / waived 0 | 我 | **已闭环**，见本文件 P2 清零段与 `archive_ledger.json` 回执；`delivery_probe --list` 三态归零 | ✅ 2026-11-21 |
| P2 | 手机端硬轨：App 无指令入口（2.8.0/2.9.1 两版实测）→ 每次新会话首条粘贴（14 条正文/13 条对应 B 编号；云端 doc v9） | 用户 | 每个新会话开始时，资料库打开「手机指令粘贴区（复制即用）」→ 从第 2 行起全选复制 → 作为该会话**第一条消息**发出，然后再提需求 | 已形成习惯（连续 2 个新会话都先粘贴）即算完 |
| P2 | GitHub 账号双因子 | 用户 | 在账号安全设置里开启 2FA | 2026-12-08 前 |
| ~~P2（已闭环 2026-11-21）~~ | 内容流欠账真补：`D-d054c8d-F04`／`D-78d068c-F04`（历史/W2 演进说明）＋`D-13ea480-F02/F06`（第13例方法论与复盘判例）等共 56 条 waived 已全部经 `--reopen`→真补落库→scan 核销 | 我 | **已闭环**，并入上方 P2 清零段，`archive_ledger.json` 回执在册、`delivery_probe --list` 归零 | ✅ 2026-11-21 |

## 5. 历史流水（原 §1 现状快照，截至 v1.68；保留不删，不作现行口径）

**现状**（快照 2026-12-27；身份 env_id=520pro-main，据 ENV_ID.json；机检三元组 `fails=2/unknowns=2/verdict=FAIL env=520pro-main snap=2026-12-29T00:01:43+08:00 host=fb5135e37e21`，本机真值跨机不可比 CI-023）：VERSION=0.8.92-dev（release=false）；**P8 前置 C1~C3 已交付**（审计 `NOTICE-520-20261224-RULES-P8-GRANT` / hub `0a3ee0d`）：commit `e935340` 已推远端 main，五件判据+三依赖+全文 v1.67+自身锚定入库，S2 `rules_gate --check` PASS mode=full 四处一致、两反例 rc=5、T3 断链 0、secret_scan --strict rc=0、rules_audit --consistency 45=45、dlv_check 真单 PASS；完成报告 `RPT-520-20261224-RULES-P8-PREREQ-DONE`（正本 `018ba72` / outbox `4ce8213`）已投并通过审计 S4 独立验收；审计 FT-20261224-01（hub `076bd9c`）已执行 C4 hub 锚定翻向、`verdict: PASS`、V1~V5 全过；本轮按票 §5 纠正 `pointer_*` 错填并加固空 blob 假红误报，收口报告 `RPT-520-20261224-RULES-P8-CLOSE`；**FT-20261224-03 已批落地 v1.68**（规则分发退役 keysrv、git 唯一通道；520pro 远端 8297ffe/015fc2a/19af313，hub 603234c/726d782；本仓已 rebase 对齐 A/B=0/0，登记件 `RULES.ref.json` note 与 `RULES-REGISTRY.json` 三处同步 hub）；V6 三家副本由审计另单；110/111/112 已交付（见文末 12-17 段）：110 两闸口径统一（push 自检改走 `verify/selfcheck_push.sh`，与 `hooks/pre-commit` ④ 调**同一个** `precommit_baseline.py --check`，两条命令 rc 同为 0、红项同为 12 条存量）、不推即欠账机检（`verify/unpushed_delivery_check.py`）；111 回传口 `inbox/520`→`outbox/520`、`actor_map.json` 副本收敛 2 处、`dlv_whoami.py` 进仓（审计侧判 PASS，见 DLV-520-20261217-111）；112 回传口路由机检入 `copy_consistency_check.py`。三单已推 `main=2fc15a68`、A/B=0/0、C2 复跑 rc=0。全量机检 **fails=2/unknowns=2/verdict=FAIL env=520pro-main snap=2026-12-29T00:01:43+08:00 host=fb5135e37e21**（真值由 `python3 verify/gen_handoff_triplet.py` 从 `.git/verify_summary.json` **生成并自动附三个环境指纹**，禁手写；本值为**本机真值，跨机不可比**（CI-023），换机须重跑 `bash verify.sh --summary-json`；红项详见本机 `.git/verify_summary.json` 的 `fail_items`，摘要不列具体红项名）。**125 三元组差异**：原 `fails=5/unknowns=2/verdict=FAIL` → 现 `fails=2/unknowns=2/verdict=FAIL`；5 条存量逐条实测定性 = 2 条环境假红 + 2 条已绿 + 1 条欠账（非红），详见本机 `/tmp/c125_evidence/` 与 `.git/verify_summary.json`；差异根因=前值是跨环境手写旧值（审计侧实测 1 红、本机 2 红），125 后改机检生成、账物对齐。**审计复判 PASS（`NOTICE-520-20261220-125-PASS`，hub main `e2de523a`）：七项返工审计机逐条重跑全过，125 P1 返工 PASS（逾期 1h57m、记录保留）、CI-005 RESOLVED；交付 `83094dd`、回执 `outbox/520=df0733a`。PASS 令 §2 点名两遗留缺陷（本批已修、归 128-C0 同批）：①`test_handoff_gate.py` ② 的 snap 改固定新鲜值、与真源快照年龄解耦（审计机旧快照超 24h 时②自红的定时炸弹已拆）；②`verify.sh` 里 test_handoff_gate 跑在快照落盘前致首跑自指红——因①的解耦，首跑即收敛（实测首跑/重跑均 fails=2/unknowns=2、无 test_handoff_gate 自指）。**历史：095 三件已交付（DLV node A8xjuHvrIyCOowq7t476Pg）。本轮 INSTR-520-20261213-096 完成：①exp-cover 空卡实测 9 条红（非审计贴的 2 条）→ 7 张显式 `gate_applicable=false` + 理由（病4/8/9/13/14/方向1 注入类、病1 台账「人工必问无 selftest」），2 张 applicable 全覆盖，四种反判据 8 例回归；②镜像验戳改「自证完整」：按 `.SOURCE_STAMP.files` 591 条逐文件 sha256，不再要求上游 commit 在本仓可达；③AGENTS.md 首三行补唯一入口 + 真源归属；④顺带修 `session_evidence` 无界读（2.3GB 会话 OOM rc=137，改 Popen 流式）。提交 e5ab164/90f9ef3/8e17879；fresh clone + 隔离 HOME `install.sh` **rc=0**（自检全部通过）；镜像反例 rc=3；`JUDGE_SYNC_OK tests=72 git_head=bb9df6c15e1e stamped_files=591`。已推 `main=bb9df6c`（push rc=0；终验 NET-4 后手工 `ls-remote` 复核一致、A/B=0/0）；DLV-096 归档 node `whCiCc9qFqwaquVPFA7bKX`，方法论 node `WVeFuABNkZ0chmLdVdTGSX`。（096 当时全量机检 fails=0/unknowns=2/verdict=COND-PASS；当前真值见本段开头 12-17 快照。）

097 完成（INSTR-520-20261213-097）：①清单改**机器生成**——`scripts/audit_delivery_headers.py` 只扫 `git ls-tree -r --name-only <rev> -- docs/交付/`，双断言（计数不等 exit 4、逐行 `cat-file -e` 不过 exit 3）+ `--selftest` 真文件过/假路拒，74=74；②草案全文 `D-24`→`D-29`（D-24=0、D-29=5 行），§五改「豁免不补头」；③`LEGACY-HEADER-EXEMPT.md` 豁免 21 条（33−12，到期 2027-03-31）；④11 个从未入库的幽灵单隔离 `/tmp/quarantine-097/`（未删、未补造）。提交 `74619a1`；方法论「审计清单只能由 git 树生成」落库 node `1bhE8mLrDW0hmCBzV1Rye8`，机器核销欠账 `D-74619a1-F02`（status=closed）。全量机检 **fails=0/unknowns=2/verdict=COND-PASS**（rc=0）。

098 到令（2026-12-13 08:40）后：**097 §3.1 被撤回**——清单真源改由审计侧出（`audit/HEADER-AUDIT-520-AUTHORITATIVE.md`，hub main，74 行），我 097 的清单降级为历史证据（保留不删）。本单改为核对：16 份标 `✗` 的 DLV 单逐份说明缺因（14 份缺 `responds_to`，其中 9 份用 `instr_sha` 等价承载；1 份 md5 对照表无 front-matter；1 份漏 ts），豁免 21 条（33−12，验存在 21/21），草案 `D-24`=0 / `D-29`=5。**口径差 5 份待审计裁**：权威按"字段存在"判 16 条，我按 D-29 §105「六字段+四枚举」判 21 条（多出 5 份 `verdict=PARTIAL`）。提交 `426555a`→`4d54443`，已推（A/B=0/0），两单已归档。途中 GitHub 链路断约 20 分钟（http=000→200 但 20s 超时），顺手修了 `push.sh --status` 只 tail 中间态导致提交链被堵的缺陷（无结论报 UNKNOWN，方法论已落库）。

099 / 101R / 102 三单完成（2026-12-13 01:30 同轮）：

- **099 R1 任务1+2（同笔 `6e56cd3`）**：`verify.sh` 欠账段 `no`→`warn`（`gate_archive_ledger.py` 一行未动，单跑仍 rc=2）；`pre-commit` 两个写仓调用改 `--check` 只读、删掉 `git add`、新增账本白名单（三账本与业务同批 → BLOCK）。验证：造假欠账 `D-FAKE-099R1` → gate rc=2 且 verify rc=0；改前 `verify.sh.bak` 同场景 rc=2。三笔提交 `name-only` 无交叉夹带。
- **099 任务3 A1 对照（`fac2e7f`）**：`ls-tree` 74=74、明细 66=66、文件集合双向差集为空；判定差 **16 条全为口径差**——8 条 `verdict: PARTIAL`（我判 ✗，A1 判"字段存在"）、8 条非交付单不适用五字段。逐条列表＋`grep` 取证。DLV-099 判 **COND-PASS**。
- **101R 清盘（`b5ae4d9` + `b79a576`）**：183 件留 8 删 175，**12G → 481M**；清单先入仓再删，KEEP md5 复核 8/8 一致，两个他人工作区目录未动（越界为零，X6 已验）。
- **102 装机自证（`6252710`）**：干净 clone + 隔离 HOME，HEAD `b778f8e` / 2026-12-13 01:17:58，**INSTALL_RC=0**，汇总「自检：全部通过」；两条 `list-user-spaces` 标 `[环境]`（隔离 HOME 无 library 授权）。对照审计侧 `6a27851` rc=1 的自锁已拆。
- 附带：`secret_scan.baseline` 登记 20 行（101/101R 原文 `/workspace` 路径，历史档案）；方法论「自锁闭环」落库 node `EJrpGPBbM8eBQQ1oYAT2rr`，落库欠账 open 0；`push.sh` 探活改 `ls-remote` 后三次推送均 1~2 次成功。
