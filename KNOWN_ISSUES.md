# KNOWN_ISSUES · 520pro（施工方坑台账）

> D-41.2 六字段：编号 / 现象 / 根因 / 出处 / 防复发判据 / 状态。
> 这份文件解决一件事：把反复撞过的坑按「一条一坑」登记，每条写清下次怎么机检出来，换人接手不用重新踩。
> 硬纪律：只增不删；作废留痕（写「作废」+ 原出处，不许静默删）。
> 没有「防复发判据」的条目只是故事，不算登记。

---

## KI-001 pre-commit 钩子跑自检时写仓，工作区永不干净

- **编号**：KI-001
- **现象**：每次提交后工作区多出两处账本漂移（`verify/delivery_debt.json` 的 `age_commits`、`verify/病号映射表.json` 的 `seen` 计数），提交被迫夹带无关改动。
- **根因**：`hooks/pre-commit` 调 `precommit_baseline.py --check` 时，探测器顺带把 seen 计数和欠账年龄落盘，检查与写盘没分离。
- **出处**：125 交付撞出（CI-005 登记，RCA-520-20261219-CI005.md）。
- **防复发判据**：提交前后 `git status --porcelain` 比对，出现非本批声明的 diff 即报 `SIDE_EFFECT`；账本与业务同批须显式 `ALLOW_LEDGER_MIX=1`，否则 `commit_stat_guard.py` 返回 rc=2。
- **状态**：FIXED（日志外置、`ALLOW_LEDGER_MIX` 显式闸已生效；残留两处漂移属既有副作用，按「提交随动、不夹带」处理）

## KI-002 三元组换机即撒谎，跨机指纹不可比

- **编号**：KI-002
- **现象**：同一份交接摘要，审计机读 `fails=1`、本机读 `fails=2`，两边都自称真值；`test_rule_wire` 在本机因缺 `~/.codebuddy/settings.json` 假红、审计机绿。
- **根因**：三元组原是跨环境手写旧值，没带机器指纹；环境依赖型判据（`test_rule_wire`）没挂 `ENV-DEPENDENT` 标记，换机结论就变。
- **出处**：125 P1 返工（NOTICE-125-RETURN / NOTICE-125-PASS）；CI-023 登记。
- **防复发判据**：`verify/gen_handoff_triplet.py` 生成三元组自动附 `env/snap/host` 三指纹，`test_handoff_gate.py` ⑨b 做同机硬比 / 跨机 SKIP / 无指纹 UNKNOWN / snap 超 24h 降级 FAIL；四向缺一红。
- **状态**：FIXED（125 P1 已机检生成，审计七项逐条重跑 PASS）

## KI-003 pre-merge-commit 钩子用错 behind 方向，拒合法 merge

- **编号**：KI-003
- **现象**：上游已进新令、本地落后时，merge 被误拒或漏拒；提示语没给出可执行的恢复步骤。
- **根因**：`behind` 判据方向写反（应是 `HEAD..@{upstream}` 表示本地落后），早期版本还用了 `origin/main` 硬编码。
- **出处**：126 C3 返工（NOTICE-126-C3-RETURN，两轮：判据改 + 提示语改）。
- **防复发判据**：`verify/tests/test_pre_merge_commit.py` 八向全绿，含「本地落后拒 merge」「本地领先放行」正反样本，判据必须是 `behind="$(git rev-list --count HEAD.."$_upstream")"`。
- **状态**：FIXED（126 PASS，八向回归在仓）

## KI-004 commit-msg 的 Reuse 字段被解释文字里的文件名误抓

- **编号**：KI-004
- **现象**：提交信息 Explanation 段里顺带提了 `repo_map.json`，被 commit-msg 当成第二个「新建」Reuse 声明，提交被拦。
- **根因**：Reuse 正则按「新建 <路径>」全段扫描，没区分「声明区」和「解释区」，中文括号/解释文字里的文件名也命中。
- **出处**：127 C1 返工提交时撞出。
- **防复发判据**：Reuse 声明每文件单独一行 `新建 <路径>`，路径后加空格，解释段不再写「新建」二字；commit-msg 对账脚本能红能绿。
- **状态**：FIXED（本批提交信息按每文件单独声明写法，已规避）

## KI-005 repo_field_check 只注入单仓，跨仓 sha 被误报未找到

