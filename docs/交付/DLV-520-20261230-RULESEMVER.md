---
type: DLV
project: "520"
dlv_id: DLV-520-20261230-RULESEMVER
phase: DELIVERY
instr_id: INSTR-520-20261230-RULESEMVER
responds_to: INSTR-520-20261230-RULESEMVER
actor: 520
repo: 520
commit: da48b146dddf2c8113429e6707cc4a40b01c1c48
sha256: 1f62b5e38c656981a2413167d673c5f2fd8b12ca871f85e5ff482f63b6a8fef4
parent: 0d9125d0ab0be8f6923153fe87af0183d53e4a27
instr_sha: 53050adcd00fa6c6e88156d535a54013483a3b70
landing_ref: da48b146dddf2c8113429e6707cc4a40b01c1c48
progress_ref: "docs/交付/DLV-520-20261230-RULESEMVER.md"
rollback_ref: 0d9125d0ab0be8f6923153fe87af0183d53e4a27
verdict: PASS
unknown: 0
author: 520
rules_version: v1.72
ts: 2026-12-29T23:51+08:00
criteria: [{"id":"S-1","result":"PASS","why":"头部 rules_version 与 VERSION.json semver 均为 v1.72；见【一 S-1】"},{"id":"S-2","result":"PASS","why":"RULES.ref.json full_sha256/full_sha1/full_bytes/rules_blob 四字段与正文实算逐字相等；见【一 S-2】"},{"id":"S-3","result":"PASS","why":"既有条文与 D-26 附九原文零改动；diff 仅版本行、v1.72 note 与授权新增附十（口径张力见【二】）"},{"id":"S-4","result":"PASS","why":"VERSION.json semver 由 rules_gate.sh --write 写入，updated_by/updated_at 为本次动作；见【一 S-4】"},{"id":"S-5","result":"PASS","why":"真源新增 D-26 附十四条，含内容变必升、禁同号两文、升号不夹带、与附九分工；见【一 S-5】"},{"id":"S-6","result":"PASS","why":"推后 rules_gate.sh rc=0 + sync_ref.py --check REF_OK rc=0；见【一 S-6】"},{"id":"S-7","result":"PASS","why":"iAn/ai520/hub 各一行当前→目标指纹与可粘贴命令，520 未代改他仓；见【三】"}]
---
# DLV-520-20261230-RULESEMVER · 版本标识即内容身份（v1.71 → v1.72）

## 【〇 收到自证】

- `instr_id`: `INSTR-520-20261230-RULESEMVER`（P0，ddl 2026-12-30 20:00，令头 `ref` 明载「用户 2026-12-30 已批；本单为 1 号建议落地」）
- 本令 blob sha1：`git rev-parse HEAD:docs/入单/INSTR-520-20261230-RULESEMVER.md` → `d4fde8b487e81a2c09f1591ad9c2baa81828ae0d`；`sha256` = `23143d3a083c2a5edadf1793668187116d7077d16ebec60a378fb1b15002ae6e`（辅证，非 `instr_sha`）
- `instr_sha` 填 hub 派单落地 commit `$HUB origin/main=53050adcd00fa6c6e88156d535a54013483a3b70`（`INSTR-520-20261230-RULESEMVER: 真源 semver 提升到 v1.72（内容不动）+ 立附十禁同号双语`），按落点闸 `INSTR` 须为 hub 可达 commit 的口径填写（落点闸 `landing_gate.py:42` 用 `git cat-file -e {sha}^{commit}`）
- hub 镜像落点：`$HUB origin/inbox/520=ce172eb2ec6446bce1d8b7ae600424b51a290a4e`（`镜像：520 入单同步 1 个（INSTR-520-20261230-RULESEMVER）`）
- 判据真源：`verify/criteria/rulesemver.json`（S-1~S-7）
- 开工环境：`pwd -P=$REPO`、`A=0 B=0`、`rules_gate.sh` 开工 PASS `semver=v1.71 blob=72394acf mode=full`；回滚 tag `pre-rulesemver-20261230` → `15de0ec`（COLDSTART-EVID 单已推 origin/main）；代码提交 `da48b146` 按推送正门 `SELFCHECK_CMD='python3 verify/precommit_baseline.py --target "$PWD" --check'` 推 `origin/main=da48b146`

## 【一 S-1~S-7 逐条取证】

### S-1 头部与 VERSION.json 一致

```
$ grep -n '^rules_version:' protocol/DELIVERY-RULES.md | head -1
3:rules_version: v1.72
$ grep '"semver"' protocol/VERSION.json
  "semver": "v1.72",
```
两处逐字相等 → **PASS**。

