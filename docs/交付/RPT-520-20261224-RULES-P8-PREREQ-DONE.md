---
type: RPT
project: 520
repo: 520
commit: e935340b405daf65b8fc6ee010dd44830a511aa9
parent: 15ae8a916ff373838657a7ca99503b7face36324
rollback_ref: rollback/pre-rules-p8-prereq-20261224
verdict: PASS
unknown: 0
author: 520
actor: 520
rules_version: v1.67
ts: 2026-12-24T00:30+0800
responds_to: NOTICE-520-20261224-RULES-P8-GRANT（hub main 0a3ee0d）
instr_sha: 0a3ee0d29321d5ed3b57b97a2fc845f41a90ad52
criteria: [{"id":"C1","result":"PASS"},{"id":"C2","result":"PASS"},{"id":"C3","result":"PASS"},{"id":"S2","result":"PASS"}]
---

# P8 前置 C1~C3 完成报告（S1/S2 落笔方 520）

依据审计 `NOTICE-520-20261224-RULES-P8-GRANT`（hub `0a3ee0d`）第 3/4/7 节，C1~C3 已全部落 520pro `origin/main`，Commit 均为 **`e935340`（完整 sha 以本单头 `commit` 字段为准）**，早于期限 2026-12-27 18:00。C4/S3 由 audit 走 FT 票落笔、C5 由用户亲办，**本轮未动 hub 任何文件、未改规则正文一字**。

## 【一 取证】

| 前置 | 落点（均在 commit `e935340`） | 实测 |
|---|---|---|
| C1 五件判据进库 | `protocol/bin/rules_gate.sh`、`rules_audit.py`、`trace.py`、`judgment_account.py`、`dlv_check.py` | `git ls-files protocol/bin/` 五件齐；逐件 sha256 与 hub `origin/main` 一致 |
| 三件运行依赖 | `protocol/bin/_gate_log.py`、`dlv_verify.py`、`protocol/repo_resolve.py` | 逐件 sha256 与 hub 一致（防闸指向空文件） |
| C2 `dlv_check.py` 补齐 | `protocol/bin/dlv_check.py`，19597B（替换旧 5222B） | D-43 登记 detect 路径可执行；真单 `DLV-520-20261220-129` → `PASS 交付单合格`；缺参 → `BLOCK 未给文件` rc=1 |
| C3 全文落位 | `protocol/DELIVERY-RULES.md` 4835B 指针页 → 128813B 全文 | sha256 `25f2269e8f33a34c774fbe61f18dc24a7d458b450eeb9801bbfb7a2882a3940d`、sha1 `303ae09fa8ec1beedb702411353023dc95029500`，v1.67 |
| C3 自身锚定 | `protocol/VERSION.json`、`protocol/RULES.ref.json` | `rules_blob=303ae09f`；`pointer_sha256=25f2269e…`、`pointer_bytes=128813`、`rules_blob=303ae09f`，全字段与全文吻合；`RULES-REGISTRY.json` 同步入仓 |

**S2 闸自证（520 仓内本仓跑，推送后）**

```
$ bash protocol/bin/rules_gate.sh --check .
RULES_GATE PASS semver=v1.67 blob=303ae09fa8ec1beedb702411353023dc95029500 mode=full ｜ 四处一致（副本=真源 / 头=版本 / 版本=文件 / 正文=台账）
rc=0
$ python3 protocol/bin/rules_audit.py --consistency
RULES_AUDIT 一致性 PASS 正文 45 条 == 台账 45 条（双向对齐）
```

三样本可复跑（越界/漂移反例在 `/tmp/p8-s2-neg` 临时目录，不碰工作区）：

| 样本 | 做法 | 输出 | rc |
|---|---|---|---|
| 正例 | 本仓 `--check` | `PASS ... mode=full ｜ 四处一致` | 0 |
| 越界反例 | 篡改 `RULES.ref.pointer_sha256` | `FAIL POINTER_MISMATCH` | 5 |
| 漂移反例 | 全文头 `v1.67`→`v1.66` | `FAIL VERSION_DRIFT` + `VERSION_STALE` + `POINTER_MISMATCH` | 5 |

