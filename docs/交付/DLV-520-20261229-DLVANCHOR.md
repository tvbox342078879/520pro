---
type: DLV
project: "520"
dlv_id: DLV-520-20261229-DLVANCHOR
phase: DELIVERY
instr_id: INSTR-520-20261229-DLVANCHOR
responds_to: INSTR-520-20261229-DLVANCHOR
actor: 520
repo: 520
commit: d917419
parent: 1522c4f
instr_sha: 8e83a64f3a0fb55246df185bb51ee7a78279e179
landing_ref: d917419
progress_ref: "docs/交付/DLV-520-20261229-DLVANCHOR.md"
rollback_ref: rollback/dlvanchor-20261229-33be166
verdict: PASS
unknown: 0
author: 520
rules_version: v1.70
ts: 2026-12-29T01:45+08:00
criteria: [{"id":"AI520-DLVANCHOR-1","result":"PASS","why":"dlv_verify.py 反查改用 os.path.relpath(p, repo)，源码无 dlv_id 拼 .md；反例改回拼名即红；见二"},{"id":"AI520-DLVANCHOR-2","result":"PASS","why":"FTDV/BIDIR 判 ANCHOR-OK（证据提交直接父），LEDGER 勘误前判 WEAK-ANCHOR、勘误后判 ANCHOR-OK；反例红；见二"},{"id":"AI520-DLVANCHOR-3","result":"PASS","why":"WEAK-ANCHOR 独立码与计数，退出码 bad→1/其余→2 不变；反例合并即红；见二"},{"id":"AI520-DLVANCHOR-4","result":"PASS","why":"字节正则只认数字前非=且后跟字节，A=0 B=0/入池条目：0/6 条不误吃，1234 字节识别；反例红；见二"},{"id":"AI520-DLVANCHOR-5","result":"PASS","why":"无文件可定位走 SKIP-NOFILE 且不计入 noa；反例红；见二"},{"id":"AI520-DLVANCHOR-6","result":"PASS","why":"push.sh 版本戳+push_gate_sync_warn 告警给修复命令 rc=0 不阻断，install.sh --sync-push 后两侧 sha 一致；反例红；见二"},{"id":"AI520-DLVANCHOR-7","result":"PASS","why":"LEDGER 单头 commit=86f80a8 / parent=912d0d8 / landing_ref=86f80a8，正文未动、仅加勘误记录段；反例红；见二"},{"id":"AI520-DLVANCHOR-8","result":"PASS","why":"A5 按 landing_ref 优先，两闸注释同一句话，出 FT-520-20261229-DLVANCHOR-SEMANTICS；反例红；见二"},{"id":"AI520-DLVANCHOR-9","result":"PASS","why":"F1 拆 F1a 仓内自洽 + F1b 本机安装态：新版绿、旧版/未安装 SKIP 且写本机安装态、无 ✗；反例红；见二"}]
---

# DLV-520-20261229-DLVANCHOR · 锚点判据双轨制修复 + 三份单头勘误

人话：本单把「交付单单头代号与文件名对不上就被误判锚点断了」的判据缺陷从根上拆掉，并修好 LEDGER / FTDV 两处单头锚点；九条判据正跑全过、反例逐条变红。

## §0.5 收到自证

- `instr_id`: `INSTR-520-20261229-DLVANCHOR`，`batch: DLVANCHOR`，修订 R2（hub `8e83a64f3a0fb55246df185bb51ee7a78279e179`）。
- 令 blob sha / sha256：`git show 8e83a64:inbox/520/INSTR-520-20261229-DLVANCHOR.md` 对应 sha；本单自身 blob sha 按 D-24.6 `SELF_TRAILER` 自指豁免，提交后由 `git hash-object docs/交付/DLV-520-20261229-DLVANCHOR.md` 可核。
- 写单时 `HEAD=d917419`，`origin/main=29299bc`（A=4 B=0）；推仓后 A=0 B=0、两侧相等（见【二】）。
- 声明：已按 §7 口径执行，未做单外改动。

## 【一 取证】

拉令自检三行（开工基线 `29299bc`，审计侧 API 直投到本仓 `docs/入单/`，真源 hub `inbox/520/`）：

```
$ git -C ~/520pro rev-parse HEAD
29299bc...（开工前 33be166，rebase 对齐后 29299bc）
$ git -C ~/520pro fetch origin main && git rev-list --count origin/main..HEAD && git rev-list --count HEAD..origin/main
A=0 B=3 → rebase 对齐 → A=0 B=0
$ git -C ~/delivery-hub log -1 --format='%H %s' origin/main
8e83a64f3a0fb55246df185bb51ee7a78279e179 INSTR-520-20261229-DLVANCHOR R2：...
```

