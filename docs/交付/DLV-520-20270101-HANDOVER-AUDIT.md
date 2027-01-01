---
type: DLV
project: "520"
dlv_id: DLV-520-20270101-HBAUDIT
phase: DELIVERY
instr_id: INSTR-520-20270101-HANDOVER-AUDIT
responds_to: INSTR-520-20270101-HANDOVER-AUDIT
actor: 520
repo: 520
commit: accbd5085efb48b25e4c8bdccd79ba274598c1a7
parent: 61652888928e9c460003a8191d1de0ec7a4f480f
instr_sha: 0cd8e86ac9ca238c2fb837043032031111347f77
landing_ref: accbd5085efb48b25e4c8bdccd79ba274598c1a7
progress_ref: "docs/交付/DLV-520-20270101-HANDOVER-AUDIT.md"
rollback_ref: pre-handover-audit-20270101
verdict: PASS
unknown: 0
author: 520
rules_version: v1.72
ts: 2027-01-01T10:20+08:00
criteria: [{"id":"HB-1","result":"PASS","why":"outbox/520 有 DLV-520-20261229-T5HARD-R1.md（0da689a，blob 2372f261），两侧 sha256 同为 39853976…；见【二 HB-1】"},{"id":"HB-2","result":"PASS","why":"T5HARD / FTDV-REWORK / LEDGER-DEBT 三份用主仓版覆盖回传口旧版，覆盖后 24 份两列 sha256 全等（24/24）；见【一 Q2】+【二 HB-2】"},{"id":"HB-3","result":"PASS","why":"全量对账答出并补齐：补齐前 SAME=20/DIFF=3/ONLY_MAIN=1，补齐后 SAME=24/DIFF=0/ONLY_MAIN=0，扫描脚本与输出原文齐；见【一 Q2】"},{"id":"HB-4","result":"PASS","why":"ts 不刷、新增 errata_ts，下游按 effective_ts=max(ts,errata_ts) 排序，成文于 protocol/DLV-FIELDS.md:11-25，未动规则正文（不出 FT 单）；见【一 Q3】"},{"id":"HB-5","result":"PASS","why":"verify/outbox_delivery_check.py 正跑 rc=0，反例（回传口造一份旧版）rc=1 并指名该文件，selftest 7/7；见【二 HB-5】"}]
---

# DLV-520-20270101-HANDOVER-AUDIT · 回传口取证与补齐（Q1~Q3 + HB-1~HB-5）

> 一句话：审计侧独立复验 23 份票全部成立，但回传口 `outbox/520` 缺 `T5HARD-R1` 且三份是旧版；本单查清机制原因（出单后无「必推回传口」步骤）、全量对账、定 ts 勘误口径、补推 4 份并落机检 + 冒烟用例。

## 【〇 收到自证与开工锚】

```
$ git rev-parse HEAD; git rev-parse origin/main; git rev-list --count origin/main..HEAD; git rev-list --count HEAD..origin/main
61652888928e9c460003a8191d1de0ec7a4f480f
61652888928e9c460003a8191d1de0ec7a4f480f
0
0
$ git hash-object docs/入单/INSTR-520-20270101-HANDOVER-AUDIT.md
2900046536f55ef1fef60715f754808062d32fc5
$ git log -1 --format=%H -- docs/入单/INSTR-520-20270101-HANDOVER-AUDIT.md
61652888928e9c460003a8191d1de0ec7a4f480f
```

- 本单 blob sha = `2900046536f55ef1fef60715f754808062d32fc5`（hub `0cd8e86` 与 520pro 直投 `6165288` 树内同一 blob）；`instr_sha` = `0cd8e86ac9ca238c2fb837043032031111347f77`（hub 真源投递 commit，落点闸按 hub 可达判）；520pro 侧直投 commit = `61652888928e9c460003a8191d1de0ec7a4f480f`（开工时 HEAD）。
- 工作区：`git status --short` 跟踪文件 0 改动；另有 24 个 `docs/入单/` 下历史未跟踪文件（`INSTR-520-20261229-*` / `NOTICE-520-20261220-*` 等，往轮收单口遗留、非本单新增）、8 个 `*.bak-*` 备份（同上）。本单未删、未纳入提交。
- 回滚点：`pre-handover-audit-20270101` → `61652888928e9c460003a8191d1de0ec7a4f480f`；开工双闸 `rules_gate PASS v1.72`、`sync_ref --check REF_OK`。

