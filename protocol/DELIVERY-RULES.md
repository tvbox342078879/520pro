# 交付纪律 v1（唯一真源）

rules_version: v1.72
rules_version_note: v1.72（2026-12-30 用户批）：**版本标识即内容身份——本版为标识纠正，既有正文一字不动**——v1.71 末态正文因 D-26 附九从 144218B / sha256:9ae8cd72 变为 145472B / sha256:a813eaef，semver 却仍写 v1.71，导致同一 semver 指代两份不同正文、落后副本本地自比双绿（假绿）。本版仅升 patch 位并新增 D-26 附十立规，D-26 附九及其余既有条文原文零改动。
rules_version_note: v1.71（2026-12-29 用户批）：**规则落后态与闸坏态分流——落后不等于闸坏，豁免不等于没人看**——新增 D-26 附八。起因：`rules_fresh.sh` 判「本机规则副本落后于真源」时返 `rc=1`，按 D-26 附三原判据「`rc≠0` 连续 3 次同脚本同日」会被误报成 `GATE_STUCK`（闸自己坏了），而它其实是健康闸在如实报告落后态——两者处置完全不同：落后该拉新，闸坏该修环境。同时 `rc`（0/1/2）与 `enforce`（soft/hard）两层语义此前混在一个字段里，「硬态开工码」无处安放。本版一并收口：① 两层语义分开、`enforce` 不落盘由 `next_anchor.py` 现算、硬态开工码 7（与 6 `BOOT_STALE` 分开）；② `rules_fresh.sh` 豁免 `GATE_STUCK`，改由 `RULES_BEHIND_STUCK` 连续 **5** 条盯（`note` 带 `behind_streak=N`）；③ 豁免的三条兜底（恒 2 由 `SOURCE_UNREACHABLE`、恒误报 1 由 `sync_ref.py --check` 反证、恒 0 由 `BOOT_STALE`/`SOURCE_DRIFT`）；④ `full_*` 是缓存不是真值，`pull_rules` 证拉取完整性、`SOURCE_DRIFT` 证 ref 是否当前真值，两闸必须都跑。同步把 `_gate_log.py` 的 docstring 口径改为「会计两条红即停」。
rules_version_note: v1.70（2026-12-27 用户批）：**覆盖率闸——每个模块必须有判据，缺一块不许发版**——新增 D-47。起因：诊断中心规划 §8 闸2「coverage = 有判据模块数 / 全部模块数，<100% 不许发版」自 2026-12-16 定稿起一直未实现；ai520 vc28 手机端 12 项自检全绿而电脑侧 4 个判据脚本里 3 个是坏的（基线过期 / 探针编译不过 / 读已删文件直接崩），形成「假绿」。落点选在**交付闸**（`dlv_check`）而非派单闸（`instr_lint`）：规划口径是"<100% 不许发版"，不是"不许派单"；落派单闸会把未覆盖模块的施工全部卡死。同时补两条防冤案：① 模块名与判据文件名对不上时允许 `declared_modules.json` 用对象形式给显式 `criteria`（如 `core` 的判据在 `verify/base01_check.py`、`scan` 的在 `verify/qr_push_check.py`），只写字符串名会被误判为缺失；② 明确覆盖率闸只管"有没有判据"，判据是否跑得动不在本条范围（脚本崩溃/超时/抛异常一律记 FAIL，不得静默，见 D-47.7）。`forward: true`，按 `dlv_id` 的 `YYYYMMDD ≥ 20261228` 判定生效。
rules_version_note: v1.69（2026-12-26 用户批）：**结论取证四要素——治「结论无锚」模式**——新增 D-46（FT-520-20261226-D46-CONCLUSION-FOUR，审计 `NOTICE-520-20261226-D46-APPROVED`）；四字段 `source_head`/`commands[]`/`observed_output[]`/`minimal_repro`、12 个红标签与 `forward: true` 全部按批准稿原文入真源，并补明 `forward` 边界按单号日期 `YYYYMMDD` 判定（DLV front-matter 无 `ts` 字段）；判据 `protocol/bin/conclusion_gate.py` 原样迁 hub，不得改字段名与红标签口径。
rules_version_note: v1.68（2026-12-24 用户批）：**规则分发退役 keysrv——git 是唯一分发通道**（FT-20261224-03）——D-26 附四加 v1.68 修订块：① 规则分发只走 git 真源（现为 520pro），keysrv 的 `manifest` 与 `action=rules` 降为历史只读；② 许可（`halt`/`whoami`/`task`/`verify`）仍留云端，与规则版本解耦。起因：P8 翻向后全文真源已在 520pro，而 keysrv 实测 manifest 无鉴权可读、报 v1.65（落后两版）、blob 仅为 author 分片指纹、本机 ADMIN_TOKEN 已 403、store.json 样例 v1.55 与线上 v1.65 本就脱节——规则强控名存实亡。同步改 D-41.6②「不一致先 `pull_rules`」为「按 `rules_gate` 自证修复，`pull_rules` 降历史兜底」。
rules_version_note: v1.67（2026-12-20）：**编号空间隔离——规则号与决策号不得互占**——新增 D-45。起因：12-18 写的三条决策记录编号 D-41/D-42/D-43，与 12-20 新编的规则 D-42/D-43/D-44 直接撞车；`NOTICE-iAn-20261218-108109-REPLY.md` 里「已记 D-43」指决策（派单编号全局唯一），而规则 D-43 是「交付单闸的判定面」，同号两义，`trace.py verify` 按 id 匹配时把规则号当决策号校验、连报缺字段。根因＝规则与决策长期共用 `D-` 前缀，新增一方时无人核对另一方是否已占号。
rules_version_note: v1.66（2026-12-20）：**闸本身也要被审**——新增三条。D-42 摘要四件（吸收 CI-024）：交接摘要只写 `fails/unknowns/verdict + env/snap/host`，红项名一律指机检产物 `fail_items`、不在摘要复述，生成器自动带三字段禁人手补，末尾声明「本机真值跨机不可比」；起因=520 handoff 列了两条红项名，审计机同仓同 commit 实跑零交集，接手者被引向幻影待办。D-43 交付单闸的判定面：`DLV` 纳入白名单、front-matter 解析须归一引号与行内注释（`project: "520"` ≡ `520`）、卡点段认【待拍板】与拉令认单头 `instr_sha+commit`（过渡口径，下批收紧）、身份自洽在审计侧（在册名 audit）豁免、D-41 两档自本版起真执行；起因=拿真实 DLV 单撞闸，BLOCK 4 项无一是单的问题，闸恒红被当噪音（KI-003）。D-44 闸健康度：恒红检测（≥90% 样本都报即报警）、抽样须跨全历史（取最近 N 张＝恒绿）、新机检必须附反向样本自证、降 warn 须写明原因与复查期限；起因=一天三撞同形态（dlv_check 恒红 / D-41 不可达 / CI-006 只 warn 不 BLOCK），恒红与恒绿同样等于没闸（KI-008）。
rules_version_note: v1.65（2026-12-17 用户批）：**两处口径收口**——① D-34 附「云侧落库」中 v1.21 的「审计方操作时用 `lark-cli drive`（两者底层为同一套存储）」表述**作废**：2026-12-17 实测审计侧 lark-cli 看到的是豆包办公租户的空骨架（`01-知源App-iAn` 仅两个 zip、`02-知源App-AppV2` 与 `04-交付中枢-审计` 均空），与用户手机资料库里施工方落的 node 不互通（同 v1.22 实测）；② 五证④ 加附：doc 类 node 按 `NORMALIZED_MATCH`（去行首行尾空白+去空行后的 sha256）判、必须标注非逐字节，drive/file 类仍按逐字节。起因=DLV-AppV2-20261216-089 实测 doc 节点逐字节 7/7 MISMATCH（通道排版规范化所致、规范化后 7/7 相同），叠加删除判 BLOCKED 暴露 v1.21 与 v1.22 两条自相矛盾。
rules_version_note: v1.64（2026-12-16）：**资料库目录口径唯一化**——D-34 附① 加两条机检：`WRONG_CLOUD_PATH`（单内 Library 夹路径必须匹配 `/我的资料/<规定项目夹>/0[1-4]-*/`，不符即红、该件不计交付）、`CLOUD_PATH_NOT_REPORTED`（五证里「Library 夹路径」为空或只写"已上传/已落库"而无具体夹 → 红）。起因=实测撞出两套目录并存：生态级 D-34 附（01-交付单/02-日志/03-报告/04-大件）与审计侧 055 单+`audit/资料库落点账.md`（交付单/回执/判据/代码快照/规划 + 00-先看这个）；施工方照 055 建夹、规则那套从未建，导致 12-15/12-16 七轮交付零落库且两天无人发现。合并口径：回执→01-交付单、规划/人话版→03-报告、判据/代码快照→04-大件、取消「00-先看这个」；055 §4 的分类写法作废。
rules_version_note: v1.63（2026-12-16 用户批）：**双档制——坑要落盘、人要能接手**——新增 D-41 六子条：每仓必备 KNOWN_ISSUES（坑台账）与 HANDOVER（交接单）；填一坑写一条、只增不删、作废留痕；交接单八节、凭证只写位置不写值；交付同窗口更新；超 3 天标 STALE、超 7 天闸红；新机开工先跑三条开机自检（头对齐/规则同源/入口在分支）。起因=v2n HANDOFF 8 天未更仍讲旧版、ai520 坑台账空转 13 行、施工分支无入口。
rules_version_note: v1.59（2026-12-11）：**收单与判定分离——闸只能拦结账，不能拦上报**——D-37 附五：设闸的目的是让判断有据，不是让信息进不来。任何单（不管格式缺项、共性未清、欠账未补）一律先收进账并判；闸只冻结「结账/开工/解除」，绝不冻结「交单/上报/自查说明」。禁止审计方以「不验收」为由让施工方停止交付；吊销口径改为「照收照判、结账冻结」。理由：收不到单 = 失去观察面，比收到一张脏单严重得多；过高的收单门槛会训练施工方「宁可不报」，与 D-37 要治的沉默卡死同源。
rules_version_note: v1.58（2026-12-11）：**共性排查——同一个问题第二次就停开工**——新增 D-37 与 `protocol/bin/common_gate.py`：口径比 D-36 更早（D-36 管第三次收自证权，本条管第二次即停）。同一类问题第 2 次出现即：① 必须查根因（交 RAM：现象/时间线/根因/为何没早知道/防复发）② 必须上报（落 `audit/COMMON-ISSUES.jsonl`）③ 根因经确认 + 防复发落机检之前**不许开工**（`common_gate.py` rc=9 NO_PREVENTION 拦）④ 交付单新增必填段「卡点与自报」（卡了什么/卡多久/何时上报，无则显式写「卡点：无」），缺即 BLOCK。起因：拉令与身份两条不同名目的卡点，根因是同一个——卡住不查、不报、闷头打补丁；审计侧因单里无卡点段而完全不知情，靠 iAn 诊断才知道，靠用户追问才发现。
rules_version_note: v1.58（2026-12-11）：**卡点两次法——同一卡点第二次必须出根因，不出根因不许开工**——新增 D-37：卡点＝施工方无法继续（拉不到令／拿不到身份钥匙／仓拿不到／环境缺依赖／令文自相矛盾／判据跑不通）。第一次卡住：30 分钟内必须报 CAP 单（卡在哪一步／报错原文／已试过什么），禁静默等待。同一根因第二次：必须交 RCA 单（根因层级／证据命令＋输出／机制级修法／同因覆盖面＝还有哪些项目会一样卡／复发预防），并把「重试一次就好了」明确列为不合格根因。RCA 未交或被否 → 该项目 HALT：审计侧不派新单、施工方不许开工。审计侧义务三件：`audit/BLOCKS.jsonl` 记卡点（含 repeat）／派单后超时无回执自动记「疑似卡点」／共性排查须一次覆盖全部项目，禁逐项目各修一遍。起因：2026-12-10 520 找不到身份卡数小时、2026-12-11 拉令卡住，两次都是它静默等、不报不查，而审计侧也是等用户催 iAn 去查才知道——问题不在单次卡，在同型问题第二次出现时没人被强制去找根因。rules_version_note: v1.57（2026-12-11）：**三次法——同一个错第三次不再退回，收自证权**——新增 D-36：计数对象是「同一判据 + 同一失败原因」（换说法/换壳重犯算同一）。第 1 次退回改产物；第 2 次退回并要求把人工提醒改成机检/行为判据；第 3 次不再退回，三件同时生效：① 该项判 FAIL 并写入账 ② 收回自证权，该判据改由审计侧机检（accept.sh 直跑），施工方只交产物 ③ 该类能力降级，后续同类活先过闸才准开工。`audit/JUDGMENTS.jsonl` 每条新增 `repeat` 字段；`repeat=3` 时 verdict 必须 FAIL，单里须出现「自证权已收回」。第三次做对则计数清零、不升级。同轮另落两条机检：`dlv_check` 加「令来源硬闸」（单头缺 `instr_sha` 或正文缺拉令自检三行即 BLOCK，2026-12-11T14:00 起生效）与 `ts` ISO 分钟级校验。起因：一天内判据被同一手法破三次（V2 抄表达式→只咬末端→行为级）；520 入池行搬了四次仍未归位；520 自 12-10 起 11 份单零拉令证据，而我方把这些要求只写在 NOTICE/RK 文字里、没写进闸，063 round3 缺 `instr_sha` 与 `ts` 写成 `T0616` 时我判了 COND-PASS——要求靠记得，忘了就等于没要求。
rules_version_note: v1.56（2026-12-11）：**仓界不分家 + 一脚本两用分口**——新增 D-34 附二：交付单 `commit` 必须指业务仓且可 `cat-file -e` 取到，产物一律不落 delivery-hub（hub 的 inbox 只收 DLV/INSTR/NOTICE/RK 四类文本单），新增判据 `HUB_ARTIFACT`（protocol/bin/hub_clean_check.py 已落，挂 accept.sh）。起因见附二实例。
rules_version_note: v1.52（2026-12-10）：不新增条号。规则闸改双模——施工方机器只有指针页（无判据全文）时，正文↔台账双向一致由作者侧校验；施工方侧只验副本=真源/头=版本/版本=文件，指针页条号不得越出台账。
rules_version_note: v1.48（2026-12-10）：钥匙服务真上云（keysrv@腾讯云，地址见 KEYS-CLOUD.md），KEYS_URL 默认打云端；云函数只读故 admin 写走"本地改 store 再重部署"；同轮修 P-030（云端 whoami/_auth 仍比明文 token，哈希化后云端鉴权全灭）。 v1.47（2026-12-10）：附六补"能力表留痕"——push/deliver 每次须贴 capgate 输出，缺判 CAP_NOT_ENFORCED、RV PARTIAL。 v1.46（2026-12-10）：**能力表**——新增 D-26 附六：`capabilities.json` + `capgate.py`（照 App `CapabilityGate`：role×action→ALLOW/GUIDE/DENY，未列落 GUIDE，远端 version 高则覆盖）；builder 可 push/dlv/deliver，不可 merge_to_main/edit_rules/issue_license/close_issue/halt_switch/sign_grant；join 验完身份即打能力清单。实测七组全对（push ALLOW／merge DENY／未列动作 GUIDE／author 全允／reader 降级／from-license 判角色／清单输出）。 v1.45（2026-12-10）：**施工证——照 App 授权码原样搬**——新增 D-26 附五：`license_gate.py`（码形 inst|expire|role|plan|sig，SHA256withECDSA/EC P-256，公钥与 App `LicenseManager` 逐字相同），把 App 三闸（授权码/AccessGate 三态/CapabilityGate 能力表）映射到限制施工方；有证优先，无证退账号/token。实测五组：有效 PASS／换机 4／过期 8／改签 7／无证 2。起因=用户「完整看 App 逻辑，找对应方法限制施工方」。 v1.44（2026-12-10）：**身份分层，作者不被自己关住**——附四之附：instances 带 role（author/builder），keygate 先 whoami 再判闸；作者豁免 halt 与授权到期（只告警），施工方照停照到期；作者不豁免签名篡改/版本漂移/副本不一致。起因=用户指出「我肯定不能也被关着」——全网停手若把作者一起关，等于自己拔自己网线。照 App 侧「作者号豁免」口径实现。 v1.43（2026-12-10）：**钥匙上云，git 只做账本**——新增 D-26 附四：① `protocol/keysrv`（manifest 签名+TTL / 任务一次性 / 验收签 / HALT，本地与 SCF 双模）② `protocol/bin/keygate.py`（六码分流：断网6/签名7/到期8/停手9/漂移5）③ `join.sh` 第 ⓪ 步强制问钥匙。起因=用户指出「规则都在 git，交出去就没人管得住」：git 分发副本，云端分发许可；App 能停是因为 key 在云函数，生态要同样强控就得把三样搬上去。实测：PASS/HALTED rc=9/KEY_TAMPER rc=7/KEY_EXPIRED rc=8/任务二次取 ALREADY_CONSUMED/无 token 403 全部成立。 v1.42（2026-12-10）：**闸要留痕，活性按留痕判**——新增 D-26 附三：① 每次闸跑完调 `_gate_log.py` 记一行到 `protocol/gates/runlog.jsonl`（`rules_gate.sh`/`copy_norm.py` 已接）② `rules_audit.py` 活性改判 `max(红码, runlog 跑过次数)` ③ 新增 `GATE_STUCK` / 禁 `LOG_AS_PROOF`。起因=P-027 实测：原判据「命中=红码进 commit message」，闸判绿一千次算 0 命中，35 条里只有 D-30 因历史红过一次才 ACTIVE——尺子量错，不是规则没生效。修后实测 ACTIVE 1→3（D-26、D-01 翻绿）。 v1.41（2026-12-10）：**副本一致性口径定死**——① D-01 附「副本一致性按归一化比对」（`copy_norm.py`，比归一化后 sha256，不比原始字节；字典外占位符 `UNDICT_PLACEHOLDER`；标签必须写明哪侧哪种口径）② D-35 附三「占位符字典唯一真源」（`protocol/PLACEHOLDER-DICT.json`，新增占位符走 D-28 入口，禁临时自造；脱敏不得替换判据数值，违者 `DESENSITIZED_PROOF`）。起因=RV-520-20261210-002 实测 DLV-901 同一份两处 sha256 不等（hub `c1530f6e…` / 520pro `7abac4ca…`），146 行实质一致、差异全在路径写法，且 pro 版内部混用两套写法——D-01「逐字一致」与 D-35 附「占位符脱敏」在执行层直接打架，规则不能靠"两条都成立"来立，得定一个能跑的口径。 rules_version_note: v1.40（2026-12-11）：**preflight 两用语义分开**——D-27 附二「基线 / 验收」（默认基线只记 rc、恒 0 是设计；`--verify` 透传 rc，`cmd` 红即 `CMD_NOT_PASS`）。起因=iAn 在 DLV-043 §七 自报「`cmd:false` 仍 rc=0」并请求审计方修；同一脚本被两用（开工拿基线 / 验收报通过），语义不分则"恒绿"在两种场景里含义相反。 v1.39（2026-12-11）：**证据锚存在性闸**——D-27 附「file:行号 必须真存在」（新增 `EVIDENCE_PHANTOM` 判据：文件不存在 / 行号超界即红，空行 warn），`preflight.sh` 已落。起因=043 的反向验证只验"格式错"（改非数字→红），未验"行号编造"：`core-8.md:9999` 在旧闸下照样 rc=0，编一个行号就能过判据。 v1.38（2026-12-10）：**规则生命周期收口**——① D-26 附二「规则适用性检验四态」（新增 `protocol/bin/rules_audit.py` + `protocol/RULES-REGISTRY.json` 身份证台账，正文与台账双向一致）② D-28 附「规则新增与退役唯一入口」（只能 FT 票 + 同步台账，禁在别处造条号）。首跑实测：35 条 ｜ ACTIVE 1 ｜ INERT 11 ｜ DECORATIVE 23 → `RULES_BLOATED`（本表第一次跑就超线，如实记录）。 v1.37（2026-12-10）：**规则版本从根上收口**——① D-26 附「规则副本一致性闸 rules_gate.sh」② D-17 附三「enter 第三步跑规则闸」③ D-35 附「新人接入唯一入口 join.sh + AGENTS 禁复制条文」。新增 `protocol/VERSION.json`（版本唯一真源，脚本生成、禁手改）与 `protocol/bin/{rules_gate.sh,join.sh}`。起因=同一天内 v1.34/v1.35/v1.36 三个版本号并存于文件头与 commit message；新人加入只会手抄一份，抄完即成第二真源。 v1.36（2026-12-10）：**附二·开工首命令=拉令三处（D-17 附二）+ NO_FETCH 判据（D-30 附二）+ 子代理台账强制与排期权归审计方（D-31 附）**——不新增条号，全部挂既有条。起因=042 落仓 2 小时无人知晓、两台 subagent=NONE、施工方自排队。另：v1.35 未落文件（commit message 记 v1.35 而文件仍 v1.34），自此以文件为准。 v1.34（2026-12-10）：①″ 增「经验入池三条硬约束」——①写对仓 ②同轮同仓 ③丢弃必报（DROPPED 行 + 三数 + --strict）；另禁自编病号（写前 grep 台账）。起因=审计侧 10 次 Lesson 全落空气、病16 为自编号、丢弃被静默吞。 v1.33（2026-12-10）：①″ 增「第零步 身份闸」——开工先跑 identity-gate.sh 验在册与交付格，净盘工程并入 520（DEC-520-20261210-001，用户 AUTHZ"并入"）；起因=netdisk-app 在册外开工一个月，交付才被判 NO_RECEIPT，六道 CHK 全在产物侧、身份侧零检查。新增 protocol/projects.json 工程登记表。 v1.32（2026-12-10）：①″ 增「归因链闭合」——parallel_guard 对 payload 不挑食（带/不带 transcript 均记账 405→406→407），guard_cmd 只看 command；故"执行了但计数不动"只能归因派发层断，禁止再引向脚本 bug 或 payload 不匹配。 v1.31（2026-12-10）：①″ 增「记账语义三分类」——guard_cmd 只在 deny 分支记账（calls==blocked，禁用于判活）、parallel_guard 每次 Bash 记（可靠，但 automation 豁免）、stop_guard 收尾才记；判活顺序改为 被拦 > parallel_guard 增量 > 其余不作数；废除 v1.29 跨 hook 求和。 v1.30（2026-12-10）：①″ 增「钩子生效条件」——四前提 P1 脚本/P2 条目/P3 宿主/P4 未豁免 + 一判据 J1（中性探针 calls 增量）；审计机实证配置齐备（9 条）但 calls 恒 512 不增，属"配置齐而不生效"的假安全。 v1.29（2026-12-10）：①″ 增两条硬约束——「探针判据必须中性」（禁拿某只特定钩子判机制活性，520 误判实例）+「探针与取证产物必须落仓」（口头"已完成"不构成交付，Git 无提交即未交付）。新增 protocol/bin/probe-hook.sh。 v1.28（2026-12-10）：钩子实证定论——iAn 侧 G9 拦截 + B-04 并行闸均实测生效，撤销 v1.27「未取证→按无臂处理」；改为宿主分层表（施工会话 ALIVE / 审计 MainAgent 不加载 / 原生 App 无）+ 观测纪律（审计侧观测不得推广到施工侧）+ 通用层分叉欠账（G9 仅 iAn 侧有）。 v1.27（2026-12-10）：①″ 双臂措辞收紧——「手机不跑 hook」两边都不成立，真值=机制可用但真实会话未取证（心跳账无真实 session、mtime 停在 12-08、今日两次触发零新增）；改为「未取证→按无臂处理」+ 开工先自检 hook 活性。 v1.26（2026-12-10）：D-32.7 附二①″ 硬约束更正——「手机不跑 hook」是宿主混淆（手机原生 App 不跑 / 手机打开的云电脑照跑，本机心跳账 guard_cmd 35/35、parallel_guard 405/18、stop_guard 72/72 均为钩子自记）；改为「双臂」：既挂钩子也手工可跑，不押单臂。 v1.25（2026-12-10）：D-32.7 附二①增「六道前置闸」（preflight-all.sh，六 CHK 三态 + selftest，不新增条号），把命名/zip/版本三联动/交付三件/rules_used/路径六项从末端闸前置到开工；起因=13 次被拒 0 次发生在开工。 v1.24（2026-12-10）：D-32.7 附二①增「交付三件」预检（通道/格式/命名，不新增条号），preflight.sh 无条件打印并对 plan 内 artifacts 校验命名正则；起因=iAn 传裸 apk 被拒、zip 规定两处都没在开工时读到。 v1.23（2026-12-10）：D-35 附「机位持久性不统一」（审计侧每会话重建 vs 520 常驻单卷，实测互证）；D-32.7 命令可用占位符（secret_scan 拒绝对路径时的替代口径）。 v1.22（2026-12-10）：D-34 附 云侧落库 实测更正——审计侧（豆包办公租户）与用户手机资料库（Library）不互通，落库执行方改为施工方本人，审计方不代落；回执五证 + NO_CLOUD_PROOF 判据。 v1.21（2026-12-10）：D-34 附 云侧落库 口径更正——产品名是豆包资料库（Library），不是飞书；路径写作 Library/我的资料/…，接口仍走 lark-cli drive（底层同一套存储）。 v1.20（2026-12-10）：D-34 附「云侧落库」——交付件除落仓外必须落飞书资料库，路径与 folder token 写死，骨架已由审计方建好，五证登记；解决「交在哪/有几条路径/不同模型不同目录」。 v1.19（2026-12-10）：D-30 附「施工中途查令」——inbox-watch.sh 心跳点检查 + 单头 interrupt 语义（hard/soft）；解决长任务跑到过期或慌切丢进度。 v1.18（2026-12-10）：D-32.7 附增「开工前置四则」（拉令→preflight→三行复述→小步），把判据从收尾挪到开工；另立三指标 first_pass/blocked_count/blind_minutes。 v1.17（2026-12-10）：D-32.7 增「开工词」「查词」两表（不新增条号）：开工词首动作必须是拉令、查词只归审计方。 v1.16（2026-12-09）：新增 D-35 沙箱易失与冷启动自愈（真源只在远端/未推即丢/bootstrap.sh/冷启动判据/沙箱体检）。 v1.15（2026-12-09）：D-32.8 唤醒词只指施工看板，不得解释为查业务库卡/项目卡；实例=520 回 6 张云库卡。 v1.14（2026-12-09）：新增 D-34 产物落库路径与命名（四类路径+三证+SHA256SUMS+禁令）。 v1.13（2026-12-09）：D-33 补全为九子条（基线先行/三类判据/三证/产物区不作证据），起因=立规时未取基线即派单（P-020）。 v1.12（2026-12-09）：新增 D-33 产物出口单一（施工方禁自发产物、禁自建看板页面，唯一出口固定链接）。 v1.11（2026-12-09）：D-32.7 唤醒首响应改一行（固定链接 + 三数），命令写死绝对路径，禁现场推路径、禁长篇 md 输出。 v1.10（2026-12-09）：新增 D-32 看板与唤醒（唯一看板机检生成 + 唤醒词命中即跑 + 计划对实际偏差三类 + 只读）。 v1.9（2026-12-09）：新增 
**D-30 附：施工中途查令（v1.19，不新增条号）**

