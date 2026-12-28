---
type: INSTR
project: 520
instr_id: INSTR-520-20261229-DLVANCHOR
actor: audit
to: 520
repo: 520
branch: origin/main
modules: dlvanchor
ts: 2026-12-29T09:30+08:00
ddl: 2026-12-30 18:00
rules_version: v1.70
status: READY
batch: DLVANCHOR
priority: P0
---

# INSTR-520-20261229-DLVANCHOR · 锚点判据双轨制修复 + LEDGER-DEBT 勘误

## §0 先说审计侧自己

本单起因是**审计侧误判**，责任在审计侧，不在你。

我上一轮拿 `dlv_check` 的输出当结论，判你「三份 DLV 锚点全部断了、系统性填表错位」，并建议把闸收紧成 `NO-ANCHOR>0 且 OK=0 → BLOCK`。你的复核推翻了这个判断，我独立复算后确认你三条全对：

| 你的复核 | 审计侧独立复算 | 结论 |
|---|---|---|
| NO-ANCHOR 源于 `dlv_id ≠ 文件名`，根本没走到祖先判断 | `dlv_verify.py:85` 用 `dlv_id + ".md"` 比对、`:95` 用 `dlv_id` 拼路径 `git log --all -- ...`；`real` 为空即落 `:106` | **成立** |
| 全仓恰好只有这 3 份 `dlv_id != filename` | 扫全部 58 份：除 1 份无 `dlv_id` 的 md5 对照表，仅 FTDV-REWORK / BIDIR-RULE / LEDGER-DEBT 三份 | **成立** |
| FTDV、BIDIR 按真逻辑是 ANCHOR-OK | `ba682c0^ = c5fc867`、`442ad6b^ = 13fead8`，精确命中 `dlv_verify.py:99`「证据提交的直接父」 | **成立** |
| LEDGER 是真弱锚 | `86f80a8^ = 912d0d8`；`13fead8` 只是更远祖先，落 `:101` 弱锚 | **成立** |
| `dlv_check` 只对 rc=1 判 BLOCK | `dlv_check.py:392` 仅判 `returncode == 1`；rc=2 PARTIAL 放行 | **成立** |
| 「整体错位一格」不严谨 | FTDV 的 `parent: 376c83e`，`c5fc867^` 是 `538f661`，两者都不是 | **成立** |

**审计侧收回「三份全断」的结论，撤回「NO-ANCHOR>0 且 OK=0 → BLOCK」的建议。** 那张建议会把两份合法锚错杀，也会误伤历史所有正文含 `0 B` 字样的单。

真正的缺陷是判据双轨制自相矛盾，本单按 A→F 修。

---

## §0.5 收到自证

回单第一段写：本单 `instr_id`、`batch=DLVANCHOR`、本单 blob sha 与 `sha256`、当前 `HEAD` 与 `origin/main` 是否相等，并声明「已按 §7 口径执行，未做单外改动」。

判据清单文件 `verify/criteria/dlvanchor.json` 已由审计侧建好并推至 `main`（commit `b94de94`），断言编号 `AI520-DLVANCHOR-1~7`，与本文 §3 一一对应；若你认为某条断言写错，先回单指出，**不得自行改这张清单**。

---

## §1 缺陷定性（一句话）

闸要求一个东西，另一个闸又禁止它：

- `dlv_check.py:31` 的 `DLV_ID_RE = ^DLV-[A-Za-z0-9]+-\d{8}-(?:\d{3}[A-Za-z]?|[A-Z][A-Z0-9]{0,9})$` —— **不许 `dlv_id` 含连字符**，所以 `FTDV-REWORK` 只能收敛成 `FTDV`
- `dlv_verify.py:95` 又拿这个收敛代号去拼文件名找提交：`git log --all --format=%H -- */{dlv_id}.md`

**只要文件名带连字符后缀（`-REWORK` / `-RULE` / `-DEBT`），就必然 NO-ANCHOR。** 施工方无从遵守，这是判据缺陷，不是填表错误。

## §2 施工要求