## 【一 取证】

### Q1 机制归因：R1 为什么只到主仓、没到回传口

**结论：不是 commit 失败、不是 push 失败、不是路径错——当时根本不存在「出单后必推回传口」这一步，回传一直是人工另做；R1 那一刻该步骤 0 执行。**

```
$ git -C ../delivery-hub log --all --oneline -- "outbox/520/DLV-520-20261229-T5HARD-R1.md" | wc -l
0
$ git -C ../delivery-hub log -1 --format='%h %ad %s' --date=iso origin/outbox/520 -- outbox/520/DLV-520-20261229-T5HARD.md
295a69e 2026-12-29 16:18:56 +0800 T5HARD 交付单回传：520投递 DLV-520-20261229-T5HARD.md（INSTR-520-20261229-T5HARD；主仓业务笔 8523bbd，交付单笔 c27fa78 + 勘误笔待推送；instr_sha=939ce7ecbff2e722b2837ca62081a2b85f9408d2；sha256=a9c3487082b5fd624a25111e5486a6f433e07380e8e85ab5d3b6994f0e6703e3）
```

- 12-29 16:18 回传的是**勘误前**的 T5HARD 版，提交信息自己写着「勘误笔待推送」；此后 outbox 三笔提交（`fba67d6` T3A、`b7b444d` 六份、`12f8d07` 三份）都没补它。
- R1 单成文于 12-29 21:15，21:31 `c045484` 落主仓并走正门推 `origin/main`；**未针对 R1 执行过任何 outbox 推送命令**——没有「执行命令原文与输出」可贴（真值 0 条，不是报错丢输出）。
- 机制面：`protocol/bin/` 无任何脚本/钩子在出单或推送时查回传口（`grep -rn "outbox" protocol/bin/*.py protocol/bin/*.sh` 只命中 `conclusion_gate.py:159` 的一个注释示例）；`verify/unpushed_delivery_check.py` 只查「本地 leading 未推 origin」，不查「主仓已推、回传口没推」。
- 修补（见【三】）：新增 `verify/outbox_delivery_check.py`，把「主仓 docs/交付 vs hub outbox/520 逐字一致」变成可跑机检（rc 三态 + 反例 + selftest），出单后必跑。

### Q2 全量对账（补齐前 → 补齐后）

扫描用本单新脚本 `verify/outbox_delivery_check.py`（范围 `--since 20261228` = 回传口首批交付单日期；更早 55 份界外历史单只报数不计红）。

补齐前（rc=1，与审计侧报的 4 条完全对上）：

```
$ python3 verify/outbox_delivery_check.py --repo . --hub ../delivery-hub
SAME  9f4151b5470f  DLV-520-20261230-COLDSTARTV2-R1.md
SAME  ba56dc2bea5e  DLV-520-20261230-COLDSTARTV2.md
SAME  d8fb6e78834a  DLV-520-20261230-RULESEMVER.md
SAME  3c99a7184cdf  DLV-520-20261230-SYNCREFGUARD.md
DIFF  DLV-520-20261228-FTDV-REWORK.md  main=11c0de8004f8(12407B) out=86623aa8148c(12151B)  [DIFF]
DIFF  DLV-520-20261229-LEDGER-DEBT.md  main=3411f4e631ca(10272B) out=035c1d622e42(9919B)  [DIFF]
DIFF  DLV-520-20261229-T5HARD.md  main=0205e359b0e6(12420B) out=a9c3487082b5(11549B)  [DIFF]
ONLY_MAIN  DLV-520-20261229-T5HARD-R1.md
统计: SAME=20 DIFF=3 ONLY_MAIN=1 界外历史单=55（不计红）
OUTBOX_CHECK BLOCKED 不一致 4 条（DIFF=3 + ONLY_MAIN=1）
```