长任务里开工拉一次令，之后跑几小时，新令进来说是"看不见"还是"看见不管"，过去全凭机位自觉。改成三步：

**① 心跳即检查点。** 每 15 分钟心跳、或每个 commit 之前，跑一条：
```
bash protocol/bin/inbox-watch.sh <520|iAn> <hub路径>
```
一次 fetch 的代价。三态输出必须照抄：`NO_NEW` / `NEW inbox/<项目>=<旧sha>→<新sha> + NEW_INSTR: <ID>` / `UNKNOWN`（fetch 失败，**不得**据此判定"没有新令"）。

**② 单头 `interrupt` 决定要不要停。**
- `interrupt: hard`（审计方强制标记）→ **先 `commit + push` 落盘当前进度**，再开新单；不许半路丢工作区
- `interrupt: soft`（默认）→ 记进队列，做完当前项再去拉，不许一边做老一边做新

**③ 报"看到新活"必须带单号。** 说"好像有新令"不算，必须写 `NEW_INSTR: <ID>` 原文，否则审计方无法判定它看的是哪张。这是 `INBOX_BLIND` 的反面。

**判据**：单内 `new_instr_seen` 字段列出本轮见到的 ID（无则 `—`）；长任务超过 60 分钟而期间 inbox 有新单、单里 `new_instr_seen` 仍为空 → `INBOX_BLIND`。

**为什么这条提效率**：现在只有两种坏结局——跑到过期（做完了才发现被新令覆盖，整段作废），或慌切任务把进度丢了。有 `interrupt` 语义 + 一条 watch 命令，两头都能避。

**v1.56 增补：令道单通道 + 单头 instr_sha（2026-12-11）。** 令的唯一权威位置是 `delivery-hub` 的 `inbox/<项目>` 分支；`main` 的 `inbox/<项目>/` 自 2026-12-11 冻结为归档，不再新增单；`delivery-hub-mirror` 已标废（其 inbox 停在 12-09、落后正仓 80 提交，却仍挂"只读镜像"之名，`README-DEPRECATED.md` 已置顶）。

回单单头必须带 `instr_sha`（拉令时 `origin/inbox/<项目>` 的提交短号）。无此字段按"令来源不明"不验收——有它，落后几轮当场可见，不用猜。

起因：同一症状六次复发（`INSTR-014/015/017`、`P-022`、`DLV-520-20261210-036`、`RK-520-20261211-002 §6`）。根因不是谁记性差，是同一份单同时在 main、项目分支、mirror 仓、本地副本多处并存、靠人记得同步；推送时刻一有先后就出现"我这看到 064、那边已有 065"。单通道不是更严，是更少出错的地方。


**D-30 附二：NO_FETCH 与 INBOX_BLIND 分开判（v1.36，不新增条号）。**

| 判定 | 事实 | 归因 |
|---|---|---|
| `INBOX_BLIND` | 看了（跑过 watch）、单里没记 | 记账不实 |
| `NO_FETCH` | **没跑 watch**，超时后 PROGRESS 无新单号 | 没来看 |

- 派单落仓后 **30 分钟内**必须跑一次 `inbox-watch.sh`
- 超时且 `new_instr_seen` 无对应 ID → `NO_FETCH`，与 D-01「未交付」同档计
- `NO_FETCH` **不算"未收到"，算"没来看"**——两者的整改方向不同：前者补推送，后者补节拍
- 工具复用 `protocol/bin/inbox-watch.sh`（v1.19 已实装，三态照抄），不新造

D-31 子代理派活分流与验收门（禁派/可派/必派 + artifact_path + 验收门 + 同时在场上限 + 派活台账），配 subagent_gate.py；起因=520 派活后代收不验产物（P-017）。 v1.8（2026-12-09）：新增 D-30 长任务可观测与可中断（心跳/硬上限/熔断/超时/断点），配 stall_check.py。v1.7（2026-12-09）：新增 D-24.6 单本体收尾豁免（SELF_TRAILER），解“单内登记 trailer sha 的自指循环”。v1.6（2026-12-09）：新增 D-29 历史只追加（禁 force + history_gate.py），起因=审计方 force 覆盖施工方交付（P-009）。v1.5（2026-12-09）：新增 D-25 平台无关 / D-26 副本时效 / D-27 记忆不构成证据 / D-28 问题转机制票；附 D-27a 元条「V-MANUAL 不得单独支撑 PASS」。v1.4（2026-12-09）：D-16 钥匙清单真源归位；新增 D-24 交付单机检五子条 + D-24.R 代收出口。编号不等于章节顺序，D-17/D-18 在第一节。

> 本文件是三个角色（520 模型 / i安 模型 / 审计员）共用的唯一交付规矩。改本文件必须走"规则变更票"（type=FT，phase=RULE），一票一 commit，并在单里给旧条文与新条文对照。任何角色引用本文件时以本文件当前版本为准，聊天里说的不算。


## 一 身份认领与仓界（固定，不得互换）

**D-17 开工先认领身份（v1.2 新增，v1.2.1 起 `dlv.sh enter` 强制先跑）。** 任何角色动手前先跑 `dlv_whoami.py --actor <自己> --repo <当前仓> --hub-branch <要推的分支>`，首屏必须打出 `ACTOR / PROJECT / HUB_BRANCH / WRITABLE / TICKET_REQUIRED / VERDICT`。判据：`VERDICT=PASS` 才允许开工；单 front-matter 必填 `actor`，且 `actor` 必须与 `project` 一致——不一致即越界（`dlv_check.py` BLOCK）。

**D-17 附：身份是两层，不许合并、不许各写一套（v1.2 新增）。**

| 层 | 已存在/新增 | 判什么 | 落点 | 失败时 |
|---|---|---|---|---|
| **识别层**（旧，2026-11-19 起） | **已存在，保留不动** | 我在**哪个环境**：`env_id` / `role` / `version` | 各仓 `ENV_ID.json` + `hooks/next_anchor.py:126-158`，每轮注入 `🪪 环境身份：<env_id>（角色…，版本…）` | 缺失即降级 `None`、**只提示不拦截**（防串仓、防多版本混淆） |
| **授权层**（新，本版） | 新增 | 我**能写哪里**：自有仓 / 自有分支 / 白名单 | `protocol/bin/actor_map.json` + `dlv_whoami.py`，开工一次 | 越界即 `VERDICT=FAIL`、**硬拦** |

两条硬约束：

1. **授权层必须复用识别层，不许另写 ENV_ID 读取。** `dlv_whoami.py` 直接 `importlib` 调各仓现成的 `next_anchor.env_anchor()`（实测 520pro → `ENV=520pro-main（源仓·规则闭环主线，v0.8.91）`）；读不到就写 `ENV=UNKNOWN`，不伪造。理由：两处手写读取 = 副本脱钩（同病15 第 19 例）。
2. **两层冲突即越界。** 若识别层给出的 `env_id` 不是授权层名单里自己的仓 → `FAIL 身份错位`。这一条正是"串仓库"的机器版：环境说你在 A 仓，授权说你不许动 A 仓，当场拦。

识别层自己也有已知缺陷：520 侧 `verify/tests/test_env_anchor.py` 仍把 `/workspace/新生态` 写死在用例里（实测 `✗ 新生态 读出身份 ← None`），而该目录是易失环境。这是"判据写死静态路径"（病15 第 19 例同型），修法是把它换成临时 fixture 或标 `SKIP`，不是改实现。

**D-17 附二：开工首命令 = 拉令三处（v1.36，不新增条号）。** `dlv_whoami` 判的是身份，判不了"手上有没有新令"。两者缺一即开工不全。顺序固定：

```
$ git fetch origin main audit inbox/<自己>
$ git rev-parse --short origin/main origin/audit origin/inbox/<自己>
$ bash protocol/bin/inbox-watch.sh <520|iAn> <hub路径>
```

回帖一行报四数：`main=<sha> ｜ audit=<sha> ｜ inbox=<sha> ｜ 本单排名第 N 位`（N 取 `audit/QUEUE-<日期>.md`）。**四数缺一 = `NO_ACK`**，视为未开工；报"已读头部"不算。

**为什么单列分支名**：派单曾同时落 `main` 与 `inbox/<工程>` 两处（交集为 0），施工方读哪一处都能"看到"一部分而漏掉另一部分。`main` 的 `inbox/` 自 2026-12-10 起只作镜像归档，**派单与交付单唯一落点 = `inbox/<工程>` 分支**。

**D-17 附三：enter 第三步跑规则闸（v1.37，不新增条号）。** 开工顺序写死四步：① `git fetch origin main audit inbox/<自己>` → ② `inbox-watch.sh`（看有没有新令）→ ③ `rules_gate.sh`（看手上的规矩是不是真的）→ ④ `dlv_whoami.py`（看身份与写界）。③ 红则**先 bootstrap 再开工**，不许"先干着，等会儿拉"。前四步任一红即 `NO_ACK`。

**D-18 仓界三条（v1.2 新增）。** 默认只动「自己的仓 + 自己那条 hub 分支」，其余一律要先有票：

| 动作 | 无票 | 有票 |
|---|---|---|
| 读写自己的仓、推自己的 `inbox/<自己>` | 允许 | — |
| **读别人仓的源码、改别人仓、打 tag、推别人分支** | **禁止（BLOCK）** | 需 `type=AUTHZ` 单 |
| 改 `protocol/`（纪律真源、本表、闸脚本） | 禁止 | 需 `type=AUTHZ` + 规则变更票 |
| 改用户级 `~/.codebuddy/rules/`（跨项目共用真源） | 禁止 | 需用户当场明文授权 |
| `push --force` / 删分支 / 删 tag | 禁止 | 需用户当场明文授权 + 回滚三件 |

`type=AUTHZ` 单必须四件齐：① 用户授权原文（引号原样，不许转述）② 授权对象与范围（仓 / 分支 / 文件）③ 有效期（到某时刻或某一票结束）④ 授权人＝用户。缺一 → BLOCK。**模型之间不得互相授权，只有用户能授权。**

越界不是技术故障，是纪律事件：当场停手 → `dlv.sh incident <工程> "<谁 何时 动了什么 有无票>"` 在自己仓 `docs/交付/` 生成 `INCIDENT-*.md`（越界者本就无权写 `audit`，所以不要求它写台账）→ 随自己 `inbox` 分支推 → 审计员读后转记 `audit/LEDGER.md`。

角色与写界（表即权限，改表即改权限）：

| 角色 | 自有仓 | hub 分支 | 可写 | 凭据 |
|---|---|---|---|---|
| 520 模型（施工） | `520pro` | `inbox/520` | 自有仓 + `inbox/520` | push 权 |
| i安 模型（施工） | `zhiyuan-app` | `inbox/iAn` | 自有仓 + `inbox/iAn` | push 权 |
| 审计员（复核） | 无 | `audit` | 仅 `audit`（回单与台账自落，不再经他人代抄） | push 权（仅 audit，靠 `BRANCH_GUARD` 与纪律约束） |

理由：审计员若同时能改工程仓，复核独立性消失；施工方若能改纪律或别人仓，闸就形同虚设。**"能读"不等于"能动"**——只读别人仓取证是允许的，但要在单里写清读了什么、为什么读。

## 二 四条硬纪律

**D-01 交付即入库。** 未进 hub `inbox/<工程>/` 的工作 = 未交付。聊天里说"已完成"、把内容贴成文字、只给 commit sha 而不落单，一律按未交付处理（UNKNOWN）。


**D-01 附：副本一致性按归一化比对（v1.41，不新增条号）。** D-01 的机检形态（v1.37 起）是"本地 blob == origin/main blob"。但同一份交付件在两处——hub `inbox/<工程>/` 与施工仓 `docs/交付/`——要求"sha256 逐字一致"时，与 D-35 附「路径写法例外」直接打架：路径一脱敏，字节必不同。

实测（RV-520-20261210-002）：`DLV-520-20261210-901` 同一份单，hub `c1530f6e…` ／ 520pro `7abac4ca…`，146 行正文实质一致，差异全在 `/workspace/...` 与 `<工作区根>/…` 的写法上。按"逐字一致"判，所有脱敏交付件一律红；按"随便脱敏"判，副本就失去比对意义。

**定死四条**：
1. 副本比对一律走 `python3 protocol/bin/copy_norm.py --cmp <a> <b>`，比的是**归一化后**的 sha256，不是原始字节。
2. 归一化字典唯一真源 = `protocol/PLACEHOLDER-DICT.json`；字典外自造的写法 → `UNDICT_PLACEHOLDER`（rc=2），判红。
3. 单内写 `sha=` 必须说明**哪一侧、哪种口径**（原始 or 归一化），只写一个裸哈希记 `UNSPECIFIED_HASH`。
4. 确需原始字节一致的场合（同一侧重复拷贝、镜像同步）用 `--raw` 单跑，**不得与副本比对混用**：拿 `--raw` 的散列去核另一侧，就是本条的典型误用。

**D-02 一票一单。** 一个 commit 对应一张交付单，单号 `DLV-<工程>-<YYYYMMDD>-<三位序号>`，全局唯一，不得复用。跨票夹带改动 → 退回（D-11）。