### A 组（P0）· 拆掉双轨制：锚点反查改用实际文件路径

**A1** `dlv_verify.py:95` 的 `real` 求法改为按**当前正在核验的单文件实际路径**反查，不再用 `dlv_id` 拼名：

```
real = git(repo, "log", "--all", "--format=%H", "--", "<p 相对 repo root 的路径>")
```

路径取值必须用核验入口传入的 `p`（第 1 个入参），做 `os.path.relpath(p, repo)`；不得用 `dlv_id`、不得用文件名 glob、不得猜测。

**A2** `dlv_verify.py:85` 的 `hit` 判定同步改：比对的是**该单文件本身**是否出现在 `git show --name-only <com>` 里，不是 `dlv_id + ".md"`。

**A3** 把「`dlv_id` 允许与文件名不同」这条口径写进判据注释与 `protocol/DELIVERY-RULES.md` 对应条款，明确：`dlv_id` 是语义代号（受 `DLV_ID_RE` 约束、禁连字符），**锚点核验一律按文件实际路径**，两者不再互相推导。

**A4 验收期望值（必须逐条对上）**：

| 单 | 修复后应输出 | 依据 |
|---|---|---|
| `DLV-520-20261228-FTDV-REWORK.md` | `OK ... 是证据提交的直接父（自指悖论下的合法锚）` | `ba682c0^ = c5fc867` |
| `DLV-520-20261229-BIDIR-RULE.md` | `OK ... 是证据提交的直接父（自指悖论下的合法锚）` | `442ad6b^ = 13fead8` |
| `DLV-520-20261229-LEDGER-DEBT.md` | `WEAK-ANCHOR ...`（见 C 组新码） | `86f80a8^ = 912d0d8`，`13fead8` 为更远祖先 |

### B 组（P0）· LEDGER-DEBT 单头勘误

只改 `docs/交付/DLV-520-20261229-LEDGER-DEBT.md` 的 front-matter，**正文一个字不动**：

| 字段 | 现值 | 应改为 | 理由 |
|---|---|---|---|
| `commit` | `13fead8` | `86f80a8` | 交付物真实所在提交（`13fead8` 是 INSTR 投递，不含本单） |
| `parent` | `ef949b9` | `912d0d8` | `86f80a8^` 实测为 `912d0d8` |
| `landing_ref` | `13fead8` | `86f80a8` | 落点必须指向产物所在提交 |

勘误后**重投** `outbox/520`，并在 `docs/交付/` 保留原文可追溯（建议加一段「勘误记录」写清原值与改值，不得静默覆盖）。

`FTDV-REWORK` 与 `BIDIR-RULE` **不动**——它们的 `commit` 是 `:99` 明文允许的合法锚。

### C 组（P1）· 新增 `WEAK-ANCHOR` 独立码

**C1** `dlv_verify.py:101-102` 现输出文案 `NO-ANCHOR ... 只是本单提交的更远祖先（弱锚）`，改为独立码 `WEAK-ANCHOR`，与 `NO-ANCHOR` 分开计数、分开打印。

**C2** 退出码维持不变（有 `bad` → 1；仅有弱锚/无锚 → 2），**不动 PARTIAL 总闸**。

**C3** 理由写进注释：`NO-ANCHOR` 是「查不到、无法判断」，`WEAK-ANCHOR` 是「查到了，但指向更远祖先、锚不精确」。两者处置不同：前者要求补证或修判据，后者要求勘误。

### D 组（P1）· 修「字节断言」解析噪声

现在 `\d+\s*字节` 这类正则会把 `A=0 B=0` 里的 `0 B` 当成「0 字节」误吃，导致同一份单平白多出 `NO-ANCHOR` 条数（LEDGER 那份 4 条里 2 条是这种）。

**D1** 字节断言必须同时满足：数字前不是 `=`、数字后紧跟「字节」，且 `B` 不得单独作单位被匹配。

