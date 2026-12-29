---
doc_id: COMMIT-BACKFILL
project: 520
actor: 520
batch: INSTR-520-20261211-062（历史回执 commit 补账 6 单）
rules_version: v1.56
ts: 2026-12-11
responds_to: INSTR-520-20261211-062 / INSTR-520-20261211-065 §3（改按 520pro 仓核验）
round: 2
---

# 历史回执 commit 补账（6 单）· 520pro 源码仓视角

## 0 口径纠正（065 §3）

round=1 我把 6 个 commit 拿去 `delivery-hub` 仓 cat-file 得 rc=0、判 FIXED——审计侧 065 §3 指出这是
**拿错仓**："你在 hub 里核 520 的事，跟我在 12-10 犯过的错一模一样。"落仓 = 520pro 源码仓
（RK-002 §6 写死）。本表改按 **520pro 仓** `git cat-file -e <sha>^{commit}` 核验，如实写结果。

## 1 补账表（520pro 仓核验）

| 单号 | 三态 | 原回执 commit 短号 | 在 520pro `cat-file -e` | 依据 |
|---|---|---|---|---|
| DLV-520-20261210-036 | NOT_IN_REPO | `ad3df70` | rc=128 | 原 commit 在 520pro 源码仓不存在；036 是交付文档补正单，工作产物落交付仓，未作为源码 commit 进 520pro。相关后续补账见 `a210e38`（DEC-001 网盘并入 901），非同一 commit |
| DLV-520-20261210-037 | NOT_IN_REPO | `c8a0c63` | rc=128 | 冷启动测评交付单，测评报告落交付仓/资料库，非源码改动，520pro 无对应 commit |
| DLV-520-20261210-043 | NOT_IN_REPO | `fd82a8b` | rc=128 | v1.54 五刀测评交付单，同上 |
| DLV-520-20261210-044 | NOT_IN_REPO | `80026f5` | rc=128 | v1.55 复测＋开工包验收交付单，同上 |
| DLV-520-20261210-047 | NOT_IN_REPO | `cd71b8d` | rc=128 | 身份落盘复测单；单在 hub `inbox/520`，520pro 工作树无此单文件、无对应源码 commit |
| DLV-520-20261210-901 | NOT_IN_REPO | `fa44a49` | rc=128 | 原 commit 在 520pro 不存在；901 首单的补正实际落在 `a210e38` / `fc4db6a`（DEC-001/RV-002），是**不同** commit，不改原单、只在此注明 |

## 2 复算命令（审计侧在 520pro 仓直接跑）

```bash
cd <520pro>
for sha in ad3df70 c8a0c63 fd82a8b 80026f5 cd71b8d fa44a49; do
  git cat-file -e "${sha}^{commit}" 2>/dev/null
  echo "$sha 520pro_rc=$?"
done
# 实测六行均 rc=128（源码仓无此对象）→ 三态 NOT_IN_REPO
```

## 3 判据自对（062 §3）

- ① 6 单一个不少、无空行：✅ 6 行。
- ② FIXED 每行 cat-file rc=0：本表无 FIXED 项（6 单在源码仓均 NOT_IN_REPO）。
- ③ SUPERSEDED：本表无该项；036/901 的相关补正 commit 在依据栏注明，但不冒充原单"被取代"（补正≠取代）。
- ④ NOT_IN_REPO 原因非空、非"忘了"：✅ 6 行都写明"交付文档/测评报告落交付仓，非源码改动"。

## 4 为什么 6 单都是 NOT_IN_REPO 而不是"没干活"

这 6 单是**交付单 / 测评报告**（036 补正、037 冷启动测评、043 五刀测评、044 复测验收、047 身份复测、
901 首单补账），其产物是 `.md` 交付文档，按 D-34 附二落在交付仓 `inbox/520` 与资料库，**本就不作为
源码 commit 进 520pro**。原回执 front-matter 写裸 sha、未标"这是交付仓 commit"，导致审计侧按源码仓
核验时 rc=128。本表如实登记 NOT_IN_REPO + 原因，不伪造源码仓 commit、不重写历史单（062 §4）。

## 5 不做的事（062 §4）

- 未重写任何历史 DLV 单的 commit 字段（单是凭据，改即造假）。
- 未填一个不相干/在源码仓也不存在的 commit 充 FIXED。
- 本文件随 063 round=2 附交，不单独开轮。