**D-03 六段固定。** 顺序与标题不可改：【一 取证】【二 判据】【三 改动】【四 未做与UNKNOWN】【五 回滚】【六 待拍板】。缺段即不合格。

**D-04 判据成对。** 每条改动至少一组：正判据（该绿的绿）+ 反判据（该红的红）。反判据没有真红输出（rc 非 0 或 BLOCK 原文），该条记 FAIL，不记 PASS——这是本条的唯一口径。

## 三 证据形态

**D-05 三行体。** 每条判据三行：`$ 命令` / 输出（≤10 行，长输出落盘给路径）/ `verdict: PASS|BLOCK|FAIL|SKIP|UNKNOWN`。命令必须可复制执行，禁止"已运行过"。

**D-06 文件:行硬要求。** 任何"改了 X"必须给 `path:line`。给不出 → 该条 UNKNOWN。

**D-07 禁词。** 禁用：基本可用、大体、应该没问题、差不多、大概率、已基本完成、问题不大、已验证。结论只能落在 verdict 行。

**D-07b 通道词唯一所指（2026-12-08，作废 core-8 M3 原「二选一分别点头」口径）。**
- **推代码** = `commit/push` 自己仓 `main` + hub `inbox/<自己>`。默认必须做，不问人。
- **发线上** = `publish.sh` 门2（COS `update/*.bin` / GH Release / 更新清单）。自动，受 `deliver_gate` 三值一致闸；不过即 BLOCK，不问人。
- **推仓库** = APK zip 上传到**WorkBuddy「资料库」→「我的资料」→「i安」→「APK」夹**。死 ID：`parent=7VFU0secUZrWXqsCtjUgqc`、`space=dPQlQDHy2BUBWH2Zecy8Kd`，工具=宿主 `LibraryUpload`。
  - **不是**百度网盘 / bdpan / COS / GitHub / 任何第三方网盘；
  - **不是** App 内的「云盘」「网盘转存」页面——那是产品功能，与交付通道同名不同物；
  - 回执必带 `node_id` 与 `parent_id`，缺一即按未交付（D-01）。
- 「推」单字仍禁用；但判据从"人点头"改为"按上面三条各自过闸"。

**D-07c 落点与代收盘（2026-12-08）。** 未拿到私有 hub 凭据的一方（现为 520），交付单落 **公开镜像** `delivery-hub-mirror` 的 `refs/heads/inbox/<工程>`；审计员每轮用镜像→私有 hub `inbox/<工程>` 代收盘（逐字不改，commit 里记来源 sha）。判据：`git ls-remote` 镜像该分支 HEAD 与 hub 该分支内容一致。
**D-07d 口径同源（canon）。** 跨仓共用的规则段落（现为「交付动作受控词」）唯一真源是 `protocol/canon/M3.md`（含 `{{REPO}}`/`{{HUB_BRANCH}}`/`{{LIB_FOLDER}}` 占位符，取值见 `protocol/canon/values.json`）。各仓副本必须与真源逐字一致，用 `protocol/bin/canon_check.py <工程> --repo <仓>` 机检，`VERDICT=PASS` 才许开工。禁各自改写措辞。

**D-08 UNKNOWN 三要素。** 每条 UNKNOWN 必须写：项名 | 为什么判不了 | 需要什么条件才能判。三要素缺失 → 退回。

## 四 入场与交接（换模型 / 新项目）

**D-09 一档入场闸（所有人、每次开工）。** 开工前必须跑 `dlv.sh enter <工程> <仓>`，并把首屏的 `PREFLIGHT 领先=A 落后=B` 两数原样抄进本单第一段。跳过 = 开工无效。B>0 且未判 merge = 禁开工。

**D-10 二档换模型交接闸。** 任何模型被替换/接手，旧模型必须交一张 `type=HANDOFF` 单，含四值（远端 HEAD / 本地 HEAD / 落后 commit 数 / 到期点+责任人）+ 三条"接手必知"+ 三条"接手禁做"。四值缺一 → `handoff_ledger.py` BLOCK，接手模型据此拒开工。只写"用户已授权不推"而无四值 = BLOCK。

**D-11 三档新项目接入闸。** 新项目第一张单必须是 `type=ONBOARD`（序号 000），填固定六项：仓地址 / 构建命令 / 测试命令 / 交付落点 / 回滚手段 / 密钥位置（只写位置不写内容）。审计员签过之前，该项目不许开工；未签先开工的部分不计入交付。

**D-12 规则版本对齐。** 每张单 front-matter 必填 `rules_version`。与本文件当前版本不一致 → 退回重填（换模型时最常见的错就是拿旧规矩干活）。

## 四之二 进度可溯源（D-19…D-22，v1.3 新增）

**D-19 清单锚。** 每轮开工与每次回话的首行必须报 `STEP=<编号> <标题>`（编号取自 `plan/PLAN-<工程>.json`）。不报 = 不知道在干哪一步 = 跑偏。跨轮、跨模型、跨设备无例外。

**D-20 只认可命中证据。** 进度打勾必须带证据，且只收两种：`file:<路径>:<行号>`（必须能在仓里读到该行）、`commit:<sha>`（必须 `git cat-file -e` 通）。`cmd:<命令> -> rc=N` 只能当补充说明，**不能单独打勾**——否则又回到"我说跑过了"。

**D-21 顺序闸。** 清单里每项都有 `prereq`（前置项）。前置未 PASS 就打勾 → `BLOCK`（跳步）。跳过前置的代价是可量的：520 跳过 `P0-1` 票据去做 `P1-1`，直接导致 B-21 的回滚演练只能写 UNKNOWN。

**D-22 偏差当轮处置。** `progress.py --check` 出现任一类偏差（`MISSING` / `FAKE` / `SKIP` / `STALE`），当轮的单里必须附三段：承认（事实与影响面）/ 纠偏动作（改什么、改到哪）/ 防复发（判据或闸）。缺一段退回。

分工：**清单由审计员维护（改清单要票），进度由各工程 owner 自己写**（放各自仓 `docs/交付/PROGRESS.json`，一人一仓不会有冲突）。审计员只读各仓进度，不代填。

## 五 回滚与复核

**D-13 回滚三件。** 每张 FT 单必须同时成立：引用可寻址（`git cat-file -e` rc=0）/ 指纹可校验（`sha256sum` 清单实跑）/ 恢复命令存在（一行"恢复命令：git …"）。三件缺一 → `rollback_gate.py` BLOCK。宣称"已备份"而无 ref = BLOCK。

**D-14 回单必回应。** 审计员回单里每条退回项给编号 R-n。下一张单必须以 `responds_to` 指回该回单，并在【三 改动】后附"上单整改对照表"（R-n → 改法 → 判据 → 结论）。

**D-15 审计可读性（v1.1 新增）。** 中枢必须存在一条**公开只读镜像**（`delivery-hub-mirror`），每次 `dlv.sh push` 同步推一份 `inbox/` + `audit/` + `STATE.json` + `START-HERE.md`。理由：审计员无 GitHub 凭据，私有仓对它等于不存在——已实测 `git ls-remote` 私有仓返回 `could not read Username`，即"交付了但审计员看不见 = 未交付"（D-01 的延伸）。单内仍禁写口令/密钥内容（沿用 D-06）。

**D-16 钥匙清单（2026-12-09 由 `START-HERE.md` 提为正式条文·真源归位）。** 谁有哪把钥匙、能读什么、能写哪里，一张表定死；改表即改权限，改表要走 `type=AUTHZ` + 规则变更票。

| 谁 | 钥匙类型 | 读 | 写 | 现状 |
|---|---|---|---|---|
| 审计员 | 账号 token（`repo` 域） | 全部 | **仅 `audit`**（纪律约束，非 GitHub 强制） | 已下发，回单自落 |
| iAn | deploy key（读写） | 全部 | `inbox/iAn`（`BRANCH_GUARD` 约束） | 已装 |
| 520 | 待发写 key | 全部 | `inbox/520`（`BRANCH_GUARD` 约束） | 未发，交付走 D-07c 代收 + D-24.R |
| 任何陌生读者 | 公开镜像 | `mirror` / `audit` | 无 | 已通 |

三条规矩：① 写 key 能推所有分支，隔离靠 `BRANCH_GUARD` + 纪律，越界即 `FAIL CONF-1`；② 越界不是技术故障而是纪律事件，须记 `audit/LEDGER.md` 写明谁何时推了不该推的分支；③ 新模型接入先交公钥（`ssh-keygen -t ed25519 -f ~/.ssh/dlv_<自己> -N ''`），私钥永不出本机、不进聊天、不入仓。

判据：`dlv_whoami.py --actor <自己>` 的 `VERDICT=PASS` 且其 `WRITABLE` 与本节表逐项一致；表里没有的 actor 一律 `FAIL 身份错位`。


## 六 推送机制（"自动推"如何成立）

1. `dlv.sh push <单>` 是**唯一推送出口**（推两条：`inbox/<工程>` + 镜像 `mirror`）：先跑 `dlv_check.py`，不过不推；过了才写进 hub `inbox/<工程>/` 并以 `DLV: <id> <verdict>` 提交、推到 `inbox/<工程>` 分支。
2. 各自仓装 pre-push 钩子，拦直推：

```bash
#!/usr/bin/env bash
# .git/hooks/pre-push
msg=$(git log -1 --format=%s)
case "$msg" in
  DLV:*|wip/*|Merge*) exit 0 ;;
  *) echo "BLOCK 直推被拦：commit message 须以 DLV: 或 wip/ 开头（交付走 dlv.sh push）"; exit 1 ;;
esac
```

3. 一人一分支（`inbox/520`、`inbox/iAn`、`audit`）→ 结构上不可能冲突，不需要 merge 演练。
4. 审计员 `git fetch` 三条分支即得全部交付，`git diff --stat inbox/<工程>` 就能判断"有没有新单"。

## 七 目录与命名

```
delivery-hub/
  START-HERE.md            唯一入口（人/模型第一步只读这个）
  STATE.json               现状快照（机器可读：各工程 head/phase/未闭环）
  protocol/                本纪律 + 模板 + 脚本 + 闸
  inbox/iAn/               i安 交付单 + INDEX.md
  inbox/520/               520 交付单 + INDEX.md
  audit/                   复核回单 + LEDGER.md
```

单文件命名只用 `DLV-…md`；索引 `INDEX.md` 一行一张单、最新在上、append-only。

### D-23 地基冻结（2026-12-08 用户令）

清单项数在地基期内是**上限**，不是起点。`frozen=true` 时：

1. **不得扩项**。任何"再补一条"的冲动一律拒绝，除非有真实事故编号。
2. **例外只有一条路径**：INCIDENT 编号 + `authz_by=用户`。模型之间不得互授（沿用 D-18）。
3. **冻结期内不接新功能**。地基没做完就开新功能，等于地基白修。
4. **已勾项判据只许补证据，不许重定义**。改了判据等于把已过的验收作废。

判据：`plan/PLAN-iAn.json` 的 `frozen` 为 `true` 且项数不增；新增项若无 INCIDENT + `authz_by=用户`，`dlv_check` 应判 BLOCK。

## 八 交付单机检（D-24，v1.4 新增）

**D-24 交付单机检五子条（2026-12-09，用户授权）。** 解决 D-01 只有定性条文、无机检的问题：条文写"未进 hub = 未交付"，但没人判、判不出来也没记什么，实测 12-08 起 69 条提交仅 2 条被单命中。由 `protocol/bin/receipt_gate.py` 双向比对，任一不过即退单。

| 子条 | 判据 | 记法 |
|---|---|---|
| D-24.1 覆盖 | 施工仓 `main` 每个非 merge 提交，必须被 hub `inbox/<工程>/` 某张 DLV 的 `commit` 或 `parent` 命中 | `NO_RECEIPT` |
| D-24.2 同点 | 施工仓 `docs/交付/DLV-*.md` 与 hub 同名文件 `sha256` 逐字一致 | `COPY_DRIFT` |
| D-24.3 实体 | DLV 的 `commit` 必须 `git cat-file -e` 通过 | `DANGLING_COMMIT` |
| D-24.4 有料 | DLV 须含【三 改动】表且每行带 `path:line`；无表或全空 → `verdict` 不得为 PASS | `EMPTY_PAYLOAD` |
| D-24.5 时点 | `ts` 不得早于 `commit` committer date 300 秒以上 | `BACKDATED` |

**D-24.R 代收出口（防误判）。** 无写 key 的一方（现为 520）在 D-07c 代收期内，其未覆盖提交记 `PENDING_RELAY`，不记 `NO_RECEIPT`；但须同时满足：① 公开镜像 `inbox/<工程>` HEAD 与私有 hub 逐字一致；② 每批代收在 commit message 记来源 sha。缺任一条，回退记 `NO_RECEIPT`——通道没通不能算施工方违约。

五子条口径：`NO_RECEIPT` / `COPY_DRIFT` / `DANGLING_COMMIT` / `EMPTY_PAYLOAD` / `BACKDATED` 全部 **fail-closed**；rc=0 全绿、rc=1 有红、rc=2 无法判定（不得计通过）。

机检入口：

```
python3 protocol/bin/receipt_gate.py --project <iAn|520> --repo <施工仓> --hub <hub仓> [--json]
```

接入：各仓 `verify.sh` / `scripts/judge_all.sh` 各加一行；`dlv_check.py` 推送前先跑本闸，红则不推。

判据（本条的元判据）：`receipt_gate.py` 对 12-08 起的历史必须能报出 ≥40 条 `NO_RECEIPT`（2026-12-09 首次实测 43 条：初版仅做前缀匹配算得 67，加入 `parent` 区间判定后收紧到 43，取后者为准），且补单后的同一区间必须转 rc=0。报不出 40 条即闸失效；报出 67 条则说明覆盖判定未用区间法，同样判失效。
## 九 同源四条（D-25…D-28，v1.5 新增）



用户 2026-12-09 指出四类混乱：跨平台各搞一套、用旧副本、凭记忆干活、发现问题就地打补丁。四条同根——**同一事实出现了四个副本**（空间 / 时间 / 认知 / 处置）。本节把四个副本各自收回到一个真源上，每条配一个可机检的闸。

### D-25 平台无关（空间同源）

**交付事实只存在于 git 对象里。** 任何在自己平台产出的内容——飞书文档、aka 链接、对话里的代码框、本地未提交的文件、粘贴的截图——一律是**副本**，不是交付。判据：

1. 一个结论要成为事实，必须能在 `git show <ref>:<path>` 或 `commit:` 里读到；读不到即 `PLATFORM_ONLY`，按未发生处理（D-01 延伸）。
2. 反过来的义务同样成立：**审计员的结论只写 `audit/`，施工方的交付只写 `inbox/<工程>/`**。任何一方只在自己平台说"我做了/我判了"，对方无义务知晓——这不是态度问题，是通道没有第二条腿。
3. **新人接入禁止自建一套**：新角色只能走 D-11（ONBOARD 000）+ D-16（钥匙清单）两条入口；自建群、自建文档库、自建镜像一律视为未接入。
4. 平台副本允许存在，但**只能指向 git 对象**（贴 commit sha 或 `path:line`），不得承载唯一内容。

闸：`discipline_gate.py --check platform --dlv <单>`。单的【一 取证】若只引飞书/aka/对话且无任何 `git show`/`commit:`/`file:line`，判 `PLATFORM_ONLY`。

### D-26 副本时效（时间同源）

**D-26 附：规则副本一致性闸（v1.37，不新增条号）。** 「记得拉」不是机制。副本时效从"人自觉"改成"机检红"，三处一致才算过：

| 检查 | 不一致时 |
|---|---|
| 本地 `protocol/DELIVERY-RULES.md` 的 blob == `origin/main` 上的 blob | `STALE_RULES`（拿旧副本干活） |
| 规则头 `rules_version` == `protocol/VERSION.json` 的 `semver` | `VERSION_DRIFT`（两处手抄不一致） |
| `VERSION.json` 的 `rules_blob` == 本地 blob | `VERSION_STALE`（版本真源没跟随文件） |

- 命令：`bash protocol/bin/rules_gate.sh`（改完规则跑 `--write`）
- `protocol/VERSION.json` 是**版本唯一真源**，由脚本生成，**禁止手改**
- **人手只改一处**：规则头 `rules_version`；其余由 `--write` 自动同步
- 判据：退出码 0。5 即拦，先 `bootstrap.sh` 再开工

**为什么这条必要**：今天同一份文件出现过 `v1.34 文件头 / v1.35 commit message / v1.36 又改一次` 三个版本号。人在两处写同一个数，迟早不一致；不一致时闸红，才有人去修。

**跨沙箱最大的坑是各自拿着旧副本干活。** 判据：

1. 任何工作副本开工前必须 `git fetch` 并算 `git rev-list --count HEAD..origin/<branch>`；`>0` 且未判 merge → `STALE_COPY`，禁开工（D-09 的数据版，D-09 只要求抄数，本条要求拦）。
2. **禁止跨仓读工作区**。读别人仓一律 `git show <ref>:<path>`；直接读对方工作树 = 读到的是对方那一刻的快照，不是真源，判 `WORKTREE_READ`。
3. 审计员自己也在约束内。实测记录：`/home/user/520pro` 是 11-23 05:31 的 clone，本地 `d6ffe86` 落后远程 41 个提交，却曾被用来下结论——这是本条的第一例，审计员自记 INCIDENT。
4. 副本只作缓存，不作证据。用旧副本得出的结论必须重跑后才能进 RV。

闸：`discipline_gate.py --check stale --repo <路径> --branch main`。落后数 >0 即 `STALE_COPY n=<数>`。

**D-26 附二：规则适用性检验四态（v1.38，不新增条号）。** 有规则不等于规则在生效。`protocol/bin/rules_audit.py` 把每条规则判成四态：

| 态 | 定义 | 含义 |
|---|---|---|
| **ACTIVE** | 有机检脚本 + 近 30 天 ≥1 次真实命中（判定码出现） | 真在拦 |
| **INERT** | 有机检，但 30 天 0 命中 | 装了没触发，或判据是假的（闸恒定 PASS） |
| **DECORATIVE** | 无机检脚本，只有文字 | 写了没人执行 |
| **BROKEN** | 机检脚本缺失 | 断了 |

**红线**：INERT + DECORATIVE 合计 **不得超过半数**；超半 → 该规则集判 `RULES_BLOATED`，须出 FT 票做一轮收口（补判据或退役），不许继续往上加条。

**D-26 附三：闸要留痕，活性按留痕判（v1.42，不新增条号）。** 附二原判据「命中=判定码出现"（红码进 commit message）有根本缺陷：**闸判红一次算命中，闸判绿一千次算 0 命中**。于是每次跑都 PASS 的健康闸永远 INERT——首跑 35 条只有 D-30 一条 ACTIVE，正是因为历史上红过一次。**这是尺子量错，不是规则没生效（P-027）**。

改法两条并用：

1. **留痕**：每次闸跑完（不论 rc）调一句 `python3 protocol/bin/_gate_log.py <条号> <脚本名> <rc>`，append 到 `protocol/gates/runlog.jsonl`；`rules_gate.sh`、`copy_norm.py` 已接，其余闸由各施工方在自己工单里接（D-28 入口）。
2. **读账**：`rules_audit.py` 的活性 = `max(红码数, runlog 跑过次数)`；不再拿「脚本名出现在 commit message」当活性（那只能证明文件被写过，证明不了闸被执行）。

**判据**：`GATE_LOG` 行必须有 `ts/rule/gate/rc` 四字段；`rc≠0` 连续 3 次同脚本同日 → 报 `GATE_STUCK`（闸恒红，可能环境坏或判据写死）。**豁免（v1.71）**：`rules_fresh.sh` 不参与 `GATE_STUCK` 判定——它的 `rc=1` 是「本机落后于真源」的落后态，不是闸坏，改由 `RULES_BEHIND_STUCK`（连续 5 条）盯，细则见 D-26 附八。**禁 `LOG_AS_PROOF`**：留痕只证「跑过」，不证「判对」，判对仍看判据本身。

**D-26 附四：钥匙上云，git 只做账本（v1.43，不新增条号）。** 钥匙（哪版算数 / 这单给不给 / 这张签不签 / 停不停）原全放 git：git 分发的是**副本**，clone 一次就有一整套，控制力只剩「事后说你不对」。App 侧之所以能停能推，是因为钥匙在云端（`?action=version`）。生态要同样强控，三样必须上云：

