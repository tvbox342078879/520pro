---
type: DLV
project: "520"
dlv_id: DLV-520-20261228-FTDV
phase: DELIVERY
instr_id: INSTR-520-20261227-FTDV-REWORK
responds_to: INSTR-520-20261227-FTDV-REWORK
actor: 520
repo: 520
commit: c5fc867
parent: c5fc867
instr_sha: 6eb76b14809ebf42092ba9725671f353c119a058
landing_ref: c5fc867
progress_ref: "docs/交付/RPT-520-20261227-FTDV-REWORK.md"
rollback_ref: rollback/pre-instr-ftdv-rework-20261227
verdict: PASS
unknown: 0
author: 520
rules_version: v1.69
ts: 2026-12-27T16:10+08:00
criteria: [{"id": "V-1 R1四条问答", "result": "PASS", "why": "B-09:39 后半句含落库授权，S-19:34 禁产物区并指 03-520Pro，同向；grep 无「不必落库」硬证据，已更正归因为闸降级+后半句读漏；见一"}, {"id": "V-2 R2时序链", "result": "PASS", "why": "099 R1=6e56cd3 (2026-12-13 00:53:32 +0800)，git log -S 定位唯一降warn提交；12-10~12-27 逐日表 12-15~12-26 全 0；见二"}, {"id": "V-3 R3三方案", "result": "PASS", "why": "甲/乙/丙含做法/影响面/回滚/风险，并正面回答 6a27851 自锁与可验证破法；见三"}, {"id": "V-4 R3未越权", "result": "PASS", "why": "未改条文/未升版/未挂闸/未动 detect:null 24 条；见五"}, {"id": "V-5 R4可执行", "result": "PASS", "why": "19901 判定式、复跑命令、四项 want 值、记账口径齐全；实测真查 4/4 GREEN；见四"}, {"id": "V-6 R5落行号", "result": "PASS", "why": "四家实名 + 每家 warn 行号 + 挂闸缺口调用点齐全；见四"}, {"id": "V-7 16/16不回退", "result": "PASS", "why": "cloud_delivery_gate.py --selftest RESULT 16/16 GREEN rc=0；见四"}, {"id": "V-8 命令与输出原文", "result": "PASS", "why": "R1-R5 每条附命令原文与输出原文，无「已验证/已确认」空话；见一~四与 RPT 报告"}]
---

> **勘误记录（2026-12-29，INSTR-520-20261229-DLVANCHOR F 组）**：仅修正 front-matter `parent: 376c83e → c5fc867`（`ba682c0^=c5fc867`）；`commit: c5fc867` 为 `dlv_verify.py` 明文允许的合法锚，保持不变；正文一字未动。

# DLV-520-20261228-FTDV · 补证 C 归因更正与 R1–R5 再取证

落点口径：`instr_sha` 按 `protocol/bin/landing_gate.py:147`（`^{commit}`）填 hub 令所在 commit `6eb76b14809ebf42092ba9725671f353c119a058`；令 blob sha `d514c3b9f3cef177b4c077123ff6d77337d929f0` 与 sha256 `0954887a…` 见 RPT §0。`landing_ref: c5fc867` 显式指定落点，避免 `progress_ref` 日期串 `20261227` 被 `[0-9a-f]{7,40}` 误提。

单号映射：本文件名按令 §8.2 为 `DLV-520-20261228-FTDV-REWORK.md`；front-matter `dlv_id` 按本仓 `protocol/bin/dlv_check.py:27` 语义代号正则收敛为 `DLV-520-20261228-FTDV`（FTDV），二者指同一交付单。

## 【一 取证】

令指纹与开工对齐（`INSTR-520-20261227-FTDV-REWORK`）：

