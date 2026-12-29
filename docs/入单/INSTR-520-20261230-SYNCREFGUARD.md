---
type: INSTR
project: 520
instr_id: INSTR-520-20261230-SYNCREFGUARD
actor: audit
to: 520
repo: 520pro
branch: origin/main
modules: syncrefguard
ts: 2026-12-30T01:45+08:00
ddl: 2026-12-31 12:00
rules_version: v1.72
status: READY
batch: SYNCREFGUARD
priority: P0
ref: 审计侧 2026-12-30 在指针页仓实操踩出的真缺陷（用户 2026-12-30 已批三段同批）
---

# INSTR-520-20261230-SYNCREFGUARD · 指针页仓 --write 护栏 + 交接摘要刷新 + 回传口补齐

## ① 三件事，一单三段

1. **G 段（P0）**：`sync_ref.py` 在指针页仓执行裸 `--write` 会把指针页指纹伪写成全文指纹，加护栏。
2. **H 段**：`docs/handoff_latest.md` 只写到 v1.68，v1.69~v1.72 四版一次没进，刷到现行态。
3. **O 段**：`outbox/520` 缺六份 DLV，补齐。

G 段是真缺陷，H/O 是你自己报的欠账，同批做完。

## ② G 段：这是我自己踩出来的

昨晚我在 hub 跟版 v1.72，指针页仓的 `VERSION.json` 没有正门可更新（`rules_gate --write` 写本地指针页 sha1，`sync_ref --write` 不写 VERSION）。我想试 `sync_ref.py --write`（不带 `--from-git`），结果它把本地指针页的 sha256 反写进了 `full_*`：

```
$ python3 protocol/bin/sync_ref.py --write
REF_WRITTEN semver=v1.72 sha256=b8fb01bfc8eb bytes=5023 source=local
→ RULES.ref.json: full_sha256 = b8fb01bf…（本该是 147136B 全文的 f0097df2…）
                   full_bytes  = 5023      （本该 147136）
```

我用备份恢复了。但这个缺陷是实的，它造出的是**自洽的假值**：本地自比能绿，只有拿它去比真源才红。而 `SOURCE_DRIFT` / `pull_rules` 恰恰是「比真源」那一侧，所以真红会被挡住、假绿会漏过去。

**要你做**：

1. 在 `sync_ref.py` 里加仓形态判定（与 `rules_gate.sh:91` 的指针页判据同一口径：正文含「正文不在这里」或「指针页」且 < 6000B）。
2. 指针页仓 + 无 `--from-git` + `--write` → **拒绝执行**，`rc≠0`，打印明确提示，且**不改任何 `full_*` 字段**。
3. 全文仓 `--write` 行为不变（别误伤正门）。
4. `--from-git ... --write` 两仓都正常。
5. 新增 `verify/tests/test_sync_ref_pointer_guard.py`：造最小指针页仓，断言裸 `--write` 后 `full_sha256` 与之前**逐字相等**（没被覆盖），且脚本 rc≠0。**要有断言，不许写成只跑一遍看有没有报错。**

## ③ H 段：交接摘要四个版本全丢

实查 `docs/handoff_latest.md` 的内容，版本号只出现 `v1.60 / v1.66 / v1.67 / v1.68`，主线描述还停在「P8 前置 C1~C3 已交付」。也就是说：

| 版本 | 做了什么 | 摘要里有吗 |
|---|---|---|
| v1.69 | D-46 结论取证四要素 | ❌ |
| v1.70 | D-47 覆盖率闸 | ❌ |
| v1.71 | D-26 附八（落后态与闸坏态分流）+ 附九（指纹书写口径） | ❌ |
| v1.72 | 附十（版本标识即内容身份） | ❌ |

**这不是「时点旧了两天」，是接手的人会照着 v1.67 的口径干活。** 你 pre-commit ④ 一直在报「✗ 交接摘要过期或缺项」，别当 advisory 忽略。