> **v1.68 修订（FT-20261224-03，2026-12-24 用户批）：钥匙分两类，处置分开。**
> ① **规则分发**（哪版算数）——以 git 唯一真源分发（现为 `tvbox342078879/520pro` 的 `protocol/DELIVERY-RULES.md`），配 `rules_gate.sh` 的 `SOURCE_DRIFT`/`STALE_RULES` 判据自证。keysrv 的 `manifest` 与 `action=rules` **降为历史只读，不再作为分发通道**（实测：manifest 无鉴权可读、版本标签脱节、本机 token 已 403）。
> ② **许可**（这单给不给 / 这张签不签 / 停不停）——仍留云端 `keysrv2`：`halt` / `whoami` / `task` / `verify`，与规则版本解耦，不受本修订影响。
> 下表「manifest」一行自此为历史留存，其「云端动作」不再作为分发依据。

| 钥匙 | 云端动作 | 判据 |
|---|---|---|
| **manifest** | 返回 `semver+blob+expires_at`，带 HMAC 签名 | 签名不符 `KEY_TAMPER`；过期 `KEY_EXPIRED`；与本地 VERSION.json 不等 `VERSION_DRIFT` |
| ~~manifest~~（v1.68 起） | **已降为历史只读，不再作为分发通道** | 分发以 git 真源 + `rules_gate.sh` 为准 |
| **task** | 一单一码，取即作废 | 二次取回 `ALREADY_CONSUMED`；实例 token 错 `INSTANCE_DENIED` |
| **verify** | 交 `dlv+sha` 指纹，回签或拒 | 无指纹 `NO_FINGERPRINT`；签只在云端产生，本地自签无效 |
| **halt** | 一处置 true | `HALTED` rc=9，全网下次开机即停 |

入口只有一个：`join.sh` 第 ⓪ 步跑 `keygate.py`，六码分流（6 断网 / 7 签名 / 8 到期 / 9 停手 / 5 版本漂移）。断网可 `--offline-ok` 按只读降级接入，但**降级态不许交付**。

**红线两条**：① 版本真源 `VERSION.json` 的 `--write` 只许在中心机执行，施工方本地 `--write` 出的版本不认（`LOCAL_SIGN`）；② git 保留全套历史与 RV/ISSUES 作账本，但**不再当钥匙**——`clone` 到的不等于可用。

服务端实体：`protocol/keysrv/server.py`（本地 `--port` 与腾讯云 SCF `handler(event, context)` 双模）+ `protocol/keysrv/store.json`（真源样例，密钥与 admin token 走环境变量，禁入仓）。


**身份分层：作者不受运营闸约束（v1.44，附四之附）。** 照 App 的做法（`setpolicy` 带 `account/hash` 自证 `role=AUTHOR`；`update.json` 明写「作者号对自动下载豁免」）。这边同样分两层：`instances` 带 `role`（`author` / `builder`），`keygate` 先查 `?action=whoami&token=` 认身份，再判闸。

- **作者豁免**：`halt`、授权到期 → 只打 `AUTHOR_EXEMPT` 告警，rc=0 继续；施工身份照停（9）/照到期（8）。
- **作者不豁免**：签名篡改（`KEY_TAMPER` 7）、版本漂移（`VERSION_DRIFT` 5）、规则副本不一致（`STALE_RULES` 5）——内容错了，谁的身份也不免。
- **判据**：作者 token 必须存在本机环境变量（`KEYS_TOKEN`），禁写进仓、禁与施工 token 同值；中心 `store.json` 里放的是样例 token，部署时整体换掉（`TOKEN_SAMPLE` 禁上生产）。

**D-26 附五：施工证——照 App 授权码原样搬（v1.45，不新增条号）。** App 限制用户的三道闸，对应到施工方，同一算法、同一把作者公钥：

| App 侧（实证） | 施工方对应 | 判据 |
|---|---|---|
| `LicenseManager`：码形 `dev\|expire\|role\|plan\|sig`，`SHA256withECDSA`（EC P-256，DER→Base64），公钥内嵌、私钥离线 | 施工证：`inst\|expire\|role\|plan\|sig`，`license_gate.py` 同一把公钥验 | 签名无效 `BAD_SIG` 7；换机 `DEVICE_MISMATCH` 4；过期 `EXPIRED` 8；无证 `NO_CODE` 2 |
| `AccessGate`：有码/登录→EXEMPT；离线→TRIAL；被封→LOCKED；试用 24h 到期→LOCKED | 有证→放行到 role；无证→只读试用；到期→锁死 | 无证不许交付，只读可看不可推 |
| `CapabilityGate`：`platform×action→NATIVE/WEB/GUIDE`，远端表 version 高则覆盖内嵌 | 施工方能力表：动作白名单（push/commit/真机/交付），远端可下发、可逐项收 | 表内未列动作一律 GUIDE（只读提示），越权 `CAP_NOT_ALLOWED` |

**为何比 token 硬**：① 离线可验（断网照判，不依赖我的服务活着）② 实例绑定（换机即失效，抄不走）③ 到期自锁（不用我催）④ 伪造不出（私钥只在作者手里）。`LICENSE` 有值优先走此路，无值退回账号/token（附四）。

**D-26 附六：能力表——照 App 的 CapabilityGate（v1.46，不新增条号）。** 附五的证只答"他是谁、能到什么时候"，不答"他能干哪些动作"。补一张表：`protocol/capabilities.json`（`roles → action → ALLOW / GUIDE / DENY`，未列动作落 `default=GUIDE`，远端 `version` 更高则覆盖内嵌——与 App 同一条覆盖规则）。

| 判决 | 含义 | rc |
|---|---|---|
| `ALLOW` | 可真做 | 0 |
| `GUIDE` | 只读提示，不许执行（未列动作一律这档） | 1 |
| `DENY` | 硬拒 | 2 |

builder 现在能：`fetch/commit/push/dlv/real_device/deliver`；**不能**：`merge_to_main/edit_rules/issue_license/close_issue/halt_switch/sign_grant`。author 为 `*: ALLOW`（作者不受限）。命令：`python3 protocol/bin/capgate.py --from-license --action <动作>`；`join.sh` 验完身份即打一张本角色能力清单。

**禁 `CAP_FORK`**：施工方不得在自己仓里另写一份能力表；改权限只走中心这张表 + 附五换证。

**钥匙服务已上云（v1.48）**：`keysrv` 部署在腾讯云 `ap-guangzhou`，外网地址见 `protocol/KEYS-CLOUD.md`。`KEYS_URL` 默认指向云端，`KEYS_STORE` 仅作断网兜底。云函数文件系统只读，故 admin 写操作在本地改 store 后重部署生效；读路径实时。谁拉不到云端，判 `KEY_UNREACHABLE`，不得转为本地放行。

**D-26 附七：作者豁免与作者令（v1.51，不新增条号）。** 规矩是给施工方设的，作者本人不能被自己的闸关住；但"作者说了算"必须有账，否则等于随口一句就改规矩。

**四条豁免（只对 `role=author`）**：
1. 停手：全网 HALT 时作者照常干，只打 `AUTHOR_EXEMPT`（施工方 rc=9）。
2. 授权到期：manifest 过期不影响作者，只打 WARN（施工方 rc=8）。
3. 版本漂移：作者本地副本落后只 WARN，不 rc=5（施工方必须 rc=5）。
4. 交付留痕：`capgate` 输出、`RULES PASS` 行、DLV 编号对作者不强制（作者直接改 main、直接发证）。

**三条不豁免（作者也要守）**：
1. 私钥：签发私钥离线保存，不进仓、不上云环境变量以外的任何地方。
2. 四处一致：作者改规则也必须 `rules_gate --write` + 重签 manifest，否则施工方会 KEY_TAMPER/DRIFT 停在门外。
3. 作者令必须落卡：一句话要变成条文 + 版本号，才算生效（见下）。

**作者令（AUTHZ）机制**：
- 作者任何一句要求，先记 `bash protocol/bin/authorize.sh "<原话>" --version vX --affects all|builder`，生成 `AUTHZ-<日期>-<序号>`。
- 落条 = 改本正文 + 升 semver + `rules_gate --write` + 重签 manifest + 重部署分片。落完把 `--version` 补进台账（status 从 PENDING → LANDED）。
- **未落条的作者令不算规则**：施工方仍按现行版本执行（与 D-27a「V-MANUAL 不得单独支撑 PASS」同源）。落地后对所有 `affects` 范围内施工方立即生效，无需重新发单。
- 作者令与既有条文冲突时，以**更新的令**为准，并在本条下方追一句"覆盖 D-xx 第 N 款"，不许留两套说法。

**能力表必须留痕（v1.47）**：表不会自动箍住人，只有"跑之前调一次"才算生效。故定死：`push`、`deliver` 两个动作**每次**都要调 `capgate.py --action <动作>` 并把输出贴进交付说明；缺则判 `CAP_NOT_ENFORCED`，RV 一律 PARTIAL（与"未贴 runlog"同级）。作者本人在自己仓里跑可免，但对外交付同样要贴。
**首跑读数（2026-12-10，v1.38）**：35 条 ｜ ACTIVE **1** ｜ INERT **11** ｜ DECORATIVE **23** → **超线，判 `RULES_BLOATED`**。这条读数本身就是结论：**三分之二的规矩只有文字，另外三分之一装上没响过。**

**D-26 附八：规则落后态与闸坏态分流（v1.71，不新增条号）。** 附三的 `GATE_STUCK` 判的是「闸自己坏了」——环境坏、判据写死、脚本跑不通。但 `rules_fresh.sh` 判的是一件完全不同的事：**本机规则副本落后于真源**。它返 `rc=1` 时闸本身是健康的、判断也是对的，只是结论为「该拉新」。把这两件事塞进同一个 `GATE_STUCK`，等于把体检报告当成仪器故障。

**① 两层语义分开。** `rc`（0/1/2）回答「这一跑得出了什么结论」，`enforce`（soft/hard）回答「这个结论要怎么拦」。

| 层 | 取值 | 含义 |
|---|---|---|
| `rc` | 0 | FRESH / PASS，一切正常 |
| `rc` | 1 | BEHIND / FAIL，结论是「落后」，不是「坏」 |
| `rc` | 2 | CANNOT，无法判定（真源不可达、缺件），**不退化 BEHIND** |
| `enforce` | `soft` | 只告警，不拦开工 |
| `enforce` | `hard` | 拦开工，退出码 **7** |

`enforce` **不落盘**，由 `next_anchor.py` 按当时规则版本现算——落盘会与真源漂移，且 `enforce` 是策略不是事实。硬态开工码定为 **7**，与 **6**（`BOOT_STALE`：装了但内容不对）分开：6 是「装错了」，7 是「装的旧了」，处置路径不同。

**② `rules_fresh.sh` 豁免 + `RULES_BEHIND_STUCK`。** 该脚本 `rc=1` 不进 `GATE_STUCK` 计数，改由 `RULES_BEHIND_STUCK` 盯：连续 **5** 条 `rc=1` 才报。为什么是 5 不是 3——`rc=1` 的正常生命周期是「真源已更新、本机尚未拉新」，这个窗口本来就要存在几轮；3 条在正常迭代期就会误报，5 条才说明「确实拉了、拉了很多次仍落后」，那才是真问题。每次记录在 `note` 里带 `behind_streak=N`，审计读 runlog 即可还原当时是否已转 hard。

**③ 豁免不等于没人看。** 三条兜底：

- 恒 `rc=2`（真源长期不可达）→ 由 `SOURCE_UNREACHABLE` 探针盯，不许靠「反正没红」混过去；
- 恒误报 `rc=1`（其实已同步）→ 由 `sync_ref.py --check` 反证，它直接比字段与重算值；
- 恒 `rc=0`（闸形同虚设）→ 由 `BOOT_STALE` / `SOURCE_DRIFT` 兜底。

**④ `full_*` 是缓存不是真值。** `RULES.ref.json` 的 `full_sha256` / `full_sha1` / `full_bytes` 记的是「上次已知良好状态」，用于判「自上次以来正文有没有被动过」，**不是**「当前真源长什么样」——当前真值只能实时算。分工：`pull_rules` 证**拉取完整性**（下发的字节到没到），`SOURCE_DRIFT` 证 **ref 是否当前真值**（实时对真源），**两闸必须都跑**，缺一不可。

**D-26 附九：指纹书写口径（RULECLOSE-D，只加不删，不新增条号）。** 审计侧 2026-12-29 查真源指纹时拿 sha1 比账上裸 8 位 `c5ccaf94`，四个文件全对不上，一度误判真源被动过；改 sha256 比对四个全中。真源内容完好，混的是文档/交付单层的裸指纹写法。

**① 必带算法前缀。** 凡书写指纹，必须带算法前缀：`sha256:c5ccaf94` / `sha1:6565ee79`；git 对象提交哈希标 `git-sha1:<短sha>`。**裸 8 位十六进制视为无效引用**，不得作为相等判断或真源校验的依据。

**② 机读产物字段名带算法。** 新建机读产物（如 `protocol/RULES-SOURCE.json`）指纹字段必须带算法（`sha256` / `sha1` / `full_sha256` / `full_sha1`），禁止裸 `full_` / `sha` 这类无算法字段名。

**③ 历史交付单零改动。** 已被验收过的历史交付单是被验收的原始凭据，不回改原文；如需补注，只能另加勘误段，不得改原文。

**④ 机检只报 WARN。** `verify/bare_fingerprint_check.py` 扫描指定 docs 目录，对裸指纹输出 `WARN BARE_FINGERPRINT <文件>:<行> <值> algo=<算法>` 与总数/分布；WARN 不影响脚本退出码（恒 0），不拦正常流程。

**D-26 附十：版本标识即内容身份（v1.72，只加不删，不新增条号）。** 起因：v1.71 末态因正门连带同步 `full_*` 增入 D-26 附九（144218B → 145472B）却未升号，iAn 停在旧正文、其 `rules_gate` 与 `sync_ref --check` 仍双双 PASS，形成「同一 semver 两份正文」的假绿。立四条：

**① 内容变必升 semver。** 真源正文有任何内容变化（含「按正门连带同步 `full_*`」这类只增条文的改动），`semver` 必须升，至少动 patch 位；不得把内容变更留在旧 semver 名下。

**② 禁止同一个 semver 承载两份不同正文。** `semver` 是内容身份，不是标签；同一版本号必须逐字对应唯一正文，副本自比全绿不能替代与真源身份比对。

**③ 升号不得夹带。** 升 semver 时正文除版本标识行、新增的版本 `note` 行与当次明确授权新增的附则外，不得顺带改动任何既有条文，防止「升号」变成夹带内容的通道。

**④ 与 D-26 附九的分工。** 附九管「指纹怎么写」，附十管「版本号怎么动」；`full_*` 是内容指纹，`semver` 是内容身份，二者不得互相替代。

### D-27 记忆不构成证据（认知同源）

**模型不是真源，仓库是。** 本条把 core-8 B-06 / B-03 / B-13 从"人工自觉"改成"可机检"：

1. 任何未在本回合工具输出中出现的事实断言——版本号、条数、行号、sha、分支、状态、时间点——必须同段带 `commit:` / `file:<路径>:<行>` / `cmd:<命令> -> rc=N`；缺证据即 `MEMORY_CLAIM`，该条降为 `UNKNOWN`，不得进 PASS。
2. 断言"已查实 / 现行 / 最新 / 已占号 / 已验证"这五个词，是本条的重点命中词：出现即要求同段有证据，否则红。
3. 记忆可以用，但只能用来**提出假设**，不能用来**下结论**。假设落地必须重取证。

闸：`discipline_gate.py --check claim --file <md>`，扫断言行与证据标记的配对。

### D-27a 元条：V-MANUAL 不得单独支撑 PASS

core-8 与施工纪律里有大量条款的验证器标着 `V-MANUAL-*`（人工验证）。跨沙箱、跨模型、跨会话时，人工验证等于没有验证。判据：**任何以 `V-MANUAL` 为唯一验证器的条款，其"通过"只能记 `UNKNOWN`，不得记 PASS**；要转 PASS 必须补一个机检落点（脚本 + 判据输出）。本条不是新要求，是把已有的虚验证显式降级。

### D-27 附：证据锚必须真存在（v1.39，不新增条号）

**格式对不等于证据真。** `file:行号` 类判据必须过三道机检，`preflight.sh` 已落：

| 判据 | 条件 | 码 |
|---|---|---|
| 文件存在 | `$F` 在 repo 内可读 | `EVIDENCE_PHANTOM`（rc=5） |
| 行号在范围内 | `L <= wc -l $F` | `EVIDENCE_PHANTOM`（rc=5） |
| 该行非空 | `sed -n "${L}p"` 去空白后非空 | `EVIDENCE_BLANK`（warn，不拦） |

**为什么这条必要（实证）**：043 的 T4 反向验证把 evidence 改成"坏行号"三个汉字 → rc=5，于是宣布"闸活着"。但那验的是**格式**。换成 `boot/rules/core-8.md:9999`（格式合规、行号不存在）→ **旧闸 rc=0**。也就是说：**只要编一个看起来合规的行号，就能通过判据。** 判据写实全部建立在"行号指向真东西"之上，这一层不卡住，13 项写实可以全靠编。

**第二个坑（同日复现，同条文管）**：`preflight.sh` 用 `json.dumps(ev)` 未加 `ensure_ascii=False`，中文路径被转成 `\u4ea4\u4ed8` 字面序列，`sed` 一律读不到。旧闸对此只打印"文件读不到"不判红 → **14 项里 7 项（R-3/R-5/R-7/R-8/R-10/R-12/SEC-1）从未被真正读过，却全记 rc=0**。修正后重跑才 14/14 真绿。**结论：闸绿 ≠ 判据执行过；判据读不到文件必须红，不能只打印。**

**反向验证（v1.39 实测）**：

```
正向      core-8.md:12   → rc=0
超界      core-8.md:9999 → rc=5 EVIDENCE_PHANTOM（共 56 行，判据指 9999）
缺文件    nonexist.md:5  → rc=5 EVIDENCE_PHANTOM
```

### D-27 附二：基线 / 验收两用语义必须分开（v1.40，不新增条号）

`preflight.sh` 有两个用途，退出码含义相反，混用即误判：

| 模式 | 命令 | cmd 类判据的行为 | 退出码 |
|---|---|---|---|
| **基线**（默认） | `preflight.sh plan.json R-1 .` | 只记录 rc，不改退出码 | 恒 0（绿了反而要警惕"早做完或判据是摆设"） |
| **验收**（`--verify`） | `preflight.sh plan.json R-1 . --verify` | rc≠0 → `CMD_NOT_PASS` | rc=0 才算通过 |

**判据**：任何拿「preflight rc=0」证明"判据通过"的结论，必须由 `--verify` 模式产出；用基线模式报验收通过记 `BASELINE_AS_PROOF`。

**实证（本轮）**：

```
T-FALSE(cmd:false) 基线     → rc=0   （设计如此：基线不判通过）
T-FALSE(cmd:false) --verify → rc=5   CMD_NOT_PASS
T-TRUE (cmd:true)  --verify → rc=0   VERIFY PASS
```

**起因追记**：iAn 在 `DLV-043` §七 第 89 行**主动报了这条缺陷**（"把 HYG-1 的 evidence 改成 `cmd:false`，preflight 仍 rc=0"），并明确写"这是工具缺陷，不是本单可修（040 禁改实现、且 preflight 在 hub 归审计方），请审计方评估"。它报对了，我没及时接。另它同段报了"数字行号改错不红"——即本文 D-27 附的 `EVIDENCE_PHANTOM` 洞，它也比审计侧早发现。**两条都是它先报、我后修。**


**v1.56 增补：判据脚本一脚本两用必须分口。** 同一脚本若同时当"开工基线"与"验收判据"、或同时当"提交闸"与"全仓体检"，必须在命令层显式分口（`--staged` / `--verify` 这类开关），不许靠调用方自觉。