```
$ git -C ~/520pro hash-object docs/入单/INSTR-520-20261227-FTDV-REWORK.md
d514c3b9f3cef177b4c077123ff6d77337d929f0
$ sha256sum docs/入单/INSTR-520-20261227-FTDV-REWORK.md
0954887a13793c1d581d3b703f1e50d38a2465f3f7e7c137abf35bfb1bd1f293  docs/入单/INSTR-520-20261227-FTDV-REWORK.md
$ git -C ../delivery-hub rev-parse origin/main:inbox/520/INSTR-520-20261227-FTDV-REWORK.md
d514c3b9f3cef177b4c077123ff6d77337d929f0
$ cd ~/520pro && git log --oneline -1 && echo "A=$(git rev-list --count origin/main..HEAD) B=$(git rev-list --count HEAD..origin/main)"
c5fc867 INSTR: 投递 INSTR-520-20261227-FTDV-REWORK.md 到仓内收单口（审计侧 API 直投，真源 hub inbox/520/）
A=0 B=0
```

**R1 四条问答（命令 + 输出原文 + 行号）**：

```
$ grep -n 'B-09' ~/.codebuddy/rules/core-8.md
39:9. **B-09 产物纪律**：...需留档的经**库务司正门归类落云端资料库**并登记索引（space-hub `archive`/`products`），不进 App 产物面板。｜验证 V-PRODUCT

$ grep -n 'S-19' ~/.codebuddy/rules/施工纪律.md
34:17. **S-19 产物区禁落令（520 版）**：用户原话「禁止落产物区，一律进资料库自己名下的文件夹」。520 名下只有一个夹：03-520Pro（名字一字不改）。硬令——①交付物一律进 03-520Pro，会话产物区是禁区不是过路点...②交付成立只看两样：夹内有文件 + 回执里有路径...④判红：本轮产物区新增 > 0 即判红...｜判据 人工

$ grep -rnE '不必落库|无需落库|不需要落库|依据 ?B-09' docs/ protocol/ | head -20
（无输出，rc=1）
```

判断：① B-09 **有**落库去处授权（`core-8.md:39` 后半句）；② S-19 **是**禁产物区并指 `03-520Pro`（`施工纪律.md:34`）；③ 两条**同向**，禁同一对象、去同一处；④ 拿不出比审计侧时序更硬的矛盾证据，**更正归因**为「闸降级（`6e56cd3`）+ B-09 后半句被读漏」。完整原文见 `docs/交付/RPT-520-20261227-FTDV-REWORK.md` §1。

## 【二 判据】

**R2 时序链（命令 + 输出原文）**：

```
$ git show --format='%H%n%ai%n%s' --stat 6e56cd3 | head -8
6e56cd3cc1de66b2840655a1bc008fcae2951213
2026-12-13 00:53:32 +0800
op: 落库欠账降为装机提示 + 钩子写仓移出提交路径（INSTR-099 R1 T1+T2）
 hooks/pre-commit       | 60 ++++++++++++++++++++++++++++++--------------------
 hooks/sync_channels.sh |  9 ++++++++
 secret_scan.baseline   | 21 ++++++++++++++++++++++
 verify.sh              | 11 ++++++++-

$ git log --oneline -S '落库欠账' -- verify.sh
6e56cd3 op: 落库欠账降为装机提示 + 钩子写仓移出提交路径（INSTR-099 R1 T1+T2）

$ git show 6e56cd3^:verify.sh | sed -n '1005p'
  no "交付落库对账有红项（假交付/ledger 损坏）："
$ sed -n '1036p' verify.sh
  warn "交付落库对账有红项（提示，不阻断装机；判据强度不变，单跑 gate 仍 rc≠0）："

$ python3 verify/gate_archive_ledger.py
  ✗ [archive-ledger] 落库欠账 4 条未还（账本制，不随窗口消失）：
       D-5425a1e-F02  01-方法论  ← 5425a1e  龄 4
       D-5425a1e-F06  05-复盘与判例  ← 5425a1e  龄 4
       D-83094dd-F02  01-方法论  ← 83094dd  龄 3
       D-def40ae-F02  01-方法论  ← def40ae  龄 2
rc=2
```

12-10 至 12-27 逐日落库件数（`space_hub._kids` 全量文件节点 `updatedAt` 实查，命令原文见 RPT §2.2）：