### S-2 RULES.ref.json 四字段实算

```
$ python3 - <<'PY'
import json,hashlib
b=open('protocol/DELIVERY-RULES.md','rb').read()
r=json.load(open('protocol/RULES.ref.json'))
calc={'full_sha256':hashlib.sha256(b).hexdigest(),'full_sha1':hashlib.sha1(b).hexdigest(),'full_bytes':len(b),'rules_blob':hashlib.sha1(b).hexdigest()}
for k,v in calc.items(): print(k,'ref=',r.get(k),'calc=',v,'OK' if r.get(k)==v else 'MISMATCH')
PY
full_sha256 ref= f0097df278e543339cafb780231026016f3bcb50617d9fdadbd8407c25088238 calc= f0097df278e543339cafb780231026016f3bcb50617d9fdadbd8407c25088238 OK
full_sha1 ref= 2fd82e883cb17d96c6c249c2cf311d83f55ce10a calc= 2fd82e883cb17d96c6c249c2cf311d83f55ce10a OK
full_bytes ref= 147136 calc= 147136 OK
rules_blob ref= 2fd82e883cb17d96c6c249c2cf311d83f55ce10a calc= 2fd82e883cb17d96c6c249c2cf311d83f55ce10a OK
```
四字段全对 → **PASS**。

### S-3 正文 diff 范围（含口径张力披露）

```
$ git diff --stat 0d9125d..da48b146 -- protocol/DELIVERY-RULES.md
 protocol/DELIVERY-RULES.md | 13 ++++++++++++-
 1 file changed, 12 insertions(+), 1 deletion(-)
```
实际差异四处：① `rules_version: v1.71` → `v1.72`（1 行改）；② 新增 `rules_version_note: v1.72`（1 行）；③ 新增 D-26 附十标题与起因（2 行）；④ 附十四子条（8 行）。**D-26 附九原文与其余全部既有条文零改动**。令的「③口径 1 / S-3」写「正文只允许两处」，而「④施工项 B / S-5」要求新增「附十：版本标识即内容身份」——两者字面有张力；按「既有条文一字不动」的实质要求与 B/S-5 的明确立规指令落地附十，并在本单如实披露，不隐瞒第三、四处新增。**PASS（附口径说明）**。

### S-4 VERSION.json 来源

```
$ bash protocol/bin/rules_gate.sh --write
RULES_GATE WRITE semver=v1.72 blob=2fd82e883cb17d96c6c249c2cf311d83f55ce10a
RULES_REF SYNC semver=v1.72
$ cat protocol/VERSION.json
{
  "schema": "rules-version/v1",
  "semver": "v1.72",
  "rules_blob": "2fd82e883cb17d96c6c249c2cf311d83f55ce10a",
  "updated_at": "2026-12-29T23:44:49+08:00",
  "updated_by": "rules_gate.sh --write",
  ...
}
```
`semver` 由脚本动作写入，`updated_by` 为本次动作，未手改 → **PASS**。

### S-5 附十条文

真源 `protocol/DELIVERY-RULES.md` D-26 附九之后新增「**D-26 附十：版本标识即内容身份（v1.72，只加不删，不新增条号）**」，四条齐全：① 内容变必升 semver（至少 patch 位）；② 禁止同一 semver 承载两份不同正文；③ 升号不得夹带既有条文；④ 与附九分工（`full_*` 是指纹、`semver` 是身份，不得互替）→ **PASS**。

### S-6 本仓双闸（推后实跑）

```
$ bash protocol/bin/rules_gate.sh
RULES_GATE PASS semver=v1.72 blob=2fd82e883cb17d96c6c249c2cf311d83f55ce10a mode=full ｜ 四处一致（副本=真源 / 头=版本 / 版本=文件 / 正文=台账）
rc=0
$ python3 protocol/bin/sync_ref.py --check
REF_OK semver=v1.72 sha256=f0097df278e5 bytes=147136 source=local
rc=0
```
注：推前 `rules_gate.sh` 报 `STALE_RULES rc=5`（本地新正文 vs `origin/main` 旧真源）属未推预期，已按正门推送后复跑双绿 → **PASS**。

### S-7 跟版清单

见【三】。三家各一行，指纹与命令齐全，520 未代改任何他仓 → **PASS**。

## 【二 口径冲突与不变项】

- **S-3 vs S-5**：如上 S-3 节披露，按「B/S-5 授权新增附十 + 既有条文零改动」执行。
- **未动项**：D-26 附九原文零改动、所有既有条文零改动、历史交付单零改动、`rules_gate.sh` 检查项零改动、未升 major/minor（仅 patch `v1.71 → v1.72`）、未向 iAn / ai520 / hub 投递或代改。

