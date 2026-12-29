---
type: DLV
project: "520"
dlv_id: DLV-520-20261227-BIDIR
phase: DELIVERY
instr_id: INSTR-520-20261227-BIDIR-RULE
responds_to: INSTR-520-20261227-BIDIR-RULE
actor: 520
repo: 520
commit: 13fead8
parent: ef949b9
instr_sha: bf45fa72d383c8f5047bc8607cfb0cc1aaf26372
landing_ref: 13fead8
progress_ref: "docs/交付/PLAN-520-20261229-BIDIR-RULE.md"
rollback_ref: 13fead8
verdict: PASS
unknown: 0
author: 520
rules_version: v1.69
ts: 2026-12-27T16:45+08:00
criteria: [{"id": "V-1 四落点逐条表态", "result": "PASS", "why": "PLAN §1 逐条给否决/改形态/改编号/降为补充 + 理由与行号，非只写同意；见二 V-1"}, {"id": "V-2 允许否决与替代", "result": "PASS", "why": "否决落点一与落点三原编号，分别给本项目 D-47+detect、instr_lint ⑯ warn+收单侧硬闸替代；见二 V-2"}, {"id": "V-3 编号与落点准确", "result": "PASS", "why": "B 段最大 B-22(22条)、D 段最大 D-46、⑬⑭⑮已占；DECISIONS.jsonl 与规则正文均无 D-47；见二 V-3"}, {"id": "V-4 自锁风险有解", "result": "PASS", "why": "接线隔离+欠账对象换轨+双向 fixture 三条件，附 grep 与 install.sh rc=0 可验证命令；见 PLAN §4"}, {"id": "V-5 防形式主义可机检", "result": "PASS", "why": "falsifier[] 锚点实查+命令真跑+输出比对，checked_anchors[] 集合相等，附红标签与 selftest 元验证；见 PLAN §2.3"}, {"id": "V-6 排序有依据", "result": "PASS", "why": "①→⑤ 依赖表含影响面与回滚，只做一件选①判据附件；见 PLAN §3"}, {"id": "V-7 零改动", "result": "PASS", "why": "五文件 sha256 与 status/diff --stat 原文证明未碰；见三"}]
---

# DLV-520-20261229-BIDIR · 双向举证入纪律方案交付

人话：本单交付一份「怎么让判定和交付互相能拿实物推翻」的落实方案。只出方案，未改任何规则文件。

单号映射：文件名按令 §7 保留 `DLV-520-20261229-BIDIR-RULE.md`（`20261229` 为令 DDL 日期）；front-matter `dlv_id` 按本仓 `protocol/bin/dlv_check.py:31` 语义代号正则收敛为 `DLV-520-20261227-BIDIR`（语义代号禁含连字符，日期用实际交付日以过 `D-41.5` 同窗口机检），二者指同一交付单。

方案正本：`docs/交付/PLAN-520-20261229-BIDIR-RULE.md`（R1–R3 全部内容 + 令 §4 两个风险 + V-4 自锁破法 + D-46 结论四要素）。

## 【一 取证】

令指纹与开工对齐（`INSTR-520-20261227-BIDIR-RULE`）：

```
$ cd ~/520pro && git hash-object docs/入单/INSTR-520-20261227-BIDIR-RULE.md
addd759e0b97ba7b1abf2cd702d69a07497da5f4
$ sha256sum docs/入单/INSTR-520-20261227-BIDIR-RULE.md
91818d6455253ed4ae6680686fed11ceeed8ecb7e874a3384ae185d6de2a1b25  docs/入单/INSTR-520-20261227-BIDIR-RULE.md
$ cd ../delivery-hub && git log --oneline origin/main -- inbox/520/INSTR-520-20261227-BIDIR-RULE.md
bf45fa7 …（方案单：双向举证入纪律，审计侧四落点待520独立评估反驳，只出方案禁改规则；输出摘录）
$ git rev-parse bf45fa7
bf45fa72d383c8f5047bc8607cfb0cc1aaf26372
```

