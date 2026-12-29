---
type: INSTR
project: 520
instr_id: INSTR-520-20261229-RULECLOSE-B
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
priority: P1
ref: 规则收口方案 T0–T6 修订版 v8（用户 2026-12-29 批）
---

# INSTR-520-20261229-RULECLOSE-B · 副本机检（RULES-SOURCE.json + rules_copy_check.py）

T3 的**清理已经做完了**，本单只补**防复发**。

## 零 事实基线（我实测的清理结果，你核一遍）

`zy-app@origin/main = cd833dd`：

| 原 6 份 | 现状 |
|---|---|
| `boot/rules/core-8.md` | **已不存在**（`boot/` 整个目录已删，随 boot 链退役） |
| `boot/rules/施工纪律.md` | **已不存在** |
| `boot/judge/通用层/rules/core-8.md` | **已不存在** |
| `boot/judge/通用层/rules/施工纪律.md` | **已不存在** |
| `docs/core-8.md` | 存在，**1515 B 指针页**（原 16061 B 全文已换成指针） |
| `docs/施工纪律.md` | 存在，**1401 B 指针页**（原 6618 B） |

`git grep -c "仓内真源" origin/main -- 'docs/*' 'boot/*'` = **0 命中**，措辞也已改掉。

**所以：正文副本已经清干净了，缺的是「以后不许再长出来」的机检。**

---

## 一 两件必做

### 1｜`protocol/RULES-SOURCE.json`（真源登记表，520pro 仓）

登记 4 个真源文件的权威位置与指纹。**必须从实物算，不许照抄我下面写的值**：

| 文件 | 路径 |
|---|---|
| core-8 | `通用层/rules/core-8.md` |
| 施工纪律 | `通用层/rules/施工纪律.md` |
| 判定真源 | `通用层/rules/判定真源.md` |
| zh-style | `通用层/rules/zh-style.md` |

字段建议（可按实现调整，但必须含）：

```json
{
  "schema": "rules-source/v1",
  "truth_repo": "tvbox342078879/520pro",
  "truth_branch": "main",
  "files": [
    {"name": "core-8.md", "path": "通用层/rules/core-8.md",
     "sha256": "<实算>", "sha1": "<实算>", "bytes": "<实算>"},
    ...
  ],
  "forbidden": {"summary": "除 520pro 本仓外，任何仓不得存规则全文；只许存指针页"},
  "pointer_max_bytes": 4000
}
```

### 2｜`verify/rules_copy_check.py`（机检脚本，520pro 仓）

**扫描范围**：`zy-app` 全仓 + 各施工方仓；**排除 520pro 本仓**（本仓自己就是真源，扫了必自红）。

**三态判定（这是本单最要紧的设计，别简化成「比 sha」）**：

| 被扫文件状态 | 判定 | 理由 |
|---|---|---|
| 文件不存在 | ✅ OK | 最理想 |
| **指针页**：bytes ≤ `pointer_max_bytes`（4000）**且** 文本含「正文不在这里」或「真源在」等指向语 | ✅ OK，但**额外核**：指针里指向的仓/路径必须等于 `RULES-SOURCE.json` 的 `truth_repo` + `files[].path`；指错了 → 红 | 现在 zy-app 的 `docs/` 两份就是这个形态 |
| **全文副本**：bytes > `pointer_max_bytes`，或含大段规则正文 | ❌ 红 `FULL_COPY_LEAK` | 不论新旧都算违规——旧的是第二真源，新的是会漂移的副本 |
| 空文件（0 B） | ⚠️ 黄 `EMPTY_SHELL` | 不算红但要点名，防止"清了个空壳假装清干净" |

**关键：不许「比 sha 相等就放行」**。理由——v8 记的「三道假绿闸」（`boot_snapshot.sh`、`pack_boot.sh`、`check_boot_fresh.sh`）全是副本互比，两本一起旧也全绿。本脚本**只判形态**（全文 / 指针 / 无），不判内容新旧；内容新旧由 `pull_rules.sh` 与 `SOURCE_DRIFT` 负责，职责不许混。

