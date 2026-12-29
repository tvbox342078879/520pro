# RPT-520-20261229-LEDGER-DEBT · 落库欠账不以 12-13 为起点：三条复跑取证、三层分开诊断与 R4 清账

已收 `INSTR-520-20261227-LEDGER-DEBT`，commit=442ad6b

```
$ git -C ~/520pro log --oneline -1
442ad6bd BIDIR-RULE 方案 INSTR-520-20261227-BIDIR-RULE：四落点独立评估+三项难点+排序与自锁破法（只出方案，零规则改动） 新建 docs/交付/PLAN-520-20261229-BIDIR-RULE.md、新建 docs/交付/DLV-520-20261229-BIDIR-RULE.md；逐条核 core-8.md B 段最大 B-22(22条/active20)、RULES-REGISTRY 46条/detect:null 23条、instr_lint.py 已有⑬⑭⑮、D-47 空闲；未改五文件、未升版、未挂闸、未向 iAn/AppV2 投递；与 FTDV-REWORK 分开 commit。
```

人话：审计侧说我方把「落库断裂」的起点算错了，而且报告自己还欠着账。本轮按审计侧三把尺子逐条复跑，承认起点与归因错误，把交付物、交付单、方法论/判例三层分开重出诊断，并先把账清到零；不改任何规则条文。

## 【0 令指纹与开工对齐】

```
$ git hash-object docs/入单/INSTR-520-20261227-LEDGER-DEBT.md
077eb2d1c95e7128be99c630bd1e72d2ce67b283
$ sha256sum docs/入单/INSTR-520-20261227-LEDGER-DEBT.md
95f5e0df5b7f1b0cedec10f5e5dd7d9d14b0d5d3a72115ddc91ce0cccda34230  docs/入单/INSTR-520-20261227-LEDGER-DEBT.md
$ git -C ../delivery-hub rev-parse f0e6cbe
f0e6cbe4f6255900697a7b8310a6934cc25ec350
$ git -C ~/520pro rev-parse 13fead8
13fead8671b1cf79d8461d1dc475e14a31df8765
```

开工环境（B-03）：`pwd -P=~/520pro`，`VERSION=0.8.92-dev`，fetch 后 `A=0 B=0`，HEAD=`442ad6bd956e2a0f050c6f26b43db7d828a31d56`；令观察面父提交 `13fead8`。

## 【一 R1 · 四问逐条回答（命令原文 + 输出原文）】

### 1. 在 `6e56cd3^` 上跑过 `gate_archive_ledger.py` 吗？几条？与审计侧 6 条是否一致？

此前**没有**跑过；本轮按令复跑，结果与审计侧一致（6 条）：

```
$ git worktree add --detach ../_ledger_6e56cd3_parent 6e56cd3^
HEAD is now at e8b7de3 Merge remote-tracking branch 'origin/main'
$ cd ../_ledger_6e56cd3_parent && python3 verify/gate_archive_ledger.py
  · [delivery-probe] 无法判定：游标写盘失败（NotADirectoryError）——本轮不推进位点，下次会重判同一批 commit
  ✗ [archive-ledger] 落库欠账 6 条未还（账本制，不随窗口消失）：
       D-5425a1e-F02  01-方法论  ← 5425a1e  龄 0  应为「方法论条目（形态+修法+实例坐标）」
       D-5425a1e-F06  05-复盘与判例  ← 5425a1e  龄 0  应为「判例文档（含事件指针 event_ref）」
       D-6a27851-F02  01-方法论  ← 6a27851  龄 0  应为「方法论条目（形态+修法+实例坐标）」
       D-0863e7b-F02  01-方法论  ← 0863e7b  龄 0  应为「方法论条目（形态+修法+实例坐标）」
       D-0863e7b-F06  05-复盘与判例  ← 0863e7b  龄 0  应为「判例文档（含事件指针 event_ref）」
       D-c1e6df1-F02  01-方法论  ← c1e6df1  龄 0  应为「方法论条目（形态+修法+实例坐标）」
rc=2
```

结论：**降级之前闸就已经 rc=2、欠账 6 条**；12-13 降级不是「从绿变红」，是「红着不管」。原报告把 12-13 当起点站不住，接受纠正。

### 2. `delivery_probe.py --list` 的 `max_age 38` 怎么解释？11 月中的欠账为何挂 38 天无人动？