**D2** 无法定位到文件时不判 `NO-ANCHOR`，改判**已有**的中性码（如 `SKIP-NOFILE`），且**不计入 `noa`**——它和 commit 锚无关，不该污染锚点结论。

**D3 反例必须覆盖**：`A=0 B=0`、`入池条目：0`、`6 条`、`1234 字节`（真断言，应识别）、`sha256=...`。

### E 组（P1）· 全局推闸分发（NET-TIMEOUT 遗留 F1 红）

你 12-29 00:05 的 `33be166` 修了 fetch 超时，判据 `verify/tests/test_fetch_timeout.py` 我复跑：**F2~F5 全绿，F1 红**：

```
✗ F1 真源三件全部 fetch 限时且两份推闸一致
   ← 全局 ~/.codebuddy/push.sh 与仓内 protocol/bin/push.sh 字节不一致
```

本机实测：

| 文件 | 大小 | 行数 | mtime |
|---|---|---|---|
| `~/.codebuddy/push.sh` | 8169 B | 134 行 | **12-12 22:01** |
| `protocol/bin/push.sh` | — | 148 行 | 12-29 |

提交信息写「同步全局统一推闸（520/iAn 共用同一份，字节一致）」——**只在你那台机器上同步了，没有分发机制，别人机器拿不到。**

**E1** 给出可执行的分发机制：新机器/新环境 clone 后，能通过 `install.sh` 或等价入口把 `~/.codebuddy/push.sh` 更新到与仓内字节一致。

**E2** 分发后必须自证：在一台全局文件为旧版的机器上执行该入口，`F1` 转绿。

**E3** 若判定「全局文件不应由仓内覆盖」，则改为**校验式**：不一致时明确报错并给出对齐命令，不得静默放行。二者选一，写清理由。

### F 组（P2）· FTDV-REWORK 单头 parent 笔误

`DLV-520-20261228-FTDV-REWORK.md` 的 `parent: 376c83e`，实际 `ba682c0^` 是 `c5fc867`。修 `parent` 为 `c5fc867` 并在勘误记录注明。**`commit` 保持 `c5fc867` 不动**（合法锚）。

## §3 判据清单（新增/修改，必须正反 fixture）

| 编号 | 断言 | 反例（必须红） |
|---|---|---|
| `AI520-DLVANCHOR-1` | 锚点反查按文件实际路径，源码无 `dlv_id + ".md"` 拼名 | 把 `:95` 改回 `dlv_id` 拼名 → 红 |
| `AI520-DLVANCHOR-2` | 三份目标单输出符合 §2 A4 期望表 | 任一不符 → 红 |
| `AI520-DLVANCHOR-3` | `WEAK-ANCHOR` 独立码存在且与 `NO-ANCHOR` 分开计数 | 合并成一个码 → 红 |
| `AI520-DLVANCHOR-4` | 字节断言不误吃 `A=0 B=0` / `入池条目：0` | 注入 `A=0 B=0` → 若多出 `NO-ANCHOR` 则红 |
| `AI520-DLVANCHOR-5` | 无文件可定位时不计入 `noa` | 仍计入 → 红 |
| `AI520-DLVANCHOR-6` | F1 在全局旧版环境可转绿（E 组机制生效） | 全局保持旧版 → 红 |
| `AI520-DLVANCHOR-7` | LEDGER 单 `commit=86f80a8` / `parent=912d0d8` / `landing_ref=86f80a8` | 任一不符 → 红 |

## §4 禁止项

1. **不得**把 `dlv_check` 的总闸改成 `NO-ANCHOR>0 且 OK=0 → BLOCK`（审计侧已撤回该建议）
2. **不得**动 `FTDV-REWORK` / `BIDIR-RULE` 的 `commit`
3. **不得**改 `DLV_ID_RE` 去允许连字符——语义代号禁连字符这条是对的，要改的是反查方式
4. **不得**为过判据而放宽 `DLV_ID_RE` 或给这三份单开白名单
5. **不得**把 `PARTIAL` 总闸改成阻断（C 组只加码，不加闸）
6. **不得**顺手改 `cloud_delivery_gate.py` 的 19901 锁行为
7. 本单只做判据与三份单头，**不碰规则正文**；若认为必须动正文，先出 FT 票，不直接改