两类异常逐条定性（全量扫完只此 4 条，无第五处）：

| 类别 | 文件 | 原因 |
|---|---|---|
| 只在主仓有 | `DLV-520-20261229-T5HARD-R1.md` | Q1 所述：回传步骤缺失，R1 从未推 outbox |
| 两边不同 | `DLV-520-20261229-T5HARD.md` | 回传的是 16:18 勘误前版（含 `1,2,2 → hard`），主仓 21:21 已改 soft + 加【四B】 |
| 两边不同 | `DLV-520-20261228-FTDV-REWORK.md` | 回传版无勘误记录、`parent: 376c83e`；主仓版有勘误记录、`parent: c5fc867` |
| 两边不同 | `DLV-520-20261229-LEDGER-DEBT.md` | 回传版 `commit: 13fead8`（令投递笔）；主仓版 `commit: 86f80a8`（交付物真实所在笔） |

补齐后（rc=0）：

```
$ python3 verify/outbox_delivery_check.py --repo . --hub ../delivery-hub
SAME  3c99a7184cdf  DLV-520-20261230-SYNCREFGUARD.md
统计: SAME=24 DIFF=0 ONLY_MAIN=0 界外历史单=55（不计红）
OUTBOX_CHECK PASS 一致 0 条异常
```

24 份两列 sha256 对照表（补齐后，全等）：

