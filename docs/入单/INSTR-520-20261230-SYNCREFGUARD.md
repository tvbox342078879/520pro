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

## ② G 段：护栏早就写着，但它是瞎的

昨晚我在 hub 跟版 v1.72，指针页仓的 `VERSION.json` 没有正门可更新，我想试 `sync_ref.py --write`（不带 `--from-git`），结果它把本地指针页的 sha256 反写进了 `full_*`：

```
$ python3 protocol/bin/sync_ref.py --write
REF_WRITTEN semver=v1.72 sha256=b8fb01bfc8eb bytes=5023 source=local
→ full_sha256 = b8fb01bf…（本该是 147136B 全文的 f0097df2…）
  full_bytes  = 5023      （本该 147136）
```

**你先别急着加新护栏——`sync_ref.py` 里本来就有护栏。** `is_pointer_page()` 三道判据、`POINTER_PAGE_GUARD` 退出码 4，全都在。问题是三道全瞎子：

**第一道是死字符串。** 生成器和你找的词不是同一句：

```
mk_pointer.py:28   HEADER = """# 规则正文（指针页）
mk_pointer.py:30   **正文不在这里。** 这是指针页：只列条号与标题，不含任何判据文字。
sync_ref.py:44     POINTER_MARK = '本页为指针页'
$ grep -c '本页为指针页' protocol/DELIVERY-RULES.md   → 0
```

`mk_pointer.py` 生成的字和你找的字**从 v1.68 起就没对上过**。这道判据永远返回 False。

**第二、三道是自举。** 它们拿 `ref` 自己记的 `pointer_*` 来判「当前是不是指针页」：

```python
if actual['full_sha256'] == ref['pointer_sha256']: return True
if actual['full_bytes']  == ref['pointer_bytes']:  return True
```

昨晚我重建指针页后，`ref` 里还是旧值（`5037` / `9aa9849b`），实际已变 `5023` / `b8fb01bf`，**两个旧值都不命中**。加上第一道死活，三道全漏，护栏等于没有。

**这比「没护栏」更坏**：它只在「`ref` 里的 `pointer_*` 恰好等于当前文件」时有效——自我证明。指针页每重建一次，护栏瞎一次。

我核过 520pro 那份和 hub 那份：`diff` 只有 docstring 第一行不同（4 行 diff），**代码完全相同，缺陷一模一样**。

**要你做**：

1. **让标记与生成器同源**：把 `POINTER_MARK` 改成 `mk_pointer.py` 实际输出的那句（`# 规则正文（指针页）` 或 `**正文不在这里。**`），并且**把这句话提成一个共享常量**——`mk_pointer.py` 与 `sync_ref.py` 从同一处引用，改生成器文字就自动跟着变，不许两边各写一份。
2. **加一条不依赖 `ref` 的硬判据**：正文 < 6000B **且** 含 `摘要截断，全文见私有仓`（实测出现 6 处）→ 直接定性指针页。这条单独就能站住，不看 `ref`。
3. **保留原三道作兜底**，但不作唯一依据。
4. 指针页仓 + 无 `--from-git` + `--write` → 拒绝，`rc≠0`，**不改任何 `full_*` 字段**；全文仓 `--write` 行为不变；`--from-git` 两仓都正常。
5. 新增 `verify/tests/test_sync_ref_pointer_guard.py`，两个反例都要：
   - **反例 A（复现真 bug）**：造一个指针页，`ref` 里的 `pointer_*` 故意写成**过期值**（`5037` / `9aa9849b`），正文里**不放** `本页为指针页` 这句话 → 裸 `--write` 必须被拒、rc≠0、`full_sha256` 前后逐字相等。**这个反例在旧代码上必须红，在新代码上必须绿。**
   - **反例 B（常量同源）**：把 `mk_pointer.py` 的 HEADER 改一个字 → 守卫测试必须红。
6. `test_sync_ref_write_guard.py`（扫调用点那支）保留，它是另一层，别混。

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
| G-1 | 指针页判定 | `POINTER_MARK` 与 `mk_pointer.py` 实际输出同源（共享常量，非各写一份）；另有不看 `ref` 的硬判据（<6000B + `摘要截断，全文见私有仓`） |
| G-1b | 指针页仓裸 `--write` | 拒绝 rc≠0，`full_sha256`/`full_sha1`/`full_bytes`/`rules_blob` 四字段零变动 |
| G-2 | 全文仓裸 `--write` | 行为不变，rc=0，正常刷 `full_*` |
| G-3 | `--from-git` 路径 | 两仓都正常 rc=0 |
| G-4 | 新测试断言 | 反例 A 前后 `full_sha256` 逐字相等，有真断言不是空壳 |
| G-5 | 复现真 bug 反例 | `pointer_*` 写成过期值（5037/9aa9849b）+ 正文无「本页为指针页」→ 仍被拒；**旧代码上必须红、新代码上必须绿** |
| G-6 | 常量同源护栏 | 改 `mk_pointer.py` HEADER 一个字 → 守卫测试必须红 |
| H-1 | 交接摘要 | v1.69~v1.72 四版都在，版本三元组对上 `0.8.92-dev` |
| H-2 | `test_handoff.py` | rc=0，不再报过期或缺项 |
| O-1 | `outbox/520` | 六份 `git ls-tree` 可查见 |
| O-2 | 六份回传同源 | sha256 与 `520pro docs/交付/` 同名文件逐字相等 |

判据文件：`verify/criteria/syncrefguard.json`（G-1 / G-1b / G-2~G-6 / H-1~H-2 / O-1~O-2，共 11 项）。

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