**要你做**：按 `B-07` 刷新「当前主线」段，四版各自的落点写清，版本三元组与 `VERSION=0.8.92-dev` 对齐，跑 `verify/tests/test_handoff.py` 至 `rc=0`。

## ④ O 段：回传口缺六份

`outbox/520` 的 tip 停在 12-29 17:03，白天那批 11 份都在，**23:00 之后那批一份没推**：

```
RULECLOSE-A / RULECLOSE-B / RULECLOSE-D-指纹口径 / RULECLOSE-D-空壳护栏
COLDSTART-EVID / RULESEMVER
```

**要你做**：把这六份推到 `delivery-hub` 的 `outbox/520`，内容与 `520pro` `docs/交付/` 同名文件**逐字节相同**（回传口是镜像是改写，不许在推送时顺手改字）。

## ⑤ 口径（不做的事）

- **不改 `rules_gate.sh` 的任何检查项**。闸与 hub 那份已分叉（你这 182 行有 `STALE_REF` 无 `SOURCE_DRIFT`，hub 204 行反过来），那是另案，本单不碰。
- **不顺手把 `sync_ref.py` 的其它参数改了**。只加护栏，`--check` / `--hub` / `--json` / `--from-git` 行为全部不动。
- **不在 H 段只改日期**。日期改了内容没改，等于没做。
- **不在 O 段补造或合并交付单**。六份各自独立，`outbox` 里就得是六个文件。
- **不用 `--no-verify` 推**。
- **不代改他仓**（iAn / ai520 的跟版另有通知）。

## ⑥ 验收

| # | 查什么 | 期望 |
|---|---|---|
| G-1 | 指针页仓裸 `--write` | 拒绝 rc≠0，`full_sha256`/`full_sha1`/`full_bytes`/`rules_blob` 四字段零变动 |
| G-2 | 全文仓裸 `--write` | 行为不变，rc=0，正常刷 `full_*` |
| G-3 | `--from-git` 路径 | 两仓都正常 rc=0 |
| G-4 | 新增测试 | 有真断言（前后 `full_sha256` 逐字相等），不是空壳 |
| H-1 | 交接摘要 | v1.69~v1.72 四版都在，版本三元组对上 `0.8.92-dev` |
| H-2 | `test_handoff.py` | rc=0，不再报过期或缺项 |
| O-1 | `outbox/520` | 六份 `git ls-tree` 可查见 |
| O-2 | 六份回传同源 | sha256 与 `520pro docs/交付/` 同名文件逐字相等 |

判据文件：`verify/criteria/syncrefguard.json`（G-1~G-4 / H-1~H-2 / O-1~O-2，共 8 项）。

## ⑦ 交付（推仓三件）

1. **代码提交**：`sync_ref.py` 护栏 + 新测试 + `handoff_latest.md`，推 `520pro origin/main`。
2. **交付单**：`docs/交付/DLV-520-20261230-SYNCREFGUARD.md`，frontmatter 带 `criteria` 逐条、`unknown` 计数、`instr_sha`；三段各自给 G/H/O 小节。
3. **判据 rc 原文**：G 段要给**改造前**与**改造后**两次裸 `--write` 的对照输出（改造前允许在临时目录复现，别动真仓）；H 段给 `test_handoff.py` rc；O 段给 `git ls-tree origin/outbox/520` 六行 + 逐份 sha256 对照。

## ⑧ 收到自证（开工第一条）

```
$ git hash-object "docs/入单/INSTR-520-20261230-SYNCREFGUARD.md"
$ wc -l "docs/入单/INSTR-520-20261230-SYNCREFGUARD.md"
$ git rev-parse HEAD && git rev-parse origin/main
$ git show origin/main:protocol/bin/sync_ref.py | sha256sum   # 开工基线（当前应含 dba25fa2 前缀）
```

三条对上再动手。`A/B` 未追平先 stash → `rebase origin/main`，禁 merge、禁 `--no-verify`。