| 文件 | 主仓 origin/main sha256 | 回传口 outbox/520 sha256 | 一致 |
|---|---|---|---|
| `DLV-520-20261228-FTDV-REWORK.md` | `11c0de8004f8cd84ebf189e4ca9740ceaba2eb0d89adb780f3891753f5a418b2` | `11c0de8004f8cd84ebf189e4ca9740ceaba2eb0d89adb780f3891753f5a418b2` | ✅ |
| `DLV-520-20261229-BIDIR-RULE.md` | `19c05ee4bef089a00e8734281ea934dea2c44e8a297cb662e1dc93e371605ad0` | `19c05ee4bef089a00e8734281ea934dea2c44e8a297cb662e1dc93e371605ad0` | ✅ |
| `DLV-520-20261229-COLDSTART-EVID.md` | `5a16ef56683ee99305e4986d274a6ae55551b3ad5151907bbaf8bdd88c74feb7` | `5a16ef56683ee99305e4986d274a6ae55551b3ad5151907bbaf8bdd88c74feb7` | ✅ |
| `DLV-520-20261229-DLVANCHOR.md` | `db32f6a134d844ca23929af5412a06649095b31b18d3ed0d2490f9c25042d2cb` | `db32f6a134d844ca23929af5412a06649095b31b18d3ed0d2490f9c25042d2cb` | ✅ |
| `DLV-520-20261229-FRESHSKIP.md` | `0257182e34877e70af701e635a3cca3157b8a0c816bea767a25d33fd264583d3` | `0257182e34877e70af701e635a3cca3157b8a0c816bea767a25d33fd264583d3` | ✅ |
| `DLV-520-20261229-GITENV.md` | `b6b9864320512e588f732cc978f98781b4ff112822874db1d97da6b27f9ba315` | `b6b9864320512e588f732cc978f98781b4ff112822874db1d97da6b27f9ba315` | ✅ |
| `DLV-520-20261229-HMULTI.md` | `e7ec92c7708371cf9dc26b2f4f72256d38e926fd08f5e2a877cf412a8e419bcd` | `e7ec92c7708371cf9dc26b2f4f72256d38e926fd08f5e2a877cf412a8e419bcd` | ✅ |
| `DLV-520-20261229-LEDGER-DEBT.md` | `3411f4e631ca6ddc64727d971a07f15d6f0a977f705efe10187c46847c262689` | `3411f4e631ca6ddc64727d971a07f15d6f0a977f705efe10187c46847c262689` | ✅ |
| `DLV-520-20261229-PTIMEOUT.md` | `a587b0923946c6ad56cac6c0729b4321090e51e72c1176342a5f4f88a2c4b419` | `a587b0923946c6ad56cac6c0729b4321090e51e72c1176342a5f4f88a2c4b419` | ✅ |
| `DLV-520-20261229-RULECLOSE-A.md` | `7cb6e32c2902e55839c1571ad18148d0d97dfed3d85c139c727932344005ba70` | `7cb6e32c2902e55839c1571ad18148d0d97dfed3d85c139c727932344005ba70` | ✅ |
| `DLV-520-20261229-RULECLOSE-B.md` | `aac3b8e2af86e96b4c8c9483ba0ef760e9ba1bca60867d3277e70e9d1632068a` | `aac3b8e2af86e96b4c8c9483ba0ef760e9ba1bca60867d3277e70e9d1632068a` | ✅ |
| `DLV-520-20261229-RULECLOSE-D-指纹口径.md` | `9c56dd8f782c66af82d202d5c9a58defa0f9c6e87a3fa026e666673a1dd47b5e` | `9c56dd8f782c66af82d202d5c9a58defa0f9c6e87a3fa026e666673a1dd47b5e` | ✅ |
| `DLV-520-20261229-RULECLOSE-D-空壳护栏.md` | `dcdf1b6f4a2cec6eade67c817a757f5e82dc79226da9b3f4c5e968c405816f7c` | `dcdf1b6f4a2cec6eade67c817a757f5e82dc79226da9b3f4c5e968c405816f7c` | ✅ |
| `DLV-520-20261229-SYNCUNIFY.md` | `6a37cfef89d6dbad1286fc21e3885eeb0945fbade9ef13585512f76b64759be9` | `6a37cfef89d6dbad1286fc21e3885eeb0945fbade9ef13585512f76b64759be9` | ✅ |
| `DLV-520-20261229-T10.md` | `ece15b5d412aba9f00efb2fe13eaf87c3d9d2e3998e49dfebc023acb41d9e657` | `ece15b5d412aba9f00efb2fe13eaf87c3d9d2e3998e49dfebc023acb41d9e657` | ✅ |
| `DLV-520-20261229-T3A.md` | `9fad6f4ad5394f2ae8c4444cd3eefb41260d918c9638922f1779d219bc76cb1c` | `9fad6f4ad5394f2ae8c4444cd3eefb41260d918c9638922f1779d219bc76cb1c` | ✅ |
| `DLV-520-20261229-T4A.md` | `49e0fecf421b644b3d2f0139d4c20a5404965b2620a15ee7524b5ce7193a6aba` | `49e0fecf421b644b3d2f0139d4c20a5404965b2620a15ee7524b5ce7193a6aba` | ✅ |
| `DLV-520-20261229-T5HARD-R1.md` | `39853976730ba19db38ab9f2453b6ae2bc1a75fccc45a7fa377c28917182f16c` | `39853976730ba19db38ab9f2453b6ae2bc1a75fccc45a7fa377c28917182f16c` | ✅ |
| `DLV-520-20261229-T5HARD.md` | `0205e359b0e62b7632b4091ca68b7f5dfe31360c7fe52374559d9a8792eeac3d` | `0205e359b0e62b7632b4091ca68b7f5dfe31360c7fe52374559d9a8792eeac3d` | ✅ |
| `DLV-520-20261229-V171.md` | `a1cd8288f59c8aa84aad4908805772d3cc91e0303f7078a8af9a05af2a089a86` | `a1cd8288f59c8aa84aad4908805772d3cc91e0303f7078a8af9a05af2a089a86` | ✅ |
| `DLV-520-20261230-COLDSTARTV2-R1.md` | `9f4151b5470f177022ace07d5406656005fd67c7c0d67808d23ddca983005d6c` | `9f4151b5470f177022ace07d5406656005fd67c7c0d67808d23ddca983005d6c` | ✅ |
| `DLV-520-20261230-COLDSTARTV2.md` | `ba56dc2bea5ef93d144a4492c993d95607293d8e5e7b4149969762ad0e0ae745` | `ba56dc2bea5ef93d144a4492c993d95607293d8e5e7b4149969762ad0e0ae745` | ✅ |
| `DLV-520-20261230-RULESEMVER.md` | `d8fb6e78834a60632112c6ee68fc8f699370dbc1dcb54ef0cfabe9b648d5eb0c` | `d8fb6e78834a60632112c6ee68fc8f699370dbc1dcb54ef0cfabe9b648d5eb0c` | ✅ |
| `DLV-520-20261230-SYNCREFGUARD.md` | `3c99a7184cdf73967fd04c5dbed6e444cfdd4bd6b356cac2e2a89bf76f02e77f` | `3c99a7184cdf73967fd04c5dbed6e444cfdd4bd6b356cac2e2a89bf76f02e77f` | ✅ |