实例（2026-12-11 · 520）：`secret_scan.py` 被 `pre-commit` 以无参 `--strict` 调用，默认扫 `git ls-files` 全仓已追踪文件 → 历史交付单里 38 处个人绝对路径把它永久卡红，本轮 6 个改动文件里其实 0 处。病根与 v1.40 的 preflight 完全同型。处置：加 `--staged`（`git diff --cached --diff-filter=ACM`）供 pre-commit，全仓那一路留给 verify.sh；存量走 baseline 指纹（path + 行内容 sha1）登记，新行照红。**不给 `--no-verify`、不给文件级豁免**——都等于把闸改成形式。
### D-28 问题转机制票（处置同源）

**施工中发现的问题，不许就地打补丁。** 打补丁会把问题留在原地，下一轮换人或换副本又复现。判据：

1. 发现问题必须开 `ISSUE-<工程>-<YYYYMMDD>-<NNN>`，六字段齐：**现象 / 根因（含权限原因）/ 机制修法（改规则还是加闸）/ 临时处置及其失效条件 / 防复发判据 / 影响面**。缺字段即退回。
2. **随当轮 DLV 一并交付**，写在【七 问题单】段（本版起 DLV 六段扩为七段，第七段可空表但不可缺标题）。
3. 审计员记 `audit/ISSUES.md`，并把每条转成下一轮 DEC 的 `T-n`；**下一轮开工第一件事是闭合 `T-n`**，在 DLV 里以 `responds_to: T-n` 指回。
4. "权限原因"是必填不是说辞：为什么要绕过、谁批的、批到什么时候。查不出权限原因的根因视为未查清。
5. 禁止词：`临时先这样` / `后面再说` / `先绕过` / `下轮补`——出现且无 ISSUE 编号，判 `PATCH_INSTEAD`。

闸：`discipline_gate.py --check issue --dlv <单> [--prev-dec <上轮 DEC>]`。两条判据：补丁词无 ISSUE 编号 → `PATCH_INSTEAD`；上轮 `T-n` 未在单内出现 → `CARRY_OVER`。

### 四条与现有条款的关系

| 新条 | 收编的旧条 | 变化 |
|---|---|---|
| D-25 | D-01、D-15 | D-01 只说"未进 hub 算未交付"，本条补"平台副本不得承载唯一内容"，且双向成立 |
| D-26 | D-09、D-10、D-18 | D-09 只要求抄领先/落后数，本条要求落后即拦；禁止跨仓读工作树 |
| D-27 | B-06 / B-03 / B-13 / B-19 / S-07 | 从人工自觉改为机检；元条把 V-MANUAL 显式降级 |
| D-28 | S-02、B-15 | S-02 是软条款且自认不机检，本条给票制与随单交付 |

**D-28 附：规则的新增与退役，唯一入口（v1.38，不新增条号）。**

| 动作 | 唯一做法 | 禁止 |
|---|---|---|
| **新增** | 走 FT 票（`type=FT, phase=RULE`，一票一 commit，旧/新条文对照）+ 同步 `protocol/RULES-REGISTRY.json` 加一条身份证 | 在 AGENTS / 项目文档 / PROGRESS 里自造条号或改写条文（`RULES_FORK`） |
| **退役** | 不删正文（D-29 历史只追加）：该条加 `[已退役: 见 D-YY]`，台账 `state=retired` + `retire_reason` + `retired_at` | 直接删条文、静默停用、只改台账不改正文 |

**判据**：`rules_audit.py --consistency` 双向一致（正文与台账任一侧有而另一侧无 → `REGISTRY_MISMATCH`，`rules_gate.sh` 同步红）。

**为什么"个人各写个人的"必须禁**：条号是全局命名空间。任何人私下新立一条正文里没有、台账里也查不到的规矩，别人不知道、闸不认——**这条规则从出生就是孤儿**，且与真源永久分叉。（本条首跑即自证：写完这句时正文里带了一个新条号字样，`REGISTRY_MISMATCH` 当场红——闸抓的就是这个。）

## 十 子代理（v1.9）

**D-31 子代理派活分流与验收门。** 起因：520 在审计方介入前把施工与判断一起交给子代理，父会话只派不收，产物是否存在无人核（P-017）。子代理是独立上下文、只有最后一条消息回报，父会话不主动验收就等于没交付。

**D-31.1 禁派（必须自己动手）。** ①同一文件多处改动；②需要边看边判断的调试排障；③改动少于 3 个文件且预计 15 分钟内；④规则条文定稿、裁定、判定类；⑤开放式活（"你去看看怎么弄"——它会把"看着办"实现成重写一遍）。

**D-31.2 可派。** 只读探查（跨目录找事实、扫日志）；互不依赖的独立模块改动；机械批量改（重命名、格式化）；独立复核（第二双眼睛）。

**D-31.3 必派。** 三个以上互不依赖子任务且每个预计超过 10 分钟；或需要不同工具权限域。

**D-31.4 派单必填。** 五段（语言 / 位置与版本 / 主线与本次不做 / 禁改 / 交付与验收）齐，且必须写 `artifact_path`：产物绝对路径，唯一值。

**D-31.5 验收门。** 父代理每轮检查 `artifact_path` 是否存在且非空；不存在即判该子任务未完成，不得推进依赖它的下一步。子代理自述"做完了"不构成完成。

**D-31.6 上限。** 同时在场子代理不超过 3 个；同一文件同一时段只有一个 owner（写 PROGRESS 的 owner 字段）。

**D-31.7 派活台账。** 每次派单在 `docs/交付/PROGRESS.json` 加 `subagent` 项：`{id, owner, artifact_path, dispatched_at, status, evidence}`；收活改 `status` 并填 `evidence`。

**判据。** 机检 `protocol/bin/subagent_gate.py --repo <仓>`：任一 `status=done` 但 `artifact_path` 缺失或 size=0 → `NO_ARTIFACT`；任一派单缺 `artifact_path` → `NO_PATH`；同时在场上限 >3 → `TOO_MANY`。人工：抽查派单 prompt 五段是否齐。

**D-31 附：子代理台账为强制键，排期权归审计方（v1.36，不新增条号）。**

1. `PROGRESS.json` 的 `subagent` 键**必填**：无派单写 `[]`，有派单写 `{id,owner,artifact_path,dispatched_at,status,evidence}`。缺失即 `NO_SUBAGENT_LEDGER`，与 `artifact_path` 缺失同档。
2. 连续两轮交付、未交项 ≥3 张、且 `subagent=[]` → `NO_SUBAGENT`。**不是"没活可派"，是规则没启用**；判据由 `subagent_gate.py` 输出 `active=0` 证明。
3. **排期权归审计方**：全局顺序只认 `audit/QUEUE-<日期>.md`。施工方在交付单里自写「排队：A→B→C」→ `SELF_QUEUE`，该排队不作数，按审计方队列执行。
4. 上限仍 3（D-31.6 不变）；父会话自己干的那部分不占子代理名额。

**起因（2026-12-10 实证）**：iAn `subagent=NONE`、520 `subagent=NONE`，D-31 立规一日零使用，闸却 PASS；iAn 自排「033→036→035→038→034→037」把判据闸（040/042）排在外面，导致先做活后修尺。

## 十二 看板（v1.10）

**D-32.1 唯一看板。** 施工进度只有一处出口：`protocol/bin/board.py` 机检生成（数据源三仓 git ref）。禁止手写看板、禁止凭记忆报"大概差不多了"。唯一快照文件是 `audit/BOARD.md`。

**D-32.2 唤醒词。** 以下任一词命中：`拉看板` `查进度` `看进度` `进度咋样` `开工看板` `board`。命中即立刻跑 board.py，按六块回报（全局灯 / 项目进度 / 在办令 / 最近交付与判定 / 未闭合红 / 仓库对齐）。**不得反问"要哪种看板"，不得用上次看板交差，不得只回一句话不给数。**

**D-32.3 跟随。** 看板数据永远现取：每次唤醒重新读三仓 ref 与 `plan/PLAN-*.json`、`docs/交付/PROGRESS.json`。三仓任一有提交，下次打开必须是新数。

**D-32.4 常驻。** 三个角色的开场指令（AGENTS 入口）必须含 D-32.2 唤醒词表一行；收到审计方 INSTR 点名即回执确认已载。

**D-32.5 偏差三类。** 机检出：①`NEXT_STALE`（`next` 指向已 PASS 项）；②`可做未动`（prereq 全 PASS 而自身未 PASS）；③计划外施工（人工判：正在做的活不在 PLAN 任何一项内）。①②机检直出，③由审计方对照"在做啥"标注。

**D-32.6 只读。** 看板生成不得写入任何仓；除 `BOARD.md` 落 `audit` 分支外零写。

**判据。** `board.py` 退出码 0 且六块齐；`audit/BOARD.md` 首行生成时间与当前差 ≤ 10 分钟；任一角色被点名唤醒后在回执里贴出六块数，未贴即红 `NO_BOARD`。

**D-32.7 唤醒首响应 = 一行。** 命中 D-32.2 任一词后，第一动作只有两件，顺序固定，不做任何别的：

1. 立刻回一行：`看板 <固定入口> ｜ 生成 <时间> ｜ 520 a/b · iAn c/d · 未闭合 e 条`
2. 固定入口（唯一可视化地址，任何人任何模型直接用，不重建）：`https://4mpc1wx6etwzj.doubao.link/app/app_17knsdn6hb7`

**禁**：反问要哪种看板、先解释自己在想什么、把 BOARD.md 全文贴给用户、现场猜仓库路径。用户再要明细时才跑第二条命令。

**命令写死（绝对路径，照抄不许改）：**
- 审计方机：`python3 /home/user/work/hub-main/protocol/bin/board.py --hub /home/user/work/hub --520 /home/user/work/v520b --ian /home/user/work/zy4 --out /home/user/work/hub-audit/audit/BOARD.md`
- iAn 机：`python3 /workspace/delivery-hub/protocol/bin/board.py --hub /workspace/delivery-hub --520 /workspace/520pro --ian /workspace/zhiyuan-app --out /tmp/BOARD.md`
- 520 机：`python3 /workspace/delivery-hub/protocol/bin/board.py --hub /workspace/delivery-hub --520 /workspace/520pro --ian /workspace/zhiyuan-app --out /tmp/BOARD.md`
（路径不存在的，先用 `ls -d /workspace/*` 找到两个仓再照抄同形；只许找一次，不许反复试探。）

**路径写法例外（v1.23）**：机位上的 `secret_scan --strict` 拒个人绝对路径入库（换机断链防护）时，AGENTS/常驻入口里的命令允许写成 `<hub仓根>` / `<仓库根>` 占位 + 运行时一行替换说明，**这不算违反"写死绝对路径"**——写死的对象是"命令序列与参数"，不是主机路径字符串。判据：占位符必须在同一节内给出替换方法，且实跑贴出替换后的真实输出。

**D-35 附三：占位符字典唯一真源（v1.41，不新增条号）。** v1.23「路径写法例外」只授权了"可以写占位符"，没给字典，结果各机位自己造词——实测 520 的 901 pro 版内部同时用 `<工作区根>/delivery-hub` 与 `<hub仓根>`、`<工作区根>/netdisk-app/PROGRESS.md` 与 `<网盘仓根>/PROGRESS.md`，同一目录两套写法，机械归一都归不上。

**五条**：
1. 允许的占位符只有 `protocol/PLACEHOLDER-DICT.json` 的 `entries`（现 5 个：`<hub仓根>`／`<网盘仓根>`／`<交付目录>`／`<仓库根>`／`<工作区根>`）。
2. 新增占位符走 D-28 唯一入口（FT 票 + 同步字典），**禁在单子里临时自造**。
3. 字典自检：`python3 protocol/bin/copy_norm.py --check-dict`，每个 entry 必须有 `means`，除 `<仓库根>` 外必须有 `abs`。
4. 归一化按**长串优先**：`<工作区根>/delivery-hub` 不得被拆成两个 token 后各归一段。
5. 脱敏只改路径字符串；**判据与输出数值（md5 / 行号 / rc / 计数）一律不得被替换掉**——替换掉即 `DESENSITIZED_PROOF`，判红。脱敏脱到证据没了，比不脱敏更坏。


**D-32.7 附：开工词与查词（v1.17，不新增条号）**

| 词表 | 词 | 唯一首动作 | 禁止 | 判据 |
|---|---|---|---|---|
| **开工词** | `开工` `施工` `继续` `接着干` `开始` | 第一条命令就是**拉令**：`bash protocol/bin/bootstrap.sh <项目>`（无仓则先 clone，见 D-35） | 先"深度思考"、先读 hook 旧锚点、先复述旧待办、先建任务分工、先说"没有待办" | 日志里首个命令不是拉令 → `NO_PULL_FIRST` |
| **查词** | `去查` `去看` `查一下` `看交付` `核一下` | 审计方去取交付方产物、核验、出结论（RV） | 审计方收到查词就下施工单 | 收到查词却派工单 → `WRONG_ROLE` |

拉令后一行必须报三个数，不许写叙述：
`hub main=<sha> ｜ 最新令=<INSTR-ID 或 DLV-ID> ｜ 自仓 HEAD=<sha>`

拉令失败的处理顺序（不许跳步，不许直接回"无可施工待办"）：
① `git rev-parse` fatal → 判定"无仓"，按 D-35 走 clone；② clone 成功但仍 fetch 失败 → 贴**错误原文**，最多重试 2 次；③ 两次都失败 → 写 `UNKNOWN` 并停，不许猜待办。

**实例（先有事实后才立本附条）**：520 在 12-09 收到"开工"后先输出"深度思考"，再读 hook 里指向已交付 P0.62 的旧锚点，最后报"无可施工待办"；同一时段 iAn 收到"施工"直接拉令。两家行为不一致、且都不满足"开工=先拉令"。

**D-32.7 附二：开工前置四则（v1.18，不新增条号）**

目的只有一条：**别把返工留到收尾**。判据在收尾才出现，返工就是一天的量；判据在开工就亮出来，返工是三十秒的事。

**① 开工固定三条命令，顺序不许跳。**
```
bash protocol/bin/bootstrap.sh <项目>              # 拉令，报三数
bash protocol/bin/preflight.sh <plan.json> <项ID> <仓根>   # 亮判据，记"改前 rc"
（不许有第四条：此时还不许改代码）
```
`preflight.sh` 行为：`cmd:` 判据直接跑一次并打出 `改前 rc`；`file:line` 判据直接打印那一行代码；evidence 为空 → `NO_EVIDENCE`，不许开工。**改前 rc=0 也不许开工**——那说明这项早做完或判据是摆设，先查这个。

**①′ 交付三件（v1.24，并入①，不新增条号）。** 开工时除判据外，还必须当场答出三个问题；缺一或答错，`preflight.sh` 报 `NO_DELIVERY_PLAN`，不许往下做：

```
通道：推仓库 = Library「我的资料」/<项目夹>/04-大件，工具 LibraryUpload
      （不是 COS、不是 GitHub、不是百度网盘；「推代码」「发线上」另算，见 D-07b）
格式：APK 一律打成 zip —— 内含 <name>.apk + SHA256SUMS.txt + 本版 RELEASES 行
      裸 apk 上传 = 直接拒；改后缀不算 zip
命名：<用途>-<YYYYMMDDTHHMM>.<ext>（例 ian-apk-20261210T0315.zip）
      禁中文名、禁版本号混进文件名、禁空格（版本写在单里，不写文件名，见 D-34.2）
```

判据：`preflight.sh` **无条件**打印这三条（不依赖 plan 是否写了 artifacts）；plan 内出现 `artifacts` / `artifact_path` 字段时，逐项校验命名正则 `<低case-用途>-<8位日期>T<4位时分>.<ext>`，不合规即 `NO_DELIVERY_PLAN`（退出码 5）。

起因（2026-12-10 实测，非推断）：iAn 落库 v0.2.63 时传**裸 apk**被拒，只改命名（`ian-apk-<时间>.apk`）就想往下传。`D-07b` 原文写的是「APK **zip**」，它自己仓里 `docs/交付/出包交付顺序-机制v1.2.md` 第一行也写「**只传 zip 不传裸 apk**」——两处都有，两处都没在开工时被读到。**规则只写在收工处，等于没有规则。**

**①″ 六道前置闸（v1.25，并入①，不新增条号）。** 一条命令把六道末端闸的静态判据一次跑完：

```
bash protocol/bin/preflight-all.sh <项目> <仓根> [--plan plan.json] [--instr INSTR-xxx.md] [--json]
bash protocol/bin/preflight-all.sh --selftest      # 正反例自证，必须全绿才算闸能立
```

| CHK | 查什么 | 出处 |
|---|---|---|
| `CHK-NAME` | 产物命名 `<用途>-<YYYYMMDDTHHMM>.<ext>`；禁中文名/版本号混入 | D-34.2 |
| `CHK-ZIP` | 仓内不得有裸 apk；zip 必含 `<name>.apk` + `SHA256SUMS.txt` | D-07b |
| `CHK-TRIPLE` | `version.properties` 的 Name/Code 必须出现在 `RELEASES.md` 表顶 | D-32.7 |
| `CHK-ARTIFACT` | 单头答得出交付三件（通道/格式/命名） | ①′ |
| `CHK-RULES` | 单头 `rules_used` 非空，且每条能在本规则正文唯一定位 | D-32.7 |
| `CHK-PATH` | 落库路径无中文、无版本号混入、无绝对路径 | D-34 |

三态**不折叠**：`PASS` / `RED`（带病号，如 `病16`）/ `UNKNOWN`（缺输入，等于没闸，不得当通过）。末行固定 `红 N · 无法判定 M · 通过 K`；退出码 `0` 全绿 / `5` 有红 / `3` 仅无法判定。红项即停（`BLIND_START`）。

两条硬约束：

- **第零步：身份闸（v1.33）。** 开工第一条命令必须是 `bash protocol/bin/identity-gate.sh <工程>`，验「我在册吗、我有交付格吗」，再去拉令。判据：工程在 `protocol/projects.json` 登记 **且** hub 仓存在 `origin/inbox/<工程>`；任一不成立即 RED，禁止开工。起因实证：netdisk-app 这个身份**在册外开工近一个月**（v0.7.111、27 条欠账），到交付才被 D-01 判 `NO_RECEIPT`——六道 CHK 全在**产物侧**（命名/zip/版本/三件/rules_used/路径），**身份侧零检查**，所以"我是谁"这一查从没发生过。这是「被拒才知道」的第 N 次同型复发，只是位置从出包换到了交付。
- **双臂：既挂钩子，也能手工跑（不是二选一）。** v1.28 用实证定论，不再含糊。钩子在本生态**真实生效**，已两次现场取证：① iAn 云电脑会话被 `G9`（机检列白名单）拦截，reason 写明"机检列须为 ⏳/✅全绿/⏳待构建 之一"，施工方按 B-10 读 reason 当场改回 ⏳（2026-12-10 02:47）；② `parallel_guard`（B-04 并行纪律）连续 5 批单发即 deny，阈值随拦截次数递减至 2，reason 为"能并行的必须并行，判断标准——后一条参数是否依赖前一条输出"。但钩子**按宿主分层，不是全局常开**：
  · 施工会话（iAn / 520Pro 云电脑，有 CWD 与 `~/.codebuddy/`）→ **ALIVE**，实证拦截；
  · 审计 MainAgent 会话（本审计机）→ **不加载**：心跳账 mtime 停 2026-12-08 19:59，账本无真实 session id，今日两次触发零新增，selftest 名（prove-x / t-l3-trace）才是记账者；
  · 手机原生 App（无 CWD、无 `~/.codebuddy/`）→ 钩子无从谈起。