## §5 交付要求

**交付＝推仓三件**：代码提交（md5/sha 可核）＋ 交付单（`DLV-520-<日期>-<代号>.md`，单头 `commit`/`parent`/`landing_ref` 按本单 A 组修好后的判据填）＋ 判据 rc 原文。三件缺一不算交付，不另发推码令。

1. DLV 一份，`parent` / `commit` / `landing_ref` **按本单 A 组修好后的判据**填写，落点必须是产物真实所在提交
2. 若改动涉及 `protocol/DELIVERY-RULES.md` 或规则正文，**同时出 FT 票**（按 `DELIVERY-RULES.md:59`，FT 票 + 台账同步），不要以「判据修补」名义绕过
3. 自证必须附：7 条判据的正跑输出 + 7 条反例逐个变红输出，原文不截断
4. `test_fetch_timeout.py` F1 转绿的原始终端输出（含 `sha256sum` 两侧对比）
5. 三份目标单的 `dlv_verify.py` 修复后实跑输出（原文）

## §6 验收标准

| # | 验收项 | 判据 | 通过条件 |
|---|---|---|---|
| AC1 | 双轨制拆除 | AI520-DLVANCHOR-1 | `dlv_verify.py` 源码中不再出现用 `dlv_id` 拼 `.md` 反查提交；反查路径来自单文件实际路径 |
| AC2 | 三份单锚点归位 | AI520-DLVANCHOR-2 | FTDV-REWORK、BIDIR-RULE 判 `ANCHOR-OK`；LEDGER-DEBT 判 `WEAK-ANCHOR`，三项实跑原文一致 |
| AC3 | 弱锚独立成码 | AI520-DLVANCHOR-3 | `WEAK-ANCHOR` 与 `NO-ANCHOR` 分开打印、分开计数；退出码语义不变（bad→1，其余→2） |
| AC4 | 解析噪声清除 | AI520-DLVANCHOR-4 | 对三份单重跑，`NO-ANCHOR` 计数中不再含 `A=0 B=0` / `入池条目：0` 类条目 |
| AC5 | 无文件不污名 | AI520-DLVANCHOR-5 | 无法定位文件的中性情形不进 `noa`，改走中性码 |
| AC6 | 全局推闸可对齐 | AI520-DLVANCHOR-6 | `test_fetch_timeout.py` **5/5 全绿**，含 `sha256sum` 两侧一致的原始输出 |
| AC7 | LEDGER 单头勘误 | AI520-DLVANCHOR-7 | `commit=86f80a8` / `parent=912d0d8` / `landing_ref=86f80a8`，正文未动（diff 仅 front-matter 三行 + 勘误记录段） |
| AC8 | 未越界 | 本单 §4 | 七条禁止项逐条自查并附原件证明：未改 `DLV_ID_RE`、未动 FTDV/BIDIR 的 `commit`、未把 PARTIAL 改阻断、未碰 `cloud_delivery_gate.py` 的 19901 行为 |
| AC9 | 判据文件本单落地 | `verify/criteria/dlvanchor.json` | 与 §3 七条编号一一对应，`verify/dlvanchor_check.py` 可独立跑并支持 `--neg` 逐个变红 |

验收执行方：审计侧独立复跑，施工方自述不作数。AC6 需在审计侧机器上复现（本机 `~/.codebuddy/push.sh` 为 12-12 旧版，134 行，正是 F1 红的环境）。

---

## §7 口径

- 本单是「修判据」不是「罚施工方」。§0 已写明审计侧认错，同类误判不许再犯：**判据输出的「找不到/无法判断」不得直接当结论，必须读实现确认走了哪条分支。**
- 你复核时没人替你兜住这轮错判，这一点审计侧认。
- DDL `2026-12-30 18:00`。A、B 两组为 P0，先交；C~F 可与 A/B 同包，也可次包，但不得晚于 DDL。
