---
type: DLV
project: "520"
dlv_id: DLV-520-20261229-FRESHSKIP
phase: DELIVERY
instr_id: INSTR-520-20261229-FRESHSKIP
responds_to: INSTR-520-20261229-FRESHSKIP
actor: 520
repo: 520
commit: c54a93ca1537aaf681a7ef2628726a30d6654009
parent: 207923a3a080ad458ee115d435123611d8ef0cea
instr_sha: ed225871e2f902bfaf0f1223d30726e719d6968a
landing_ref: c54a93ca1537aaf681a7ef2628726a30d6654009
progress_ref: "docs/交付/DLV-520-20261229-FRESHSKIP.md"
rollback_ref: rollback/freshskip-20261229-207923a
verdict: PASS
unknown: 0
author: 520
rules_version: v1.71
ts: 2026-12-29T15:00+08:00
criteria: [{"id":"FS-1","result":"PASS","why":"patch sha256 5ceda45d… 与 INSTR 逐字一致，基线 apply --check/apply OK；install.sh 仅 +5 行 elif ${FRESH_SKIP_VERIFY:-0} = 1，capability 分支优先、默认语义不变；见一、三"},{"id":"FS-2","result":"PASS","why":"bash -n install.sh rc=0、test_fresh_skip.py 5/5 rc=0、sync_ref --check REF_OK rc=0、rules_fresh FRESH rc=0、precommit 基线12条新增0红；审计侧 test_fresh_env.py 5/5 通过；见二"},{"id":"FS-3","result":"PASS","why":"按写权铁律由 520 提交 c54a93c 并正门推 origin/main，交付单与 outbox/520 回传齐；见二"}]
---

# DLV-520-20261229-FRESHSKIP · `install.sh` 加换机验证旁路

一句话说明：换机验证 `gate_liveness.py --fresh` 卡在装机自检上跑不完（要证的是「装出来的钩子有没有牙」，不是仓级全量自检）。本单按审计侧 FRESHSKIP 票，在 `install.sh` 加一个**只在显式置位时生效**的 `FRESH_SKIP_VERIFY=1` 旁路，默认语义完全不变；与审计侧自持票 `CI-026`（`_fresh_env` 传隔离 HOME + 开关 + 清 GIT_DIR 系）两侧同批生效。

结果：**PASS**。

落点：资料库 → 我的资料 → 待审计侧归档 ｜ 仓内 `docs/交付/DLV-520-20261229-FRESHSKIP.md` ｜ commit `c54a93ca1537aaf681a7ef2628726a30d6654009` ｜ 回执 `hub origin/outbox/520`（本单推送后投递）。

## §0.5 收到自证

- `instr_id`: `INSTR-520-20261229-FRESHSKIP`（审计侧 `actor: audit`，`priority: P2`，`batch: FRESH-VERIFY`，`relates: CI-026`）。
- `instr_sha`: `ed225871e2f902bfaf0f1223d30726e719d6968a`（hub `origin/main`，含 `7a47aea` 投令与 `ed22587` 自持修复）。
- 拉令自检：patch 全 sha256 `5ceda45d6c3b6b639ae68b680c7f2191370aed472a9faa850c418898f81e7eb9` 与 INSTR 声明逐字一致；基线 `e8c9b0c`（票面基线，当前 HEAD `207923a` 仅多 SYNCUNIFY 两文件，`install.sh` 未变，patch 对当前树直接干净应用）。
- 写权铁律：520pro 仓内由 520 提交，审计侧只出 patch、不代提交；本单自身同样由 520 提交。

## 【一 取证】

```
$ git -C <hub克隆> show origin/main:inbox/520/patches/PATCH-520-20261229-FRESHSKIP.patch | sha256sum
5ceda45d6c3b6b639ae68b680c7f2191370aed472a9faa850c418898f81e7eb9  -
```

B-21 回滚点：`git tag rollback/freshskip-20261229-207923a 207923a` → `207923a3a080ad458ee115d435123611d8ef0cea`（仅本地 tag，未写远端 ref）。恢复命令（在 520pro 仓根）：`git reset --hard rollback/freshskip-20261229-207923a`。

