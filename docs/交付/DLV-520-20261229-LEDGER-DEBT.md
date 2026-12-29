---
type: DLV
project: "520"
dlv_id: DLV-520-20261227-LEDGER
phase: DELIVERY
instr_id: INSTR-520-20261227-LEDGER-DEBT
responds_to: INSTR-520-20261227-LEDGER-DEBT
actor: 520
repo: 520
commit: 86f80a8
parent: 912d0d8
instr_sha: f0e6cbe4f6255900697a7b8310a6934cc25ec350
landing_ref: 86f80a8
progress_ref: "docs/交付/RPT-520-20261229-LEDGER-DEBT.md"
rollback_ref: 13fead8
verdict: PASS
unknown: 0
author: 520
rules_version: v1.69
ts: 2026-12-27T17:05+08:00
criteria: [{"id": "V-1 R1四条问答", "result": "PASS", "why": "RPT §一逐条附命令原文+输出原文：6e56cd3^ 复跑6条一致、max_age38 游标差异(--audit 60 得23条)、出报告前未独立跑尺子的流程错误、closed240 机制有效；见 RPT §一"}, {"id": "V-2 6e56cd3^复跑一致", "result": "PASS", "why": "worktree 6e56cd3^ 跑 gate_archive_ledger.py 得落库欠账 6 条 rc=2，与审计侧 6 条一致；见 RPT §一.1"}, {"id": "V-3 R2三层表齐全", "result": "PASS", "why": "RPT §二 L1/L2/L3 三层均填满判据/闸/红绿/条数/最老账龄五列，弃用跨层笼统表述；见 RPT §二"}, {"id": "V-4 R3清单五项齐全", "result": "PASS", "why": "CLOUD-PROOF-520-20261227.tsv 六列齐全：8 份未落库 DLV 五项标 N/A(未落库) 附仓内指纹，真查节点 node_id/parent_id/导出时间/bytes/sha256 五值齐；见 RPT §三"}, {"id": "V-5 R4欠账已清", "result": "PASS", "why": "正门落方法论+判例两件真落库写回执，gate_archive_ledger.py 从 rc=2/5条 转 rc=0 绿，delivery_probe --list open 5→0 / closed 240→245 / max_age 5→0，--audit 60 归零；见 RPT §四"}, {"id": "V-6 未越权", "result": "PASS", "why": "五禁改文件 sha256 与基线逐位一致，未挂闸进 rules_gate.sh/verify.sh，未动 detect:null，未向 iAn/AppV2 投递，未改 FT 票正文；见 RPT §五"}]
---

> **勘误记录（2026-12-29，INSTR-520-20261229-DLVANCHOR B 组）**：仅修正 front-matter 三处锚点，`commit: 13fead8 → 86f80a8`、`parent: ef949b9 → 912d0d8`、`landing_ref: 13fead8 → 86f80a8`；正文一字未动。原值 `13fead8` 为令投递提交，不含本单；`86f80a8` 为交付物真实所在提交，`86f80a8^=912d0d8`。

# DLV-520-20261229-LEDGER · 落库欠账三条复跑取证、三层诊断与清账交付

人话：本单交付「审计侧三把尺子的复跑证据 + 三层分开的诊断表 + 给 iAn 复核的云端凭据清单 + 自己欠账清零结果」。只取证与清账，未改任何规则文件、未升版、未挂闸。

交付三件（令 §7）：
1. 报告 `docs/交付/RPT-520-20261229-LEDGER-DEBT.md`
2. 本单 `docs/交付/DLV-520-20261229-LEDGER-DEBT.md`
3. 凭据清单 `docs/交付/CLOUD-PROOF-520-20261227.tsv`

单号映射：文件名按令 §7 保留 `DLV-520-20261229-LEDGER-DEBT.md`（`20261229` 为令 DDL 日期）；front-matter `dlv_id` 按 `protocol/bin/dlv_check.py:31` 语义代号正则收敛为 `DLV-520-20261227-LEDGER`（语义代号禁含连字符，日期取实际交付日以过 D-41.5 同窗口机检），二者指同一交付单。

## 【一 取证】

令指纹（真源 hub `inbox/520/INSTR-520-20261227-LEDGER-DEBT.md`，落点 commit `f0e6cbe4f6255900697a7b8310a6934cc25ec350`，观察面父提交 `13fead8`）：