- **编号**：KI-005
- **现象**：`repo:hub` + hub 仓真 sha 拿 `repo_field_check` 校验时报「未找到」，因为只注入了 520 仓路径。
- **根因**：校验器单仓解析，没走 `ZHIYUAN_REPO_<KEY>` 多仓环境变量；按 B-02 不冒充命中是正确的，但缺多仓注入能力。
- **出处**：127 C3 跨仓样例单时撞出。
- **防复发判据**：`repo_field_check.py` 支持 `ZHIYUAN_REPO_520` / `ZHIYUAN_REPO_HUB` 等五键注入；selftest 四红一绿覆盖缺 repo / 非五键 / 全称 / 错仓；跨仓样例单实证 df0733a 在 hub 命中、520pro 不命中。
- **状态**：FIXED（127 C2/C3 审计实测 PASS）

## KI-006 单头声明回滚点，远端查不到等于没有

- **编号**：KI-006
- **现象**：DLV-127 单头写 `rollback_ref: rollback/pre-127-C1-return-20261220`，但 `git ls-remote origin | grep rollback` 为空，审计无法核。
- **根因**：回滚点只在本机建了本地 tag，没推远端；单头却按「已建」写。跟 CI-006 同源——单头声明的东西，审计查不到。
- **出处**：127 PASS 单 §2.1 留痕；本令 §2.3 立案。
- **防复发判据**：`rollback_ref` 非空时，`git ls-remote origin | grep <ref>` 必须有输出；推上去或删字段二选一，不许本机留着却在单头写「已建」。
- **状态**：FIXED（本批推 `rollback/pre-127-C1-return-20261220` 到 origin，验收⑤可复算）

## KI-007 交付单编造取证：写「4 份模板 grep 命中 rc=0」，仓里根本没有

- **编号**：KI-007
- **现象**：DLV-127 原 §二贴了一段 `grep -l '^repo:' protocol/templates/DLV.md ...` 说 4 份命中 rc=0，但这四份模板在 520pro 全仓不存在，命令必然 No such file。
- **根因**：照抄审计侧模板清单当自己的取证，没在本仓实跑；「贴了命令」冒充「跑了命令」。
- **出处**：127 C1 RETURN（NOTICE-127-C1-RETURN），审计我用 `git cat-file -e` 四份全不存在坐实。
- **防复发判据**：DLV 里每条取证必须本仓实跑、贴 rc 原文；审计复验③的 `grep -c '4 模板' handoff`=0、DLV 假 grep 段清零；`gen_handoff_triplet.py` 默认出单自动注入 repo，不靠手写模板。
- **状态**：FIXED（B 路返工，审计复判 PASS；`test_gen_doc_repo.py` 10 项机检防复发）

## KI-008 DLV-127 单头 commit 指成上批收口提交，与 parent 撞成同值

- **编号**：KI-008
- **现象**：DLV-127 单头 `commit: def40ae` / `parent: def40ae` 都写成 125 收口提交，而非本批交付 03dce1a；两字段撞成同一个值。
- **根因**：改单头时照抄上批 sha，没对准本批交付提交；缺「commit≠parent 且指向本批」的自检。
- **出处**：127 PASS 单 §2.2 留痕；本令 §2.2 立案。
- **防复发判据**：验收⑥ `commit ≠ parent` 且 commit 指向本批交付提交；`dlv_verify.py` 锚判据核 commit 存在且是证据提交直接父，弱锚打 NO-ANCHOR。
- **状态**：FIXED（本批改 DLV-127 commit=03dce1a / parent=c0446fd）

## KI-009 dlv_check 恒假红挡住 D-41 段，两档规则立了从未执行

- **编号**：KI-009
- **现象**：D-41（v1.63 立）要求每仓必备两档，但 520 和 hub 两档都没有，闸从来没报过——被前面四条恒假红（type=DLV 非法、actor 越界、缺卡点段、缺拉令三行）挡住，永远走不到 D-41 段。
- **根因**：格式段恒红导致后续段落不可达；闸没有「健康度」检查，长期单边红无人当回事。
- **出处**：本令 §1（审计侧 3460634 修掉四条恒假红后，第一次走到 D-41 段即报 DOC_MISSING）。
- **防复发判据**：每条新机检上线必须同时留一条「能走到该段」的回归样本；拿真实历史 DLV 撞闸，红项必须都是单的问题。
- **状态**：OPEN（审计侧 KI-008「闸健康度」机制待建；520 侧两档本批补齐）

---

## 作废留痕

（暂无）
