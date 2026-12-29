---
type: INSTR
project: 520
instr_id: INSTR-520-20261229-RULECLOSE-A
actor: audit
to: 520
repo: 520pro
branch: origin/main
modules: ruleclose
ts: 2026-12-29T23:40+08:00
ddl: 2026-12-31 18:00
rules_version: v1.71
status: READY
batch: RULECLOSE
priority: P0
ref: 规则收口方案 T0–T6 修订版 v8（用户 2026-12-29 批）
---

# INSTR-520-20261229-RULECLOSE-A · STALE_REF 落地 + ref note 更正

规则收口方案 v8 我逐条对过实物：**十二步里八步已经做完了**（D-26 附八、T1-0 三挂点、T2 rc=6、T1-A 指针页拒绝、T5② 的 `check_gate_stuck`、hub 侧 `sync_ref`）。本单只收剩下的零头。

**本单只做三件，全在 `protocol/` 内，不碰业务代码、不碰 `app/`。**

---

## 零 事实基线（我实测，你不用重验，但要核一遍对得上）

`protocol/bin/rules_gate.sh` 现有错误码（`git show origin/main:protocol/bin/rules_gate.sh`）：

| 行 | 码 | 说明 |
|---|---|---|
| `:12` | — | 注释：`0=PASS / 5=FAIL（STALE_RULES / VERSION_DRIFT / VERSION_STALE）/ 2=缺文件` |
| `:91` | `STALE_RULES` | 本地正文 vs **远端** sha1 |
| `:88` | `REMOTE_UNREADABLE` | fetch 失败 |
| `:70` | `VERSION_DRIFT` | 头 semver ≠ VERSION.json |
| `:75` | `VERSION_STALE` | `rules_blob` ≠ 正文 |
| `:100` | `POINTER_MISMATCH` | 指针页 sha ≠ ref.pointer_sha256 |
| `:113` | `REGISTRY_MISMATCH` | 正文 ↔ 台账 |

**`STALE_REF` 全仓 0 命中** —— 这是 v8 §四·附码表里唯一没落的码。

**另外，v8 §T1 写的「`SOURCE_DRIFT` 在 `rules_gate.sh:139-155`」是旧的**：现在 `:139-155` 是无 git 仓的指针页分支，`SOURCE_DRIFT` 这个名字在 `rules_gate.sh` 里**根本不存在**，实际对应的是 `:91` 的 `STALE_RULES`（本地 vs 远端）。本单按实际代码写，不按 v8 的旧行号。

---

## 一 三件必做

### 1｜`rules_gate.sh` 增 `STALE_REF`

**位置**：插在 `--write` 分支之后、`STALE_RULES`（`:91`）**之前**。

**为什么在 `STALE_RULES` 之前**：`STALE_RULES` 要 `git fetch`，断网就报 `REMOTE_UNREADABLE`；`STALE_REF` 是**纯本地自比**（本仓 ref 的 4 个字段 vs 对**本仓正文**重算的值），不联网。放前面，断网时也能先判出「我的 ref 自己就不对」。

**判什么**（4 个字段逐一比，任一不符即红）：

| 字段 | 期望值 |
|---|---|
| `full_sha256` | `sha256(正文字节)` |
| `full_sha1` | `sha1(正文字节)` |
| `full_bytes` | 正文字节数 |
| `semver` | 正文头 `rules_version`（与 `VERSION.json.semver` 的比对已由 `VERSION_DRIFT` 管，此处只核 ref 自身与正文本体一致） |

**必须带指针页豁免**（这是本单最容易做错的一步）：

> `hub` 是**指针页仓**——正文 5037 B，而 `RULES.ref.json` 的 `full_*` 记的是 520pro 的 144218 B 全文指纹。若不加豁免，**在 hub 跑 `rules_gate` 会恒红**，正是 v8 反复踩的「一落地就自红」。
>
> 判定方式复用仓里已有的写法（`rules_gate.sh:132-137` 与 `rules_audit.py` 同款）：正文里命中「正文不在这里」且字节数 < 6000 → 判为指针页 → **`STALE_REF` 整体跳过**，打一行 INFO 说明跳过原因，不判红也不判绿。
> 指针页仓的 ref 正确性由 `sync_ref.py --check` 负责（`rc=4 POINTER_PAGE_GUARD`），不是本码的职责。

**报文格式**（沿用现有风格，首词固定）：

```
RULES_GATE FAIL STALE_REF <字段名> 本仓 ref 记=<值> 正文实算=<值>；跑 bash protocol/bin/sync_ref.py --write 让 ref 跟上正文（不是 --write，那个只刷 VERSION.json）
```

**退出码**：`5`（与其它 FAIL 一致）。

### 2｜`RULES.ref.json` 的 `note` 更正