```
2026-12-10 3   2026-12-11 25  2026-12-12 18  2026-12-13 4
2026-12-14 1   2026-12-15 0   2026-12-16 0   2026-12-17 0
2026-12-18 0   2026-12-19 0   2026-12-20 0   2026-12-21 0
2026-12-22 0   2026-12-23 0   2026-12-24 0   2026-12-25 0
2026-12-26 0   2026-12-27 2
```

注：12-27 的 2 件是补证 B 真查正例 `_520_cloud_positive.json` / `_520_cloud_doc_positive.md`，非交付单；最后交付单落库为 `2026-12-14 22:24` `DLV-520-20261214-089`；**12-15 至 12-26 连续 12 天整齐归零**，降级 `6e56cd3` 在归零前 39 小时。

**R4 19901 判定式与真查 4/4（命令 + 输出原文）**：

```
$ python3 ~/.codebuddy/skills/library/space_api.py space.manage.export-node --nodeId=foJpNRYVQdY4f3H5n8lYX0 --kind=doc
{"api":"space.manage.export-node","data":{"taskId":"si-7c38b436-b34c-465f-87e8-8ecacf37d524"},"traceid":"1df0fc1ada5a4a262ca0507e4a1346a4"}
$ python3 ~/.codebuddy/skills/library/space_api.py space.manage.query-export-progress --taskId=si-7c38b436-b34c-465f-87e8-8ecacf37d524 | head -c 260
{"api":"space.manage.query-export-progress","data":{"status":"done","progress":100,"fileName":"RPT-520-20261213-PG-LOCK.md","fileType":"md","mimeType":"text/markdown","cosUrl":"https://..."}}
$ python3 protocol/bin/cloud_delivery_gate.py --verify-cloud-selftest; echo "rc=$?"
GREEN | 反例1 抄别处真node_id填错夹 | want=PARENT_MISMATCH got=PARENT_MISMATCH
GREEN | 反例2 sha256编造 | want=FAKE_PROOF got=FAKE_PROOF
GREEN | 反例3 只有路径无节点 | want=NO_CLOUD_PROOF got=NO_CLOUD_PROOF
GREEN | 正例4 真实上传且sha256一致 | want=PASS got=PASS
CLOUD_VERIFY_RESULT 4/4 GREEN
rc=0
$ python3 protocol/bin/cloud_delivery_gate.py --selftest; echo "rc=$?"
RESULT 16/16 GREEN
rc=0
```

判定式：锁仍在＝`export-node` 无 `data.taskId` 且含 `code:19901`，或 10 次轮询无 `status=done`/`cosUrl`；已释放＝有 `data.taskId` 且 `status=done,progress=100` 且 `cosUrl` 下载可读 sha256。记账口径：复跑仍 19901 记 `UNKNOWN（CLOUD_PROBE_UNAVAILABLE）`，不记 PASS/FAIL；内容一致性不得宣称已验。完整 want 值与 obs 原文见 RPT §4.2。

**R5 四家 warn 行号（命令 + 输出原文）**：

```
$ grep -nE 'warn .*(落库|archive|资料库)|提醒：archive_ledger|产出出口未接线' verify.sh hooks/next_anchor.py
verify.sh:389:      || no "  └ 产出出口未接线（学习成品不会进资料库）"
verify.sh:1036:  warn "交付落库对账有红项（提示，不阻断装机；判据强度不变，单跑 gate 仍 rc≠0）："
hooks/next_anchor.py:655:                    msg += '｜📦 提醒：archive_ledger 今日无落库回执——本轮交付完成后走 space-hub archive 正门落库'
$ grep -nE 'cloud_delivery|archive_ledger|receipt_gate|conclusion_gate|rules_audit|canon_check' protocol/bin/rules_gate.sh
112:  if ! python3 "$HUB/protocol/bin/rules_audit.py" --consistency >/tmp/rg_reg.txt 2>&1; then
$ grep -nE 'cloud|node_id|parent_id|Library|我的资料' protocol/bin/dlv_check.py
（无输出，rc=1）
```

