# PLAN-520-20261229-BIDIR-RULE · 双向举证入纪律：落实方案（只出方案，不改规则）

> **人话**：这份方案解决「谁判谁对、判错了没人能纠」的问题——让下判断的人必须给出**可被对方拿仓里实物推翻的证据点**，让交活的人必须逐条核对后说清**哪儿跟对方不一样**。本轮只出方案，不碰任何规则文件、不升版、不挂闸。

- 对应令：`INSTR-520-20261227-BIDIR-RULE`（`docs/入单/INSTR-520-20261227-BIDIR-RULE.md`，blob `addd759e0b97ba7b1abf2cd702d69a07497da5f4`，sha256 `91818d6455253ed4ae6680686fed11ceeed8ecb7e874a3384ae185d6de2a1b25`）
- 开工观察面：`13fead8671b1cf79d8461d1dc475e14a31df8765`（`origin/main`，A=0/B=0，rebase 对齐）
- 结论定级：**提案（PASS 指方案齐备，非规则已生效）**；规则落条需另派施工单

## §0 收到自证与开工对齐（令 §8）

| 令 §8 要求 | 自证 |
|---|---|
| 四落点第一反应 | 落点一**否决**（通用层加条会制造新 `detect:null` 且 B-21 语义不相容）；落点二**改形态**（「可撞」须绑定实物锚点，不写口号）；落点三**改编号**（⑬ 已占，改 ⑯，且 warn 不自锁）；落点四**赞成但降为补充**（判据先行、经验后置） |
| `core-8.md` 现有 B 段最大编号 | **B-22**；真源 `通用层/rules/core-8.md` 共 22 条，`B-17`/`B-22` 退役墓碑占号，active 20；用户级 `~/.codebuddy/rules/core-8.md` 同值（sha256 `c5ccaf94…`），副本 `boot/rules/core-8.md` 19/20 条为旧漂移，不作判据 |
| R1–R3 编号齐全 | **R1** 独立评估四落点 / **R2** 回答三个落实难点 / **R3** 排序与影响面；另 **R4** 明确不许改，已核 |

## §1 R1 · 四个落点逐条独立评估

### 落点一：B-21 双向举证入 `core-8.md` 通用层 —— **否决，替代为本项目 D-47**

理由三条，每条有落点：

1. **编号语义冲突**：`~/.codebuddy/rules/core-8.md:53` 的 B-21 已是「改动必可回退」，B 段最大 B-22（`:55` 已退役墓碑，active 20）。新条只能从 B-23 起，但「双向举证」是**交付/判定链路的Procedure**，不是跨项目通用铁律的「动手前置约束」，放通用层要过 T4 预算与全队分发，代价与实际收益不匹配。
2. **制造第 24 条 `detect:null`**：实查 `protocol/RULES-REGISTRY.json` 共 46 条、`state=active` 40 / `retired` 6、`detect:null` **23 条**（全部 active；令 §2 说「24 条」以仓内实查 23 条为准）。通用层 B 段的验证尾注是 `V-MANUAL-xx` 人工问法（见 `core-8.md:49` B-19 尾注），写进去就是「规矩在、没人管」的下一个实例——正是 `INSTR-520-20261227-FTDV-REWORK` 已查明的断裂根因之一（`verify.sh:1032-1037`，`6e56cd3` 降 warn）。
3. **通用层真源与本项目真源不同步**：`通用层/rules/判定真源.md:181` 明写《判定口径卡》v1.3 是「项目文件，不在本仓」；通用层改条无法直接约束四家判定口径。

**替代做法**：落本项目真源 `protocol/DELIVERY-RULES.md` 新增 **D-47 双向举证**，并**在同一张 FT 票内**同步 `protocol/RULES-REGISTRY.json` 加一条带 `detect` 的身份证（现 D 段最大 D-46，`:1127`；`DECISIONS.jsonl` 与规则正文均无 D-47 占用，见 `D-45.3` `:1121`）。这样判据与条文同批落地，不新增空壳。