只改 `note` **文本**，`full_sha256` / `full_sha1` / `full_bytes` / `pointer_sha256` / `pointer_bytes` **一个数值都不许动**。

现状问题（三处）：
- `note` 开头写「本仓 `protocol/DELIVERY-RULES.md` 为 **v1.68** 真源全文」——实际已是 v1.71
- v1.69 那句写「pointer_* 同步 hub 侧指针页现指纹（`844a9438`）」，而实际 `pointer_sha256` 是 `9aa9849b…`
- 没有任何一段记载 v1.71

改法：开头「v1.68」改为「v1.71」，末尾追加一段：

```
v1.71（T1-0）：pointer_* 同步 hub 侧指针页现指纹（9aa9849b1b7b / 5037B）；新增 D-26 附八（规则落后态与闸坏态分流）。
```

历史段（v1.69 / v1.70）**原样保留**，不改写历史。

### 3｜`sync_ref.py` 的版本声明与实际对齐

`protocol/bin/sync_ref.py` docstring 第 2 行自称 **v1.72**，而 `protocol/VERSION.json` 的 `semver` 是 **v1.71**。两者必须一致。

**二选一并写明理由**：
- 若 `v1.72` 只是文件内部迭代号 → 改成「能力版本 v1.72，规则正文仍 v1.71」这类明确区分的措辞
- 若确属版本漏升 → 不要在本单升 semver（升版要走 `--write` + `sync_ref` 一整套），只把 docstring 改成与 `VERSION.json` 一致

**建议前者**：`sync_ref.py` 是工具不是规则正文，工具自己的迭代号不该占用规则 semver 空间。

---

## 二 四条禁令

1. **不许只为过闸而放宽**：`STALE_REF` 的豁免只能是「正文是指针页」，不许出现 `|| true`、不许 `[ -n "$x" ] || exit 0`、不许注释掉
2. **不许改既有码的判定面**：`STALE_RULES` / `VERSION_DRIFT` / `VERSION_STALE` / `REMOTE_UNREADABLE` / `POINTER_MISMATCH` / `REGISTRY_MISMATCH` 六条一律不动
3. **不许动 ref 的数值**：`full_*` / `pointer_*` 一个都不改；本单只许改 `note` 文本
4. **不许顺手升 semver**：正文一个字不改，所以 semver 保持 v1.71 不动

---

## 三 收到自证（开工第一条先做）

1. 贴本单 blob：`git hash-object docs/入单/INSTR-520-20261229-RULECLOSE-A.md`，与审计侧投放值比对；对不上停下问
2. 贴 `git rev-parse HEAD` 与 `git rev-parse origin/main`，确认在 `c045484` 或其后
3. 贴 `git grep -n STALE_REF origin/main -- protocol/` 的输出，确认开工前确实是 **0 命中**

---

## 四 验收（审计侧复判口径）

| # | 查什么 | 期望 |
|---|---|---|
| A-1 | 520pro 本仓跑 `bash protocol/bin/rules_gate.sh` | `rc=0`（ref 本来对得上，不能因为加了本码反而变红） |
| A-2 | **正例**：手改 `RULES.ref.json` 的 `full_bytes` 为 `144217` → 跑闸 | `FAIL STALE_REF full_bytes`，`rc=5` |
| A-3 | **反例**：`sync_ref.py --write` 复原 → 跑闸 | `rc=0` |
| A-4 | **指针页豁免**：在 hub 那种指针页正文仓（或临时造一个 5037B 含「正文不在这里」的文件）跑 | **不报 `STALE_REF`**，打 INFO 跳过，其余码照常 |
| A-5 | `git diff origin/main~1..HEAD -- protocol/RULES.ref.json` | 只有 `note` 行变；`full_*` / `pointer_*` 数值零变动 |
| A-6 | `grep -c "v1.68 真源全文" protocol/RULES.ref.json` | `0` |
| A-7 | `sync_ref.py` docstring 首 10 行的版本措辞 | 与 `VERSION.json` 的 `v1.71` 不冲突，且有明确区分说明 |

---

## 五 交付（推仓三件）

1. **代码提交**：`protocol/bin/rules_gate.sh` + `protocol/RULES.ref.json` + `protocol/bin/sync_ref.py` 一次提交
2. **交付单**：`docs/交付/DLV-520-20261229-RULECLOSE-A.md`，单头 `commit=` 与 `sha256=` 分两行
3. **判据 rc 原文**：A-1~A-7 的真实命令与原始输出逐条贴进单内，空输出写 `(空)`

推 `outbox/520`，回传审计侧。

---

## 六 顺带（不占本单验收）

改完跑一次入场闸：

```bash
bash protocol/bin/dlv.sh enter 520 <520pro 工作区>
```

应仍是 `[2b] RULES-CHECK PASS kind=全文仓` + `ENTRY OK rc=0`。这条能旁证你没把正文改坏。