本机清账前实跑得到 `max_age 5`，与审计侧 `max_age 38` 冲突；冲突根因是**游标驱动的账本状态不同**，不是谁造假：

```
$ python3 verify/delivery_probe.py --list
open 5 / closed 240 / waived 0  max_age 5
$ cat .git/delivery_probe_state.json
{"last_sha": "442ad6bd956e2a0f050c6f26b43db7d828a31d56", "last_scan_ts": "2026-12-27T16:53:06"}
$ python3 verify/delivery_probe.py --audit 60 | tail -2
--- 窗口内欠账合计: 23（其中未入账 20 条）
```

`verify/delivery_probe.py:470-550` 的 `scan()` 只扫 `last_sha` 之后的新 commit；游标越过即不再补记旧账，形成「游标静默漏账」。审计侧在另一游标状态下实跑，把 11 月中的 `D-5425a1e-F02`（龄 38 ≈ 11-19）等 18 条算进 open；只读全量 `--audit 60` 复现了窗口内 23 条该产未产（含审计侧列举的全部 12 条龄 0），证明 11 月中的账客观存在、只是本机游标下不可见。

挂 38 天无人动的直接原因：这条账既未走 `space-hub archive` 真补落库，也未走 `--waive` 显式豁免，而 `pre-commit` ④ 是「基线对比只拦新增红」，既存欠账永远不阻断；同时 L3 的尺子没挂到 L2 上，长期没人被迫面对它。

### 3. 出 `ba682c0` 这份报告前，跑过一次 `gate_archive_ledger.py` 吗？没跑说明为什么。

**没有独立跑过。** `pre-commit` ④ 确实在每次提交时调了它，但输出是 `[precommit-baseline] 基线 12 条，本次新增 0 条 / ✓ 无新增红（既存红已打印，不阻断）`；`ba682c0` 提交日志中的原文：

```
[precommit-baseline] 基线 12 条，本次新增 0 条
[precommit-baseline] ✓ 无新增红（既存红已打印，不阻断）
✓ pre-commit 通过（密钥干净 + 仓库自洽）
```

当时的注意力集中在 D-33/D-34 与 8 份 DLV 单未落库（L2），把「既存红不阻断」当成了与本次诊断无关的背景噪声，没有独立跑被诊断的那把尺子看绝对值，也没跑 `--audit` 对照全窗口。这是流程错误：出「落库断裂」诊断前必须先量自己，已写入本次方法论条目与判例。

### 4. `closed 240` 说明什么？

说明**这套账本机制平时是有效的**：240 条该产未产曾按正门真补落库或显式豁免后被机器正常核销，问题不是「机制从来不工作」，而是「存在游标静默漏账 + 18 条长期无人处置」，叠加 L2 缺闸、L3 旧闸降 warn。审计侧这一判断我方完全接受；本轮清账后 `closed 245`，进一步印证机器核销链是可用的。

## 【二 R2 · 三层分开重出诊断（替换「13 天零落库」）】

不再使用「13 天零落库」这种跨层笼统表述；三层分别由不同判据与闸管，互不代用：

| 层 | 判据在哪 | 闸在哪 | 当前红绿 | 欠账条数 | 最老账龄 |
|---|---|---|---|---|---|
| **L1 交付物本体**（文件本身上传云端资料库） | `archive_ledger.json` 的 `result=ok` 回执 + `space_hub.py archive` 写后回读（`parentId` 强凭据） | `space-hub archive` 落库正门（自动写仓级回执） | 绿（历史回执持续核销；本次新增 2 条方法论/判例真落库） | 0（清账后 open 0；累计核销 closed 245，其中降级后原有 closed 240） | 0 天 |
| **L2 DLV 交付单与云端凭据**（含 node_id/parent_id/sha256） | `protocol/bin/cloud_delivery_gate.py:141-210` `--verify-cloud`（存在性/父级/父夹标题/size/导出正文 sha256）与 8 份 DLV 单七证 | `cloud_delivery_gate.py` 独立脚本（`rules_gate.sh` / `dlv_check.py` 零调用点，**尚未挂闸**）；`--selftest` 16/16、`--verify-cloud-selftest` 4/4 GREEN | 红（8 份 DLV 单仍未落库，云端真伪按令 §9 记 **UNKNOWN**，待 iAn 见证） | 8 份 DLV 未落库（清单见 `CLOUD-PROOF-520-20261227.tsv`） | 12-17 → 12-24（最老约 10 天，按仓内提交日） |
| **L3 方法论 / 判例条目**（每轮提交须配 F02 + F06） | `verify/content_sources.json` F02/F06 信号 + `verify/delivery_probe.py:98-144` `_closed` 核销判据 + `verify/delivery_debt.json` | `verify/gate_archive_ledger.py:101-135`（内部调 `scan`）+ `verify/delivery_probe.py --audit 60` 全量只读对账 | 清账前红（审计侧 18 / 本机 5 / `--audit` 窗口 23），清账后 `gate_archive_ledger.py` **绿 rc=0** | 清账前 open 5、窗口 23；R4 清账后 **open 0** | 清账前 max_age 5（本机）/38（审计侧）；清账后 **max_age 0** |

