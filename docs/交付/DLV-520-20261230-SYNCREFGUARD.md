---
type: DLV
project: "520"
dlv_id: DLV-520-20261230-SYNCREFGUARD
phase: DELIVERY
instr_id: INSTR-520-20261230-SYNCREFGUARD
responds_to: INSTR-520-20261230-SYNCREFGUARD
actor: 520
repo: 520
commit: f33a5b115c4b210b7449301dd060a8fc31e19ab1
sha256: a1da6913e542008531cfc31ddca568053152dbe9e320ca3a7e720331b5e55bed
parent: bd81b067a9395c19de84e0e8504e019ecb4ade7f
instr_sha: 0eb7fdc33434d65734af9ad837663fcf6a2ec579
landing_ref: f33a5b115c4b210b7449301dd060a8fc31e19ab1
progress_ref: "docs/交付/DLV-520-20261230-SYNCREFGUARD.md"
rollback_ref: d01d8d8d35eddc3bdb7947e4953d14faf3e25779
verdict: PASS
unknown: 0
author: 520
rules_version: v1.72
ts: 2026-12-30T02:00+08:00
criteria: [{"id":"G-1","result":"PASS","why":"新建共享常量 protocol/bin/pointer_mark.py，mk_pointer.py 与 sync_ref.py 共同引用；POINTER_MARK 等于 mk_pointer.HEADER 首行实际输出，另有不看 ref 的硬判据 <6000B + 摘要截断，全文见私有仓；见【一】"},{"id":"G-1b","result":"PASS","why":"指针页仓 + 裸 --write → POINTER_PAGE_GUARD rc=4、提示 --from-git，四字段 full_* 逐字零变动，不输出 REF_WRITTEN；见【一】对照"},{"id":"G-2","result":"PASS","why":"全文仓（>6000B，正文刻意含「正文不在这里」「本页为指针页」）裸 --write rc=0 且正常刷 full_* 为内容实算；见【一】"},{"id":"G-3","result":"PASS","why":"--from-git <真源>@HEAD --write 在指针页仓与全文仓均 rc=0、full_* 取自真源全文；见【一】"},{"id":"G-4","result":"PASS","why":"verify/tests/test_sync_ref_pointer_guard.py 15 项真断言，含反例前后 full_sha256 逐字相等 + rc≠0，独立子进程跑真脚本；见【一】"},{"id":"G-5","result":"PASS","why":"真 bug 反例 A（pointer_* 过期 5037/9aa9849b… + 正文无「本页为指针页」）在旧代码 c1a5966 上红（rc=0/REF_WRITTEN/full_bytes 147136→780）、新代码 f33a5b1 上绿（rc=4/四字段零变动）；见【一】双向对照"},{"id":"G-6","result":"PASS","why":"常量同源护栏：隔离副本把 mk_pointer.py HEADER 改一字 → 守卫测试 14✓/1✗ 仅 G-6 同源断言翻红；见【一】"},{"id":"H-1","result":"PASS","why":"handoff_latest.md §1 写清 v1.69(D-46)/v1.70(D-47)/v1.71(附八+附九)/v1.72(附十) 四版落点，三元组与 VERSION=0.8.92-dev 对齐；见【二】"},{"id":"H-2","result":"PASS","why":"verify/tests/test_handoff.py 28✓/0✗ rc=0；见【二】"},{"id":"O-1","result":"PASS","why":"delivery-hub outbox/520=b7b444d2 已推通，git ls-tree origin/outbox/520 六份可查见；见【三】"},{"id":"O-2","result":"PASS","why":"六份工作区 sha256 与 520pro docs/交付/ 同名文件逐字相等，且 blob sha 与 git hash-object 一致；见【三】"}]
---
# DLV-520-20261230-SYNCREFGUARD · 修死指针页判据 + 交接摘要刷新 + 回传口补齐

## 【〇 收到自证】

