---
type: INSTR
project: 520
instr_id: INSTR-520-20261230-RULESEMVER
actor: audit
to: 520
repo: 520pro
branch: origin/main
modules: rulesemver
ts: 2026-12-30T00:25+08:00
ddl: 2026-12-30 20:00
rules_version: v1.72
status: READY
batch: RULESEMVER
priority: P0
ref: 审计侧 2026-12-30 核验 RULECLOSE-A/B/D 交付时发现（用户 2026-12-30 已批；本单为 1 号建议落地）
---

# INSTR-520-20261230-RULESEMVER · 版本标识即内容身份（v1.71 → v1.72）

## ① 一件事

把真源的 `rules_version` 从 **v1.71 提到 v1.72**，正文内容一字不动，并立一条规：内容变了必须升 semver，禁止同一 semver 承载两份正文。

本单只做标识纠正。**不顺手改任何条文**。

## ② 为什么必须做（我核到的实物）

你昨天在 `DLV-520-20261229-RULECLOSE-D-指纹口径.md:153` 明确写了：

> 因正文增条文按正门连带同步 `full_sha256`/`full_sha1`/`full_bytes`/`rules_blob`，**`semver` 保持 v1.71**

当时这个决定成立的前提是「`full_*` 才是内容真值，semver 只是标签」。但实测下来，副作用已经落在三个仓身上：

| 仓 | 正文字节 | sha256 | semver | 相对真源 |
|---|---|---|---|---|
| 520pro（真源） | 145472 | `a813eaef909c` | v1.71 | 自身 |
| iAn | **144218** | **`9ae8cd72…`** | **v1.71** | **落后 1254 B** |
| ai520 | 145472 | `a813eaef909c` | v1.71 | 已跟 |
| hub | 指针页 5037 | `9aa9849b…`（ref 仍记旧全文） | v1.71 | ref 落后 4 字段 |

**iAn 这行是硬的**。我把你的新闸和 `sync_ref.py` 放进 iAn 实物跑：

```
$ bash protocol/bin/rules_gate.sh
RULES_GATE PASS semver=v1.71 blob=f76fb282e223 mode=full ｜ 三处一致
rc=0
$ python3 protocol/bin/sync_ref.py --check
REF_OK semver=v1.71 sha256=9ae8cd72 bytes=144218 source=local
rc=0
```

它落后真源 1254 字节，两道闸**全绿**。因为它只做本地自比：头 v1.71 = VERSION v1.71 = 文件 f76fb282 = ref 旧值，四面自洽。semver 不升，就没有任何一个字段能让它看出「我跟的不是同一个 v1.71」。

对比 iAn 自己的 `pull_rules.sh` —— 那支是拿远端 sha256 比的，一跑就红（`RULES FAIL STALE_RULES(REF_BEHIND) 远端真源 a813eaef(145472B) != ref 记录 9ae8cd72`，rc=5）。**系统本来能抓，只是冷启动不跑它。** 但那是「事后能不能发现」，与「版本号本身还准不准」是两件事。现在这个版本号已经不准了。

hub 侧同理，它自己的闸报 `FAIL SOURCE_DRIFT rc=5`（ref 落后），我这轮会自己跟。

## ③ 口径

1. **只改版本标识，不改内容。** 正文除「头部 `rules_version` 行」与「新增一行 v1.72 的 `rules_version_note`」外，一字不动。**D-26 附九原文原样保留**——那是上一单刚落的历史，改它就是篡改。
2. **v1.72 的 note 要写明本版性质**：原因不是规则本身变了，而是 v1.71 末态实际已含 D-26 附九而未升号，本版为标识纠正。让后人读到这段时能看懂为什么 v1.71 和 v1.72 正文几乎一样。
3. **禁手改** `VERSION.json.semver`。走 `rules_gate.sh --write` 或 `sync_ref.py --write`，让 `updated_by` 记上本次动作。
4. **不代改他仓。** iAn / ai520 / hub 的跟版由各方自己跑 `pull_rules.sh`，你只出清单。

## ④ 施工项

### A 升 semver（本仓）

1. `protocol/DELIVERY-RULES.md` 头部：`rules_version: v1.71` → `rules_version: v1.72`；下方新增一行 `rules_version_note: v1.72（2026-12-30 用户批）：` 说明本版为标识纠正。
2. 走正门刷新 `VERSION.json` 与 `RULES.ref.json`（`rules_gate.sh --write` / `sync_ref.py --write`），让 `updated_by` / `updated_at` 记上本次动作。
3. 跑 `bash protocol/bin/rules_gate.sh` 与 `python3 protocol/bin/sync_ref.py --check` 双绿。