### 落点二：J-03 结论必须可撞进《判定口径卡》 —— **赞成方向，否决原措辞，改绑 D-46 实物锚**

《判定口径卡》不在 520pro 仓内（`通用层/rules/判定真源.md:181`），520 不能自行改审计侧项目文件；且令 §4 已点的风险成立：「你不同意需拿出什么才算赢」若不以实物定义，判定方可以写「若证明 A 则我对，而 A 不可证明」，频道表面存在、实际堵死。

**替代做法**：不新造 J-03 文案，直接复用 `v1.69` 已生效的 **D-46 结论取证四要素**（`protocol/DELIVERY-RULES.md:1127-1148`，判据 `protocol/bin/conclusion_gate.py:32` 的 `source_head`/`commands[]`/`observed_output[]`/`minimal_repro`），在其上追加**第五要素 `falsifier[]`**（§2.3 给可机检形）。判定口径卡的 J-03 如需引用，只写「见 D-47」，不复制条文（M2 引用不复制）。

### 落点三：派单闸加 ⑬ 双向举证段 —— **否决原编号与「空着即红」，改为 ⑯ warn + 收单侧硬闸**

1. **撞号**：`protocol/bin/instr_lint.py:142` 已有 `⑬ 缺「交付=推仓三件」表述`（warn，2026-12-17 生效域），`:160` 有 `⑭`、`:167` 有 `⑮`。再叫 ⑬ 会覆盖既有检查、破坏 `--selftest` 五例（`:325-373`）。
2. **「不一致字段空着即红」会重演自锁**：`instr_lint.py` 挂在提交路径；提交本身产生欠账 → 欠账阻断下一次 `install.sh`（`install.sh:569-570` → `verify.sh:1025-1037`），即 `6a27851` 装机自锁的同一条链（详见 `docs/交付/RPT-520-20261227-FTDV-REWORK.md:181-195`）。把新红加进提交路径，等于重新拧死这颗螺丝。
3. **派单侧和交付侧是两件事**：派单闸只该保证「令文写清双向举证要求」；「不一致字段有没有真核对」是**交付单侧**的事，归 `dlv_check.py` 与审计 `accept.sh`。

**替代做法**：`instr_lint.py` 新增 **⑯ 双向举证段**（`warn` 级，不进 `reds`，与 ⑬ 同级），生效域沿用 `:101-104` 的 `is_new` 日期口径；交付单硬闸走新判据 `protocol/bin/bidir_proof_gate.py`，接在 `dlv_check.py` / `accept.sh` 收单侧，不进 `verify.sh`。

### 落点四：经验文件 `bidirectional-proof-not-single-point-judgment` —— **赞成，但降为判据之后的登记项**

经验文件是软提示，无机器判据（`core-8.md:49` B-19 明确「自报可随口伪造」）。顺序应先让 `bidir_proof_gate.py` 在真实单上跑出正反例，再把「症状→判据落点」登记成经验条目并写 `# impl` 锚点（参看 `verify/gate_experience.py` 与 `通用层/skills/inspect-hub/scripts/chk_landing.py:69` 的五形态+六反例判法），避免再造一个「写了经验但没接电」的空转件。

## §2 R2 · 三个落实难点

### R2.1 落哪一层、走什么流程、用什么编号

| 层 | 决定 | 依据 |
|---|---|---|
| 通用铁律 `通用层/rules/core-8.md`（B-01…B-22） | **不落** | B 段最大 B-22，B-21 已占「改动必可回退」，active 20 预算；加条须 FT 票 + 全队分发 |
| 本项目交付规程 `protocol/DELIVERY-RULES.md` | **落 D-47**（现最大 D-46） | `DELIVERY-RULES.md:495` 新增走 FT 票（`type=FT, phase=RULE`）+ 同步台账；`:398` 落条＝改正文 + 升 semver + `rules_gate.sh --write` + 四处一致 |
| 判据台账 `protocol/RULES-REGISTRY.json` | **D-47 一条，`detect="protocol/bin/bidir_proof_gate.py"`** | 现 46 条、23 条 `detect:null`；`rules_gate.sh:112` 调 `rules_audit.py --consistency` 双向核对正文与台账 |
| 版本真源 `protocol/VERSION.json` | **v1.69 → v1.70**（本次不升） | `rules_gate.sh:69` 的 `VERSION_DRIFT`；`rules_gate.sh --check` 现 PASS `semver=v1.69 blob=cbc046fc8377d4b09f6d2a28d81ef3f0a79c61ea` |
| 判据脚本 | **新增 `protocol/bin/bidir_proof_gate.py`**（仅提案，不创建） | 与 `conclusion_gate.py`（D-46，v1.69 已入真源）同载体风格、同 `--selftest` 形态 |

