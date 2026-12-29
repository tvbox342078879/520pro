---
type: DLV
project: "520"
dlv_id: DLV-520-20261229-SYNCUNIFY
phase: DELIVERY
instr_id: INSTR-520-20261229-RULES-SYNCUNIFY
responds_to: INSTR-520-20261229-RULES-SYNCUNIFY
actor: 520
repo: 520
commit: 1276a657848f35bbaa638768ed9f5fbf04937c5b
parent: e8c9b0ca5a9fd83b85a5214faff61d065b39bff4
instr_sha: 2d4b0b5ebd6db9ccfaa751d1d6d0d80d8c87b419
landing_ref: 1276a657848f35bbaa638768ed9f5fbf04937c5b
progress_ref: "docs/交付/DLV-520-20261229-SYNCUNIFY.md"
rollback_ref: rollback/syncunify-20261229-e8c9b0c
verdict: PASS
unknown: 0
author: 520
rules_version: v1.71
ts: 2026-12-29T12:41+08:00
criteria: [{"id":"SY-1","result":"PASS","why":"patch sha256 1a918582… 与 INSTR 逐字一致，基线 e8c9b0c apply --check/apply OK，落地后 protocol/bin/sync_ref.py sha256=9ced0e654e592182b2fd5c87bb647c2a380a188af85980cf26cdd67e926e72f0，与 hub 33b1dd3 逐字一致；见一、三"},{"id":"SY-2","result":"PASS","why":"test_sync_ref.py 10/10 rc=0、test_sync_ref_hub.py 7/7 rc=0、sync_ref.py --check REF_OK rc=0、rules_gate PASS v1.71 blob=f76fb282 rc=0、rules_fresh FRESH rc=0；见二"},{"id":"SY-3","result":"PASS","why":"按写权铁律由 520 提交 1276a65 并正门推 origin/main，交付单与 outbox/520 回传齐；见二"}]
---

# DLV-520-20261229-SYNCUNIFY · `sync_ref.py` 收回一份

一句话说明：CI-025 修好后 hub 版 `sync_ref.py`（220 行，含指针页护栏 + `--from-git`）与 520pro 旧版（148 行）分叉，同一件校验两套行为；本单按审计侧 A 票整文件覆盖，两份逐字一致，不造第三变体。

结果：**PASS**。

落点：资料库 → 我的资料 → 待审计侧归档 ｜ 仓内 `docs/交付/DLV-520-20261229-SYNCUNIFY.md` ｜ commit `1276a657848f35bbaa638768ed9f5fbf04937c5b` ｜ 回执 `hub origin/outbox/520`（本单推送后投递）。

## §0.5 收到自证

- `instr_id`: `INSTR-520-20261229-RULES-SYNCUNIFY`（审计侧 `actor: audit`，`priority: P2`，`batch: RULES-V171`，`relates: CI-025`）。
- `instr_sha`: `2d4b0b5ebd6db9ccfaa751d1d6d0d80d8c87b419`（hub `origin/main`，含 `inbox/520/INSTR-520-20261229-RULES-SYNCUNIFY.md` 与 patch）。
- 拉令自检：patch 全 sha256 `1a918582c1bca0d08229662c2f20eef7277db942dfb3c227da53fea61112ae24` 与 INSTR 声明逐字一致；基线 `e8c9b0c`（即 PTIMEOUT 交付单笔）。
- 写权铁律：520pro 仓内由 520 提交，审计侧只出 patch、不代提交；本单自身同样由 520 提交。

## 【一 取证】

```
$ git -C <hub克隆> show origin/main:inbox/520/patches/PATCH-520-20261229-SYNCUNIFY.patch | sha256sum
1a918582c1bca0d08229662c2f20eef7277db942dfb3c227da53fea61112ae24  -
```

B-21 回滚点：`git tag rollback/syncunify-20261229-e8c9b0c e8c9b0c` → `e8c9b0ca5a9fd83b85a5214faff61d065b39bff4`（仅本地 tag，未写远端 ref）。恢复命令（在 520pro 仓根）：`git reset --hard rollback/syncunify-20261229-e8c9b0c`。