故两条都要：① 任何机位一条命令手工能拉起；② `PreToolUse(Bash)` 拦「未带 `--preflight` 就跑 `pkg/ship/publish`」。**观测纪律（防病15）**：审计侧看不到钩子记账，不等于施工侧钩子没跑——判"钩子生效没有"只认施工会话自己的 `--probe` 与心跳账，禁止用审计机的观测推广到施工机。另记：两台通用层已分叉（本审计机 `guard_cmd` 只到 G8，iAn 侧有 G9），通用层同步是独立欠账。
- **探针判据必须中性。** 判"钩子活不活"只可用**机制级判据**——心跳账 `calls` 增量、或 G1 这类三台同源都有的通用规则；**禁止**用"某只特定钩子是否拦了某条命令"来判断机制活性。2026-12-10 实测反例：给 520 的探针用「裸跑 `pkg.sh` 是否被拦」，而 `preflight_gate` 当时只装在审计机（02:40 才写），520 必然 `RAN_NO_HOOK` → 判 `HOOK-DEAD` → 误判。误判的代价不是"少拦一次"，是"把一条已成立的强制力判成不存在"。中性探针见 `protocol/bin/probe-hook.sh`，三态 `ALIVE / ABSENT / UNKNOWN`，单次不增记 `UNKNOWN` 而非 `DEAD`。
- **钩子生效条件（四前提 + 一判据，v1.30 实证定论）。** 「装了钩子」与「钩子在跑」是两件事，本生态踩过三种假安全：以为配了就有人拦、以为没记账就是死了、以为对方能看到。生效条件：
  · **P1 有脚本**：`~/.codebuddy/hooks/*.py` 存在且可执行；
  · **P2 有条目**：`~/.codebuddy/settings.json` 的 `PreToolUse` 挂上对应 matcher（Bash / Write|Edit / Agent / TaskOutput）；
  · **P3 宿主对**：运行时必须是工具级 hook 的加载者。审计机实测 `PreToolUse` 有 9 条、脚本齐全、但 `calls` 恒为 512 不增，环境里只有容器生命周期的 `RUN_HOOK_INIT` / `SANDBOX_SHUTDOWN_HOOKS`，没有工具级链路 → **配置齐备而完全不生效**，是最危险的一种；
  · **P4 未豁免**：会话非 `automation`、未置 `PARALLEL_GUARD_OFF=1`。
  · **判据 J1**：跑一次**自己不写心跳账**的动作（如 `protocol/bin/probe-hook.sh`），看 `calls` 是否增。增 → P3 成立、钩子真在跑；不增 → 即便 P1/P2 全绿也只是摆设，必须当无臂处理。
四前提里 P1/P2 可自查，**P3 只能靠 J1 试出来**——这就是为什么"配置审查"永远替代不了"活性探针"。
- **记账语义三分类（v1.31 实测，判活的硬前提）。** 三只钩子的心跳账不是同一种账，混算会得出反向结论：
  · `guard_cmd.py` —— beat 只在 deny 分支（`575` 行 `blocked=True` 硬编码）→ **calls == blocked 恒等**，**不拦就不记**。它的 calls 只反映"拦过几次"，绝不反映"被调过几次"，**禁止用于判活**；
  · `parallel_guard.py` —— beat 在正常路径（`201` 行）→ **每次 Bash 都记**，是唯一可靠的活性计数器；但 `CODEBUDDY_SESSION_TYPE=automation` 时直接 `return 0`，automation 会话里同样不记；
  · `stop_guard.py` —— 会话收尾才记，不能做即时判据。
故判活顺序：**① 是否被拦（被拦即加载，不必看账）→ ② parallel_guard 增量 → ③ 其它一律不作数**。跨 hook 求和（v1.29 `sum(calls)`）是错的：它把"只在拦截时记"混进"每次都记"，把 DEAD 和 ALIVE 搅成一个数。
- **归因链已闭合：不记账只能归因"未派发"（v1.32 实测）。** 曾怀疑"是不是没接线/插头不匹配"。实验推翻：`parallel_guard.py` 对 payload **不挑食**——带 `transcript_path` 记（405→406）、不带也记（406→407），缺字段不会静默失败；`guard_cmd.py` 只看 `command` 字符串，同样不挑。既然脚本对输入格式宽容，那么"平台跑了命令而 calls 不增"就只剩一个解释：**平台没把事件派给钩子**（插座没电，不是插头不配）。因此归因顺序固定为：① 手动喂 stdin 能拦能记 → 脚本层通；② 配置有条目 → 接线层通；③ 实测命令执行而计数不动 → **派发层断**，不得再往"脚本 bug / payload 不匹配"上引。
- **经验入池三条硬约束（v1.34，实测定论）。** 实证：审计侧在 `delivery-hub` 写 10 次 `Lesson: 病16（第k次）`，`520pro` 的 `exp_distill` 一条也扫不到（`git log --all --grep` 空）；手动在台账加 `## 病16` 后派生 63 条，病16 仍命中 0——**登记≠入池**。三条：
  · **① 写对仓**：`Lesson:`/`Reuse:` 只对**经验 owner 仓**（520pro）的 `exp_distill` 有效；写在协议仓等于废纸，记 `NO_LESSON`。
  · **② 同轮同仓**：台账 `## 病N · …` 登记与引用它的 `Lesson: 病N（第k次）` commit 必须同仓同轮；缺一方即不入池。
  · **③ 丢弃必报**：`exp_distill --apply` 必须逐条打 `DROPPED <id> WHY:<台账无此病号|无落点|幂等>`，末行 `派生 N ｜ 丢弃 M ｜ 幂等 K`，并提供 `--strict`（有丢弃即 exit 5）。
  另：**病号不得自编**。写 `病N` 前先 `grep '## 病N' docs/通病台账.md` 核到，核不到即"新病待登记"，不得直接引用。
- **探针与取证产物必须落仓。** 任何探针、`--preflight`、对账、复算，输出一律写进仓（`verify/probe-result.txt` 或回执），**对话里说"已完成 / 已跑过"不构成交付**（Git 侧无提交即视为未交付）。这条与"被拒才知道"同源：做完不落仓，等于没做——审计侧看不见，事后无法复核，也不会进病号台账。
- **判红不自己记账。** 本闸不写 `experience_recurrence.json`（禁第二本账）；只打印记账口径 `Lesson: 病16（第K次）<症状> <修法>`，由施工方 commit trailer 落账，再经 `exp_distill --apply` 派生入池。

**② 三行复述，复述与判据不符即停。**
```
做什么：<一句话>
算完的标准：<第①步打出来的判据原文>
产物路径：docs/交付/logs/<DLV-ID>/ 或 docs/交付/<DLV-ID>.md
```
复述错了当场纠，不许"先做着看"。

**③ 小步。** 一个 commit 只做一项、只动一处逻辑；每改一处就跑同一条判据命令，不许攒到最后跑。红了先二分定责：**改前基线是绿的、现在红了 → 活错**；**改前基线就红、但手工走正确路径能绿 → 闸错**。定完再动，不许两头乱改。

**④ 停手三条（接 D-30）。**
- 同一判据连红 3 次 → 停，写"卡在哪 / 试过什么 / 差什么"，等指令
- 15 分钟无命令产出 → 视为空转，只许写一行卡点，不许继续"思考"
- 同一错误重试 2 次仍红 → 写 `UNKNOWN` + 错误原文，停

**三指标（每单必填，进 PROGRESS.json）。**
`first_pass`（首次提交即 PASS：true/false）｜ `blocked_count`（本单被判红次数）｜ `blind_minutes`（无命令产出的分钟数）。
判据：连续两单 `first_pass=false` 且 `blocked_count>=3` → 该机位暂停领新单，先做流程复盘；`blind_minutes` 单轮 >15 → 该轮记 `IDLE_THINKING`。

**实例**：520 在 12-09 收到"开工"后先输出"深度思考"（无任何命令产出），再读 hook 旧锚点报"无可施工待办"——正是 `blind_minutes` 超限 + `STALE_ANCHOR` 的复合案例；iAn 同轮直接拉令，`first_pass=true`。

## 十三 产物出口与交付纪律（v1.13）

**D-33.0 基线先行。** 立任何新规矩前，先取三件现状：**数量**（产物区多少 / 仓内多少）、**位置**（文件在哪）、**实例**（一件具体反例）。取不到基线不许立规、不许派单。基线写入 `audit/产物区基线-<日期>.md`，只追加不改历史（D-29）。起因：本轮先立 D-33 再派单，用户当场指出"规则有了，你不看就开工"（P-020）。

**D-33.1 出口单一。** 给用户的任何文件、页面、链接、图片，只能由审计方统一交付；施工方在自己会话里**不得推送任何产物**。

**D-33.2 禁自建看板。** 看板唯一地址见 D-32.7；任何角色不得生成第二份"施工看板"页面/html/md 发给用户。实例：iAn 自发《施工看板-v2-可交互.html》23.4KB，仓内无此文件，已判作废。

**D-33.3 落仓不落区。** 交付件写进仓 `docs/交付/`，单里给路径；不占用户产物区、不刷用户文件列表。

**D-33.4 三类判据（机检口径，照此执行）：**
- **4a 无同名**：产物区有、仓内 `ls-tree` 找不到同名 → 自发嫌疑。
- **4b 同名不同内容**：仓内有同名但 sha256 不符 → 红 `COPY_DRIFT`。
- **4c 未登记**：仓内无同名且工单里没登记 → 红 `SELF_PUBLISH`，该文件当场作废（不计交付、不作证据）。
- **4d 空件**：登记在仓但 size=0 → 红 `EMPTY_RECEIPT`（同 D-24.R）。

**D-33.5 例外。** 仅当用户在对话里明确说"把这个发给我 / 发到这个会话"，且该文件已在仓里可定位，才允许发，且只发那一个。发前贴 `sha256`。

**D-33.6 产物区不作证据。** 审计方判定只看仓内（`git show <ref>:<path>`）；产物区文件不可追溯，一律不作证据（与 D-27 同源）。

**D-33.7 交付件三证。** 每份交付件在单内登记三项：**仓内路径** + **sha256** + **size**。缺任一 → `NO_ARTIFACT`，该件不算交付。审计方复核时逐件核这三项，不看描述。

**D-33.8 发布权。** 只有审计方能发布页面/链接给用户；看板发布固定一个地址（D-32.7），不重复新建 app。

**判据汇总。** `SELF_PUBLISH`（4c）/ `COPY_DRIFT`（4b）/ `EMPTY_RECEIPT`（4d）/ `NO_ARTIFACT`（缺三证）任一命中即该单判 PARTIAL 上限；复核单必须写明命中哪一条。

## 十四 产物落库路径与命名（v1.14）

**D-34.1 四类路径，只认这四类。** 任何产物必须落在下列四类之一，别处一律不算：

| 类 | 路径 | 放什么 |
|---|---|---|
| ① 单本体 | `docs/交付/<DLV-ID>.md` | 交付单正文（一张单一个文件） |
| ② 单内日志 | `docs/交付/logs/<DLV-ID>/` | 该单跑出来的日志/自测输出/核对文本 |
| ③ 报告成品 | `docs/交付/报告/<YYYY-MM-DD>-<主题>.md` | 盘点、复盘、方案、审计答复这类"给人看的成果" |
| ④ 大件 | 不发仓，走 release/tag | APK、zip、安装包；单内登记三证 + 存储位置 |

**D-34.2 命名。** `<用途>-<YYYYMMDDTHHMM>.<ext>`，例：`selftest-20261209T2301.txt`、`gate-neg1-20261209T2305.txt`。
禁：中文名、随机名（`新建文件`、`tmp1`）、空格、带版本号混进文件名（版本写在单里，不写文件名）。

**D-34.3 三证必在单内。** 每件产物登记：`路径` + `sha256` + `size`。与 `docs/交付/logs/<DLV-ID>/SHA256SUMS.txt` 必须一致（该文件由 `sha256sum *` 生成，一行一文件）。

**D-34.4 禁区。** 禁落 `/tmp`、工作区根目录、`docs/` 下的临时位置、用户产物区。发现即 `WRONG_PATH`。

**D-34.5 在途单按新规。** 本规则生效时未交的单，产物路径照 D-34.1 改；已写在旧路径的，单内加一行"路径更正：旧→新"，不许悄悄搬。

**D-34.6 判据（机检口径）。**
- 单内每个 `artifact_path` 必须能匹配四类路径的正则之一，否则 `WRONG_PATH`；
- `git ls-tree -l <ref> <path>` 须命中且 size>0，否则 `NO_ARTIFACT` / `EMPTY_RECEIPT`；
- `git show <ref>:<path> | sha256sum` 须等于单内登记值且等于 `SHA256SUMS.txt` 对应行，否则 `COPY_DRIFT`；
- 大件（④）须给 release/tag 名 + 存储位置 + 三证，缺一 `NO_ARTIFACT`。

**D-34.7 目录自检。** 单内附 `git ls-tree -r -l <ref> docs/交付/logs/<DLV-ID>/` 原样输出，审计方照此逐件核，不看描述。

**D-34 附：云侧落库（v1.21，不新增条号）**

交付件过去只落仓，用户要看「交没交、交在哪」只能靠问。现在**双落**：仓内一份（证据用），**豆包资料库（Library）**一份（用户看得见、可归类、可搜索）。

> 名称与通道：产品入口是豆包 App「发现 → 资料库 → 我的资料」（英文 Library），不是飞书云文档。**审计方不可用 `lark-cli drive` 代操作用户资料库。** v1.21 曾写「两者底层为同一套存储」，**该表述 v1.65 作废**：2026-12-17 实测，审计侧 lark-cli（identity=user）看到的是豆包办公租户的空骨架——`01-知源App-iAn`（`VMh6f0CyflWXUYdO7MQcZyqq6sf`）只有两个 zip、`02-知源App-AppV2`（`AK7gff2XMlQnC1dOm3Jcpnqz64V`）与 `04-交付中枢-审计`（`DTWRfWf6Clc5QGdG282cawGW6qe`）均为空，搜 `00-先看这个`、`交付单` 零结果；与用户手机资料库里施工方落的 node（如 `2Vi4FOBZhwPWFXjWM1j5pT`）不互通。故 `lark-cli drive` 只作用于审计方自己租户，不得被理解成可读、可删用户资料库；对外一律称「资料库 / Library」，不许写成「飞书空间」。

**① 路径写死（名字级，不绑 token，不许再发明）。**

```
Library / 我的资料 / <项目夹> / <类别夹> / <文件名>
```

项目夹（用户已建，直接使用，不许另开平级夹）：
`01-知源App-iAn` ｜ `02-知源App-AppV2` ｜ `03-520Pro` ｜ `04-交付中枢-审计`

类别夹（施工方各自建一次，**名字写死**，建完把路径报回来）：
`01-交付单` ｜ `02-日志`（其下建 `<DLV-ID>/`）｜ `03-报告` ｜ `04-大件`

**D-34 附①机检（v1.64，不新增条号）。** 目录名不许自己发明，两条机检：
- `WRONG_CLOUD_PATH`：单内 Library 夹路径必须匹配 `/我的资料/(01-知源App-iAn|02-知源App-AppV2|03-520Pro|04-交付中枢-审计)/0[1-4]-[^/]+/`，不符即红，**该件不计交付**（不是 PARTIAL）
- `CLOUD_PATH_NOT_REPORTED`：五证里「Library 夹路径」字段为空、或写"已上传/已落库"而无具体夹路径 → 红（"建完把路径报回来"这句从此有闸）
- 类别映射写死：回执→01-交付单｜规划、人话版→03-报告｜判据脚本、代码快照→04-大件｜「00-先看这个」取消

真需要新分类：只许 `05-…` 起，先报后建；禁止「报告/成果报告/汇报」同义分叉。

**② 谁写：施工方本人，审计方不代落。** 实测事实：审计侧登录的是**豆包办公租户**，与用户手机里的资料库（Library）**不互通**——用户 App 里的 `DLV-iAn-20261208-006.md` 在审计侧 `drive +search` 搜不到；审计侧推进去的文件用户 App 也看不到。所以：
- 施工方在自己账号的资料库里建夹、上传，**这是唯一有效通道**
- 审计方不 push、不代建、不转述；发现审计侧出现同名夹，一律删掉（那是第二套路径）

**③ 五证回执（D-33.7 三证扩到五证）。** 每件交付必须给：
`仓内路径` + `sha256` + `size` + `Library 夹路径（我的资料/03-520Pro/03-报告）` + `文件名`
可选加强项：该文件的分享链接（若 App 能生成 doubao.com 链接），审计方拿到可尝试直接读取。

**④ 核验判据。** 审计方无法直连该 Library，核验只认三样：回执五证齐全 + 同一文件 sha256 与仓内一致 + 用户抽查截图。声称「已落库」却给不出夹路径与文件名 → `NO_CLOUD_PROOF`，该件不计交付。**不许**用「我上传了但你看不到」当解释。

**D-34 附①-④ 之附（v1.65，不新增条号）：doc 类节点按 `NORMALIZED_MATCH` 判。** 实测（DLV-AppV2-20261216-089）：doc 类 node 上传时通道自动在相邻列表项间插空行、去文件末尾换行，逐字节 sha256 与仓内永不相等（七件逐字节 7/7 MISMATCH、规范化后 7/7 相同，逐件三值见该单 `docs/交付/库内字节比对报告.md` §2/§3）。故：
- 五证④「sha256 与仓内一致」对 `document` 类 node 按 **NORMALIZED_MATCH** 判：库内正文与仓内文件各自「去行首行尾空白 + 去空行」后 sha256 相等，即算内容一致；
- 回执必须写明 `NORMALIZED_MATCH（库内排版规范化，非逐字节）`，并贴三值（仓内 sha256 / 库正文 sha256 / 规范化 sha256）；只写「sha256 一致」＝ `FAKE_PROOF`（冒充逐字节）；
- `drive`/`file` 类（zip、kt、json 等二进制）原样落库，仍按逐字节 sha256 判，不得套用本条。
理由：v1.64 ④ 字面要求逐字节，而 doc 通道天生做不到——等于判据永远红、谁交都过不了。

**⑤ 用户怎么查。** 直接打开 `我的资料 → <项目夹> → <类别夹>`，东西在那就在那；这比搜更快。

**⑥ 禁。** 禁往 Library 根或「我的资料」根扔文件；禁建与项目夹平级的散目录；禁同一件在三个地方各放一份（双落＝仓一份 + Library 一份）。

**D-34 附二：业务产物只落业务仓，hub 只收单与规约（v1.56，不新增条号）。**

交付单头 `commit` 必须指**业务仓**（`protocol/repo_map.json` 里该项目对应的仓），且该 commit 必须能在该仓 `git cat-file -e` 取到；脚本、清单、CHANGELOG、补账表这类产物一律不落 delivery-hub —— hub 的 `inbox/<项目>/` 只收 DLV / INSTR / NOTICE / RK / RPT 五类文本单。

判据 `HUB_ARTIFACT`：hub 任一分支的提交新增/修改了 `inbox/` 下非上述五类 `.md` 的文件（`.py/.sh/.kt/.java/.jsonl/.patch` 等）→ 红。

**实例（2026-12-11 两起，同型）**：① 520 的 `DLV-520-20261211-063` 把 INVENTORY.md、test_rule_negative.py、COMMIT-BACKFILL.md、CHANGELOG 全提交进 `inbox/520`（提交 `3991ef5`，5 文件 499 行），520pro `origin/main` 四份一个都没有；② iAn 的 `DLV-iAn-20261211-080` 提交 `0603502` 只改了 `inbox/iAn/DLV-iAn-20261211-080.md` 一个文件，单里称 B1-1/2/3 PASS，zy4 里 `verify/sec1_layer_check.py`、`verify/ticket_gate.py` 均不存在、提交也不在 zy4。两份单自判 PASS/PARTIAL 均不成立，判 RETURN。

同源：「Git 无提交即未交付」。落错仓与未落仓等价——都是"单里说做了，仓里查不到"。


**D-32.8 唤醒词不等于查业务。** 「拉看板 / 查进度 / 看进度 / 进度咋样」只指**施工看板**（D-32.7 固定地址），**不得**解释成：查云端数据库卡片、查探源司 6 库、查项目卡、查版本表。命中后只回那一行链接；若用户另说要"看库卡/看版本表"，那是另一个动作，与唤醒词无关。
实例（反例）：520 收到「查进度」后回了 6 张云库卡（520 v0.8.92-dev / 520pro v0.8.89 / probe_readonly / 520能力生态 / i安 v0.2.25 / 知源网盘 v0.7.111），并称"无超 7 天卡片"，**没有回看板链接**——判 `WRONG_BOARD`。

## 十五 沙箱易失与冷启动自愈（v1.16）

**D-35 附：新人接入唯一入口（v1.37，不新增条号）。** 新人/新工程加入，只准走一条命令：

```
bash protocol/bin/join.sh <工程名> <你的仓路径>
```