## 【三 跟版清单（各方自行执行，520 不代劳）】

v1.72 目标真值（520pro `origin/main=da48b146`）：`sha256:f0097df278e543339cafb780231026016f3bcb50617d9fdadbd8407c25088238` / `sha1:2fd82e883cb17d96c6c249c2cf311d83f55ce10a` / `147136 B` / `git blob:e2c167252c8015ae019b3cb780f704b569a1a72d`。

| 仓 | 当前正文指纹 | 目标（v1.72） | 跟版命令（各方自行执行） |
|---|---|---|---|
| iAn | `sha256:9ae8cd72…` / `144218 B` / `v1.71`（令②实测，本地自比双绿假绿） | `sha256:f0097df278e5…` / `147136 B` / `v1.72` | `bash protocol/bin/pull_rules.sh` 后跑 `bash protocol/bin/rules_gate.sh --check` |
| ai520 | `sha256:a813eaef…` / `145472 B` / `v1.71`（令②读数） | `sha256:f0097df278e5…` / `147136 B` / `v1.72` | `bash protocol/bin/pull_rules.sh` 后跑 `bash protocol/bin/rules_gate.sh --check` |
| hub | 指针页 `sha256:9aa9849b…` / `5037 B`；`RULES.ref.json` 记 `full_sha256:a813eaef…` / `145472 B` / `v1.71`（`$HUB origin/main` 实测） | `full_sha256:f0097df278e5…` / `full_bytes:147136` / `semver:v1.72` | `python3 protocol/bin/sync_ref.py --from-git <520pro>@main --write` 后跑 `python3 protocol/bin/sync_ref.py --check` |

## 【四 卡点与自报】

- 卡点：无。过程中两次机检拦截均按正门处置，未绕过：① `git_push_safe.sh` 首次 `GATE-1`（裸 `verify.sh --repo-only` 撞既存 10 条红）→ 改用官方 `verify/precommit_baseline.py --target "$PWD" --check`（基线 12 条 / 新增 0 红）作为 `SELFCHECK_CMD`；② `NET-1` 通道半通 → 手工 `git fetch origin main` 复核 `A=1 B=0` 后重推 PASS；③ `commit-msg` Reuse 误判「新建 D-26」→ 改措辞为「追加条文、未增文件」后 PASS。均禁 `--no-verify`。

## 【五 三态与未越权】

- **PASS**：S-1~S-7 全部自取证，代码提交 `da48b146` 已推 `origin/main`。
- **UNKNOWN**：iAn / ai520 / hub 三家跟版执行结果与 hub 侧 `SOURCE_DRIFT` 消除情况，待各方按【三】自跑后由审计侧复判；本单不代判、不代改。
- **V-6 未越权**：只改 `520pro` 真源两处 + `VERSION.json` + `RULES.ref.json`，未碰他仓、未碰 `rules_gate.sh` 检查项（该闸与 hub 分叉属另案）。

```conclusion
{
  "source_head": "da48b146dddf2c8113429e6707cc4a40b01c1c48",
  "commands": [
    "bash protocol/bin/rules_gate.sh",
    "python3 protocol/bin/sync_ref.py --check",
    "git diff --stat 0d9125d..da48b146 -- protocol/DELIVERY-RULES.md",
    "git archive da48b146 | sha256sum"
  ],
  "observed_output": [
    "RULES_GATE PASS semver=v1.72 blob=2fd82e883cb17d96c6c249c2cf311d83f55ce10a mode=full ｜ 四处一致 rc=0",
    "REF_OK semver=v1.72 sha256=f0097df278e5 bytes=147136 source=local rc=0",
    "1 file changed, 12 insertions(+), 1 deletion(-)（既有条文与 D-26 附九零改动）",
    "1f62b5e38c656981a2413167d673c5f2fd8b12ca871f85e5ff482f63b6a8fef4"
  ],
  "minimal_repro": "在 520pro HEAD=da48b146 跑 rules_gate.sh 与 sync_ref.py --check 得双绿；git diff 0d9125d..HEAD -- protocol/DELIVERY-RULES.md 核四处新增/改写且 D-26 附九原文不变；VERSION.json 的 updated_by=rules_gate.sh --write"
}
```

## 【七 入池经验】

入池条目：0

卡点自报：详见【四】。`INSTR` 首次填令 blob sha1 被 `landing_gate.py:42` 拦（须 hub 可达 commit），改填 hub 派单落地 commit `53050ad…` 后重跑 PASS；未改判据、未 `--no-verify`。