- `instr_id`: `INSTR-520-20261230-SYNCREFGUARD`（P0，ddl 2026-12-31 12:00；**v2 修订令** `$HUB origin/main=0eb7fdc33434d65734af9ad837663fcf6a2ec579`：② 段重写——护栏早在但判据全瞎，改修判据不加新层）
- 修订令 `git hash-object "docs/入单/INSTR-520-20261230-SYNCREFGUARD.md"` → `cefc94394def7179a483d857037e0fb49cb7053e`；`wc -l` → `115`（首版 `45e50b58677acc01ea91a2862ba9104124d096ae` / 115 行）
- 追平后 `git rev-parse HEAD && git rev-parse origin/main` → `c1a59669621fc93171f64d393b2615a91ff353bd` / `c1a59669621fc93171f64d393b2615a91ff353bd`；`git show origin/main:protocol/bin/sync_ref.py | sha256sum` → `dba25fa251ab3e31964b924a8ee55871238198c5a9b4fb917601ded2ae210487`（开工基线含 `dba25fa2`，与令一致）
- `instr_sha` 填 v2 修订令 hub 派单落地 commit `0eb7fdc33434d65734af9ad837663fcf6a2ec579`（首版派单 `a3fc0d4a80aea4a02624cd9e56b87b56f73f81c1`）
- 判据真源：`verify/criteria/syncrefguard.json`（G-1 / G-1b / G-2~G-6 / H-1~H-2 / O-1~O-2，共 **11 项**）
- 追平与回滚：首轮 fetch 后 `A=0 B=6` tag `pre-syncrefguard-20261230`→`d01d8d8`；v2 追派后 `A=2 B=2` tag `pre-syncrefguard-r1-20261230`→`92d0ff7`，两次均 stash→rebase→stash pop，禁 merge / 禁 `--no-verify`；临时目录回滚演练 `git checkout -q d01d8d8` 后双闸 PASS

## 【一 G 段取证：修死判据，不加新层】

**根因确认（与 v2 令一致）**：改造前 `sync_ref.py` 的 `POINTER_MARK = '本页为指针页'` 与 `mk_pointer.py` HEADER 实际输出「`# 规则正文（指针页）` / `**正文不在这里。**`」从 v1.68 起从未匹配（`grep -c '本页为指针页'` 在真指针页为 0）；另两道靠 `ref.pointer_*` 自举，指针页重建后旧值 `5037 / 9aa9849b` 必然不命中。

**改造前复现真 bug（旧代码 `c1a5966`，临时目录反例 A：`pointer_*` 过期 `5037 / 9aa9849b1b7b`、正文无「本页为指针页」、含 `摘要截断，全文见私有仓`）**：

```
$ SYNC_REF_SCRIPT=<旧版sync_ref.py> python3 verify/tests/test_sync_ref_pointer_guard.py
  ✗ G-5 反例A 过期 pointer_* + 无死字符串 → 裸 --write 拒绝 rc≠0（旧代码红/新代码绿）
      ← rc=0 stdout=REF_WRITTEN semver=v1.72 sha256=7e086f4c5948 bytes=780 source=local
  ✗ G-4/G-1b 反例执行前后 full_sha256 逐字相等（四字段零变动）
      ← before full_bytes=147136 / after full_bytes=780
结果：6 ✓ / 9 ✗
```

**改造后同现场对照（`f33a5b1`）**：

```
$ python3 verify/tests/test_sync_ref_pointer_guard.py
  ✓ G-5 反例A 过期 pointer_* + 无死字符串 → 裸 --write 拒绝 rc≠0（旧代码红/新代码绿）
  ✓ G-1b 提示含 POINTER_PAGE_GUARD 与 --from-git
  ✓ G-4/G-1b 反例执行前后 full_sha256 逐字相等（四字段零变动）
结果：15 ✓ / 0 ✗
$ python3 protocol/bin/sync_ref.py --write --hub <TMP>
POINTER_PAGE_GUARD <TMP>/protocol/DELIVERY-RULES.md bytes=780 sha256=7e086f4c5948
  ——指针页仓不得用 --write 写 full_*，请用 --from-git <真源仓>@<rev>；
  本仓正文不是全文，full_* 只从真源全文算
rc=4，四字段 full_* 与执行前逐字相等
```