三层关系定性：不是 `gate_archive_ledger.py` 判错对象，而是它本来就只管 L3；拿它当 L2 的闸用才是错。L2 补挂闸属另一张单，本单只取证；L3 按 R4 清账。

## 【三 R3 · 云端凭据清单（交 iAn 复核）】

清单正本：`docs/交付/CLOUD-PROOF-520-20261227.tsv`，六列（文件名 + node_id / parent_id / 导出时间 / bytes / sha256）齐全，另附类别与说明列：

- 8 份未落库 DLV 单：五项均标 `N/A(未落库)`，`cloud_delivery_gate.py --verify-cloud` 实查 `NO_CLOUD_PROOF`；说明列附仓内 bytes 与 sha256 供 iAn 核对。
- 本次已成功真查节点：`RPT-520-20261213-PG-LOCK.md` | `foJpNRYVQdY4f3H5n8lYX0` | `GMeFNeBTxuo3yXwzhrnnCj` | `2026-12-27T17:00:31+08:00` | `5628` | `bdcbe146fb37850e93b00cd4f79065b34475621583d7e2afd6291636ef2f67a6`（node.size=5628，导出正文 6271 bytes，`NORMALIZED_MATCH`）。
- 真查命令与输出：

```
$ python3 protocol/bin/cloud_delivery_gate.py --verify-cloud-selftest
GREEN | 反例1 抄别处真node_id填错夹 | want=PARENT_MISMATCH got=PARENT_MISMATCH
GREEN | 反例2 sha256编造 | want=FAKE_PROOF got=FAKE_PROOF
GREEN | 反例3 只有路径无节点 | want=NO_CLOUD_PROOF got=NO_CLOUD_PROOF
GREEN | 正例4 真实上传且sha256一致 | want=PASS got=PASS
CLOUD_VERIFY_RESULT 4/4 GREEN
```

按令 §9，L2 云端真伪不由审计侧判，以 iAn 见证报告为准；iAn 未出见证前 L2 一律记 UNKNOWN。

## 【四 R4 · 先清自己这轮龄 0 欠账（含窗口全量核销）】

清账前：

```
$ python3 verify/gate_archive_ledger.py
  ✗ [archive-ledger] 落库欠账 5 条未还（账本制，不随窗口消失）：
       D-5425a1e-F02  01-方法论  ← 5425a1e  龄 5
       D-5425a1e-F06  05-复盘与判例  ← 5425a1e  龄 5
       D-83094dd-F02  01-方法论  ← 83094dd  龄 4
       D-def40ae-F02  01-方法论  ← def40ae  龄 3
       D-442ad6b-F02  01-方法论  ← 442ad6b  龄 0
rc=2
$ python3 verify/delivery_probe.py --list
open 5 / closed 240 / waived 0  max_age 5
```

正门落库两份（真实上传 + 回读确认 + 自动写 `archive_ledger.json` 回执，回执 note 列明覆盖的 F02 22 个 / F06 3 个 commit 短 sha）：