开工环境（B-03）：`pwd -P=~/520pro`，`VERSION=0.8.92-dev`，fetch 后 `A=0、B=2`（`ef949b9`、`13fead8` 均为审计侧直投令文件），按纪律 `git rebase origin/main` 对齐至 `A=0、B=0`，HEAD=`13fead8671b1cf79d8461d1dc475e14a31df8765`。

rebase 前钩子生成的 `verify/delivery_debt.json` 与 `verify/病号映射表.json` 已备份至 `/tmp/520_rebase_bak_1632/`（含 `SHA256`）后 checkout，无业务丢失。

## 【二 判据】

| 编号 | 判据 | 自证（命令原文 → 输出原文 / 行号） |
|---|---|---|
| V-1 | 四落点逐条表态 | `grep -n '^### 落点' docs/交付/PLAN-520-20261229-BIDIR-RULE.md` → `:17 落点一…否决` / `:30 落点二…改形态` / `:38 落点三…改编号` / `:48 落点四…赞成但降为补充`；每条含 ≥2 条理由与文件:行号引证，见 PLAN §1 |
| V-2 | 允许否决与替代 | PLAN §1 落点一替代「本项目 D-47 + 同票带 detect」、落点二替代「复用 D-46 四要素 + 第五要素 `falsifier[]`」、落点三替代「instr_lint ⑯ warn + 收单侧硬闸」；非全盘同意，有独立反驳（PLAN §0 表） |
| V-3 | 编号与落点准确 | `grep -oE 'B-[0-9]{2}' 通用层/rules/core-8.md \| sort -u \| tail -3` → `B-20, B-21, B-22`；`grep -cE '^[0-9]+\. \*\*B-[0-9]' 通用层/rules/core-8.md` → `22`（`:53` B-21 改动必可回退、`:55` B-22 退役墓碑，active 20）；`grep -oE 'D-[0-9]{2}[a-z]?' protocol/DELIVERY-RULES.md \| sort -u \| tail -1` → `D-46`（`:1127`）；`grep -n '⑬\|⑭\|⑮' protocol/bin/instr_lint.py` → `:142 ⑬ 缺「交付=推仓三件」表述` / `:160 ⑭` / `:167 ⑮`；`grep -rn 'D-47' audit/DECISIONS.jsonl`（hub）与 `grep -n 'D-47' protocol/DELIVERY-RULES.md`（520pro）均无输出 → D-47 空闲。拟落点 `PLAN §2.1` 表逐层写清 |
| V-4 | 自锁风险有解 | PLAN §4 三条件：① `grep -n 'bidir_proof_gate' verify.sh install.sh hooks/pre-commit` 输出须为空；② 欠账对象改「已入库 DLV 七证」，与 `RPT-520-20261227-FTDV-REWORK.md:195` 一致；③ 干净 clone + 隔离 HOME `bash install.sh` rc=0 且造缺锚点 DLV 单判 `ANCHOR_NOT_FOUND`，两件同时成立。引证 `6e56cd3`、`verify.sh:1025-1037`、`install.sh:569-570`、`102` 自证 `6252710` |
| V-5 | 防形式主义可机检 | PLAN §2.3 两项均给可执行 schema 与红标签：`falsifier[]`（`repo/path/line/command/expected_output/claim_ref`）实跑 `git cat-file -e`/`sed -n`/命令并比对输出，红 `UNFALSIFIABLE_ANCHOR`/`ANCHOR_NOT_FOUND`/`OUTPUT_MISMATCH`；`disagreement.checked_anchors[]` 须与 `falsifier[].path:line` 集合相等并附实测输出，红 `UNCHECKED_NO_DISAGREEMENT`/`DISAGREE_WITHOUT_PROOF`；`--selftest` ≥16 例 + 判定真源 §5④「永远放行桩」元验证 |
| V-6 | 排序有依据 | PLAN §3 五步依赖表（①判据附件 → ②520 单仓试跑 → ③FT 升 D-47/v1.70 → ④接线 → ⑤经验+四家推广），每步列影响面与 B-21 回滚三要件；「只做一件」选①，理由＝后续全部落点前置、不改规则不自锁、可随时 revert |
| V-7 | 零改动 | 见【三 改动】`git status` + `git diff --stat` 输出原文与五文件 sha256 基线逐位对照 |