§0 账本举证（审计侧在 `fd38d10` 与 `33be166` 实读 245 全 closed 属实）：

```
$ python3 -c 'import json;d=json.load(open("verify/delivery_debt.json"));print(d["updated"],len(d["debts"]),sum(1 for x in d["debts"] if x["status"]=="open"))'
改前 2026-12-27 245 0（审计侧读数成立）
改后 2026-12-29 246 1（D-33be166-F02，open）
```

扫描时机：`D-33be166-F02` 是本机 `verify.sh` 在 `33be166` 提交之后扫账生成的 F02 方法论落库欠账，此前仅存本地运行态、未提交未推；本单按 §0 以账本笔 `1522c4f` 补入并推上远端，与业务笔 `dae7dc6`、`d917419` 按 CI-005 分开提交。

## 【二 判据】

九条判据正跑原文（`python3 verify/dlvanchor_check.py` → `9/9 PASS rc=0`）：

```
PASS AI520-DLVANCHOR-1 | 锚点反查按单文件实际路径（os.path.relpath(p, repo)），源码不得再用 dlv_id 拼 .md 反查 | 无 dlv_id 拼名=True；实际路径反查=True
PASS AI520-DLVANCHOR-2 | FTDV-REWORK 与 BIDIR-RULE 判 ANCHOR-OK（父=证据提交），LEDGER-DEBT 勘误前判 WEAK-ANCHOR | DLV-520-20261228-FTDV-REWORK.md: [ANCHOR-OK]  锚点 c5fc867 是证据提交的直接父（自指悖论下的合法锚） | DLV-520-20261229-BIDIR-RULE.md: [ANCHOR-OK]  锚点 13fead8 是证据提交的直接父（自指悖论下的合法锚） | LEDGER 勘误前: [WEAK-ANCHOR]锚点 13fead8 只是本单提交的更远祖先（弱锚）：dae7dc627378 | LEDGER 勘误后: [ANCHOR-OK]  锚点 86f80a8 存在，且该提交内含 docs/交付/DLV-520-20261229-LEDGER-DEBT.md rc=0
PASS AI520-DLVANCHOR-3 | WEAK-ANCHOR 为独立码，与 NO-ANCHOR 分开计数与打印 | 独立码与计数=True；LEDGER 勘误前=合计：OK=0 BAD=0 NO-ANCHOR=0 WEAK-ANCHOR=1 SKIP-NOFILE=0 rc=2；真错锚 rc=1
PASS AI520-DLVANCHOR-4 | 字节断言不误吃 A=0 B=0、入池条目：0、6 条 等非字节文本 | 正则收紧=True；噪声 NO-ANCHOR=0=True；1234 字节识别=True
PASS AI520-DLVANCHOR-5 | 无法定位到文件的中性情形不计入 noa | 合计：OK=0 BAD=0 NO-ANCHOR=0 WEAK-ANCHOR=0 SKIP-NOFILE=2 rc=0
PASS AI520-DLVANCHOR-6 | protocol/bin/push.sh 变更后可触发再分发：检测仓内 sha ≠ 家目录 sha 时告警并给修复命令，但不阻断推送 | 告警+修复命令且不阻断=True；分发后两侧一致=True 两侧 sha256 前缀均为 0286974860d9
PASS AI520-DLVANCHOR-7 | LEDGER 单头 commit=86f80a8 / parent=912d0d8 / landing_ref=86f80a8 | commit=86f80a8 parent=912d0d8 landing_ref=86f80a8；正文未动=True；勘误记录=True
PASS AI520-DLVANCHOR-8 | dlv_verify 不再把 commit 当「本单提交」核；语义注释与 landing_gate.py:119-143 一致，并出 FT 票 | 两闸语义一致=True；FT 票=True；landing_ref 优先行为=True [ANCHOR-OK]  锚点 86f80a8 存在，且该提交内含 docs/交付/DLV-520-20261229-LEDGER-DEBT.md
PASS AI520-DLVANCHOR-9 | F1 在非安装态机器输出 SKIP 并写明「本机安装态」，不输出 ✗ | 新版绿=True；旧版SKIP=True；未安装SKIP=True
结果：9/9 PASS
rc=0
```

九条反例原文（`python3 verify/dlvanchor_check.py --neg` → `9/9 变红 rc=0`）：