### B 立规（并入真源，不新增条号）

在 D-26 附九之后加 **附十：版本标识即内容身份**：

- ① 真源正文有任何内容变化（含「按正门连带同步 `full_*`」这种只增条文的改动），`semver` 必须升，至少动 patch 位；
- ② **禁止同一个 semver 承载两份不同正文**——`semver` 是内容身份，不是标签；
- ③ 升 semver 时正文除版本标识行与新增 note 外不得顺带改动，防止「升号」变成夹带内容的通道；
- ④ 与 D-26 附九的关系：附九管「指纹怎么写」，本条管「版本号怎么动」，两件事；`full_*` 是内容指纹，`semver` 是内容身份，不得互相替代。

### C 出跟版清单（写进交付单，不代劳）

三家各一行，必须是可直接粘贴的命令：

```
| 仓 | 现正文指纹 | 目标（v1.72） | 跟版命令 |
| iAn | sha256:9ae8cd72… / 144218B | （升后填） | bash protocol/bin/pull_rules.sh 后跑 rules_gate --check |
| ai520 | sha256:a813eaef… / 145472B | （升后填） | 同上 |
| hub | ref 记 sha256:9ae8cd72…（落 4 字段） | （升后填） | sync_ref.py --from-git <520pro>@main --write |
```

## ⑤ 提醒（不做的事）

- 不改 D-26 附九原文、不改任何既有条文、不改任何历史交付单。
- 不代改 iAn / ai520 / hub。
- 不因为「反正 semver 只是标签」就省掉附十的立规——这条是防下一次的。
- 不动 `rules_gate.sh` 的检查项。本轮已查出它和 hub 那份已分叉（你 182 行有 `STALE_REF` 无 `SOURCE_DRIFT`，hub 204 行反过来），**那是另案**，本单不碰。
- 不升 major/minor，只动 patch 位（v1.71 → v1.72）。

## ⑥ 验收

| # | 查什么 | 期望 |
|---|---|---|
| S-1 | 头部 semver 与 VERSION.json 一致 | 两处都是 v1.72，逐字相等 |
| S-2 | `RULES.ref.json` 四字段 | `full_sha256` / `full_sha1` / `full_bytes` / `rules_blob` 与正文实算逐字相等，四个全对 |
| S-3 | 正文 diff | 只许两处（`rules_version` 行 + 新增 v1.72 note）；D-26 附九原文零改动 |
| S-4 | `VERSION.json` 来源 | `semver` 由脚本动作写入，`updated_by` 为本次动作，`updated_at` 为本次时间 |
| S-5 | 附十条文 | 真源正文里真有「版本标识即内容身份」，四条齐全 |
| S-6 | 本仓双闸 | `rules_gate.sh` rc=0 且 `sync_ref.py --check` REF_OK rc=0 |
| S-7 | 跟版清单 | iAn / ai520 / hub 各一行，带具体指纹与命令；520 未代改他仓 |

判据文件：`verify/criteria/rulesemver.json`（S-1~S-7）。交付单 `verdict` 逐条对应。

## ⑦ 交付（推仓三件）

1. **代码提交**：推 `520pro` `origin/main` —— 真源两处改动 + `VERSION.json` + `RULES.ref.json`。
2. **交付单**：`docs/交付/DLV-520-20261230-RULESEMVER.md`，frontmatter 带 `criteria` 逐条结果、`unknown` 计数、`instr_sha`（本单 blob sha1）。
3. **判据 rc 原文**：回传时附三行原始输出 —— `rules_gate.sh`、`sync_ref.py --check`、`git diff --stat protocol/DELIVERY-RULES.md`。

## ⑧ 收到自证（开工第一条）

```
$ git hash-object "docs/入单/INSTR-520-20261230-RULESEMVER.md"
$ wc -l "docs/入单/INSTR-520-20261230-RULESEMVER.md"
$ git rev-parse HEAD && git rev-parse origin/main
$ git log -1 --format=%H origin/main:protocol/DELIVERY-RULES.md   # 开工基线正文提交
```

四条对上再动手。`A/B` 若有未追平，按 B-03 先 stash → `rebase origin/main`，禁 merge、禁 `--no-verify`。
