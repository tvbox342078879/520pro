rules_version: v1.60
rules_version_note: v1.60（2026-12-11）：**看得见才算判了**——新增 D-38 判罚入账（非 PASS 必列 criteria_failed，COND-PASS 带瑕疵也要列，否则 ATTRIB 矩阵与共性台账失明；`judgment_account.py` rc=2 挂 accept ③b）；新增 D-39 核验落点跟交付落点（repo_map 每项目带 refs，commit 在 feat 不在 refs 上判「落点错位」WARN，不许判「未交产物」；`dlv_verify._refs_miss`）。同轮给 ATTRIB 首见拆两类：此前正常=真退化、此前空白=从未建立。
rules_version_note: v1.59（2026-12-11）：**收单与判定分离——闸只能拦结账，不能拦上报**——D-37 附五：任何单一律先收进账并判；闸只冻结「结账/开工/解除」，不冻结「交单/上报」；禁止以「不验收」为由让施工方停止交付；不交本身判 OVERDUE/ABSENT。一句话：收单门槛越低越好，判定门槛越高越好。
rules_version_note: v1.58（2026-12-11）：**共性排查——同一个问题第二次就停开工**——新增 D-37 与 `protocol/bin/common_gate.py`（rc=9 NO_PREVENTION）：同根因第 2 次出现即必须查根因（RAM 五要素）、必须上报（`audit/COMMON-ISSUES.jsonl`）、根因确认+防复发落机检前不许开工；交付单新增必填段「卡点与自报」，缺即 BLOCK。与 D-36 并存：D-37 先拦（第2次），D-36 后收自证权（第3次）。
rules_version_note: v1.58（2026-12-11）：**卡点两次法**——新增 D-37：卡点六类（拉令/身份/仓/环境/令文/工具）；第一次 30 分钟内必报 CAP 三行；同一根因第二次必交 RCA 五段（根因层级/证据/机制修法/同因覆盖面/复发预防）；RCA 未交或被否 → 该项目 HALT，审计侧不派新单、施工方不许开工。审计侧义务：`audit/BLOCKS.jsonl` 记 repeat／派单后 2 小时无回执自动记疑似卡点／共性排查一次覆盖全部项目。
rules_version_note: v1.57（2026-12-11）：**三次法——同一个错第三次不再退回，收自证权**——新增 D-36：计数对象＝同一判据＋同一失败原因（换壳重犯算同一）。第 1 次退回改产物；第 2 次退回并要求改机检/行为判据；第 3 次不再退回：该项判 FAIL、收回自证权（该判据改由审计侧 accept.sh 直跑）、该类能力降级。`JUDGMENTS.jsonl` 每条加 `repeat`；`repeat=3` 时 verdict 必须 FAIL 且单内出现「自证权已收回」；反例：第三次做对则清零。同轮另落两条机检：`dlv_check` 增「令来源硬闸」（缺 `instr_sha` 或正文缺拉令自检三行即 BLOCK，2026-12-11T14:00 起）与 `ts` ISO 分钟级校验。
rules_version_note: v1.55（2026-12-10）：不新增条号。①修 keygate 无凭证放行（role 未赋值即走到 PASS，现无凭证直接 rc=4 NO_CRED）；②修 bootstrap 有仓却因缺 HUB_PAT 无法 join（改为只有无仓需 clone 才要令牌，有仓/ worktree 一律先用自带 remote）；③仓判定改用 git rev-parse，兼容 worktree。

# 规则正文（指针页）

**正文不在这里。** 这是指针页：只列条号与标题，不含任何判据文字。

```
指  针   protocol/RULES.ref.json（semver / full_sha256 / 各角色分片哈希 / 云端地址）
正  文   tvbox342078879/delivery-rules-private（作者私有仓，施工方无权限）
下  发   ?action=rules&token=<token>（按角色裁剪）
拉取     bash protocol/bin/pull_rules.sh
校验     片 sha256 必须等于 RULES.ref.json 里 parts[角色].sha256，不等判 STALE_RULES
校验补充（v1.54）：本页 sha256 记在 RULES.ref.json 的 pointer_sha256，无 git 仓的自包含包靠它验副本时效。

```

条号目录（全文 789 行，本页仅存标题）：

## 一 身份认领与仓界（固定，不得互换）
## 二 四条硬纪律
## 三 证据形态
## 四 入场与交接（换模型 / 新项目）
## 四之二 进度可溯源（D-19…D-22，v1.3 新增）
## 五 回滚与复核
## 六 推送机制（"自动推"如何成立）
## 七 目录与命名
### D-23 地基冻结（2026-12-08 用户令）
## 八 交付单机检（D-24，v1.4 新增）
## 九 同源四条（D-25…D-28，v1.5 新增）
### D-25 平台无关（空间同源）
### D-26 副本时效（时间同源）
### D-27 记忆不构成证据（认知同源）
### D-27a 元条：V-MANUAL 不得单独支撑 PASS
### D-27 附：证据锚必须真存在（v1.39，不新增条号）
### D-27 附二：基线 / 验收两用语义必须分开（v1.40，不新增条号）
### D-28 问题转机制票（处置同源）
### 四条与现有条款的关系
## 十 子代理（v1.9）
## 十二 看板（v1.10）
## 十三 产物出口与交付纪律（v1.13）
## 十四 产物落库路径与命名（v1.14）
## 十五 沙箱易失与冷启动自愈（v1.16）

> 本页与全文的对应关系由 `full_sha256` 锁定；改全文必须同时改此处版本头与 RULES.ref.json，并重签云端 manifest。