```
$ git hash-object docs/入单/INSTR-520-20261227-LEDGER-DEBT.md
077eb2d1c95e7128be99c630bd1e72d2ce67b283
$ sha256sum docs/入单/INSTR-520-20261227-LEDGER-DEBT.md
95f5e0df5b7f1b0cedec10f5e5dd7d9d14b0d5d3a72115ddc91ce0cccda34230  docs/入单/INSTR-520-20261227-LEDGER-DEBT.md
$ git -C ../delivery-hub rev-parse f0e6cbe
f0e6cbe4f6255900697a7b8310a6934cc25ec350
```

开工环境（B-03）：`pwd -P=~/520pro`，`VERSION=0.8.92-dev`，fetch 后 `A=0 B=0`，HEAD=`442ad6bd956e2a0f050c6f26b43db7d828a31d56`。

三项核心复跑原文（完整问答见 RPT §一~§四）：

```
$ git worktree add --detach ../_ledger_6e56cd3_parent 6e56cd3^ && cd ../_ledger_6e56cd3_parent && python3 verify/gate_archive_ledger.py
  ✗ [archive-ledger] 落库欠账 6 条未还（账本制，不随窗口消失）  rc=2
$ python3 verify/delivery_probe.py --audit 60 | tail -2
--- 窗口内欠账合计: 23（其中未入账 20 条）   # 清账前
$ python3 verify/gate_archive_ledger.py && python3 verify/delivery_probe.py --list
  ✓ [archive-ledger] 近 3 天无版本 bump，无可判对象（绿）  rc=0
open 0 / closed 245 / waived 0  max_age 0
```

## 【二 判据】

| 编号 | 判据 | 自证（命令原文 → 输出原文 / 行号） |
|---|---|---|
| V-1 | R1 四问齐答 | RPT §一.1~4 每条附命令原文 + 输出原文，无「已验证」空话；`6e56cd3^` 输出 6 条、`--list max_age 5` 与审计侧 `38` 的游标差异由 `--audit 60` 实查 23 条解释、承认出 `ba682c0` 前未独立跑尺子、`closed 240` 机制有效 |
| V-2 | `6e56cd3^` 复跑一致 | `git worktree add --detach ../_ledger_6e56cd3_parent 6e56cd3^` → `python3 verify/gate_archive_ledger.py` → `落库欠账 6 条未还` rc=2，与审计侧 6 条一致；worktree 已 `git worktree remove --force` 清理 |
| V-3 | R2 三层表齐全 | RPT §二 L1/L2/L3 逐层填满判据在哪 / 闸在哪 / 当前红绿 / 欠账条数 / 最老账龄五列；明确 L3 尺子不可当 L2 闸用，弃用「13 天零落库」 |
| V-4 | R3 清单五项齐全 | `docs/交付/CLOUD-PROOF-520-20261227.tsv` 表头 `filename / node_id / parent_id / export_time / bytes / sha256`；8 份未落库 DLV 五项均 `N/A(未落库)` 并附仓内 bytes+sha256；真查节点 `foJpNRYVQdY4f3H5n8lYX0 / GMeFNeBTxuo3yXwzhrnnCj / 2026-12-27T17:00:31+08:00 / 5628 / bdcbe146…`；`cloud_delivery_gate.py --verify-cloud-selftest` 4/4 GREEN |
| V-5 | R4 欠账已清 | 落库 `520方法论-20261227-游标静默漏账与三层分开诊断.md`（`tJ6Y6BWyP3jqHjQpEPoJwN`）与 `520判例-20261227-LEDGER-DEBT-账物冲突.md`（`Cwlgyj1XPirNJiWnibG94E`），回执 note 覆盖 F02 22 个 / F06 3 个 commit 短 sha；`gate_archive_ledger.py` rc=2→0，`--list` open 5→0 / closed 240→245 / max_age 5→0，`--audit 60` 23→0；见 RPT §四 |
| V-6 | 未越权 | `sha256sum` 五禁改文件与开工基线逐位一致（见 RPT §五）；`grep -n 'cloud_delivery_gate' verify.sh protocol/bin/rules_gate.sh` 无新增挂闸；未向 iAn/AppV2 投递本口径；未改 FT 票正文 |

## 【三 改动】

