---
type: DLV
project: "520"
dlv_id: DLV-520-20261230-COLDSTARTV2-R1
phase: DELIVERY
instr_id: INSTR-520-20261230-COLDSTARTV2
responds_to: INSTR-520-20261230-COLDSTARTV2
actor: 520
repo: 520
commit: d0c8ab2d5444130ca46fae6f4dc3b9e1c12cfec9
sha256: 18d71f4e93f041d6a12f9d52f33194fbb0c41e3c3136cb4db53d26991b6dbf9b
parent: 2ec37a713f37d29799cb482b2959fc5dabdfe3a3
instr_sha: 788d1ef03603f08a530d67249d4fb9b7fc46cbcd
landing_ref: d0c8ab2d5444130ca46fae6f4dc3b9e1c12cfec9
progress_ref: "docs/交付/DLV-520-20261230-COLDSTARTV2-R1.md"
rollback_ref: pre-coldstartv2-r1-20261230
verdict: PASS
unknown: 0
author: 520
rules_version: v1.72
ts: 2026-12-30T03:11+08:00
criteria: [{"id":"V-1","result":"PASS","why":"§1 现网码位 0..9 共 10 项逐码带文件:行号，§2 冷启动码取 40..49 空档，交集 0；见【一 V-1】"},{"id":"V-2","result":"PASS","why":"§3 C1~C8 共 8 行，每行含文件:行号 + 可复制命令 + 期望输出；见【一 V-2】"},{"id":"V-3","result":"PASS","why":"§4 明列 join.sh 双写点、install.sh 快照、pull_rules.sh 无 --check-repo，含跑完 join 后本机钩子 sha1 未变断言 1 处；见【一 V-3】"},{"id":"V-4","result":"PASS","why":"§3 8 行 owner 列 + §5 分派表，凡 520pro 仓内文件 owner=520；见【一 V-4】"},{"id":"V-5","result":"PASS","why":"§6 三条历史误判（ai520 全分支 0 命中 / 790 行 cc347e22 / 心跳路径与挂法）均标更正与实测值；见【一 V-5】"},{"id":"V-6","result":"PASS","why":"§3 8 行均有 SYNCED / BEHIND / CANNOT 阈值对应具体命令输出；见【一 V-6】"},{"id":"V-7","result":"PASS","why":"sync_ref.py / install.sh / hooks/next_anchor.py / protocol/VERSION.json / rules_gate.sh 五件 0 改动；见【二 零改动自证】"},{"id":"V-8","result":"PASS","why":"§4.5 界定 520pro / iAn / ai520 三家并给 C1~C8 逐家逐项三态阈值（8 行），明写 BEHIND=有台账但落后 / CANNOT=无自证手段，ai520 VERSION.json/rules_gate.sh 补齐前 8 处一律判 CANNOT 而不是 BEHIND，补齐后转 SYNCED；见【一 V-8】"}]
---
# DLV-520-20261230-COLDSTARTV2-R1 · 冷启动生效闸 v2 票面 §4.5 / V-8 修订

> 一句话：承接审计侧 `INSTR-520-20261230-COLDSTARTV2 v2.2`（hub `788d1ef`）新增的 §4.5 覆盖范围与 V-8 判据，在首交已 PASS 的票面上补齐三家覆盖清单与逐家逐项三态阈值，实现文件一个字节不动。

## 【〇 收到自证与开工锚】

- `instr_id`: `INSTR-520-20261230-COLDSTARTV2`（P0，ddl 2026-12-31 18:00；v2.2 新增 §4.5 + V-8）
- `$ git hash-object "docs/入单/INSTR-520-20261230-COLDSTARTV2.md"` → `1491f7de268769503eb38b01664f1ab008181058`；`$ wc -l` → `147`
- `$ git rev-parse HEAD && git rev-parse origin/main`（开工前）→ `327f361102cd8f989672d3b85090ecf98ca262dc` / 同值；`A=0 B=0`
- `instr_sha` = hub 派单落地 commit `788d1ef03603f08a530d67249d4fb9b7fc46cbcd`（`INSTR-520-20261230-COLDSTARTV2 v2.2: 新增 4.5 覆盖范围 + V-8`）；本令 blob sha1 = `1491f7de268769503eb38b01664f1ab008181058`
- 判据真源：`verify/criteria/coldstartv2.json`（V-1~V-8，8 项；审计侧直投 `90b4617`，rebase 冲突按真源取远端）；首交 `docs/交付/DLV-520-20261230-COLDSTARTV2.md`（V-1~V-7 全 PASS，`instr_sha=71b6c5c`）
- 回滚点：`pre-coldstartv2-r1-20261230` → `327f361102cd8f989672d3b85090ecf98ca262dc`；开工双闸 `RULES_GATE PASS semver=v1.72`、`REF_OK semver=v1.72 sha256=f0097df278e5 bytes=147136`

