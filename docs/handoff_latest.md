# 交接摘要（handoff_latest）

> **用途**：换模型 / 新会话 / 换设备接手时，**先读这三项再动手**（core-8 `B-07`）。施工令只读本仓 `docs/入单/`，不再 fetch 或 show 外部 `delivery-hub`；外部 clone 不是开工硬依赖。
> **纪律**：三项缺一 = 交接不完整；本文件由**当前主线负责人**在每次阶段收尾时更新，不写历史流水账。
> **机检**：`verify/tests/test_handoff.py` 查三项齐全 + 版本号与 `VERSION` 一致（过期即红）+ 第 4 段账目三齐（B-14）+ **三通道接手条款在位**（core-8 / 薄壳 / 手机指令各有一句"先读本文件"的动作）。

## 1. 当前主线（三句：现状 / 下一步 / 卡点）

**现状**（快照 2026-12-12；身份 env_id=520pro-main，据 ENV_ID.json）：VERSION=0.8.92-dev（release=false）；092/093/094 均已推并归档（DLV-092R node W5FNQGrYUyj28HPUZX341y / 093 node ZNisg14DOUMOKEcTsJUk6O / 094 node y1KkDqNg9oTb510b57MDkT）；本轮 INSTR-520-20261213-095 三件已完成：①8 张经验卡 L-011…L-018（三篇 12 条目→8 卡，覆盖映射无遗漏，含合并理由）②头部六字段草案 D-24（定义表 + 3 个反例 + 机检口径，未改 DELIVERY-RULES 正文）③本仓 72 文件格式清单（41 单：六字段齐 25 / 缺 responds_to 14 / 六字段全缺 1 / 缺 ts 1）。提交 29680d9 + 0b530ae，远端 main=0b530ae，A/B=0/0；DLV 归档 node A8xjuHvrIyCOowq7t476Pg，方法论落库 node JjLYp2DLcpoqWul7nz6P94。全量机检 **fails=0/unknowns=2/verdict=COND-PASS**（2 unknown 为用户级模式未装，不冒充绿）。推闸遇 github.com 主页探活 NET-1 超时：ls-remote rc=0 + api.github.com HTTP=200 双证可达，用 GIT_PROBE_URL 覆盖探活目标、SELFCHECK_CMD 显式给自检命令后 PASS（未改推闸代码）。

**下一步**：095 三件已推已归档 → 交审计复核；等 D-24 四条报审请求裁决；4 条旧格式令（INSTR-20261210-029/030/031/032 无 front-matter ts）处置待用户拍板（补 ts 重投 or 书面作废，禁擅自兜底）。新令若到，先 git fetch 看 docs/入单/ 再开工。

**卡点**：fresh-clone 端到端未实跑（记 UNKNOWN，不冒充通过）；`protocol/bin/push.sh` 对账 `git fetch` 无超时（既有行为，待办、不阻断）；090/092/089 原令 T 编号与裁定口述有错位，已在 DLV-092 §零-2 逐条如实校正。

## 2. 版本与位置

- 仓库根：当前 clone 目录（用 `pwd -P` 确认，不在本文件写死绝对路径）
- 施工令入口：本仓 `docs/入单/`（随仓检出；开工不得改为 fetch 外部 hub）
- 版本：0.8.92-dev
- 远端：核对口径是 `git rev-parse HEAD` 与 `gh api repos/tvbox342078879/520pro/commits/main --jq .sha` **两值相等**——本文件不写死 sha，因为任何一次收尾提交都会让写死值过期（写方法不过期）；`ls-remote` 常因网络抖动超时，超时记「无法判定」不算通过
- 推送一律走 `~/.codebuddy/push.sh`（推闸 v2 唯一正门；hooks/git_push_safe.sh 与 push-safe 薄壳均为转调），不裸 push；**开工入口唯一是仓根 `AGENTS.md`**
- 当前主线自检口径：`bash verify.sh --summary-json` 的 `fails`/`unknowns` 实数抄进 §1 现状（**禁手写「应 0✗」**，R-14）；`python3 verify/skill_contract_check.py --require-mirror` 应无 ✗（体积项允许 ⚠）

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
| P0 | 095 溯源三件（8 卡 / 六字段草案 / 72 文件清单）：已推 main=0b530ae、A/B=0/0、DLV 归档 node A8xjuHvrIyCOowq7t476Pg | 我 | 交审计复核 095 + D-24 四条报审请求待裁决 | 2026-12-15 12:00 |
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