### Q3 口径：勘误改单时 ts 刷不刷

**结论：不刷 `ts`，新增/更新 `errata_ts`；下游排序与时序校核一律用 `effective_ts = max(ts, errata_ts)`（无 `errata_ts` 时取 `ts`）。**

- 落点：`protocol/DLV-FIELDS.md:11`（字段表）、`:13`（结论）、`:17`（下游排序）、`:24`（历史单不回改）。`protocol/templates/` 在 `.gitignore:61` 被忽略、模板不进仓，故口径落 `protocol/` 根的被跟踪文件。
- 依据：`ts` 是「首次交付时刻」凭据（`DLV-520-20261229-T5HARD.md` `ts: 2026-12-29T16:10+08:00`），回改会让历史证据漂移；勘误事实由 `errata_ts` + 独立补证单承载（本例 `DLV-520-20261229-T5HARD-R1.md` `ts: 2026-12-29T21:15+08:00`）。
- 历史单不动：T5HARD 已验收，按 D-26 附③「历史交付单零改动」不回改原文、不补字段；下游按 `max(ts, errata_ts or ts)` 并在有补证单时取补证单时刻（`protocol/DLV-FIELDS.md:24`）。
- **未改规则正文**（`protocol/DELIVERY-RULES.md` 零改动：`git diff 6165288..accbd50 -- protocol/DELIVERY-RULES.md` 空，`rules_version` 仍 v1.72）→ 不另出 FT 单、不在本单夹带。

## 【二 判据】

**HB-1（R1 回单在回传口且逐字相等）：**

```
$ git -C /tmp/hub_fb97_clone ls-tree origin/outbox/520 -- outbox/520/DLV-520-20261229-T5HARD-R1.md
100644 blob 2372f26125192d4abf271d1a1e78bf4b09c0262f	outbox/520/DLV-520-20261229-T5HARD-R1.md
$ sha256sum ./docs/交付/DLV-520-20261229-T5HARD-R1.md
39853976730ba19db38ab9f2453b6ae2bc1a75fccc45a7fa377c28917182f16c  docs/交付/DLV-520-20261229-T5HARD-R1.md
```

**HB-2（三份覆盖后两列全等）：** 见【一 Q2】表：`11c0de80…` / `0205e359…` / `3411f4e6…` 三份主仓与回传口逐字一致，24/24 全等。

**HB-3（Q2 全量清单 + 补齐后两类为零）：** 见【一 Q2】补齐前 rc=1（4 条）与补齐后 rc=0（0 条）输出原文。

**HB-4（ts 口径成文）：** 见【一 Q3】+ `protocol/DLV-FIELDS.md:11-25`。

**HB-5（机检落点正反可跑）：**

```
$ python3 verify/outbox_delivery_check.py --repo . --hub ../delivery-hub; echo rc=$?
OUTBOX_CHECK PASS 一致 0 条异常
rc=0
$ python3 verify/outbox_delivery_check.py --repo . --hub /tmp/hub_neg --outbox-ref outbox/520; echo rc=$?
DIFF  DLV-520-20261229-T5HARD.md  main=0205e359b0e6(12420B) out=a9c3487082b5(11549B)  [DIFF]
统计: SAME=23 DIFF=1 ONLY_MAIN=0 界外历史单=55（不计红）
OUTBOX_CHECK BLOCKED 不一致 1 条（DIFF=1 + ONLY_MAIN=0）
rc=1
$ python3 verify/outbox_delivery_check.py --selftest
OUTBOX_CHECK_SELFTEST PASS (7/7)
```