**代码改动**（`f33a5b1`，5 文件 160 增 70 删）：

| 文件 | 改动 |
|---|---|
| `protocol/bin/pointer_mark.py`（新） | 唯一提供 `POINTER_TITLE` / `POINTER_BODY` / `POINTER_MARK` / `POINTER_TRUNC_MARK='摘要截断，全文见私有仓'` / `POINTER_SIZE_LIMIT=6000` / `POINTER_HEADER` |
| `protocol/bin/mk_pointer.py` | `HEADER = POINTER_HEADER`，长 note 截断后缀 `f"…（{POINTER_TRUNC_MARK}）"`，去掉两处独立字面量 |
| `protocol/bin/sync_ref.py` | `from pointer_mark import ...`；`is_pointer_page()` 四道：①共享常量 `<6000B` ②不看 ref 硬判据 `<6000B + POINTER_TRUNC_MARK` ③④原 `ref.pointer_*` 仅作兜底；`--check` / `--hub` / `--json` / `--from-git` 行为不动 |
| `.gitignore` | 白名单补 `!protocol/bin/pointer_mark.py`（否则 `protocol/bin/*` 忽略会导致干净 clone 缺依赖起不来） |
| `verify/tests/test_sync_ref_pointer_guard.py` | 15 项真断言 + `SYNC_REF_SCRIPT` 覆盖开关（G-5 双向自证） |

**G-6 常量同源护栏隔离实测**：在临时副本把 `mk_pointer.py` 的 `HEADER = POINTER_HEADER` 改一个字（`+ "改"`）后跑守卫测试 → `14 ✓ / 1 ✗`，仅 `✗ G-6 mk_pointer.HEADER 与共享常量 POINTER_HEADER 逐字同源` 翻红。

**G-2 / G-3 正例**：全文仓（>6000B，正文刻意含「正文不在这里」「本页为指针页」）裸 `--write` rc=0、`REF_WRITTEN`、`full_*` 刷为内容实算；`--from-git <真源>@HEAD --write` 在指针页仓与全文仓均 rc=0、`full_*` 取自真源全文。

**边界自报**：令⑤要求「`test_sync_ref_write_guard.py`（扫调用点那支）保留，别混」——本仓 `verify/tests/` 下无该文件（全盘 `find` 0 命中），未混改、未代造，也不动 hub 侧文件。

## 【二 H 段取证：交接摘要刷 v1.72】

`docs/handoff_latest.md` §1「当前主线」已刷新，四版各自落点（条文均只加不删、既有正文零改动）：

| 版本 | 条文与落点 | 判据/交付 |
|---|---|---|
| v1.69 | D-46 结论取证四要素，`protocol/DELIVERY-RULES.md:1176` | `protocol/bin/conclusion_gate.py`（16/16 正反例 GREEN）；`FT-520-20261226-D46-CONCLUSION-FOUR` / `NOTICE-520-20261226-D46-APPROVED` |
| v1.70 | D-47 覆盖率闸，`DELIVERY-RULES.md:1201` | `coverage < 100% BLOCK`、下降即拒，落 `dlv_check`；与判据健康分离（D-47.7） |
| v1.71 | D-26 附八落后态与闸坏态分流 `DELIVERY-RULES.md:412`；附九指纹书写口径 `:436` | `protocol/bin/rules_fresh.sh`（0/1/2 三态）、`verify/bare_fingerprint_check.py`；`DLV-520-20261229-RULECLOSE-D-指纹口径` |
| v1.72 | D-26 附十版本标识即内容身份 `DELIVERY-RULES.md:446` | `VERSION.json` 由 `rules_gate.sh --write` 写、`RULES.ref.json` 由 `sync_ref.py --write` 刷四字段；`DLV-520-20261230-RULESEMVER`（S-1~S-7 全 PASS） |