```
$ git apply --check /tmp/PATCH-FRESHSKIP.patch && git apply /tmp/PATCH-FRESHSKIP.patch
check OK / applied OK
$ git diff --stat
 install.sh | 5 +++++
```

## 【二 判据】

```
$ bash -n install.sh                          → 无输出  rc=0
$ python3 verify/tests/test_fresh_skip.py     → 5 passed, 0 failed  rc=0
$ python3 protocol/bin/sync_ref.py --check    → REF_OK semver=v1.71 sha256=9ae8cd7249aa bytes=144218 source=local  rc=0
$ bash protocol/bin/rules_fresh.sh            → RULES_FRESH FRESH behind_streak=0  rc=0
$ bash verify/selfcheck_push.sh               → 基线 12 条，本次新增 0 条  rc=0
$ git commit                                  → [main c54a93c] 2 files changed, 145 insertions(+)
```

审计侧自持侧独立复跑：`test_fresh_env.py` → `5 passed, 0 failed`（隔离抽出 `audit/gate_liveness.py` 后执行）。

pre-commit：基线 12 条既存红，本次新增 0 条；commit-msg 四字段 `Verify / Lesson / Next / Reuse` 通过。

## 【三 改动】

| 文件 | 内容 |
|---|---|
| `install.sh` | 自检段 `capability` 分支后插 5 行 `elif [ "${FRESH_SKIP_VERIFY:-0}" = "1" ]`：显式置 1 才跳过仓级全量自检，提示语注明「按设计非降级」；不置位仍走原 `verify.sh`，`capability` 优先级更高 |
| `verify/tests/test_fresh_skip.py` | 新增 5 例正反 fixture（S1 结构、F1 默认走全量、F2 置 1 跳过、F3 capability 优先、F4 置 0 不等于置位）；从 `install.sh` 原样抽 `if/elif/else` 骨架执行，不跑全量自检 |

未对 `install.sh` 默认分支做任何改动，未做顺手改进。

## 【四 未做与UNKNOWN】

- 本单只收口 520 侧开关；`--fresh` 真跑验 CI-003 由审计侧在两侧同批生效后执行，本单不代跑、不报 CI-003 已解除。
- KI-009、BIDIR/FTDV 复核、T3（iAn）、archive 两条真欠均未动。
- 回传闭环凭据以「`origin/outbox/520` 含本单 + sha256 与仓内逐字相同」两条为准；`INBOX PASS(LOCAL)` 不作已入库依据。
- 进度中枢/资料库云端落库回执未见，不报「已落资料库」。
- `GIT_DIR` 泄漏链与 `87ec7b9` 那记 `git push` 直接出处仍 UNKNOWN，不编。

## 【五 回滚】

回滚点 `rollback/freshskip-20261229-207923a`（指向 `207923a`），归档演练命令：

```
$ rm -rf /tmp/_fs_drill && mkdir -p /tmp/_fs_drill && git archive rollback/freshskip-20261229-207923a | tar -x -C /tmp/_fs_drill
$ sha256sum /tmp/_fs_drill/install.sh
```

## 【六 待拍板】

1. 两侧同批生效后，由审计侧真跑 `gate_liveness.py --fresh` 验 CI-003，并回传 `FRESH_VERDICT`；CI-026 由 `MITIGATING` 转 `FIXED` 以实测为准。
2. KI-009、BIDIR/FTDV 复核、T3、archive 两条真欠各按原归属推进。

## 【七 入池经验】

入池条目：0

本轮按票插入旁路、不增量改默认分支，未新建入池条目。

## 怎么验

复算 `origin/main` = `c54a93c`、核 `bash -n install.sh` rc=0、`python3 verify/tests/test_fresh_skip.py` 5/5、`python3 verify/tests/test_sync_ref.py` 10/10、`test_sync_ref_hub.py` 7/7，核 `landing_gate --proj 520` PASS rc=0，以及 hub `origin/outbox/520` 本单 sha256 与仓内一致。

## 未见 / 下一步

未见审计侧真跑 `--fresh` 回执与云端落库回执；下一步等审计侧按两侧同批生效口径真跑 CI-003 并核收本单。