**输出**（每条一行，末行总结）：

```
RULES_COPY <OK|FULL_COPY_LEAK|EMPTY_SHELL|POINTER_WRONG_TARGET> <仓> <相对路径> bytes=<n> sha256=<前12>
...
RULES_COPY_CHECK=<PASS|FAIL> total=<n> ok=<n> leak=<n> shell=<n> wrong=<n>
```

退出码：`0` 全 OK ／ `5` 有红 ／ `2` 扫描根不存在（`CANNOT`，不许当 PASS）。

**不挂 `landing_gate` 的 `CORE_CHECKS`** —— 它是全仓治理扫描，不是 ai520 的交付判据，挂上去会让 ai520 每次推包都跑全仓扫描。由审计侧手动跑 / 定时跑。

---

## 二 四条禁令

1. **不许「比 sha 相等就放行」**：必须按形态三态判，理由见上
2. **不许扫 520pro 本仓**：真源扫自己必自红
3. **不许挂 `landing_gate`**：它是治理扫，不是交付判据
4. **不许把 `pointer_max_bytes` 定得能装下全文**：4000 是上限，超过就不是指针页了

---

## 三 收到自证（开工第一条先做）

1. 贴本单 blob：`git hash-object docs/入单/INSTR-520-20261229-RULECLOSE-B.md`，与审计侧投放值比对
2. 贴 `git rev-parse HEAD` 与 `git rev-parse origin/main`，确认在 `c045484` 或其后
3. 贴 `git -C <zy-app 路径> ls-tree origin/main docs/ --name-only | grep -E "core-8|施工纪律"` 与两份文件的 `wc -c`，证明你看到的是 1515 B / 1401 B 的指针页

---

## 四 验收（审计侧复判口径）

| # | 查什么 | 期望 |
|---|---|---|
| B-1 | 对当前 zy-app 跑 `python3 verify/rules_copy_check.py --repo <zy-app>` | `rc=0`，`leak=0`，`docs/core-8.md` 与 `docs/施工纪律.md` 均判 `OK`（指针页形态） |
| B-2 | **正例**：把真源全文塞回 `zy-app/docs/core-8.md` → 重跑 | `FAIL`，两条 `FULL_COPY_LEAK`，`rc=5` |
| B-3 | **反例**：把指针页改成一个指向 `other-repo/x.md` 的说明 → 重跑 | `POINTER_WRONG_TARGET`，`rc=5` |
| B-4 | 对一个不存在的仓路径跑 | `rc=2`，报 `CANNOT`，**不许报 PASS** |
| B-5 | `grep -n "CORE_CHECKS" verify/rules_copy_check.py` | 脚本里不引用它；`hooks/landing_gate.py` 的 `CORE_CHECKS` 列表**未增加本脚本** |
| B-6 | `RULES-SOURCE.json` 的 4 个 sha256 | 与 `git show origin/main:通用层/rules/<f> \| sha256sum` 逐个相等 |
| B-7 | 扫 520pro 本仓 | 明确打印「SKIP 真源仓」并**不判红** |

---

## 五 交付（推仓三件）

1. **代码提交**：`protocol/RULES-SOURCE.json` + `verify/rules_copy_check.py`
2. **交付单**：`docs/交付/DLV-520-20261229-RULECLOSE-B.md`，单头 `commit=` 与 `sha256=` 分两行
3. **判据 rc 原文**：B-1~B-7 的真实命令与原始输出逐条贴进单内，空输出写 `(空)`

推 `outbox/520`，回传审计侧。

---

## 六 与单 A 的关系

`RULECLOSE-A`（`STALE_REF`）与本单可并行，两单改的文件不重叠（A 动 `rules_gate.sh` / `RULES.ref.json` / `sync_ref.py`；B 新建 `RULES-SOURCE.json` / `rules_copy_check.py`）。若同日提交，分两次 commit，不要混在一个 commit 里。