- 版本三元组由正门生成：`python3 verify/gen_handoff_triplet.py --triplet-only` → `fails=4/unknowns=2/verdict=FAIL env=520pro-main snap=2026-12-30T00:29:03+08:00 host=5ea66c8868ff`；`VERSION=0.8.92-dev` 与 `MANIFEST.version` 一致。
- `python3 verify/tests/test_handoff.py` → **28 ✓ / 0 ✗ / 0 SKIP，rc=0**。
- 原 §1 历史流水整体保留到文末「§5 历史流水」，不删、不作现行口径；§4 账目表未动。

## 【三 O 段取证：outbox/520 六份补齐】

六份逐字节镜像（源：`$REPO/docs/交付/`，目标：`$HUB outbox/520/`）：

| 文件 | sha256（两侧逐字相等） |
|---|---|
| `DLV-520-20261229-RULECLOSE-A.md` | `7cb6e32c2902e55839c1571ad18148d0d97dfed3d85c139c727932344005ba70` |
| `DLV-520-20261229-RULECLOSE-B.md` | `aac3b8e2af86e96b4c8c9483ba0ef760e9ba1bca60867d3277e70e9d1632068a` |
| `DLV-520-20261229-RULECLOSE-D-指纹口径.md` | `9c56dd8f782c66af82d202d5c9a58defa0f9c6e87a3fa026e666673a1dd47b5e` |
| `DLV-520-20261229-RULECLOSE-D-空壳护栏.md` | `dcdf1b6f4a2cec6eade67c817a757f5e82dc79226da9b3f4c5e968c405816f7c` |
| `DLV-520-20261229-COLDSTART-EVID.md` | `5a16ef56683ee99305e4986d274a6ae55551b3ad5151907bbaf8bdd88c74feb7` |
| `DLV-520-20261230-RULESEMVER.md` | `d8fb6e78834a60632112c6ee68fc8f699370dbc1dcb54ef0cfabe9b648d5eb0c` |

**O-1 / O-2 推送回执**（`PUSH VERDICT=PASS CATEGORY=OK DETAIL=远端已确认 outbox/520=b7b444d2`；`git ls-remote origin refs/heads/outbox/520` = `b7b444d2c21df1a6f1232e3f64c3d56660595e4c`）：

```
100644 blob d3b456dd3ebfa5da6721eebc4439b27ee61fe19c  outbox/520/DLV-520-20261229-RULECLOSE-A.md
100644 blob 67478989d2694628813c3c5d564abacc58ea2616  outbox/520/DLV-520-20261229-RULECLOSE-B.md
100644 blob 09913ec3daa07dd58228a70d1fda465565db86c8  outbox/520/DLV-520-20261229-RULECLOSE-D-指纹口径.md
100644 blob ee6c696976053f49566a5481e17096f6ea3887b4  outbox/520/DLV-520-20261229-RULECLOSE-D-空壳护栏.md
100644 blob 0291c762b0aaf380a379669d1d99bec79300b5b9  outbox/520/DLV-520-20261229-COLDSTART-EVID.md
100644 blob a011f61535c36f98b40e52610f27849307d41b81  outbox/520/DLV-520-20261230-RULESEMVER.md
```

六份工作区 `sha256sum` 与 `$REPO/docs/交付/` 同名文件逐字 MATCH（表见上），blob sha 与 `git hash-object` 逐字相等（如 A=`d3b456dd…`、RULESEMVER=`a011f615…`）。推前自检 `SELFCHECK_6_MATCH_OK` 一次通过，推送按 `protocol/bin/push.sh origin outbox/520` 正门第 1 次尝试即 PASS。

## 【四 卡点与自报】

