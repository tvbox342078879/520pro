---
type: DLV
project: "520"
dlv_id: DLV-520-20261229-RULECLOSE-A
phase: DELIVERY
instr_id: INSTR-520-20261229-RULECLOSE-A
responds_to: INSTR-520-20261229-RULECLOSE-A
actor: 520
repo: 520
commit: df695daa0e6394d64fec1d0f3ca9107f80566cc3
sha256: aa3946770a90fd28e320bc6e0e62b98d2558fa50adb7dea21282142d6a8dd3ea
parent: 5a025eb319642244919bbae06200d65be1b26855
instr_sha: 1b556e16d93903e96635ecfc7d8af6a8ef993478
landing_ref: df695daa0e6394d64fec1d0f3ca9107f80566cc3
progress_ref: "docs/交付/DLV-520-20261229-RULECLOSE-A.md"
rollback_ref: c0454842e0051a952aacec8e3190db70e7f87682
verdict: PASS
unknown: 0
author: 520
rules_version: v1.71
ts: 2026-12-29T23:10+08:00
criteria: [{"id":"A-1","result":"PASS","why":"本仓跑 bash protocol/bin/rules_gate.sh → rc=0 RULES_GATE PASS mode=full；见【二 判据】"},{"id":"A-2","result":"PASS","why":"手改 RULES.ref.json full_bytes=144217 → FAIL STALE_REF full_bytes rc=5；见【二 判据】"},{"id":"A-3","result":"PASS","why":"sync_ref.py --write 复原后跑闸 rc=0；见【二 判据】"},{"id":"A-4","result":"PASS","why":"5037B 指针页仓（hub 实物）跑新版闸 → INFO STALE_REF_SKIP，其余码照常，rc=0；见【二 判据】"},{"id":"A-5","result":"PASS","why":"git diff df695da~1..df695da -- protocol/RULES.ref.json 只有 note 行变，full_*/pointer_* 数值零变动；见【二 判据】"},{"id":"A-6","result":"PASS","why":"grep -c \"v1.68 真源全文\" protocol/RULES.ref.json → 0；见【二 判据】"},{"id":"A-7","result":"PASS","why":"sync_ref.py docstring 区分「能力版本 v1.72」与「规则正文 semver v1.71」，与 VERSION.json 不冲突；见【二 判据】"}]
---
# DLV-520-20261229-RULECLOSE-A · STALE_REF 落地 + ref note 更正 + sync_ref 声明对齐

一句话说明：给规则闸补上最后 missing 的纯本地自比码 `STALE_REF`，带指针页豁免，并更正 ref note 与工具版本声明。

结果：**PASS**。

## 【一 取证】

拉令自检三行（开工第一条先做）：

```
$ git hash-object "docs/入单/INSTR-520-20261229-RULECLOSE-A.md"
c3c08a95edba3f04963f2c827dbbb01341e74622
$ git -C "$HUB" ls-tree origin/main inbox/520/INSTR-520-20261229-RULECLOSE-A.md
100644 blob c3c08a95edba3f04963f2c827dbbb01341e74622	inbox/520/INSTR-520-20261229-RULECLOSE-A.md
$ git rev-parse HEAD && git rev-parse origin/main
5a025eb319642244919bbae06200d65be1b26855
5a025eb319642244919bbae06200d65be1b26855
$ git grep -n STALE_REF origin/main -- protocol/
(0 命中)
```

开工前 `A=0 B=6`，按 B-03 stash 存量后 `rebase origin/main` 追平至 `5a025eb`，`A=0 B=0`（禁 merge、禁 `--no-verify`）。回滚点 `c0454842e0051a952aacec8e3190db70e7f87682`（`git cat-file -e` 验证 OK）。

**一处事实校正**：令 §1.2 要求「note 末尾追加一段 v1.71」，实查 `RULES.ref.json` note 末尾已有 v1.71 段（`9aa9849b1b7b / 5037B`），故未重复追加整段，只在已有段末尾补「；新增 D-26 附八（规则落后态与闸坏态分流）」，并把开头「v1.68 真源全文」改为「v1.71 真源全文」。历史段 v1.69/v1.70 原样保留。

## 【二 判据】

A-1 本仓跑闸（原始输出）：

```
$ bash protocol/bin/rules_gate.sh
RULES_GATE PASS semver=v1.71 blob=f76fb282e2237df464d2478526cc5867f6e28ac0 mode=full ｜ 四处一致（副本=真源 / 头=版本 / 版本=文件 / 正文=台账）
rc=0
```

A-2 正例（手改 `full_bytes` 为 144217）：

```
$ bash protocol/bin/rules_gate.sh
RULES_GATE FAIL STALE_REF full_bytes 本仓 ref 记=144217 正文实算=144218；跑 bash protocol/bin/sync_ref.py --write 让 ref 跟上正文（不是 --write，那个只刷 VERSION.json）
rc=5
```