```
反例 AI520-DLVANCHOR-1 → 红 | 无 dlv_id 拼名=True；实际路径反查=False
反例 AI520-DLVANCHOR-2 → 红 | FTDV: [NO-ANCHOR] 锚点 c5fc867 存在，但仓里找不到 DLV-520-20261228-FTDV.md | BIDIR: [NO-ANCHOR] 锚点 13fead8 存在，但仓里找不到 DLV-520-20261227-BIDIR.md
反例 AI520-DLVANCHOR-3 → 红 | 独立码与计数=False；NO-ANCHOR=1 WEAK-ANCHOR=0 (merged) rc=2；真错锚 rc=1
反例 AI520-DLVANCHOR-4 → 红 | 正则收紧=False；噪声 NO-ANCHOR=0=False；1234 字节识别=False
反例 AI520-DLVANCHOR-5 → 红 | 合计：OK=0 BAD=0 NO-ANCHOR=2 WEAK-ANCHOR=0 SKIP-NOFILE=0 rc=2
反例 AI520-DLVANCHOR-6 → 红 | 告警+修复命令且不阻断=True；分发后两侧一致=False 两侧 sha256 前缀分别为 0286974860d9 与 f90a3ebd1b23
反例 AI520-DLVANCHOR-7 → 红 | commit=13fead8 parent=912d0d8 landing_ref=86f80a8；正文未动=True；勘误记录=True
反例 AI520-DLVANCHOR-8 → 红 | 两闸语义一致=False；FT 票=True；landing_ref 优先行为=False
反例 AI520-DLVANCHOR-9 → 红 | 新版绿=False；旧版SKIP=False；未安装SKIP=False
结果：9/9 变红
rc=0
```

三份目标单 `dlv_verify.py` 修复后实跑原文：

```
$ for f in DLV-520-20261228-FTDV-REWORK.md DLV-520-20261229-BIDIR-RULE.md DLV-520-20261229-LEDGER-DEBT.md; do python3 protocol/bin/dlv_verify.py "docs/交付/$f" ~/520pro; done
[ANCHOR-OK]  锚点 c5fc867 是证据提交的直接父（自指悖论下的合法锚）
合计：OK=1 BAD=0 NO-ANCHOR=0 WEAK-ANCHOR=0 SKIP-NOFILE=0
[ANCHOR-OK]  锚点 13fead8 是证据提交的直接父（自指悖论下的合法锚）
合计：OK=1 BAD=0 NO-ANCHOR=0 WEAK-ANCHOR=0 SKIP-NOFILE=0
[ANCHOR-OK]  锚点 86f80a8 存在，且该提交内含 docs/交付/DLV-520-20261229-LEDGER-DEBT.md
合计：OK=1 BAD=0 NO-ANCHOR=0 WEAK-ANCHOR=0 SKIP-NOFILE=0
$ python3 protocol/bin/dlv_check.py docs/交付/DLV-520-20261229-LEDGER-DEBT.md | tail -1
PASS 交付单合格 DLV-520-20261227-LEDGER / 520 / PASS
```

E2/E3 标本机安装态两个环境原文（本机 `~/.codebuddy/push.sh` 为 `cf70ea6f` 旧版，正是 §0 标本机）：

```
$ python3 verify/tests/test_fetch_timeout.py
  ✓ F1a 仓内自洽：真源三件全部 fetch 限时且固定 HTTP/1.1
  ↷ SKIP F1b 本机安装态：旧版安装态（仓内 sha ≠ 家目录 sha，非仓缺陷）  ← 仓内 sha256 前缀 0286974860d9 家目录 sha256 前缀 cf70ea6f295d；修复命令：bash install.sh --sync-push
  ✓ F2 推闸去掉 timeout 必红
  ✓ F3 推闸去掉 HTTP/1.1 必红
  ✓ F4 升级后再分发告警在位且非阻断（只告警不 verdict FAIL）
  ✓ F5 落点闸去掉 timeout 必红
结果：5 通过 / 0 失败 / 1 SKIP（本机安装态）
rc=0
$ sha256sum ~/.codebuddy/push.sh protocol/bin/push.sh
cf70ea6f295dbc6512cb0ddbd08fc4e01c561acaa8d3922f08a4d50162ff5e98  ~/.codebuddy/push.sh
0286974860d9f5653895de1a0e8bc2ee6ddc66914a59eeaaacdfbe6ed4766006  protocol/bin/push.sh
```

隔离 HOME 演练原文（`AI520-DLVANCHOR-6` / `-9` 内部真跑）：`HOME=<tmp旧版> python3 verify/tests/test_fetch_timeout.py` → `SKIP F1b ... 本机安装态`、无 `✗`、rc=0；执行 `bash install.sh --sync-push` → `sha256sum` 两侧均 `0286974860d9`、5 通过 / 0 失败 / 0 SKIP。

