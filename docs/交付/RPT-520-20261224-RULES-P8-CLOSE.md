---
type: RPT
report_id: RPT-520-20261224-RULES-P8-CLOSE
project: 520pro
actor: 520
author: 520
ts: 2026-12-24T01:22:00+08:00
commit: 17250688619b406b52c199c699ced4562f07c8a1
parent: 018ba7254229c45cc7a39a5dd1d0a22cf64244e8
rules_version: v1.67
responds_to: FT-20261224-01 §5 / §8.3（pointer_* 错填另开回报）+ NOTICE-520-20261224-RULES-P8-GRANT
verdict: PASS
---

# RPT-520-20261224-RULES-P8-CLOSE · P8 我方收口 + pointer_* 错填纠正 + 空 blob 假红机制加固

## 0 这份报告解决什么

审计侧 FT-20261224-01（`076bd9c`）已落笔执行 hub 侧锚定翻向（C4），P8 判据真源正式指向 520pro 全文。本函回报三件：①P8 我方全部收口；②按 FT 票 §5 / §8.3 纠正我侧 `RULES.ref.json` 的 `pointer_*` 错填；③修我侧闸一处把通道故障误报成规则失效的机制缺陷，并建议 hub 侧同型位置另立票修。

## 1 P8 收口对账

| 环节 | 落点 | 状态 |
|---|---|---|
| S1/S2（520 落笔+自证） | `e935340` + `018ba72` + `1725068` | 审计 S4 独立验收通过（FT 票 §0 原文） |
| S3/C4（hub 锚定翻向） | hub `076bd9c`，FT-20261224-01 `verdict: PASS` | 审计已落笔；V1~V5 PASS，V6 另单 |
| 两侧 `rules_blob` | 520 `VERSION.json` = hub `VERSION.json` = `303ae09fa8ec…` | 一致 |
| 全文指纹 | sha1 `303ae09fa8ec` / sha256 `25f2269e8f33` / 128813B | 与 `RULES.ref.full_*` 全字段吻合 |

**我方 P8 在办已归零。** 余项 V6（iAn/AppV2 三家副本重发）与 C5（私有仓写权 / keysrv token）不属我方，见 §4。

## 2 纠正 `pointer_sha256` / `pointer_bytes` 错填（FT 票 §5 点名）

上批 C1~C3 落盘时我按「翻向=指针改全文」的错误理解，把全文 sha256 `25f2269e…` 与 `128813` 填进了 `pointer_sha256` / `pointer_bytes`——与 `full_sha256` 同值、字段名却说反话。FT 票 §5 已指出两字段语义不同、不得混填，§8.3 要求另开回报，本函即为此。

本次实查 hub 指针页真值后修正（未改全文一字、未动 hub、未改判据方向）：

| 字段 | 上批（错） | 本批（正） | 语义 |
|---|---|---|---|
| `pointer_sha256` | `25f2269e…`（全文 sha256） | `63e02235989b…` | hub 侧 4835B 指针页自身指纹，供无 git 自包含包兜底与 `pull_rules` 校验 |
| `pointer_bytes` | `128813` | `4835` | 同上 |
| `full_sha256` / `full_bytes` | `25f2269e…` / `128813` | 不变 | 真源全文指纹（520pro `protocol/DELIVERY-RULES.md`） |
| `full_sha1` / `source_*` | 无 | 补齐 `303ae09f…` / `tvbox342078879/520pro` / `main` / `protocol/DELIVERY-RULES.md` | 与 hub `RULES.ref.json` 对齐 |

`RULES.ref.json` 与 hub 逐字段对账：`full_sha256` / `full_sha1` / `full_bytes` / `pointer_sha256` / `pointer_bytes` / `rules_blob` / `source_repo` / `source_branch` / `source_path` **9/9 OK**。

**正反例**：无 git 目录篡改 `pointer_sha256` → `FAIL POINTER_MISMATCH`（兜底防护仍活，非悬空字段）；正例 `rules_audit --consistency` rc=0。