**前置查号**：`D-45.3`（`DELIVERY-RULES.md:1121`）要求新增 D-NN 前 grep `audit/DECISIONS.jsonl`；实查 hub `audit/DECISIONS.jsonl` 与 520pro `protocol/DELIVERY-RULES.md` 均无 `D-47`，号位空闲。

### R2.2 判据怎么有牙（不变成下一个 `detect:null`）

1. **形态**：可执行脚本 `protocol/bin/bidir_proof_gate.py`（约 200~300 行），不写纯人工；`RULES-REGISTRY.json` 的 D-47 `detect` 字段直接指向它，由 `rules_gate.sh:112` 的 `rules_audit.py --consistency` 保证「正文有条 ⇔ 台账有身份证 ⇔ `detect` 指向真实脚本」三者不脱钩。
2. **接线（避开自锁）**：只接 `protocol/bin/dlv_check.py` 与审计 `accept.sh` 的**收单/结账侧**；**不接 `verify.sh` / `install.sh` / `hooks/pre-commit` 阻断位**。这样 12-13 的「提交产生欠账→阻断装机」链不会被重新激活。
3. **自证要求**：脚本自带 `--selftest`，正反例不少于 16 例（对齐 `conclusion_gate.py` 16/16、`cloud_delivery_gate.py` 16/16），并照 `判定真源.md §5④` 做**元验证**：挂一个「永远放行」的桩 gate，证明工具能判它是假绿，不得判 PASS。
4. **三态出口**：`0` 全绿 / `1` 有红 / `2` 输入不足记 `UNKNOWN`（附尝试命令与原始输出，不折叠成绿），与 `判定真源.md §4` 和 D-46.3 对齐。

### R2.3 怎么防形式主义（令 §4 两个具体风险的可机检解）

> 设计原则：**不靠措辞约束，靠核对成本**——写一句空话零成本，那就让合规必须附真实可复跑的锚点与命令输出。

**风险一：「可推翻着力点」写成不可证伪句。** 机检形：判定方结论须带 `falsifier[]`（≥1 条），每条为固定 JSON 对象：

```json
{"repo": "520pro", "path": "verify.sh", "line": 1032,
 "command": "git show 6e56cd3 -- verify.sh | sed -n '1,40p'",
 "expected_output": "落库对账从阻断降为提示",
 "claim_ref": "R1-归因"}
```

- `bidir_proof_gate.py` 实跑三类校验：① `git cat-file -e <source_head>:<path>` 或本地 `sed -n '<line>p'` 确认**锚点真实存在**；② 真子进程执行 `command` 并取 stdout/stderr；③ 校验 `expected_output` 关键片段确实出现在输出中（禁用「略 / TODO / ... / <...>」等占位，禁止 `command` 为空或不可执行）。
- 任一失败判红：`UNFALSIFIABLE_ANCHOR`（不可证伪/无命令）/ `ANCHOR_NOT_FOUND`（行号或文件不存在）/ `OUTPUT_MISMATCH`（声明与实测输出不符）/ `PAIR_MISMATCH`（命令与输出数组不等长，复用 D-46 口径）。
- 这直接堵死「你若证明 A 则我对，但 A 无法证明」：A 必须落到仓内 `path:line` 与可复跑命令，无法证明的锚点过不了 `ANCHOR_NOT_FOUND`/`UNFALSIFIABLE_ANCHOR`。