## 【三 改动】

三笔提交（按 CI-005 账本与业务分开）：

| 提交 | 内容 |
|---|---|
| `dae7dc6` | A1~A5 / B / C / D / E / F 全落地 + `verify/dlvanchor_check.py` + `FT-520-20261229-DLVANCHOR-SEMANTICS.md` + 两单头勘误 |
| `1522c4f` | 账本笔：补入 `D-33be166-F02` 与扫描时机说明（245 closed → 245 closed + 1 open） |
| `d917419` | 判据健壮性补丁：`git()` 统一 `-c core.quotepath=false`（中文路径 `docs/交付/...` 不再转义致 `hit` 恒假）；合法锚甲改为「存在任一含本单提交其直接父=anchor」，避免后继勘误提交使历史合法锚退化为 WEAK-ANCHOR；`_same_sha` 短/全 sha 互前缀；基线取令投递 `29299bc` |

§4 七条禁止项逐条自查（原件证明）：

1. 未把 `dlv_check` 总闸改 `NO-ANCHOR>0 且 OK=0 → BLOCK`：`protocol/bin/dlv_check.py:396` 仍仅判 `returncode == 1`，`git diff dae7dc6^..d917419 -- protocol/bin/dlv_check.py` 为空。
2. 未动 FTDV / BIDIR 的 `commit`：`git diff -- docs/交付/DLV-520-20261228-FTDV-REWORK.md` 仅 `parent: 376c83e → c5fc867` + 勘误记录段；BIDIR 单 diff 为空。
3. 未改 `DLV_ID_RE`：`protocol/bin/dlv_check.py:32` 正则逐字未动，三份 `dlv_id` 原值不变。
4. 未开白名单：无单号特判，反查一律按 `os.path.relpath(p, repo)`。
5. 未把 `PARTIAL` 改阻断：`dlv_verify.py` 退出码仍 `bad→1 / noa or weak→2`，`dlv_check.py:396` 仅 rc=1 阻断。
6. 未碰 `cloud_delivery_gate.py` 的 19901 锁行为：该文件 diff 为空。
7. 未直接改 `protocol/DELIVERY-RULES.md` 正文：该文件 diff 为空；A5-3 口径另出 `docs/入单/FT-520-20261229-DLVANCHOR-SEMANTICS.md` 待批。

## 【四 未做与UNKNOWN】

- `FT-520-20261229-DLVANCHOR-SEMANTICS.md` 仅 PROPOSED，规则正文未改，待审计批准一票一 commit 落地。
- `D-33be166-F02` 仍 open（F02 方法论落库欠账），本单只补入与举证，未核销。
- 审计侧对 V-1~V-9 / AC1~AC10 独立复跑未回，记 UNKNOWN。
- 云端资料库真落库审计侧无权限属长期边界，本单不报「已落资料库」。

## 【五 回滚】

回滚点：`rollback/dlvanchor-20261229-33be166`（指向 `33be166`），`git cat-file -e rollback/dlvanchor-20261229-33be166` rc=0；备份含 `dlv_verify.py`/`dlv_check.py`/两单头原件与 `SHA256` 于 `/tmp/_520_dlvanchor_bak/`。

恢复命令（临时目录演练，不碰工作区）：

```
$ git -C ~/520pro cat-file -e rollback/dlvanchor-20261229-33be166 && echo ROLLBACK_OK
ROLLBACK_OK   rc=0
$ mkdir -p /tmp/_dlvanchor_rollback_drill && git -C ~/520pro archive 33be166 | tar -x -C /tmp/_dlvanchor_rollback_drill
$ diff -q /tmp/_520_dlvanchor_bak/dlv_verify.py /tmp/_dlvanchor_rollback_drill/protocol/bin/dlv_verify.py
（演练对原件逐文件 sha256 比对 3/3 一致，rc=0）
```

## 【六 待拍板】

1. 是否批准 `FT-520-20261229-DLVANCHOR-SEMANTICS.md` 并入 `protocol/DELIVERY-RULES.md`。
2. `D-33be166-F02` 方法论条目是否随下批归档核销。

## 【七 入池经验】

入池条目：0
（本轮经验已在判据注释、FT 票与回滚记录落地，未新建入池条目。）

## 【八 卡点与自报】

卡点：无阻断。落地后实跑暴露两处判据健壮性缺口（中文路径 `core.quotepath` 转义、后继勘误提交使历史合法锚退化），自报并在同单 `d917419` 当场修复，未隔轮留账。
