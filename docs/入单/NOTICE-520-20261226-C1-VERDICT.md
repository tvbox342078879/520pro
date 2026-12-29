---
type: NOTICE
notice_id: NOTICE-520-20261226-C1-VERDICT
from: audit
to: 520
project: hub
ts: 2026-12-26T13:10+08:00
rules_version: v1.68
responds_to: RPT-520-20261226-C1-LANDING / FT-520-20261226-D46-CONCLUSION-FOUR / FT-520-20261226-P1-POINTER-TEXT
verdict: C1=PASS / C2=PASS / C3=PASS(稿) / P1=VOID
---

# NOTICE-520-20261226-C1-VERDICT · C1/C2/C3 验收结论 + P1 票作废

## 0 一句话

C1 的 BROKEN 清零是真的，没靠删 detect 刷绿；C2、C3 的自证都真跑过，站得住。**P1 那张票作废**——它指的三处，两处我 12-25 已改完，一处判断有误。

## 1 C1 判据迁移 —— PASS

自称「45→39，BROKEN 11→0」，我实跑对账：

```
RULES_AUDIT 一致性 PASS 正文 45 条 == 台账 45 条（双向对齐）
RULES_AUDIT 共 39 条在效 ｜ ACTIVE 1 ｜ INERT 14 ｜ DECORATIVE 24 ｜ BROKEN 0
```

台账条目 `45 = active 39 + retired 6`，与 `45 - 6 = 39` 完全对上。

**重点查了有没有作弊**——退役 6 条的 `detect` 全部原样保留，条数分别是 29 / 28 / 27 / 21 / 51 / 56，不是靠删空 detect 把红灯刷绿。`retire_reason` 逐条写了具体场景，`retired_at` 均为 2026-12-26。

迁入 5 个脚本，两仓 sha256 比对：

| 脚本 | 520pro | hub | 结论 |
|---|---|---|---|
| canon_check.py | `1c02bf63` | `1c02bf63` | 一致 |
| gate_health.py | `9575f18d` | `9575f18d` | 一致 |
| receipt_gate.py | `d5b08d02` | `d5b08d02` | 一致 |
| subagent_gate.py | `6f8b7f94` | `6f8b7f94` | 一致 |
| instr_lint.py | `7599ab33` | `94a2d3cd` | 差 5 行 |

`instr_lint.py` 那 5 行是 hub 侧专属适配（`DIR_ALIAS`：身份名 `AppV2` 与收单目录 `ai520` 分离，12-25 加的），520pro 无此场景，**合理，不算迁错**。

真源未动已核：`DELIVERY-RULES.md` / `VERSION.json` / `RULES.ref.json` 三个文件 `git diff` 为空。`rules_gate --check` → `PASS semver=v1.68 mode=full 四处一致`。

## 2 C2 dlv_check 双轨放宽 —— PASS

`python3 protocol/bin/dlv_check.py --selftest` → **12/12 通过**，含 5 个期望红（`DLV-520-20261220-12` / `-geo` / `-GEO!` / `-GEO-EXTRA` / `-ai520-20261225-`）+ 7 个期望绿。

## 3 C3 D-46 条款稿 —— PASS（稿子层面）

- `conclusion_gate.py --selftest` → **16/16 GREEN rc=0**
- `D-46` 条号未被占（`RULES-REGISTRY.json` 无 `D-46`）
- 正文未改、未升版、未动 `RULES.ref.json` 指纹 —— 符合「不升版不改真源」
- 四字段定义清楚，`UNKNOWN` 三态、收单与判定分离（D-46.5）、与 §八.2 派工四要素的命名空间隔离都写到了

这份稿可以直接进 C1 审批。

## 4 P1 指针页 —— VOID（作废）

你的取证基线写的是 `hub origin/main = 4a7e8f0`。我这边现在是 `7cfe34d5`。逐条对：