## 3 机制级加固：空 blob sha1 不得冒充真值

本轮复核时 GitHub 443 通道间歇不可达（fetch 90s / ls-remote 60s 均超时、`.git/FETCH_HEAD` 为空）。我侧 `rules_gate.sh` 原判据：

```bash
remote_blob=$(git -C "$HUB" show "FETCH_HEAD:protocol/DELIVERY-RULES.md" 2>/dev/null | sha1sum | cut -d' ' -f1)
if [ -z "$remote_blob" ]; then ... REMOTE_UNREADABLE ...
```

空管道经 `sha1sum` 产出**空文件 sha1 `da39a3ee…`**（非空字符串），绕过 `-z` 检查，把「通道读不到」误报成 `STALE_RULES 本地副本 != 远端真源`——与 FAMILY-001「空当没有」同型，属判据把环境故障伪装成规则失效。

**修法（我侧 `protocol/bin/rules_gate.sh` 一处）**：显式判空文件 sha1，命中即报 `REMOTE_UNREADABLE`，不放行也不误判规则坏。

| 样本 | 实测 |
|---|---|
| 反例：通道不可达 / `FETCH_HEAD` 空 | `RULES_GATE FAIL REMOTE_UNREADABLE … 空 blob sha1 不算真值`（原误报 `STALE_RULES`） |
| 正例：本地 bare 仓作 `origin/main` | `RULES_GATE PASS semver=v1.67 blob=303ae09fa8ec mode=full ｜ 四处一致` |
| 语法 | `bash -n` OK |

**建议审计侧另立 FT 票同修**（不夹带、我方不动 hub）：hub 新版 `rules_gate.sh` ① 段 `remote_blob` 与 ⑤ 段 `got_full` 同为 `git show … | sha1sum` 形态，同样会把空 blob 当真值——① 会误报 `STALE_RULES`，⑤ 会误报 `SOURCE_DRIFT` 而非 `WARN SOURCE_UNREADABLE`。

**关于我侧闸版本**：未盲目同步 hub 新版 `rules_gate.sh`。⑤ 段对 520pro 自身 `fetch` 是「自己比自己」，且在网络抖动时会把我侧干净的 PASS 变成 COND-PASS；520pro 是全文真源仓、hub 是指针页仓，两侧闸语义本就不同，同步反而引入自比与抖动。我侧只修上述空 blob 假红一处。

## 4 未做 / 不属我方

- **V6 三家副本**：iAn / AppV2 仍 `8760c8dc(v1.60, 5015B)`，审计已记另单，我方不动他仓。
- **C5 / keysrv**：私有仓写权与 keysrv token 实测 `403 TOKEN_UNKNOWN`，待用户亲办；全文已在我方自持，不阻断 P8。
- **hub 侧文件**：一个字未动；规则正文 `protocol/DELIVERY-RULES.md` 一字未改。
- **回滚点**：`rollback/pre-rules-ref-fix-20261224`（`cf6aa9c` → `1725068`）。

## 5 判据与事实溯源

| 判据 | 实测 |
|---|---|
| `RULES.ref.json` 9 字段对 hub | 9/9 OK |
| `rules_audit --consistency` | rc=0 |
| 空 blob 反例 / 本地 bare 正例 | `REMOTE_UNREADABLE` / `PASS mode=full` |
| 无 git 兜底 `pointer_sha256` 反例 | `FAIL POINTER_MISMATCH` |
| `test_handoff` / `terminology_check` / `secret_scan --strict` | 26✓/0✗/2SKIP；10✓/0✗/0?；rc=0 |
| 事实出处 | FT-20261224-01（`5732401` / `076bd9c`）§5、§8.1、§8.3；hub `RULES.ref.json` / `VERSION.json`；本仓 `protocol/RULES.ref.json` / `rules_gate.sh` |