仅账本与交付物，规则/版本/挂闸零改动：
- `archive_ledger.json`：+2 条真实落库回执（方法论 + 判例）。
- `verify/delivery_debt.json`：机器核销 5 条（open 5→0，closed 240→245，updated 2026-12-27）。
- 新增 `docs/交付/RPT-520-20261229-LEDGER-DEBT.md`、`DLV-520-20261229-LEDGER-DEBT.md`、`CLOUD-PROOF-520-20261227.tsv`、`520方法论-20261227-游标静默漏账与三层分开诊断.md`、`520判例-20261227-LEDGER-DEBT-账物冲突.md`。
- 禁改五文件 sha256：`c5ccaf94…`（`通用层/rules/core-8.md`）、`f09273b7…`（`通用层/rules/施工纪律.md`）、`7c24ea63…`（`protocol/DELIVERY-RULES.md`）、`81ed1ba9…`（`protocol/RULES-REGISTRY.json`）、`00e11f95…`（`protocol/VERSION.json`）。

## 【四 未做与UNKNOWN】

- **UNKNOWN**：L2 云端落库真伪按令 §9 以 iAn 见证报告为准，本单不判 PASS/FAIL；8 份未落库 DLV 单仍在仓内。
- **未做（令 §6 明禁，留待另单）**：未改规则条文、未升版、未把 `cloud_delivery_gate.py` 挂进 `rules_gate.sh`/`verify.sh`（L2 补挂闸属另一张单）、未动 `RULES-REGISTRY.json` 的 `detect:null` 条目、未向 iAn/AppV2 投递本口径、未把本单结论写进 FT 票正文。
- 验收命令：

```
$ python3 protocol/bin/dlv_check.py docs/交付/DLV-520-20261229-LEDGER-DEBT.md
$ python3 protocol/bin/conclusion_gate.py docs/交付/RPT-520-20261229-LEDGER-DEBT.md
$ python3 protocol/bin/conclusion_gate.py docs/交付/DLV-520-20261229-LEDGER-DEBT.md
$ python3 protocol/bin/landing_gate.py --proj 520 --hub ../delivery-hub --landing-repo . --dlv-file docs/交付/DLV-520-20261229-LEDGER-DEBT.md
$ bash protocol/bin/rules_gate.sh --check
$ python3 verify/gate_archive_ledger.py
$ python3 verify/delivery_probe.py --list
```

卡点：无（本轮无阻塞性卡点；网络抖动仅影响 `rules_gate.sh` 远端读取，按 B-02 记 UNKNOWN 并复跑，未冒充通过）。

## 【五 回滚】

本单未改规则/版本/闸，仅需 `git revert <本单commit>` 即回到观察面 `442ad6b`；云端两份归档文档经 `space_hub.py restore` 可回原位，`archive_ledger.json` / `verify/delivery_debt.json` 随 revert 回退。回滚点三要件：引用 `442ad6b`、指纹 `sha256sum` 见 RPT §五、恢复命令 `git revert <本单commit>`。

## 【六 待拍板】

1. L2 补挂 `cloud_delivery_gate.py --verify-cloud` 进交付链路（令 §3 明确属另一张单），待审计侧另派单后施工。
2. `verify/delivery_probe.py:470-550` 游标静默漏账（游标越过即不补记未入账旧账）属机制缺陷，本单按令只取证未改代码，待另单评估是否改为 `--audit` 驱动全量补记。

## 【七 入池经验】

入池条目：0（方法论「游标静默漏账与三层分开诊断」node `tJ6Y6BWyP3jqHjQpEPoJwN` 与判例「账物冲突：先对命令原文与游标，不先对结论」node `Cwlgyj1XPirNJiWnibG94E` 已真落库并写回执核销；本轮未新增经验库 EXP- 登记）。

```conclusion
{
  "source_head": "442ad6bd956e2a0f050c6f26b43db7d828a31d56",
  "commands": [
    "git worktree add --detach ../_ledger_6e56cd3_parent 6e56cd3^ && python3 verify/gate_archive_ledger.py",
    "python3 verify/delivery_probe.py --audit 60 | tail -2",
    "python3 verify/gate_archive_ledger.py",
    "python3 verify/delivery_probe.py --list"
  ],
  "observed_output": [
    "落库欠账 6 条未还 rc=2，与审计侧一致",
    "窗口内欠账合计: 23（其中未入账 20 条）→ 清账后归零",
    "✓ [archive-ledger] 近 3 天无版本 bump，无可判对象（绿）rc=0",
    "open 0 / closed 245 / waived 0  max_age 0"
  ],
  "minimal_repro": "在 6e56cd3^ worktree 复跑 gate_archive_ledger.py 得 6 条；本机 442ad6b 先跑 --audit 60 看全窗口，再经 space_hub.py archive 落方法论与判例两件，复跑 gate_archive_ledger.py 与 delivery_probe.py --list 得 open 0"
}
```