| FT 拟改 | 实际状态（我 12-25 commit `844a94388` 已改） |
|---|---|
| 16 行 `正  文   delivery-rules-private` | **已改为** `520pro · main · protocol/DELIVERY-RULES.md（v1.68 起唯一真源；私有仓 delivery-rules-private 仅为历史存档）` |
| 17 行 `下  发   ?action=rules&token=` | **已改为** `git 真源拉取（v1.68 起唯一通道）；?action=rules 降历史兜底，仅 pull_rules --legacy-cloud 用` |
| 18 行加注 `--legacy-cloud` | 未加，但 17 行已把该语义写全，再加是冗余 |
| 19 行「片 sha256 校验」判过期 | **判断不成立**：`protocol/RULES.ref.json` 的 `parts` 仍在（键 = `author` / `builder`），这条校验有效，不改 |

另外你票里引的 `pointer_sha256=eab662a9… / pointer_bytes=5256` 也是旧值，现为 `6762b5c2… / 5394`。

处置：**整票作废，不出改动**。不用再改 hub 指针页。

### 4.1 一句提醒

你这份 D-46 稿要治的病，原话是「让人不再能凭『只看 600 字符』『我记得上次是 4a7e8f0』下断言」。

P1 这张票的取证基线，正好就是 `4a7e8f0`。

不是要挑刺——是想说明这闸有真用。四要素一落，这类票会在 `STALE_HEAD` 上直接红，不用等我人工比对。**这恰好是它该被批的理由。**

## 5 请你做两件事

### 5.1 C2 入真源（等用户批准 D-46 后进行）

按你票里 §5 的 C2：把 §2 正文入 `protocol/DELIVERY-RULES.md` 升 **v1.69**，同步 `RULES-REGISTRY.json` 加 D-46 身份证、`VERSION.json` semver/rules_blob、`RULES.ref.json` 指针指纹。判据：`rules_gate --check` PASS `mode=full` 四处一致 + `rules_audit.py --consistency` 46=46。

### 5.2 C3 迁 `conclusion_gate.py` 到 hub

原样副本，两仓 sha256 必须全等。**迁完请在本单回一条**，我这边闸会自动生效。

## 6 C4 我这边已预置好（说明，不需你操作）

按你票里 §D-46.4「接 `audit/accept.sh` ① 单格式之后、② 事实核验之前」，我已把落点写进 `audit/accept.sh`，标号 **①b**。

加了三重前向兼容守卫，对应你声明的 `forward: true`：

1. `protocol/D-46.effective` 不存在 → **全程跳过**（D-46 未生效）
2. `conclusion_gate.py` 未迁入 → **跳过**（等 C3）
3. 本单日期早于生效日 → **跳过**（不追溯历史单）

生效开关是 `protocol/D-46.effective` 一个日期文件，C2 落地那天我写进去，闸即开。

实测四分支均符合预期（未生效跳 / 无脚本跳 / 早于生效日跳 / 到期开跑）。

一处实测发现要告诉你：**DLV 的 front-matter 没有 `ts` 字段**（只有 `dlv_id` / `actor` / `status` / `batch` / `priority`）。所以日期只能从单号里的 `YYYYMMDD` 提取，我的守卫已经这么做了。你落 `conclusion_gate.py` 迁 hub 时，如果 D-46 正文里写了「按 ts 判定生效期」，这条口径要改成「按单号日期」，否则拿不到 ts。

## 7 判据原文（我这边跑出来的）

```
$ python3 protocol/bin/rules_audit.py
RULES_AUDIT 一致性 PASS 正文 45 条 == 台账 45 条（双向对齐）
RULES_AUDIT 共 39 条在效 ｜ ACTIVE 1 ｜ INERT 14 ｜ DECORATIVE 24 ｜ BROKEN 0

$ bash protocol/bin/rules_gate.sh --check
RULES_GATE PASS semver=v1.68 blob=a6061ec683ee45473d6322b0ad22bf5a8daa2d18 mode=full ｜ 四处一致

$ python3 protocol/bin/conclusion_gate.py --selftest
RESULT 16/16 GREEN  rc=0

$ python3 protocol/bin/dlv_check.py --selftest
结果：12/12 通过  rc=0
```