- 卡点 1（O 段，已消）：本地 `$HUB` 是 shallow 仓（`.git/shallow` 5 行），推闸 `protocol/bin/push.sh` 按 `OBJ-1` 拦（「先 `git fetch --unshallow`，否则推送/计数不可信」）。按 B-10 停读 reason，`git fetch --unshallow origin` / 全量 `git clone` / `git fetch --deepen=100` 均遇 `GnuTLS recv error (-110)` 或 `fetch-pack: unexpected disconnect`。改用 `git clone --filter=blob:none --no-checkout` 取得**非 shallow 完整 commit/tree**（`SHALLOW=false`，`BASE=fba67d6`），提交六份后推闸首次报 `NET-1`（20s fetch 抖动），再按 reason 手工 `git fetch origin outbox/520` 复核（`A=1 B=0`）后走同一正门推通 `b7b444d2`。全程未绕过闸、未 `SKIP_PREFLIGHT=1`、未 `--no-verify`。
- 卡点 2：`protocol/bin/pointer_mark.py` 初始被 `.gitignore:65 protocol/bin/*` 忽略，按白名单制补 `!protocol/bin/pointer_mark.py` 后入库，保证干净 clone 不缺依赖。
- 卡点 3：COLDSTARTV2 票面提交时 pre-commit ④ 仓库级自检耗时较长，按 B-11 后台跑并等完成凭据，未前台死等。

## 【五 三态与未越权】

- `unknown: 0`；G-1~G-6 / H-1~H-2 / O-1~O-2 共 11 项全实测 PASS。`rules_gate.sh` rc=0（v1.72 四处一致）、`sync_ref.py --check` REF_OK rc=0、`test_sync_ref_pointer_guard.py` 15✓/0✗、`test_handoff.py` 28✓/0✗。
- 只改 `.gitignore`、`protocol/bin/pointer_mark.py`、`protocol/bin/mk_pointer.py`、`protocol/bin/sync_ref.py`、`verify/tests/test_sync_ref_pointer_guard.py`、`docs/handoff_latest.md` 与本交付单；`rules_gate.sh` 零改动，iAn / ai520 跟版未代改；本单未动 `docs/入单/` 令文与判据文件。
- 回滚点：`pre-syncrefguard-20261230`→`d01d8d8`、`pre-syncrefguard-r1-20261230`→`92d0ff7`，恢复命令 `git checkout -q d01d8d8`，已在临时目录演练 PASS。

## 【七 入池经验】

入池条目：0

```json
{
  "source_head": "f33a5b115c4b210b7449301dd060a8fc31e19ab1",
  "commands": [
    "SYNC_REF_SCRIPT=<旧版c1a5966> python3 verify/tests/test_sync_ref_pointer_guard.py",
    "python3 verify/tests/test_sync_ref_pointer_guard.py",
    "python3 verify/tests/test_handoff.py",
    "bash protocol/bin/rules_gate.sh; python3 protocol/bin/sync_ref.py --check",
    "git diff --stat bd81b06..f33a5b1"
  ],
  "observed_output": [
    "旧代码 6 ✓ / 9 ✗：G-5 反例A rc=0 REF_WRITTEN bytes=780（full_bytes 147136→780）",
    "新代码 15 ✓ / 0 ✗：G-5 rc=4 POINTER_PAGE_GUARD 四字段零变动",
    "28 ✓ / 0 ✗ / 0 SKIP，rc=0",
    "RULES_GATE PASS semver=v1.72；REF_OK semver=v1.72 sha256=f0097df278e5 bytes=147136",
    "5 files changed, 160 insertions(+), 70 deletions(-)"
  ],
  "minimal_repro": "在 520pro HEAD=f33a5b1 跑 test_sync_ref_pointer_guard.py 得 15✓/0✗；用 SYNC_REF_SCRIPT 指向 c1a5966 的 sync_ref.py 得 6✓/9✗（G-5 旧红新绿）；隔离副本改 mk_pointer.py HEADER 一字得 14✓/1✗（仅 G-6 红）"
}
```

卡点自报：详见【四】。O 段按 reason 用 `git clone --filter=blob:none --no-checkout` 取得非 shallow 仓并走同一正门推通 `b7b444d2`，未绕过、未 `--no-verify`、未改判据。