## 【一 V-1~V-8 逐条取证】

统一核验命令（在 `<REPO>` 根实跑，票面路径 `P=docs/方案/COLD-START生效闸-v2-20261230.md`）：

```
$ python3 verify/terminology_check.py
结果：10 ✓ ｜ 0 ✗ ｜ 0 ·（无法判定）
$ python3 -c "import json;d=json.load(open('verify/criteria/coldstartv2.json'));print(','.join(d['assert']['all_of']),len(d['expect']))"
V-1,V-2,V-3,V-4,V-5,V-6,V-7,V-8 8
```

### V-1 码表零撞车

`$ sed -n '20,37p' "$P" | grep -c '^| [0-9] |'` → `10`（0…9 全表逐码带 `文件:行号`）；`$ python3` 取现网码集合与 §2 冷启动错误码 `40..49` 交集 → `0`。首交 §1/§2 一字未改，撞车数 `0`。**PASS**。

### V-2 断点可复跑

`$ sed -n '58,69p' "$P" | grep -c '^| C'` → `8`；§3 C1~C8 每行含 `文件:行号` + 可直接复制命令 + 期望输出（首交已逐条取证）。**PASS**。

### V-3 隔离纪律

`$ grep -c 'sha1sum.*next_anchor.py.*跑前逐字相等' "$P"` → `1`；§4 明列 `join.sh` 双写点（`$HUB/AGENTS.md` 与 `$HOME/.codebuddy/hooks/next_anchor.py`）、`install.sh:88,91-120,399` 快照、`pull_rules.sh:13-21` 无 `--check-repo`。**PASS**。

### V-4 owner 齐全

`$ sed -n '58,69p' "$P" | grep -c '^| C.*| 520\|本机环境\|audit'` → `8`；§5 分派表逐项标 owner，凡 `<REPO>` 内文件 owner=520。**PASS**。

### V-5 无误判残留

`$ sed -n '/## 6. 历史误判更正/,/## 7./p' "$P" | grep -c '^| [123] |'` → `3`；三条误判（ai520 全分支 0 命中、790 行 cc347e22、心跳账本路径与挂法）均标历史误判并给更正实测值。**PASS**。

### V-6 三态阈值

`$ sed -n '58,69p' "$P" | grep -c 'SYNCED=.*BEHIND=.*CANNOT='` → `8`；每项三态对应具体命令输出。**PASS**。

### V-7 零实现改动

见【二 零改动自证】；五个实现文件逐一 `git diff --quiet` → 全 `UNCHANGED`。**PASS**。

### V-8 覆盖范围含 ai520（本轮新增）

- `$ sed -n '/## 4.5 覆盖范围/,/## 5. owner/p' "$P" | grep -c '^| C'` → `8`（C1~C8 逐家逐项三态阈值矩阵，列依次为 520pro / iAn / ai520）。
- `$ grep -c "补齐前.*CANNOT" "$P"` → `8`（ai520 八项一律 `CANNOT(49)`，明确「不是 `BEHIND`」；补齐后按同口径转 `SYNCED`，依据 `INSTR-ai520-20261230-PROTOCOLKIT`）。
- §4.5 覆盖清单三行：`520pro` 正常判三态；`iAn` 正文仍 v1.71、有自证手段→`BEHIND`（落后 2918B），跟版转 `SYNCED`；`ai520` 无 `VERSION.json` / `rules_gate.sh`→补齐前 `CANNOT`，不判 `BEHIND`。
- §4.5 明写三态定义：`BEHIND` = 「有台账、比真源旧」，`CANNOT` = 「没有自证手段」，与审计侧 V-8 判据逐字对齐。
- `verify/criteria/coldstartv2.json` 的 `all_of` 与 `expect` 均含 V-8，共 8 项一致。**PASS**。

## 【二 零改动自证】

```
$ git diff --stat 327f361..HEAD
 .../INSTR-520-20261230-COLDSTARTV2.md            | 17 ++++++++++--
 ...COLD-START生效闸-v2-20261230.md | 32 ++++++++++++++++++++--
 verify/criteria/coldstartv2.json                  |  8 +++++-
 3 files changed, 52 insertions(+), 5 deletions(-)
$ for f in protocol/bin/sync_ref.py install.sh hooks/next_anchor.py protocol/VERSION.json protocol/bin/rules_gate.sh; do ...; done
protocol/bin/sync_ref.py UNCHANGED
install.sh UNCHANGED
hooks/next_anchor.py UNCHANGED
protocol/VERSION.json UNCHANGED
protocol/bin/rules_gate.sh UNCHANGED
```