```
$ python3 ~/.codebuddy/skills/space-hub/scripts/space_hub.py archive --file "docs/交付/520方法论-20261227-游标静默漏账与三层分开诊断.md" --target "🧬 520进化论/01-方法论" --source "520·LEDGER-DEBT" --note "…覆盖F02欠账22条(015fc2a … f0d1744)" --keep
  ✅ 文件已落库并回读确认：520方法论-20261227-游标静默漏账与三层分开诊断.md（tJ6Y6BWyP3jqHjQpEPoJwN）
{已存至 TVBox 生态空间/🧬 520进化论/01-方法论/520方法论-20261227-游标静默漏账与三层分开诊断.md}

$ python3 ~/.codebuddy/skills/space-hub/scripts/space_hub.py archive --file "docs/交付/520判例-20261227-LEDGER-DEBT-账物冲突.md" --target "🧬 520进化论/05-复盘与判例" --source "520·LEDGER-DEBT" --note "event_ref=INSTR-520-20261227-LEDGER-DEBT;覆盖F06欠账3条(5425a1e 7c9f8f6 f0d1744)" --keep
  ✅ 文件已落库并回读确认：520判例-20261227-LEDGER-DEBT-账物冲突.md（Cwlgyj1XPirNJiWnibG94E）
{已存至 TVBox 生态空间/🧬 520进化论/05-复盘与判例/520判例-20261227-LEDGER-DEBT-账物冲突.md}

$ python3 verify/delivery_probe.py --backfill 60
📥 补记入账 0 条（窗口 60 个 commit，欠账共 0 条）
```

清账后（机器核销，未手改账本状态）：

```
$ python3 verify/gate_archive_ledger.py
  ✓ [archive-ledger] 近 3 天无版本 bump，无可判对象（绿）
rc=0
$ python3 verify/delivery_probe.py --list
open 0 / closed 245 / waived 0  max_age 0
$ python3 verify/delivery_probe.py --audit 60 | tail -2
--- 窗口内欠账合计: 0（其中未入账 0 条）
```

变化有据：`open 5 → 0`（机器核销 5 条），`closed 240 → 245`（+5），`max_age 5 → 0`；窗口内 20 条未入账（含审计侧列举的 12 条龄 0）由两份真实落库回执覆盖后 `--audit 60` 归零。两份文档 node_id / parent_id 已由 node-info 回读确认（`tJ6Y6BWyP3jqHjQpEPoJwN` @ `gHB7RvYcTF1tbRKZ0WRuKm`、`Cwlgyj1XPirNJiWnibG94E` @ `dhFlDqCICCwPGIUl1Bv4aF`，均在 `RYUDZM28yhPFgC8wh3F8kg` 空间的 `🧬 520进化论` 下，与历史方法论同落点）。

## 【五 三态边界与未越权】

- **PASS**：R1 四问、R2 三层表、R4 清账（V-1/V-2/V-3/V-5 可复跑）。
- **UNKNOWN**：L2 云端落库真伪，按令 §9 待 iAn 见证报告；本单不判其 PASS/FAIL。
- **V-6 未越权**：禁改五文件 sha256 与开工基线逐位一致——`通用层/rules/core-8.md=c5ccaf94…`、`通用层/rules/施工纪律.md=f09273b7…`、`protocol/DELIVERY-RULES.md=7c24ea63…`、`protocol/RULES-REGISTRY.json=81ed1ba9…`、`protocol/VERSION.json=00e11f95…`；无 `cloud_delivery_gate.py` 挂进 `rules_gate.sh`/`verify.sh`；未向 iAn/AppV2 投递本口径；未改 FT 票正文。

```conclusion
{
  "source_head": "442ad6bd956e2a0f050c6f26b43db7d828a31d56",
  "commands": [
    "cd ../_ledger_6e56cd3_parent && python3 verify/gate_archive_ledger.py",
    "python3 verify/delivery_probe.py --audit 60 | tail -2",
    "python3 verify/gate_archive_ledger.py",
    "python3 verify/delivery_probe.py --list"
  ],
  "observed_output": [
    "落库欠账 6 条未还（账本制，不随窗口消失）rc=2，与审计侧一致",
    "窗口内欠账合计: 23（其中未入账 20 条）→ 清账后归零",
    "✓ [archive-ledger] 近 3 天无版本 bump，无可判对象（绿）rc=0",
    "open 0 / closed 245 / waived 0  max_age 0"
  ],
  "minimal_repro": "在 6e56cd3^ worktree 复跑 gate_archive_ledger.py 得 6 条；本机 442ad6b 先跑 --audit 60 看全窗口，再经 space_hub.py archive 落方法论与判例两件，复跑 gate_archive_ledger.py 与 delivery_probe.py --list 得 open 0"
}
```