反例构造：临时 hub 副本 `/tmp/hub_neg`，仅把 `outbox/520/DLV-520-20261229-T5HARD.md` 换成旧版（`a9c3487082b5`，来自 hub 提交 `295a69e`），其余 23 份取补齐后内容；脚本必须报红 → 实测 rc=1 且指名该文件。

**冒烟用例**：`verify/smoke/INSTR-520-20270101-HANDOVER-AUDIT.smoke.yaml`（SM-HB-01~04 四条与 §9 表逐条对应，均 `blocks: true`）。

**口径确认**：知晓 `verify/criteria/t5hard.json` 里 T5HARD-3 描述「`1,2,2` → 仍 hard」写反，以代码实测 `1,2,2 → soft rc=0` 为准；该判据集属审计侧，本单未改。

## 【三 改动】

| 文件:行 | 改法 | 判据 |
|---|---|---|
| `verify/outbox_delivery_check.py`（新建） | 主仓 vs 回传口逐字对账机检，rc 0/1/2，带 selftest 7 例 | HB-5 |
| `verify/smoke/INSTR-520-20270101-HANDOVER-AUDIT.smoke.yaml`（新建） | §9 四条冒烟用例 | §4.4 |
| `protocol/DLV-FIELDS.md:1-25`（新建） | `ts` / `errata_ts` / `effective_ts` 字段口径 | HB-4 |
| `docs/handoff_latest.md:9-19` | 刷新 §1 现状三元组 + 下一步 + 卡点 | CI-023 |

回传口补推动作（独立动作，非第四件）：

| 项 | 值 |
|---|---|
| 分支 | hub `outbox/520` |
| commit | `0da689a757b06744ebe7af75a514609e98bef6fc`（父 `12f8d07` 旧 outbox 头） |
| 内容 | 新增 `T5HARD-R1`；覆盖 `T5HARD` / `FTDV-REWORK` / `LEDGER-DEBT` 三份为主仓版（逐字节镜像，未改一字） |
| 推前自检 | `SELFCHECK_4_MATCH_OK`（逐份 sha256 对照 520pro docs/交付） |
| 远端终验 | `git ls-remote origin refs/heads/outbox/520` → `0da689a757b0…` |

## 【四 未做与UNKNOWN】

- 无（`unknown: 0`）。
- 未改规则正文；未反向覆盖（回传口一律以主仓版为准）；未另开回传通道；未改已验收的 23 份交付单正文。
- 本交付单自身回传 `outbox/520` 在本单提交后另推（推前用 `SELFCHECK` 逐字校验，推后复跑 `outbox_delivery_check` 应为 SAME=25 rc=0）。

## 【五 回滚】

```
$ git cat-file -e pre-handover-audit-20270101^{commit}; echo rc=$?
rc=0    # tag → 61652888928e9c460003a8191d1de0ec7a4f480f
恢复命令：git reset --hard pre-handover-audit-20270101
```

回传口回滚：`git revert 0da689a`（outbox 历史可回溯至 `12f8d07`）。

## 【六 待拍板】

- 无待拍板；卡点：无（HB-1~HB-5 全 PASS，待审计亲判）。

## 【七 入池经验】

入池条目：0

```json
{
  "source_head": "accbd5085efb48b25e4c8bdccd79ba274598c1a7",
  "commands": [
    "python3 verify/outbox_delivery_check.py --repo . --hub ../delivery-hub",
    "python3 verify/outbox_delivery_check.py --selftest",
    "git -C ../delivery-hub log --all --oneline -- outbox/520/DLV-520-20261229-T5HARD-R1.md | wc -l"
  ],
  "observed_output": [
    "OUTBOX_CHECK PASS 一致 0 条异常",
    "OUTBOX_CHECK_SELFTEST PASS (7/7)",
    "0"
  ],
  "minimal_repro": "在 520pro HEAD=accbd50 跑 outbox_delivery_check 正反两跑（--hub ../delivery-hub 与 /tmp/hub_neg）"
}
```