**风险二：「不一致＝无」分不清真无异议与懒得想。** 机检形：交付方须填 `disagreement` 对象，含 `statement` 与 `checked_anchors[]`：

- `checked_anchors[]` 必须与判定方 `falsifier[]` 的 `path:line` 集合**逐条相等**，每条附 `verdict ∈ {agree, disagree}`、`check_command`、`observed_output`，并由 gate 真跑校验。
- `statement="无"` 但 `checked_anchors` 为空，或集合少一条 → `UNCHECKED_NO_DISAGREEMENT`；有 `disagree` 则须附自己的 `falsifier[]` 反证锚点，否则 `DISAGREE_WITHOUT_PROOF`。
- 区分办法就是**核对开销**：真无异议要逐条跑完判定方列出的全部锚点并留输出；懒得想写「无」会因为缺 `checked_anchors` 直接判红。两者在机器眼里不再同形。

**边界说明**：若判定方根本没给 `falsifier[]`（旧单或 UNKNOWN 声明），交付方的 `disagreement` 不强求 `checked_anchors`，避免上下游互相卡死；此时 gate 判 `UPSTREAM_NO_FALSIFIER` 并只 warn，不冻结收单。

## §3 R3 · 排序、影响面、回滚、只做一件

| 序 | 动作 | 依赖 | 影响面（哪几方 / 是否挡现有流程） | 回滚方式（B-21 三要件） |
|---|---|---|---|---|
| ① | 出 `protocol/bin/bidir_proof_gate.py` + `--selftest` ≥16 例含元验证 | 无 | 仅 520pro 新增一个未接线脚本；**不挡任何现有流程** | 引用＝新增文件 commit sha；指纹＝sha256；恢复＝`git revert <sha>`，不改任何既有文件 |
| ② | 520 单仓试跑 2~3 张真实单（含 1 张故意漏 `falsifier`/漏 `checked_anchors` 的反例） | ① | 仅 520 判定/交付单；记录误伤率与模板敷衍率，不对外分发 | 同①，且试跑不写规则 |
| ③ | FT 票升 D-47 + `RULES-REGISTRY.json` 加带 `detect` 的身份证 + `rules_gate.sh --write` 升 v1.70 | ② 试跑通过 + 用户批准 | 规则真源、四处一致、版本闸；**需另派施工单**，不自动推四家 | `git revert <FT提交>` + `rules_gate.sh --write` 回写 v1.69；可恢复点＝当前 `13fead8` 与 v1.69 blob `cbc046fc` |
| ④ | `instr_lint.py` 加 ⑯ warn、`dlv_check.py` 接 `bidir_proof_gate.py` | ③ | 派单格式（warn 不阻断）、交付单格式（收单侧硬闸）；审计侧 `accept.sh` 需同步同 sha256 判据 | 摘除 ⑯ 分支与调用点，`git revert` 对应 commit |
| ⑤ | 经验文件登记 + 四家推广 | ④ 稳定运行 | 跨账号协同；**由用户批准后按各家夹位分别落**，不自动投递 | 删经验条目、`git revert` 分发 commit |

**只做一件选 ①**：因为它把「可机检」从口号变成可复跑实物，是 ②③④⑤ 的共同前置；不改规则、不升版、不挂闸、不自锁，做完可随时 `git revert`，且若试跑证明设计不成立，沉没成本最小。

**生效域建议（回答 §2 三问之一）**：先 520 一家试跑（①②③），再按用户批准推四家（⑤）。不对称风险靠「判据脚本同 sha256 分发、四家共用一份真源」化解；若四家同时上而无试跑数据，最容易把一套漏判的 schema 全队铺开，重演 `detect:null` 的模式级教训。

## §4 V-4 · 自锁风险的逐条可验证破法

12-13 自锁链原文（`verify.sh:1032-1035`）：「提交本身会产生欠账 → 欠账又阻断下一次 `install.sh`，机制自锁（从 `6a27851` 起干净 clone 跑 `install.sh` 恒 rc=1，而 `6a27851^` 绿）」；调用链 `install.sh:569-570` → `verify.sh --target` → `:1036 warn`（`6e56cd3` 由 `:1005 no` 降级）。