三件差异：审计侧直投本仓令单 v2.2（`2ec37a7`，`INSTR-520-20261230-COLDSTARTV2.md`）、审计侧直投判据 V-8（`90b4617`，`verify/criteria/coldstartv2.json`）、本方票面 §4.5 补写（`d0c8ab2`）。本交付单随下一笔提交落 `docs/交付/`，票面内容 `sha256:18d71f4e93f041d6a12f9d52f33194fbb0c41e3c3136cb4db53d26991b6dbf9b`，主体落点 `commit=d0c8ab2d5444130ca46fae6f4dc3b9e1c12cfec9`。

## 【三 附记：本轮收令实况（不计入 V-1~V-8）】

- 收令口 `protocol/bin/pull_instr.sh 520` 跑通（rc=0），补入本仓此前未跟踪的 25 份历史令单，并将 `INSTR-520-20261230-COLDSTARTV2.md` 更新为 v2.2（`c1e9d0e`→`1491f7d`）。本交付只提交票面、判据与本单，不夹带令单。
- 令龄闸 `verify/instr_intake_guard.py` 实测 `verdict=BLOCK stale=2`（rc=2）：两条均为 `INSTR-520-20261213-100`（`superseded_by: 102`）与 `INSTR-520-20261213-101`（`superseded_by: 101R`），正文均标「本令已作废，勿施工」，替代令已交付 PASS。这是守卫未识别 `superseded_by` 的历史假红；**未改判据、未使用逃生阀、未绕过闸**，仅如实报出，留待用户/审计侧裁决是否给作废令加豁免。
- 同批拉回的 `INSTR-520-20261229-RULES-T1A/T2/T5B` 三令实现落点与验收测试均已实测全绿（`test_rules_src 8/8`、`test_boot_check 5/5`、`test_gate_stuck 12/12`、`test_rules_fresh 8/8`），但无单独 DLV 回执；属「已实现未回执」存量，不冒称本单完成，另账待处。
- 正门 `protocol/bin/push.sh` 推 `d0c8ab2` 终验报 `NET-4 UNKNOWN`（第 2 次 push rc=0，终验两通道 TLS 空回包）；按规则不重推，手工 `git fetch origin main` 已确认 `origin/main=d0c8ab2d5444130ca46fae6f4dc3b9e1c12cfec9`，`A=0 B=0`，落点确认。

## 【四 回滚】

- 引用：`pre-coldstartv2-r1-20261230` → `327f361102cd8f989672d3b85090ecf98ca262dc`（`git cat-file -e` 验证通过）
- 恢复命令：`git reset --hard pre-coldstartv2-r1-20261230`（仅临时目录演练，不触碰工作区）

## 【七 入池经验】

入池条目：0

```json
{
  "source_head": "d0c8ab2d5444130ca46fae6f4dc3b9e1c12cfec9",
  "commands": [
    "git hash-object docs/入单/INSTR-520-20261230-COLDSTARTV2.md",
    "python3 verify/terminology_check.py",
    "python3 -c \"import json;d=json.load(open('verify/criteria/coldstartv2.json'));print(','.join(d['assert']['all_of']),len(d['expect']))\"",
    "grep -c '补齐前.*CANNOT' docs/方案/COLD-START生效闸-v2-20261230.md",
    "git diff --stat 327f361..HEAD"
  ],
  "observed_output": [
    "1491f7de268769503eb38b01664f1ab008181058 / 147 行",
    "10 ✓ ｜ 0 ✗ ｜ 0 ·（无法判定）",
    "V-1,V-2,V-3,V-4,V-5,V-6,V-7,V-8 8",
    "8（ai520 八项补齐前一律 CANNOT，不是 BEHIND）",
    "3 files changed, 52 insertions(+), 5 deletions(-) —— 令单 v2.2 + 判据 V-8 + 票面 §4.5，实现五件 UNCHANGED"
  ],
  "minimal_repro": "在 520pro HEAD=d0c8ab2 核对票面 §4.5 三家清单与 C1~C8 逐家逐项三态矩阵、verify/criteria/coldstartv2.json V-1~V-8 与 git diff --stat 327f361..d0c8ab2 零实现改动"
}
```

卡点自报：详见【三】。