A-3 反例（`sync_ref.py --write` 复原后跑闸；为保持 A-5 只 note 行变，复原后把 `updated_at` 恢复原值）：

```
$ python3 protocol/bin/sync_ref.py --write
REF_WRITTEN semver=v1.71 sha256=9ae8cd7249aa bytes=144218 source=local
rc=0
$ bash protocol/bin/rules_gate.sh
RULES_GATE PASS semver=v1.71 blob=f76fb282e2237df464d2478526cc5867f6e28ac0 mode=full ｜ 四处一致（副本=真源 / 头=版本 / 版本=文件 / 正文=台账）
rc=0
```

A-4 指针页豁免（520pro 新版闸 + hub 实物 5037B 指针页 + 其余码全绿对照）：

```
$ bash "$TMP/hubptr/protocol/bin/rules_gate.sh"
RULES_GATE INFO STALE_REF_SKIP 正文是指针页（含「正文不在这里」且 <6000B），full_* 记的是真源全文，跳过本码；指针页仓 ref 正确性由 sync_ref.py --check 的 POINTER_PAGE_GUARD 负责
RULES_GATE INFO POINTER_OK 无 git 仓，改用指针页 sha256 比对通过
RULES_GATE PASS semver=v1.71 blob=7d04abb4f45c5287488c321333527fe319c62f1b mode=pointer ｜ 副本=真源 / 头=版本 / 版本=文件（正文↔台账由作者侧校验）
rc=0
```

（对照：直接以 hub 原 `VERSION.json` 跑同指针页，仍报 `VERSION_STALE` rc=5，但不报 `STALE_REF`，证明「其余码照常」。）

A-5 / A-6 / A-7：

```
$ git diff df695da~1..df695da -- protocol/RULES.ref.json | grep '^[+-]' | grep -v '^[+-][+-]'
-  "note": "本仓 protocol/DELIVERY-RULES.md 为 v1.68 真源全文，...（略）"
+  "note": "本仓 protocol/DELIVERY-RULES.md 为 v1.71 真源全文，...；新增 D-26 附八（规则落后态与闸坏态分流）。"
$ grep -c "v1.68 真源全文" protocol/RULES.ref.json
0
$ sed -n '2p' protocol/bin/sync_ref.py
"""RULES.ref.json 与真值的对账器（hub 侧部署版 · 能力版本 v1.72 · 规则正文 semver 仍 v1.71 · CI-025）
$ grep '"semver"' protocol/VERSION.json
  "semver": "v1.71",
```

A-1~A-7 逐条对应 `verify/criteria/ruleclose.json`。

## 【三 改动】

| 文件 | 改动 |
|---|---|
| `protocol/bin/rules_gate.sh` | 新增 `STALE_REF` 段（插在 `VERSION_STALE` 之后、`STALE_RULES` 之前，纯本地自比 4 字段、指针页豁免、rc=5）；退出码注释补列全码 |
| `protocol/RULES.ref.json` | 仅 `note` 行：开头 v1.68→v1.71、已有 v1.71 段补 D-26 附八；`full_*`/`pointer_*`/`rules_blob`/`updated_at` 零变动 |
| `protocol/bin/sync_ref.py` | docstring 第 2 行区分工具能力版本 v1.72 与规则正文 semver v1.71 |

代码提交 `df695da`；四道禁令全守（无 `|| true`、不动既有六码判定面、不动 ref 数值、不升 semver）。

## 【四 未做与UNKNOWN】

- 令 §六「顺带跑 `bash protocol/bin/dlv.sh enter`」：该文件在 hub 仓 `protocol/bin/`，不在 520pro 仓；按写权不越界执行，列为本单未做（不占 A-1~A-7）。
- 本单提交时 `protocol/RULES.ref.json` 的 `full_*` 为 A 判据基线值 `9ae8cd72…`；同批 D 单因正文增条文按正门同步了 `full_*`，两单按各自 commit 复判互不混淆。

## 【五 回滚】

- `rollback_ref: c0454842e0051a952aacec8e3190db70e7f87682`（开工前 HEAD，`git cat-file -e` 验证 OK）
- 恢复命令：`git -C "$REPO" rebase --onto c0454842e0051a952aacec8e3190db70e7f87682 5a025eb319642244919bbae06200d65be1b26855`

卡点自报：A-4 首次误拷 hub 旧版 rules_gate.sh 作 fixture 载体，未打 INFO STALE_REF_SKIP；改为「520pro 新版闸 + hub 指针页实物」后复跑通过，耗时约 3 分钟，未改判据。

## 【六 待拍板】

无。请审计侧复判 A-1~A-7 并从 520pro `origin/main` 回传本单至 `outbox/520`。

## 【七 入池经验】

入池条目：0

卡点自报：A-4 首次误拷 hub 旧版 rules_gate.sh 作 fixture 载体，未打 INFO STALE_REF_SKIP；改为「520pro 新版闸 + hub 指针页实物」后复跑通过，耗时约 3 分钟，未改判据。