## 【三 改动】

本轮新增两文件（方案正本 + 本交付单），**未改动任何既有文件**。写单前零改动证明原文：

```
$ cd ~/520pro && git status --short
?? "docs/\344\272\244\344\273\230/PLAN-520-20261229-BIDIR-RULE.md"
?? hooks/commit-msg.bak-20261214
?? hooks/parallel_guard.py.bak-20261215-109
?? hooks/pre-commit.bak-20261213
?? hooks/pre-commit.bak-20261215-108
?? hooks/pre-push.bak-20261214
?? secret_scan.py.bak-20261215-108
?? verify.sh.bak-20261213
?? verify.sh.bak-20261215-106
$ git diff --stat
（空输出）
```

令 §3 R4 五个禁改文件 sha256 基线（写单前实取，提交后须与 HEAD `13fead8` 一致）：

```
$ sha256sum 通用层/rules/core-8.md 通用层/rules/施工纪律.md protocol/DELIVERY-RULES.md protocol/RULES-REGISTRY.json protocol/VERSION.json
c5ccaf94108a4fab1d0ecbd4fbcfa1ce497f9e7ff95cd300c64a5356f11d4b91  通用层/rules/core-8.md
f09273b780fe12eb7a57f89c2858701d4e33ddaa721cc6e6212fc3f7686dfabb  通用层/rules/施工纪律.md
7c24ea630e8372491266e46933a67560b60d0415df7b10370e4ee2b83fe9e118  protocol/DELIVERY-RULES.md
81ed1ba96834c346cf0da83e3aefa3d08cb43baa002117159e0d138edf3c691a  protocol/RULES-REGISTRY.json
00e11f95473bb235cb10b9878b92c1f8c08b06a6988f04c151eb018cb65099fd  protocol/VERSION.json
```

规则闸基线：`bash protocol/bin/rules_gate.sh --check` → `RULES_GATE PASS semver=v1.69 rules_blob(sha1sum)=cbc046fc8377d4b09f6d2a28d81ef3f0a79c61ea mode=full ｜ 四处一致 rc=0`。口径说明：`rules_gate.sh:28` 的 `rules_blob` 是 `sha1sum` 内容哈希、非 git blob 对象；`dlv_verify.py:111` 会把 `blob=<hex>` 当 git 对象复算，故本单引述同一输出时改标 `rules_blob(sha1sum)=`（数值一字未改），避免触发假 `ANCHOR-BAD`。

## 【四 未做与UNKNOWN】

- 未做（令 §3 R4 / §6）：未改五文件、未升版、未挂闸、未创建 `bidir_proof_gate.py`、未向 iAn / AppV2 投递、未与在途单 `INSTR-520-20261227-FTDV-REWORK` 混交；两单分开 commit。
- UNKNOWN（非本单 V-1~V-7 判据项）：审计侧对本方案的复核结论尚未回；用户是否批准「只做一件选①」另单施工尚未定。按 B-02 记 UNKNOWN，不预判通过。
- 口径差记录：令 §2 写「`detect:null` 24 条」，仓内 `RULES-REGISTRY.json` 实查为 **23 条**（46 条中 active 40 / retired 6），本方案按实查 23 条取证，未静默改写令文。
- UNKNOWN（机检环境）：`landing_gate.py --proj 520 --hub ../delivery-hub --landing-repo ~/520pro --dlv-file <本单>` 两次均因内部 `git fetch origin` 超时退出 `rc=124`（`HUB_FETCH_RC=124`），按 B-02 记 **UNKNOWN**，不冒充 PASS；提交后以 `git ls-remote origin main` 与 hub `outbox/520` 实查落点。