破法三条，均为**可验证动作**而非「注意触发条件」：

1. **接线隔离**：新 gate 不进 `verify.sh`/`install.sh`/`pre-commit` 阻断位，只进 `dlv_check.py`/`accept.sh`；验收证据＝`grep -n 'bidir_proof_gate' verify.sh install.sh hooks/pre-commit` 输出为空。
2. **欠账对象换轨**（与 `RPT-520-20261227-FTDV-REWORK.md:195` 方案乙一致）：欠账对象从「技能 CHANGELOG bump / 未落库的提交」改为「**已入库 DLV 单内嵌七证 + 真查**」，交付顺序写死「先落库取 `node_id`/`parent_id` 与导出实测 sha256 → 再写 DLV 单入仓」，commit 落盘瞬间欠账恒为 0。
3. **双向 fixture 硬验**：① 干净 clone + 隔离 HOME 跑 `bash install.sh` 须 `rc=0`（复刻 `102` 装机自证 `6252710`）；② 造一张 `falsifier[]` 缺锚点的 DLV 单跑 `bidir_proof_gate.py` 须判红 `ANCHOR_NOT_FOUND`。**两条同时成立**才算不自锁；只过②不过① = 自锁复发，整单 RETURN。

## §5 R4 · 本轮零改动声明

本方案只新增 `docs/交付/PLAN-520-20261229-BIDIR-RULE.md` 与对应 DLV 单；**未改动** `通用层/rules/core-8.md`、`施工纪律.md`、`protocol/DELIVERY-RULES.md`、`protocol/RULES-REGISTRY.json`、`protocol/VERSION.json`（零改动证明见 DLV 单 §【三 改动】）。未升版、未挂闸、未向 iAn / AppV2 投递，且与在途单 `INSTR-520-20261227-FTDV-REWORK` 分开交付、分开 commit。

## §6 结论四要素（D-46）

```conclusion
{
  "source_head": "13fead8671b1cf79d8461d1dc475e14a31df8765",
  "commands": [
    "cd ~/520pro && git hash-object docs/入单/INSTR-520-20261227-BIDIR-RULE.md && sha256sum docs/入单/INSTR-520-20261227-BIDIR-RULE.md",
    "cd ~/520pro && grep -oE 'B-[0-9]{2}' 通用层/rules/core-8.md | sort -u | tail -3 && grep -cE '^[0-9]+\\. \\*\\*B-[0-9]' 通用层/rules/core-8.md",
    "cd ~/520pro && python3 -c \"import json;r=json.load(open('protocol/RULES-REGISTRY.json'))['rules'];print(len(r),sum(1 for v in r.values() if v.get('detect') is None))\"",
    "cd ~/520pro && grep -n '⑬\\|⑭\\|⑮' protocol/bin/instr_lint.py | head -8",
    "cd ~/520pro && bash protocol/bin/rules_gate.sh --check"
  ],
  "observed_output": [
    "addd759e0b97ba7b1abf2cd702d69a07497da5f4 / 91818d6455253ed4ae6680686fed11ceeed8ecb7e874a3384ae185d6de2a1b25",
    "B-20 B-21 B-22 / 22",
    "46 23",
    ":142 ⑬ 缺「交付=推仓三件」表述 / :160 ⑭ / :167 ⑮",
    "RULES_GATE PASS semver=v1.69 blob=cbc046fc8377d4b09f6d2a28d81ef3f0a79c61ea mode=full rc=0"
  ],
  "minimal_repro": "在 520pro 13fead8 上依次跑上述五条命令；预期 B 段最大 B-22=22条、登记表 46条/detect:null 23条、instr_lint.py 已有⑬⑭⑮、rules_gate PASS v1.69；据此核对本方案 §1–§4 每个落点与编号建议，任何一项不符即推翻对应结论。"
}
```