四步：① 在册校验（不在 `projects.json` 直接拒，新增须 FT 票 + 用户 AUTHZ）→ ② 拉真源（复用 `bootstrap.sh`）→ ③ 规则闸（`rules_gate.sh` 三处一致）→ ④ 输出 AGENTS 三行（引用 + 四数命令 + 排期规则）。

**铁律：AGENTS 里禁止复制规则条文正文，只准写「引用 + 校验命令」。** 抄正文 = 制造第二个真源，抄完那一刻就开始与真源分叉（今日三个版本号并存即实例）。判据：AGENTS 内出现连续 80 字以上与 `DELIVERY-RULES.md` 相同的正文 → `COPIED_RULE`。

**D-35.1 易失声明。** 任何机位的本地文件都可能被清：工作副本、`/tmp`、家目录、常驻入口，甚至整个沙箱重建。**只有远端 git 是持久的**。这不是故障，是前提。

**D-35.2 每轮先冷启动。** 开工第一步固定：
```
bash <(git -C <hub> show origin/main:protocol/bin/bootstrap.sh) <项目>
```
或直接 `bash protocol/bin/bootstrap.sh 520|iAn`。它做三件：仓在就 fetch、不在就 clone；打出 `rules_version` 前三行；列出 inbox 最近三张令。**不依赖任何本地缓存**。

**D-35.3 常驻入口不是真源。** AGENTS.md / 常驻指令只是加速层，丢了不构成事故，但有义务重建。真源永远是 `origin/main:protocol/DELIVERY-RULES.md`。

**D-35.4 未推即丢。** 任何账、单、产物必须当轮 `commit + push`。只写本地 = 下轮必丢。503 等外部故障允许写 `*-pending.json`，但必须当轮推上去并在单内标 UNKNOWN。

**D-35.5 冷启动判据。** 审计方可随时要求"冷启动测试"：清掉本地工作副本（保留证据目录）后，该机位须在 5 分钟内恢复到"知道最新 rules_version + 最近三张令"。做不到即红 `NO_BOOTSTRAP`。

**D-35.6 沙箱体检。** 每机位须交一份重置证据：`uptime`、`/workspace` 各目录 `ctime`、关键文件 `mtime` 分布、shell history 最早一条、日志首行。审计方据此判该机位易失周期（每轮清 / 每会话清 / 常驻）。


**D-35 附：机位持久性不是统一的（v1.23，实测更正）**

同一个词"被清"，在三个机位是三种事实，不许互相套：

| 机位 | 实测 | 依据 |
|---|---|---|
| 审计侧 VM | **容器根每会话重建**（`/`、`/etc/hostname`、`/proc/1` 同刻 = 会话开始）；家目录持久；`/tmp` 回到镜像状态 | 2026-12-09 23:00 实测；探针同会话内不清 |
| 520 云电脑 | **常驻单卷，从未被清** | `.git` mtime 12-08、reflog `clone from …` 未删；014/015 交付物仍在；transcript 单卷从 11-18 写到 12-10 |
| iAn 云电脑 | 家目录多会话并存（12-08 起持续） | 其自报 + AGENTS/PROGRESS 连续 |

**由此两条**：
1. **不许拿一台机位的清理经验推断另一台**。审计方 2026-12-09 曾据自己 VM 判"`/workspace` 每会话重建"，520 用 `.git` mtime + reflog 反驳成立——**该结论对 520 机位无效**，已作废。
2. 判"是否被清"只认三件本地证据：`.git` 目录 mtime、`reflog` 尾部两条、交付物是否还在。**cwd 落在非 git 目录导致的 `rev-parse` fatal，不是"仓被清"**（520 12-09 的真实原因就是这个：cwd 在网盘仓，fatal 属于网盘目录）。

**D-35.7 规则生效与清空的关系。** 清空**不影响**规则生效——只要每轮 bootstrap 从远端取。清空影响的是：①本地未推的账（必丢）；②常驻唤醒词（丢则下轮不自动跳，需重建）；③本地 clone（丢则拉不到令，bootstrap 会补）。


---

**D-36 三次法：同一个错第三次不再退回，收自证权（v1.57，新增条号）。**

三次法只对「同一判据 + 同一失败原因」计数，**换说法、换壳重犯算同一个**（典型壳子：从抄表达式改成只咬末端，从把行搬错位置改成搬到另一处错位置）。

| 第几次 | 处置 |
|---|---|
| 第 1 次 | 退回，给证据，要求改产物 |
| 第 2 次 | 退回，**要求改机制**：把「审计提醒」变成机检或行为判据，单里须写「这类事以后你怎么防」 |
| 第 3 次 | **不再退回**，三件同时生效 |

第 3 次的三件：

1. 该项判 `FAIL` 写入账（不再用 `COND-PASS` + 留一笔这种软化处理）。
2. **收回自证权**：该判据改由审计侧机检，`accept.sh` 直跑（或落进闸），施工方只交「能被闸咬住的产物」，不再交「我认为做到了」的说明。
3. 该类能力降级：后续同类活，先过闸才准开工，不许边做边说。

**记账字段**：`audit/JUDGMENTS.jsonl` 每行新增 `repeat`（整数，本判据第几次同因失败）。`repeat=3` 时 `verdict` 必须为 `FAIL`，且交付单正文须出现「自证权已收回」字样；缺任一项即 `REPEAT_UNCAPPED`（与 D-27 判据瑕疵同级，挂 accept.sh）。

**反例边界**：第三次是「做对了」→ 计数清零，不升级，且这一笔要在账里写明「第 3 次已咬住」，避免下次被误按累计失败处理。

**禁止**：

- 禁把「同一次失败拆成两个不同判据」来绕过计数（拆判据须在账里显式声明拆分理由，否则按同一判据计）。
- 禁在 `repeat=3` 之后继续「再给一次机会」——第四次机会只能来自审计侧改判据本身，不能来自施工方再交一版。
- 禁拿「这次我改进了方法」当不升级理由：方法改进只在第 2 次有效，第 3 次之后看结果不看说法。

起因（2026-12-11）：同一天三件事各占一级。判据半咬在 V2 身上走了三次（抄表达式 → 只咬末端 → 行为级，第三次咬住后清零）；520 入池行位置第 1 次在 front-matter、第 2 次搬到正文首段、第 3 次仍在第 19 行、第 4 次由审计侧直接改（第 3 次本应判 FAIL 收权，当时判了 COND-PASS 留一笔，属软化过头）；520 自 12-10 定「拉令回帖三行」起，后续 11 份单零拉令证据，而我方只把要求写在 NOTICE/RK 文字里、未落闸，063 round3 缺 `instr_sha`、`ts` 写为 `T0616` 时我仍判 COND-PASS。结论：要求只写在文字里，等于靠审计记得；审计忘了，就等于没有要求。


---

**D-37 卡点两次法：同一卡点第二次必须出根因，不出根因不许开工（v1.58，新增条号）。**

「卡点」定义（六类，命中任一即算）：

| 类别 | 现象 |
|---|---|
| `CH_CMD` | 拉不到令：head 不动、watch 不触发、mirror 落后、分支取不到 |
| `CH_ID` | 拿不到身份：无钥匙／token 失效／whoami 不认／角色未赋值 |
| `CH_REPO` | 仓拿不到：clone 失败、远端拒绝、权限 403、仓被清 |
| `CH_ENV` | 环境缺依赖：SDK 缺、网络不可达、磁盘满、进程起不来 |
| `CH_INSTR` | 令文自相矛盾：两条要求互斥、判据无法执行、缺定义 |
| `CH_TOOL` | 判据/脚本跑不通：脚本自身报错、参数不认、依赖缺失 |

**处置阶梯**：

1. **第一次卡住** → 30 分钟内必须报 `CAP` 单，三行不许少：卡在哪一步（命令原文）、报错原文（不转述）、已试过什么（试了几次、每次结果）。**禁静默等待**——等审计发现、等用户催、等下一轮，都算违规。
2. **同一根因第二次**（换报错文字、换命令、换分支但仍同一根因，算第二次）→ 必须交 `RCA` 单，五段齐：
   - 根因层级：`通道 / 身份 / 仓 / 环境 / 令文 / 工具` 选一个，并说清是哪一层、哪个具体环节
   - 证据：命令 + 原始输出（贴文本，不写"我验证过")
   - 机制级修法：改的是机制，不是这一次的运行
   - **同因覆盖面**：列出还有哪些项目／哪些环节会因同一根因卡住（这一项必须写，不许空）
   - 复发预防：下次怎么在 30 分钟内自己发现，而不是等别人问
3. **RCA 未交、或被审计侧判不合格** → 该项目 `HALT`：
   - 审计侧不派新单（已派未开工的挂起）
   - 施工方不许开工，不许"边排查边做别的"
   - 状态挂到 `STATE.json`，恢复须审计侧书面解除

**不合格根因（直接退回，不许当理由）**：

- 「重试一下就好了」——这不是根因，是现象
- 「环境问题」四个字不指向具体环节
- 只修自己项目、不写同因覆盖面（明知道 iAn 同型好过、520 还卡，却只对自己的仓做处理）
- 把根因归结为"审计侧没告诉我"而没有自查动作（拉令失败第一件事是自己核对 head，不是等通知）

**审计侧义务（不履行同样是违规）**：

1. `audit/BLOCKS.jsonl` 每条记：项目／类别／首次时间／`repeat`／CAP 或 RCA 单号／状态（open/closed）。
2. **超时自动检测**：每张 INSTR 下发后，若该项目在 2 小时内无任何提交或回执 → 自动记一条「疑似卡点」（repeat 计数），不再靠人想起来。
3. **共性排查一次覆盖全部项目**：同一根因在 A 项目解决后，必须在同一轮核查 B/C 项目是否同因，禁"A 修好了、B 下次再说"。
4. 禁把"施工方说没问题"当解除依据：解除 HALT 要看到 RCA 的机制级修法在仓里可 `cat-file -e` 取到。

**与 D-36 的分工**：D-36 管"交付物同一个错第三次"，D-37 管"开工同一个卡点第二次"。两条都指向同一件事——**同型问题不许靠重复劳动解决，必须换机制**。

起因（2026-12-11）：12-10 520 找不到身份卡了数小时；12-11 拉令读到旧令卡住、11 份单零拉令证据。两次都是施工方静默等、不报不查，审计侧等到用户催第三方（iAn）去查才知道。用户原话：「同问题遇到第二次必须排查，必须上报，不解决不许开工」。


---

**D-37 共性排查：同一个问题第二次就停开工（v1.58，新增条号）。**

D-36 管的是「第三次收自证权」；本条更早——**第二次就必须停**。两条并存：D-37 先拦，D-36 后收。

## D-37.1 什么算「同一个问题」

按**根因**归类，不按现象名归类。不同名目的卡点，若根因相同即同一类：

- 「拉令拉不到」与「找不到身份锚」→ 若根因都是「卡住不查、不报、闷头补丁」，记同一类（SILENT_STALL）。
- 每类给一个 `type` 码（如 `SILENT_STALL` / `FORMAT_REPEAT` / `CHANNEL_STALE`），台账按 `type` 聚合，不按单据聚合。

## D-37.2 第二次出现的三个强制动作

1. **查根因**：交 RAM（Root-cause Analysis Memo），五要素缺一不可——现象、时间线（何时开始卡/卡多久/何时自报）、根因、**为何没早知道**、防复发措施。
2. **上报**：进 `audit/COMMON-ISSUES.jsonl`（`cid/type/title/first_seen/occurrences/status/blocking/root_cause/why_not_known`）。上报由审计侧代记，但 RAM 必须由施工方写——**屋里没人自己能查的根因，不算根因**。
3. **停开工**：`common_gate.py <项目>` 返回 `rc=9 NO_PREVENTION` 即禁止开工。解除条件三条同时成立：RAM 交齐、根因经审计侧确认（不是它说是就是）、防复发落成机检（脚本或闸，不许是「以后注意」）。

## D-37.3 交付单新增必填段

每份交付单必须有「卡点与自报」段：本轮卡了什么、从何时卡到何时、**何时上报给谁**；没有卡点必须显式写「卡点：无」。缺此段即 BLOCK。

理由：卡点不被记录，就等于没发生过。审计侧只能看到成品，看不到「它在这三小时里卡住了、且没告诉我」。

## D-37.4 禁止

- 禁「先开工后补 RAM」：`common_gate` 不通过时任何施工动作都算违规，产出一律不验收。
- 禁把根因写成现象复述（「因为拉不到令所以卡住」不是根因）。
- 禁只改现象不改根因就申请解除（例：把入池行搬对、但「三次都自称已归位」的行为模式不改，CI 不解除）。
- 禁由审计侧代写 RAM：审计侧可以代记台账、可以确认根因，但不能替它写「我为什么没早知道」。

起因（2026-12-11）：用户原话——「今天是拉令，明天遇到同一个问题，他仍然还卡着，你同样不知道问题，他同样不找原因，要不是我让 iAn 去查，我都不知道咋回事，昨天找不到身份就卡了几个小时。同问题遇到第二次必须排查，必须上报，不解决不许开工。」


## D-37 附五：收单与判定分离（v1.59，不新增条号）

**闸只能拦结账，不能拦上报。**

1. **收单不设门槛**：任何单——格式缺项、共性未清、欠账未补、ts 写错——一律先进账，再判定。缺什么就判什么，不许以「不合格」为由拒收或让单留在门外。
2. **判定不留情面**：收进来照判 FAIL，缺字段记 FAIL、共性未清记 FAIL、账缺记 BLOCKED。判罚照样入 `audit/JUDGMENTS.jsonl`。
3. **闸的作用域只有三个**：结账、开工、解除。`common_gate.py` 的 `rc=9` 冻结的是「开工与结账」，不是「交单」。
4. **禁止以「不验收」代替「判 FAIL」**：说「你现在做什么都不验收」会让施工方得出「交也白交」的推论，然后不交——这等于审计方亲手关掉自己的观察面。正确表述是「照收照判、结账冻结」。
5. **无单本身要判**：不交不是「没消息」，是 OVERDUE/ABSENT，要入账（`common_watch.py`）。

**为什么**（2026-12-11，用户驳回原设计）：「你阻止他交单就是错误的，他交不了单，你收不到单子，你就发现不了问题。」
一句话：**收单门槛越低越好，判定门槛越高越好。** 两件事一旦混在一个闸上，闸就成了消音器。

## D-38 判罚入账：留一笔也必须进账（v1.60）

**凡是判了红，就把红项写进 `criteria_failed`；只在正文说一句「留一笔」等于没判。**

1. **非 PASS 强制列项**：`verdict` 为 `RETURN` / `FAIL` 而 `criteria_failed` 为空，视为**未入账**，机检直接报（`judgment_account.py` rc=2）。
2. **COND-PASS 带瑕疵必须列**：条件通过但有瑕疵项（未过、留一笔、暂不计、待补）一律写进 `criteria_failed`；只写在 `basis` 里的话，矩阵与共性台账都看不见。
3. **入账与判定分开记**：入账不改判定档位——列了瑕疵仍是 COND-PASS，但这一笔会进 `ATTRIB.md` 的计数与时间线。
4. **机检落点**：`protocol/bin/judgment_account.py`，挂 `audit/accept.sh` ③b；巡检与矩阵生成前也跑一次。

**为什么**（2026-12-11 实测）：520 的入池行从 round1 就错位，我前两轮判 COND-PASS「留一笔」没写进 `criteria_failed`，于是矩阵里该簇的首次劣化点被推到 round3——**判定账看不见的东西，我在共性排查里也看不见**。
一句话：**留一笔不是宽容，是把自己眼睛蒙上。**

## D-39 核验落点必须跟交付落点（v1.60）

**核验看哪个分支，必须和施工方交在哪个分支一致；不一致判「落点错位」，不许判「未交产物」。**

1. **登记核验分支**：`protocol/repo_map.json` 每个项目带 `refs`（如 iAn = `main` + `feat/iAn-lyrics-multisrc`）。
2. **commit 存在但不在 refs 上**：核验器输出 `[ANCHOR-WARN] 落点错位`（计入 NO-ANCHOR，不判 BAD、不判未交）。判「未交」的前提是 commit 在整个仓里都不存在。
3. **落点错位的处置指向施工方合并**：要求把 feat 合进 main 并交合并 commit sha，不是重新开发。
4. **核验器落点**：`protocol/bin/dlv_verify.py` 的 `_refs_miss()`；`audit/accept.sh` ② 打印 `verify_refs=` 明示本次核了哪些分支。

**为什么**（2026-12-11 实测）：iAn 的 `verify/sec1_layer_check.py`、`verify/ticket_gate.py` 在 `origin/feat/iAn-lyrics-multisrc` 上，我核 `main` 判它「未交产物（造假）」——**一半的「未交」是我自己制造的**。
一句话：**核验口径与交付口径不对齐，审计方就会批量生产假 FAIL。**

## D-38/D-39 配套：ATTRIB 首见的两类（v1.60 读法）

矩阵时间线最后一列不再一律写「（首见）」，分两类：

- `（首见·此前正常）`：该项目此前有 PASS，到这一轮才坏 —— **真退化**，查翻转点（时间点前后对照）。
- `（首见·此前空白）`：该项目此前一次都没成过 —— **不是退化**，是能力或口径从未建立，别按退化查。

粗粒度说明：PASS 条不记判据，只能按项目维度判「是否正常过」，做不到同判据比对。

## 十六 诊断中心三条闸（D-40，v1.61 新增）

**D-40 判据随单交付。** 每个功能交付单必须同时带两件：①该功能的功能判据 ②该功能依赖的外部契约探测项。派单闸硬拦：单内出现模块 X 而无 `<模块X>` 判据 → 不开工、拒收。判据是施工方的活，不由审计侧事后补。

**D-40.1 覆盖率闸。** 覆盖率 = 有判据模块数 / 全部模块数。低于 100% 不许发版；较上一版下降即拒（`COVERAGE_LOW`）。

**D-40.2 判据锚点外移。** 判据不得只断言我方函数自洽，必须断言外部事实（接口字段名与类型、鉴权方式、错误码表、频控阈值）。外部事实首次成功即冻结为基线（`rule/contracts/<源>.json`，带 `captured_at` 与 `sample_sha`），此后每次探测做结构化 diff；冻结后只许加字段，不许删字段。

**D-40.3 四态与归属三查。** 判定增两态：`DRIFT`（外部源变更，橙）与 `ENV`（网络/账号/证书不可归因，黄）。归属口径：
- 我方本版改动触及该模块 → `FAIL`（我方改坏）
- 我方零改动且探测偏离基线 → `DRIFT`，必须点名接口与字段
- 我方零改动、探测正常而功能仍坏 → `FAIL`（我方逻辑在别处）
- 网络/账号/证书异常 → `ENV`
禁止把 `ENV` 或空集折算为 `PASS`。

**D-40.4 空集不得报绿。** 空集报 `N/A`（灰显）；连续三次空集升 `DRIFT`（多为鉴权失效返回空，不是真的没数据）。

**D-40.5 用户实测即真值。** 用户手机实测未通过即事实为坏，不得因判据全绿而改判。应用须提供「这里坏了」入口：一点落一条 pending case，并冻结当时探测值作坏样本基线；该判据此后同因复发自动红。

**D-40.6 判据随版本持续巡检。** 产物须带每日后台自检（本地跑，不需新版本），结果落漂移台账（`ts / 判据id / 状态 / 关键字段指纹`），能回答「从哪天开始不对」。

**配套机检（v1.61 起）**：`instr_lint` 第⑩条（单内模块无对应判据 → 红）；`dlv_check` 增 `CRITERIA_MISSING`；发版前置 `COVERAGE_LOW`。

**起因（2026-12-16 用户指令）**：Ai520 077A 判据 16/16 全绿、真机点「打开相机」即闪退——判据全在仓外纯 JVM probe，UI 层（权限/生命周期/取景）与外部契约零覆盖。用户原话：「我这边通过说明正确，没通过说明错误」「有些项目目前正确，过一段时间就不对了，诊断中心用以前的判据去判结果还是正确」「诊断中心要跟着具体项目同步成长」。