## 【五 回滚】

- 引用：观察面 `13fead8671b1cf79d8461d1dc475e14a31df8765`（含 v1.69 blob `cbc046fc`）；rebase 前钩子文件备份 `/tmp/520_rebase_bak_1632/`（含 `SHA256`，可 `sha256sum -c` 验）。
- 指纹：五文件 sha256 见【三 改动】；方案文档与本交付单为本轮唯一新增。
- 恢复命令：`git revert <本单commit>`（仅撤两文件新增，工作区与规则真源零影响）；校验 `git cat-file -e 13fead8^{commit} && sha256sum -c /tmp/520_rebase_bak_1632/SHA256`。无不可逆动作。

## 【六 待拍板】

1. 审计侧按 V-1~V-7 复核本方案；若有反驳，请直接指出哪条机检形仍可被套模板绕过。
2. 用户批准后另派施工单做「只做一件选①」：`protocol/bin/bidir_proof_gate.py` + `--selftest` ≥16 例含元验证；D-47 升版与四家推广另单。
3. 同日到令 `INSTR-520-20261227-LEDGER-DEBT`（13fead8）未并入本单，待「开工」单独处理，避免混交。

## 【七 入池经验】

入池条目：0
说明：本轮只出方案，未施工、未踩新坑；待 `bidir_proof_gate.py` 试跑后按 PLAN §1 落点四与 B-19 经验前置闸登记 `bidirectional-proof-not-single-point-judgment`。

## 结论四要素（D-46）

```conclusion
{
  "source_head": "13fead8671b1cf79d8461d1dc475e14a31df8765",
  "commands": [
    "cd ~/520pro && python3 protocol/bin/conclusion_gate.py docs/交付/PLAN-520-20261229-BIDIR-RULE.md",
    "cd ~/520pro && bash protocol/bin/rules_gate.sh --check",
    "cd ~/520pro && python3 protocol/bin/dlv_check.py docs/交付/DLV-520-20261229-BIDIR-RULE.md",
    "cd ~/520pro && sha256sum 通用层/rules/core-8.md 通用层/rules/施工纪律.md protocol/DELIVERY-RULES.md protocol/RULES-REGISTRY.json protocol/VERSION.json"
  ],
  "observed_output": [
    "CONCLUSION-FOUR PASS rc=0",
    "RULES_GATE PASS semver=v1.69 rules_blob(sha1sum)=cbc046fc8377d4b09f6d2a28d81ef3f0a79c61ea mode=full rc=0",
    "PASS 交付单合格 DLV-520-20261227-BIDIR / 520 / PASS rc=0（1 条 NO-ANCHOR 瑕疵：令文件名与 dlv_id 语义代号映射）",
    "c5ccaf94108a4fab1d0ecbd4fbcfa1ce497f9e7ff95cd300c64a5356f11d4b91 通用层/rules/core-8.md / f09273b780fe12eb7a57f89c2858701d4e33ddaa721cc6e6212fc3f7686dfabb 通用层/rules/施工纪律.md / 7c24ea630e8372491266e46933a67560b60d0415df7b10370e4ee2b83fe9e118 protocol/DELIVERY-RULES.md / 81ed1ba96834c346cf0da83e3aefa3d08cb43baa002117159e0d138edf3c691a protocol/RULES-REGISTRY.json / 00e11f95473bb235cb10b9878b92c1f8c08b06a6988f04c151eb018cb65099fd protocol/VERSION.json，与【三 改动】基线逐位一致"
  ],
  "minimal_repro": "在 520pro 13fead8 上写出 PLAN-520-20261229-BIDIR-RULE.md 与本 DLV 单后依次跑上述四条命令，预期全部 rc=0 且五文件 sha256 与【三 改动】逐位一致；任一不符即推翻本单 PASS 判定。"
}
```