```
$ git apply --check /tmp/PATCH-SYNCUNIFY.patch && git apply /tmp/PATCH-SYNCUNIFY.patch
check OK / applied OK
$ sha256sum protocol/bin/sync_ref.py
9ced0e654e592182b2fd5c87bb647c2a380a188af85980cf26cdd67e926e72f0  protocol/bin/sync_ref.py
# hub 33b1dd3:protocol/bin/sync_ref.py 同 sha，逐字一致
```

## 【二 判据】

```
$ python3 verify/tests/test_sync_ref.py        → 10/10 passed   rc=0
$ python3 verify/tests/test_sync_ref_hub.py    → 7 passed, 0 failed  rc=0
$ python3 protocol/bin/sync_ref.py --check     → REF_OK semver=v1.71 sha256=9ae8cd7249aa bytes=144218 source=local  rc=0
$ bash protocol/bin/rules_gate.sh --check      → RULES_GATE PASS semver=v1.71 blob=f76fb282e223…  rc=0
$ bash protocol/bin/rules_fresh.sh             → RULES_FRESH FRESH behind_streak=0  rc=0
$ git commit                                   → [main 1276a65] 2 files changed, 268 insertions(+), 26 deletions(-)
```

pre-commit：基线 12 条既存红，本次新增 0 条；commit-msg 四字段 `Verify / Lesson / Next / Reuse` 通过。

## 【三 改动】

| 文件 | 内容 |
|---|---|
| `protocol/bin/sync_ref.py` | 整文件替换为 hub `33b1dd3` 版（220 行）：指针页护栏（含「本页为指针页」/ `sha256==pointer_sha256` / `bytes==pointer_bytes` 三判据，`--write` rc=4、`--check` 报 GUARD 而非假漂移）、`--from-git <仓目录>@<rev>` 取 `git show` 内容字节算指纹、退出码新增 4 |
| `verify/tests/test_sync_ref_hub.py` | 同步 hub 侧 7 例正反 fixture（含「护栏不误拦全文仓」） |

未对 `sync_ref.py` 做任何顺手改进或格式化，以保持两份 sha256 逐字一致。

## 【四 未做与UNKNOWN】

- 本单只收口 `sync_ref.py` 一份；`--fresh` 跳过开关（`install.sh` 归 520、`gate_liveness.py` 归审计侧）、KI-009、BIDIR/FTDV 复核、T3（iAn）、archive 两条真欠均未动。
- 回传闭环凭据以「`origin/outbox/520` 含本单 + sha256 与仓内逐字相同」两条为准；`INBOX PASS(LOCAL)` 不作已入库依据。
- 进度中枢/资料库云端落库回执未见，不报「已落资料库」。
- `GIT_DIR` 泄漏链与 `87ec7b9` 那记 `git push` 直接出处仍 UNKNOWN，不编。

## 【五 回滚】

回滚点 `rollback/syncunify-20261229-e8c9b0c`（指向 `e8c9b0c`），归档演练命令：

```
$ rm -rf /tmp/_su_drill && mkdir -p /tmp/_su_drill && git archive rollback/syncunify-20261229-e8c9b0c | tar -x -C /tmp/_su_drill
$ sha256sum /tmp/_su_drill/protocol/bin/sync_ref.py
```

## 【六 待拍板】

1. `--fresh` 第一条方案出票：520 改 `install.sh:607-616` 加 `FRESH_SKIP_VERIFY=1`；审计侧自持改 `audit/gate_liveness.py:193` 传该变量与隔离 `HOME`，两处同批生效。
2. hub 侧 docstring 中「hub 侧部署版」措辞按票面 §5 视为历史，后续统一处理，不在本单范围。
3. KI-009、BIDIR/FTDV 复核、T3、archive 两条真欠各按原归属推进。

## 【七 入池经验】

入池条目：0

本轮按票整文件覆盖、不增量修补，未新建入池条目。

## 怎么验

复算 `origin/main` = `1276a65`、核 `sha256sum protocol/bin/sync_ref.py` = `9ced0e654e592182…`（与 hub `33b1dd3` 同）、跑 `python3 verify/tests/test_sync_ref.py`（10/10）与 `test_sync_ref_hub.py`（7/7），核 `landing_gate --proj 520` PASS rc=0，以及 hub `origin/outbox/520` 本单 sha256 与仓内一致。

## 未见 / 下一步

未见审计侧独立复跑回执、云端落库回执；下一步等审计侧按第二条口径核收，并推进 `--fresh` 两张票。