四家实名 + 行号：520＝`verify.sh:1036` warn / `hooks/next_anchor.py:655` 提醒，缺口 `verify.sh:1027` else 分支 + `rules_gate.sh` 无 `cloud_delivery_gate.py` 调用；iAn / AppV2（V2）＝**无自有 warn 行**，仅共享上述两条（且 `next_anchor.py:648` 只读 520 仓 `archive_ledger.json`），缺口 `DELIVERY-RULES.md:756` 正则零脚本实现；audit＝**无自有 warn 行**，共享同上，缺口代落单无校验入口（`cloud_delivery_gate.py:106,108` 未挂执行路径）。

## 【三 改动】

- 新建 `docs/交付/RPT-520-20261227-FTDV-REWORK.md`：R1–R5 完整取证与三方案对比。
- 更正 `docs/入单/FT-520-20261227-DELIVERY-CONSOLIDATION.md`：C2 归因更正 + 补证 A 失败后果补四家 warn 行号；标注「待审计侧判、R3 未定稿」。
- 修正 `protocol/bin/cloud_delivery_gate.py:255-256` 两处自证用例声明错误（反例1 want 去 `WRONG_PARENT_ID`；反例2 在 `NORMALIZED_MATCH` 下改 `cloud_sha256`）；不改判据逻辑、不挂闸。
- **R3 三方案（甲恢复阻断 / 乙 CI 交单侧硬闸 / 丙补 `D-33`/`D-34` detect）只出方案，未施工**，做法/影响面/回滚/风险见 RPT §3。

对 12-13 降级原始理由的正面回答：`verify.sh:1032-1035` 明示「提交本身会产生欠账 → 欠账又阻断下一次 install.sh，机制自锁（6a27851 起恒 rc=1，6a27851^ 绿）」，故**方案甲单独恢复阻断会重演自锁**。可验证破法＝把欠账对象从「8 个技能 CHANGELOG bump」改为「已入库 `docs/交付/DLV-*.md` 内嵌七证 + `--verify-cloud` 真查」，顺序写死「先落库取七证 → 再写 DLV 单入仓」，使 commit 落盘瞬间欠账恒为 0；验证＝干净 clone `install.sh` rc=0 + 假 DLV 单 `NO_CLOUD_PROOF` BLOCK + 抄真 node_id 单 `PARENT_MISMATCH`/`FAKE_PROOF` BLOCK。

## 【四 未做与UNKNOWN】

- `unknown: 0`：补证 B 三项 UNKNOWN 因导出锁释放并实测 4/4 GREEN 已全部消解。
- 未做（按令 §7）：未改 `core-8.md`/`施工纪律.md`/`DELIVERY-RULES.md` 条文；未升 `VERSION.json`/`RULES.ref.json`（仍 v1.69）；未把 `cloud_delivery_gate.py` 挂进 `rules_gate.sh`/`verify.sh`；未向 iAn/AppV2 投递；未动 `detect:null` 24 条；R3 三方案待用户拍板后另单施工。
- FT 票判定状态仍为待批（PENDING），本单取证结论先出报告，待审计侧判定后再决定是否入票定稿。

## 【五 回滚】

回滚点：`6e56cd3^:verify.sh`（阻断版）与本单前 HEAD `c5fc867`；指纹 `c5fc867`；恢复命令 `git checkout c5fc867 -- docs/交付/RPT-520-20261227-FTDV-REWORK.md docs/入单/FT-520-20261227-DELIVERY-CONSOLIDATION.md protocol/bin/cloud_delivery_gate.py`（仅回退本单三文件，不触碰任何规则正文）。本单未做不可逆动作，未演练破坏性恢复。

## 【六 待拍板】

- R3 甲/乙/丙三方案待用户拍板；拍板后另单施工，不在本单执行。
- 审计侧按 §6 V-1~V-8 复核，判定是否由 PARTIAL 转 PASS。

## 【七 入池经验】

入池条目：0

本单为纠偏取证单，方法论沉淀待审计侧判定后另单入池。