**D-40.7 交付闭环：实现完成即推仓（v1.62 新增）。** 实现完成 = `commit + push + 写交付单`，三者是同一个动作窗口，不设"推码令"，不设"推码待令"。push 自己的仓属默认必做，不受任何 HOLD、暂停、待令约束——被冻结的只有开工与结账判定（承 D-37 附五：闸只冻结结账/开工/解除，不冻结交单/上报）。派单模板必须含「交付=推仓三件」段（代码提交、DLV 交付单、判据 rc 原文）。分叉（本地落后/分叉于远端）必须先 `pull --rebase` 对齐再补推；禁止 force push——强推会冲掉作废单（VOID）与历史投递凭据，丢失即无法证明停过。未推一律判「未交」，不因"已做完"改判。


**D-41 双档制：坑台账与交接单（v1.63 新增）。** 起因三例实证：v2n `HANDOFF.md` 最后更新 2026-12-08、内容仍停在 v0.1.8 授权码改造，其后诊断中心四轮交付一字未记；ai520 `docs/KNOWN_ISSUES.md` 仅 13 行 1 条且是作废项，M1~M4 撞出的六个坑（is_dir/isdir 错键、`block_list=[0]` 语义、分片必须 `d.pcs.baidu.com`、md5 含非 hex 字符、判据脚本写死工具链路径、令文 §5 与 §3 打架）零登记；ai520 施工分支 `origin/ai520` 无 `START-HERE.md`，而施工方只在该分支作业。故立两档，缺一即闸红。

**D-41.1 每仓必备两档。** `KNOWN_ISSUES.md`（坑台账）与 `HANDOVER.md`（交接单）必须在**当前施工分支**内，不得只放在 main 或别支；缺任一，`dlv_check` 报 `DOC_MISSING`，该仓交付与发版闸红。

**D-41.2 坑台账六字段，填一坑写一条。** 每条固定：编号 / 现象（一句话，用户能懂）/ 根因（指到文件行或接口字段）/ 出处（哪个单或哪次交付撞出）/ 防复发判据（下次怎么机检出来）/ 状态（OPEN·FIXED·作废）。硬纪律：只增不删；作废必须留作废声明与原出处，不许静默删除；**没有"防复发判据"那一条只是故事，不算登记**。

**D-41.3 交接单八节，顺序不改。** ① 当前状态（一句话＋最后交付单号＋远端 sha）② 未填坑（指 KI 的 OPEN 项）③ 文件地图（目录管什么）④ 构建与自测命令（原样可复制，含环境变量与工具路径）⑤ 凭证位置（**只写位置不写值**，如 `~/.git-credentials`）⑥ 禁改区（保命文件清单，如 Judge/scan/transfer）⑦ 下一步（卡在谁身上）⑧ 交接时间。目的是"换人、换 IDE、换设备，零上下文即可接手"。

**D-41.4 同窗口更新。** 交付时 `HANDOVER.md` 的第 ① ② ⑧ 三节必须与 DLV 在**同一动作窗口**更新（承 D-40.7）；DLV 中出现「已修/已填坑/已整改」字样时，KI 台账当次必须新增或改状态一条，否则 `dlv_check` 报 `KI_UNLOGGED`。

**D-41.4 附：多单跨日的交接记录（FT-520-20261230-HANDOVER-MULTI）。** `HANDOVER.md` 第 ② 节的「交接时间」允许**滚动追加多条**，格式 `交接时间：YYYY-MM-DD`，一条一行，按时间正序排列，每轮交付追加一条，不覆盖历史。`dlv_check` 判定改为：① 取 `HANDOVER` 中**全部**「交接时间」匹配项；② 只要存在任一条与 DLV 交付日相差 ≤1 天，即判同窗口通过；③ 一条都对不上才报 `HANDOVER_NOT_UPDATED`；④ `STALE_HANDOVER`（D-41.5 超 7 天红）仍按**最新一条**计算。同时明确：`HANDOVER` 只保留最近 10 条交接记录，超出时由施工方人工归档到 `docs/HANDOVER-ARCHIVE.md`，不得无界增长。判据 `verify/handover_multi_check.py`（HM-1~HM-4 正反）。

**D-41.5 时效两档。** 交接时间超 3 天未更新 → 看板标 `STALE`（黄标，不阻工）；超 7 天 → `dlv_check` 报 `STALE_HANDOVER` 红。看板与巡查据此判断该仓是否在裸奔。

**D-41.6 开机自检三件（治"新环境规则失效"）。** 新机、新会话、换设备开工前必须跑完三条，任一条不过即 BLOCK 并如实报缺件名，不许以"应该没问题"开工：
① **头对齐**：`git fetch` 后 `rev-list --left-right --count HEAD...origin/<branch>` 必须 `0 0`（本地 origin ref 过期是高频假因，不许据过期 ref 断言"对方没交"）；
② **规则同源**：本地规则 sha 与真源（git，现 `520pro`）一致，不一致报 `STALE_RULES`/`SOURCE_DRIFT` 并按 `rules_gate.sh` 自证修复；`pull_rules` 降为历史兜底通道，不再是默认动作；
③ **入口在分支**：`START-HERE.md`（或等价入口）在本仓当前分支内存在。

**配套机检（v1.63 起）**：`dlv_check` 增 `DOC_MISSING`（两档缺件）/ `KI_UNLOGGED`（说修了坑但台账没动）/ `HANDOVER_NOT_UPDATED`（同窗口未更）/ `STALE_HANDOVER`（超 7 天）；看板增 `HANDOVER_STALE`（超 3 天黄标）。

---

## D-42 摘要四件：本机真值，跨机不可比（v1.66 新增，吸收 CI-024）

**起因**：520 的 `handoff_latest.md` 写「fails=2/unknowns=2，2 条=test_env_anchor + test_guard_cmd」，审计机同仓同 commit 实跑是 `fails=1/unknowns=5`，唯一红项是 `test_rule_wire`，两条名单零交集。接手的人照名单追，追的全是别人机器上的幻影，自己机器真红的那条反而不在名单里——**双向失效**。

与 CI-023 同源不同面：CI-023 禁「跨机比数量」，本条禁「跨机传名单」。

**D-42.1 摘要只写四件。** 任何交接摘要 / handoff / 进度汇报里的机检结论，只许写：

```
fails=N/unknowns=M/verdict=V  env=<ENV_ID>  snap=<快照ts>  host=<机器标识>
```

不许写「哪几条红」。

**D-42.2 红项名一律指向机检产物。** 要列红项时，只写「见本机 `.git/verify_summary.json` 的 `fail_items`」，不在摘要里复述名字。摘要是给下一台机器看的，名字一旦写死就变成别人的假待办。

**D-42.3 生成器同步，禁人手补。** `gen_handoff_triplet.py` 产出的三件值必须自带 `env/snap/host`；取不到写 `unknown`，不许猜。人手补写的摘要值一律视为不实。

**D-42.4 声明一句跨机不可比。** 摘要末尾固定写：「本值为本机真值，跨机不可比。」

**配套机检（v1.66 起）**：`test_handoff_gate` ⑨/⑨b 指纹门控——同机硬比、跨机 SKIP、无指纹 UNKNOWN、snap 超 24h 降级 FAIL。

---

## D-43 交付单闸的判定面：只判单，不误伤写法（v1.66 新增）

**起因**：`dlv_check` 拿真实 DLV 单（127）跑，BLOCK 4 项，**没有一项是单的问题**：`type=DLV` 不在白名单、`actor=520` 在 `project="520"` 名下被判越界、缺卡点段、缺拉令三行。闸恒红，被当噪音忽略（见 KI-003）。闸的判定面必须与真实单据写法对齐，否则等于没有闸。

**D-43.1 交付单类型白名单含 DLV。** `DLV` 是交付主单型，必须在白名单内。新增白名单项时，必须同时补一条「用该类单撞闸」的回归样本。

**D-43.2 front-matter 解析必须归一引号与行内注释。** `project: "520"` 与 `project: 520` 等价；`repo: 520   # 说明` 的注释不得混入字段值。归一规则：先剥行内注释（只在「空格+#」处切），再剥包裹引号。

**D-43.3 卡点段与拉令自检的过渡口径（v1.66 起，下批收紧）。**

- 卡点：正文有【待拍板】段或 `卡点：` 字样，视作已自报。「卡在这一步等拍板」就是卡点本身，不强求固定段名。
- 拉令：正文无「拉令」字样但单头已给 `instr_sha` + `commit`（令来源与本地 head 都在），视作已自证。

**收紧计划**：下批改为定死段名与三行格式；过渡期内此两条报 warn 不报红。

**D-43.4 身份自洽校验在审计侧豁免。** 本机 `IDENTITY.md` 在册名为 `audit`/`auditor` 时，跳过「单的 actor 是不是你」这条——审计本来就该审别人的单。其余身份照旧强校验。

**D-43.5 D-41 两档自 v1.66 起真执行。** D-41 于 v1.63 立，但 `dlv_check` 的执行顺序让它在恒红段之后、永远走不到（见 KI-007）。修完 D-43.1~D-43.4 后首次可达，即报 `DOC_MISSING`。**规则立了不等于在执行，能走到才算。**

---

## D-44 闸健康度：恒红恒绿都等于没闸（v1.66 新增，KI-008）

**起因**：一天之内撞到三次同一形态——`dlv_check` 对 DLV 恒红四条（被当噪音）、D-41 段不可达（从未执行）、CI-006 之前只 warn 不 BLOCK（等于没强制）。闸在，但没起作用。

**D-44.1 恒红检测。** 拿当前闸重跑历史真实单据，按规则聚合红率。某条规则对 ≥90% 样本都报 → 「疑似恒红」，巡查标红，rc 非零。样本 <5 不下判定。

**D-44.2 抽样必须跨越全历史。** 抽样取「最近 N 张」是错的——最近的通常都是好单，健康度永远显示无恒红，这本身就是恒绿。必须按步长均匀抽样。

**D-44.3 新增机检必须附反向样本。** 每条规则上线时必须有一条「故意造坏单、断言该规则会响」的样本。一条从不触发的规则无法自证活着。

**D-44.4 恒红之外不得静默降级。** 允许把规则从 BLOCK 降为 warn，但必须同时在规则文本里写明「降级原因 + 复查期限」，不许悄悄改弱。

**配套机检（v1.66 起）**：`protocol/bin/gate_health.py`（恒红检测 + `--reverse` 反向样本自证），挂进 `common_watch.py` 的 `[GATE-HEALTH]` 段。

## D-45 编号空间隔离：规则 D-NN 与决策不得互占（v1.67 新增，KI-012）

**起因**：12-18 写的决策 D-41/D-42/D-43 与 12-20 新编的规则 D-42/D-43/D-44 撞号。`NOTICE-iAn-20261218-108109-REPLY.md` 写「已记 D-43」指的是决策「派单编号全局唯一」，而规则 D-43 是「交付单闸的判定面」——同一个号两个含义，读单的人无法从号本身判断指向哪个体系。

**D-45.1 两个命名空间，互不占用。**
- 规则编号：`D-NN`（固定两位数字，自 D-01 起顺延、不复用、不回填），**只属于规则**
- 决策编号：`D-YYYYMMDD-NN` 或 `DEC-YYYYMMDD-NN`，**只属于决策**
不得交叉占用。历史上已用 `D-YYYYMMDD-NN` 的决策记录不改名。

**D-45.2 写入口必须拦。** `trace.py decide` 拒收纯 `D-NN`；`trace.py verify` 对账本内出现的纯 `D-NN` 决策判 FAIL，报「占用规则编号空间」。写入侧与校验侧同时拦，只拦一头会漏。

**D-45.3 新增规则前先查决策账本。** 加 `D-NN` 规则之前，须 grep `audit/DECISIONS.jsonl` 确认该号未被决策占用；发现同号先处理冲突再发版。反向同理：写决策前先查 `RULES-REGISTRY.json`。

**D-45.4 撞号不得靠改历史单据解决。** 已发出的 INSTR / NOTICE / DLV 里对编号的字面引用一律不改——改历史等于篡改记录。改名方在自己的记录里留 `former_id` 字段供追溯（如 `DEC-20261218-01` 的 `former_id: D-42`），旧号在历史单据里的含义由该字段锚定。

**配套机检（v1.67 起）**：`protocol/bin/trace.py` —— `cmd_decide` 正则为 `^(D|DEC)-\d{8}-\d{2}$`；`verify` 第 4b 段校验账本内编号格式。

## D-46 结论取证四要素：治「结论无锚」模式（v1.69 新增，FT-520-20261226-D46-CONCLUSION-FOUR）

**起因**：同型「结论无锚」反复出现——① 审计侧「只看 600 字符就断言 `repo_map.json` 没有 ai520」，实查 `:38-44` 一直有；② 520 按本地过期 `origin/main=4a7e8f0` 判「P1 未落笔、FT 票 PENDING」，实为 `fb97ca6` 已落；③ 520 提出四要素要求却从未把四字段写成规则条款，审计侧无从落闸。结论必须指回观察面，禁止凭记忆或截断取证下断言（比照 B-06 / B-18 / 判定真源 §4）。

**D-46.1 适用范围。** 凡给出「判定 / 复核 / 诊断 / 审计结论」的正式单据（`NOTICE` / `DLV` / `RPT` 判定段 / `RV` / `RCA` / `CAP`）与聊天定性结论，须带齐四要素；纯派单 `INSTR`、规则提案 `FT` 票出稿（本票自身）、已声明 `UNKNOWN` 且给客观不可测理由的条目按 D-46.5 处理。**本条与 §八.2 派工四要素（批次号/前提取证/出口判据/目录白名单）是两个命名空间，不得互指或互相替代**（比照 D-45 编号空间隔离）。`forward: true`：只约束生效后的新结论，不追溯历史单；**D-46.1 的 `forward` 边界：以单据编号中的日期（`YYYYMMDD`）判定，早于 D-46 生效日的单据不适用本条**（DLV front-matter 无 `ts` 字段）。

**D-46.2 四字段定义（字段名固定，禁同义改写）。**

| 字段 | 人话说明 | 硬要求 |
|---|---|---|
| `source_head` | 结论当时看的是哪个提交 | 每个依据仓的 `ref:sha` 或裸 sha，7~40 位十六进制；多仓逗号/分号分隔；与结论发布时 HEAD 不符即 `STALE_HEAD`（观察面过期） |
| `commands[]` | 实际跑过什么命令 | 非空数组，逐条命令原文含必要参数与路径；禁「略 / TODO / ... / <...>」占位符 |
| `observed_output[]` | 命令真实吐出什么 | 非空数组，与 `commands[]` **逐条等长**，含 rc 或关键数值/原文；自述、记忆、他人转述不算输出 |
| `minimal_repro` | 别人怎么最少步骤复现这个结论 | ≥8 字，写清前提、输入、预期红/绿与判据落点；用于回答「孤例还是模式」（B-15） |

载体择一且唯一：front-matter、单个 ` ```conclusion ` JSON 块、或整体 JSON 对象；同时出现两种载体判 `AMBIGUOUS_CARRIER`。

**D-46.3 三态诚实（与 B-02 / 判定真源 §4 对齐）。** 命令报错、超时、无输出、被拦截、远端不可达一律记 `UNKNOWN` 并附尝试命令与原始输出；**「没查到」≠「没有」**，禁止用「大体 / 基本可用 / 应该没问题 / 差不多 / 大概率」等模糊词替代定性，除非同文声明 `UNKNOWN`。声明 `UNKNOWN` 而 `commands[]` 为空判 `UNKNOWN_WITHOUT_PROOF`。

**D-46.4 判据落点。** `protocol/bin/conclusion_gate.py`（520pro 已落可执行附件，自证 16/16 正反例 GREEN）：`0` 全绿 / `1` 有红 / `2` 输入不足无法判定；红标签 `MISSING_SOURCE_HEAD` / `BAD_SOURCE_HEAD` / `STALE_HEAD` / `MISSING_COMMANDS` / `MISSING_OBSERVED_OUTPUT` / `PAIR_MISMATCH` / `PLACEHOLDER` / `MISSING_MINIMAL_REPRO` / `VAGUE_CLAIM` / `UNKNOWN_WITHOUT_PROOF` / `AMBIGUOUS_CARRIER` / `NO_CARRIER`。审计侧落闸时按本脚本原样迁 hub 并接 `audit/accept.sh` ① 单格式之后、② 事实核验之前，以及判定/复核类 `NOTICE`；**不得自行改字段名与红标签口径**（M6：不在副本打补丁）。

**D-46.5 收单与判定分离。** 比照 v1.59「收单与判定分离」（D-37 附五）：四要素缺失只冻结「结账 / 判定 PASS」，**绝不冻结收单 / 上报**；单照收照判，缺项判 `FAIL` 或 `UNKNOWN`（客观不可测），禁止以「四要素不全」为由拒收或让施工方停止交付。

**配套机检（v1.69 起）**：`protocol/bin/conclusion_gate.py`（原样迁 hub，两仓 sha256 逐位全等）。

## D-47 覆盖率闸：每个模块必须有判据，缺一块不许发版（v1.70 新增，用户批 2026-12-27）

**D-47.1 适用范围与生效域。** 凡产出 APK 或可执行产物并交付的 `DLV` 单，其业务仓须有 `verify/declared_modules.json`。`forward: true`：以 `dlv_id` 中的日期 `YYYYMMDD ≥ 20261228` 判定适用；早于此日期的单不适用，不追旧账。

**D-47.2 覆盖率定义与判据形态。** `coverage = 有判据模块数 / declared 模块数`。判据"存在"的四种形态：`rule/criteria/<模块>.json`、`verify/criteria/<模块>.json`、`rule/<模块>.json`、`verify/<模块>*_check.py`。`coverage < 100%` 即 `BLOCK`，不得发版。

**D-47.3 显式映射（防冤案，必读）。** 模块名与判据文件名对不上时，`declared_modules.json` 的 `modules` 可用对象形式显式给出判据路径：

```json
{"modules": ["app", "geo",
  {"name": "scan", "criteria": ["verify/qr_push_check.py"]},
  {"name": "core", "criteria": ["verify/base01_check.py"]}]}
```

给了 `criteria` 就**只按它判**，不再按命名猜。不给映射而只写字符串名 → 按缺失处理。实测 ai520 的 `scan` 判据在 `qr_push_check.py`、`core` 判据在 `base01_check.py`，只写名字必被判缺——**这是误伤，不是真缺**，故设此款。

**D-47.4 下降即拒。** 与 `verify/coverage_history.json` 末条比，覆盖率下降即 `BLOCK`（比照规划 §8「较上版下降 → 拒」）。

**D-47.5 declared 的归属权。** `declared_modules.json` 由施工方填初稿、**审计侧核定**。审计侧抽查发现漏声明的（例如把某个模块整个不列），按缺失记，不得以"少声明"凑满 100%。这条是本闸的命门：declared 若由施工方自填自认，闸即为纸。

**D-47.6 落点与核不了的处理。** 本条落**交付闸** `dlv_check`，不落派单闸 `instr_lint`（理由见 v1.70 note）。缺 `declared_modules.json`、JSON 不可解析、业务仓不可达 → 记 `UNKNOWN` 并 `warn`，**不许当绿**；机检自身跑不动记 `D47_CHECK_ERROR` 并 `BLOCK`。红标签：`D47_COVERAGE` / `D47_REGRESS` / `D47_CHECK_ERROR`。

**D-47.7 与判据健康严格分离。** 覆盖率闸只回答"有没有判据"，**不回答"判据跑不跑得动"**。判据脚本崩溃、超时、抛异常一律记 `FAIL`/`ERROR`，不得静默跳过、不得算 `PASS` 或 `SKIP`（与 D-24 三态诚实一致）。**覆盖率 100% 而判据全坏属"假绿"，比没有覆盖更危险**——ai520 vc28 即为此例：覆盖率 9/9=100%，而 `diag_m1` 4/5、`diag_m2` 8/13、`diag_m3`/`diag_m45` 直接崩。判据自身的健康由各仓的 `instrument_selfcheck`（逐个跑所有判据脚本、崩溃记 FAIL）承担，两条闸须同时存在。

**D-47.8 派单侧的既有约束不变。** 派单侧仍由 D-40（判据随单交付）约束"本单碰到的模块必须带判据"，与本条并行不替代：D-40 管"单"，D-47 管"版"。