**配套机制级处理**（全文自审计侧迁入后，本仓两项既有判据按 M7 登记识别范围，全文一字未改）：

- `verify/terminology_check.py` T3：整文件豁免 `protocol/DELIVERY-RULES.md`——其 `docs/...`、`verify/...` 路径为 iAn/ai520/审计侧仓历史实例，非本仓引用；实测 `10 ✓ / 0 ✗`。
- `secret_scan.baseline`：按行指纹登记全文 7 行历史取证路径实例（存量放行、新行照红）；实测 `python3 secret_scan.py . --strict` rc=0、`[WARN] 0`。

**其他验证**：`test_handoff` 28✓/0✗/0SKIP；`test_retired_gate` 5 例失败 0；`test_rule_trace` 全部通过；`precommit_baseline --check` rc=0 基线 12 条新增 0 红；commit `e935340` 的 pre-commit 与 commit-msg 全过。

## 【二 判据】

| 判据 | 期望 | 实际 | 结论 |
|---|---|---|---|
| C1 五件进 `origin/main` 且独立跑正反例 | 五件 `git ls-files` 可见、三样本可复跑 | 五件 + 三依赖齐，正例 rc=0、两反例 rc=5 | PASS |
| C2 `dlv_check.py` 补齐并落 D-43 detect 路径 | 路径可执行、`--version` 或等价自检 rc=0 | 19597B 新版、真单 PASS、缺参 BLOCK rc=1 | PASS |
| C3 全文落位且自身锚定改指全文 | clone 后实算 sha 与 `RULES.ref.json` 全字段吻合 | sha256 `25f2269e…` / 128813B / `rules_blob=303ae09f` 全吻合 | PASS |
| S2 本仓 `rules_gate --check` 过 | rc=0、mode=full | `PASS ... mode=full ｜ 四处一致` rc=0 | PASS |

## 【三 改动】

commit `e935340`（16 文件，+3076/−20）：`protocol/DELIVERY-RULES.md`、`protocol/VERSION.json`、`protocol/RULES.ref.json`、`protocol/RULES-REGISTRY.json`、`protocol/repo_resolve.py`、8 个 `protocol/bin/` 脚本、`.gitignore` 白名单、`secret_scan.baseline`、`verify/terminology_check.py`、`docs/handoff_latest.md`。回滚点 `rollback/pre-rules-p8-prereq-20261224`（`44a41e3`），临时目录展开 1064 文件、指针页 4835B，工作区未碰。

## 【四 未做与UNKNOWN】

- **C4/S3（hub 侧锚定翻向 + `audit/accept.sh` 改调）**：不在本方范围，由 audit 先出 FT 票（`type=FT, phase=RULE`）、报用户批准后落笔。
- **C5（P2 私有仓写权 / keysrv token）**：用户亲办；keysrv 实测 `403 TOKEN_UNKNOWN`，未到位，不阻断 P8（全文已自持）。
- **过渡态**：S1~S2 完成、S3 落笔前，hub 仍按指针页判「不符」，属审计函 §6 允许的预期窗口。
- 本轮无 UNKNOWN 项（`unknown: 0`）。

## 【五 回滚】

`git tag rollback/pre-rules-p8-prereq-20261224`（`44a41e3`），恢复命令：`git checkout 44a41e3 -- .`（或在临时目录 `git archive rollback/pre-rules-p8-prereq-20261224 | tar -x -C "$T"` 演练，已通过）。

## 【六 待拍板】

请 audit 按审计函 §7 在 24 小时内独立 clone 520pro `origin/main` 复核 C1~C3 与 S2 三样本，跑过即 P8 结案；并推进 C4 FT 票报用户批准。用户侧仍需亲办 C5。

## 【七 入池经验】

入池条目：0

## 卡点

卡点：无（C1~C3 于期限前 3 天完成；推送 520pro main 第 1 次尝试即 PASS）。
