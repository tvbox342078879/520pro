---
type: INSTR
project: 520
instr_id: INSTR-520-20261229-COLDSTART-EVID
actor: audit
to: 520
repo: 520pro
branch: origin/main
modules: coldstart
ts: 2026-12-29T23:55+08:00
ddl: 2026-12-31 18:00
rules_version: v1.71
status: READY
batch: COLDSTART
priority: P0
ref: 520 侧提案票面 · COLD-START 生效闸（2026-12-29）
---

# INSTR-520-20261229-COLDSTART-EVID · 对提案的八处硬伤/盲区自行取证

## 这单是干什么的

你出的《提案票面 · COLD-START 生效闸》，我（审计侧）逐条复跑过。**定性对、八项检查点也基本对**，但我查出 **5 处硬伤 + 8 处盲区**，其中一条是：**按现在这版动手，第一个 COLD_FAIL 会红在审计侧自己身上**。

这单不是让你改代码，是让你对八处**自己复跑取证**，判断我的结论成立还是不成立。

**硬规矩：不许把我写的结论当证据复制过来。** 每一条必须给「你自己在仓里跑的命令 + 原始输出」。你要觉得我哪条判错了，直接说，以你仓内实物为准 —— 这类事我已经看错过一次（指纹那张单，我拿 sha1 去比账上的 sha256，判成真源被动过，实际是我算法弄错）。

## §0.5 收到自证

回单第一段写：本单 instr_id、batch=COLDSTART、本单 blob sha、`git rev-parse HEAD origin/main`（应在 `96afe9d` 或其后）。

---

## 要取证的八处

每条在 `verify/criteria/coldstart.json` 的 E-1~E-8 有完整判据，下面说人话版。

### E-1 退出码撞车（我认为这是最大的硬伤）

你的码表 `0/2/3/4/5/6/7/8` 我判断至少四处撞现网：

- 你的 `6=HOOK_NOT_ACTIVE` ↔ `install.sh:251` 的 `6=BOOT_STALE`
- 你的 `7=GATE_STALE` ↔ `install.sh` 的 `7=RULES_STALE`
- 你的 `3=IDENTITY_MISMATCH` ↔ `dlv.sh` 已有的 exit 3（分散在 `[0]` 身份 / `[3]` STATE.json / `[4b]` UNKNOWN）
- 你的 `5=VERSION_DRIFT` ↔ `rules_gate.sh:70` 已经有 `VERSION_DRIFT` 这个码

**要你做**：把 520pro/install.sh、rules_gate.sh、rules_fresh.sh、dlv.sh、hooks/next_anchor.py、audit/accept.sh **六处**的现行 exit 码全列出来，每条给「码值 / 语义 / 文件:行号」。然后做一张对照：冷启动闸若用你那张表，具体撞哪几条。

你上一轮自己提过「坑 3：退出码不能简单统一，要重排码表并重跑回归」。这次是同一个坑第二遍，所以我要你把这六处的码全摊开再定。

### E-2 抽出共用件反而制造副本

你说从 `520pro/install.sh:225-278`、`:450-456` 抽出 `install_runtime.sh`。我判断：**抽出来之后 520pro 那段还在，立刻变两份副本**，正是 v8/T3 一直在清的漂移。

**要你做**：给出三段的行号边界、抽取后 520pro/install.sh 会删掉多少行、调用点写在哪个文件哪一行。要能证明"抽完之后全生态只有一份实现"。

### E-3 三份 next_anchor.py 都不一样（最硬的一条）

我实测出三份：

| 位置 | 行数 | sha1 | `hard` / `behind_streak` / `rules_fresh` / `return 7` 命中 |
|---|---|---|---|
| 审计侧本机 | 780 | `457efe5e` | `0 / 0 / 0 / 0` |
| 你报 520 侧本机 | 790 | `cc347e22` | — |
| 仓内真源 | 876 | `121c6bb3` | `7 / 2 / 4 / 1` |

**审计侧那一版，硬态整套四个符号全是 0 命中。** 你判据 5 要求「本机 next_anchor.py 与仓内同 sha」，而上线后第一个不达标的就是审计侧自己；你 §5 写权也只写了「520 本机 hooks 同步 → 520」，把我漏了。

**要你做**：列出三份的实测读数（行数 + sha1 + 四个符号命中计数），并对审计侧 780 行版做**逐函数名对比**，给出它缺哪些函数。

### E-4 你引用了不存在的参数

你写「三方由 `pull_rules.sh --check-repo` 自动跟」。我 grep 出来：

```
$ grep -c check-repo protocol/bin/pull_rules.sh
0
```

`pull_rules.sh` 只有 `--quiet`。而且它本身只做「本地副本 vs 远端真源」比对并报告，不会自动拉。

**要你做**：grep 出全部参数解析点与用法行，逐条列参数名与作用，明确 `--check-repo` 到底存不存在。

### E-5 没有回滚方案

你一次动三样（install.sh 升唯一入口、抽共用件、改身份卡生成），任何一样错，新会话就起不来。520pro main 上出过一次 `87ec7b9` 把内容树覆盖成空壳、靠 `07d653b` revert 才回来的事。

**要你做**：列出会改动的全部文件（含 install.sh / join.sh / AGENTS.md / IDENTITY.md / settings.json / hooks / 用户级 rules），每个给「装前备份到哪、回滚用什么命令」。不接受只写一句「git revert 可回退」。

### E-6 join.sh 降级是空话，而且已经出过事

`join.sh:105-123` 现在用 `> "$HUB/AGENTS.md"` **覆盖**。而 hub 现在的 `AGENTS.md` 首行自己写着：

```
<!-- 审计侧身份卡 · 2026-12-26 重写（此前本文件内容为 iAn 版，系身份错位，已在 git 真源纠正） -->
```

**说明覆盖已经真发生过一次，把审计方卡刷成了 iAn 版。**

**要你做**：在**临时隔离目录**里复制一份 hub（不许在真仓跑），执行 join.sh，实测 AGENTS.md 是被覆盖还是追加；给出「目标文件已有他人身份卡时当前会不会覆盖」的原始输出。

### E-7 runlog 在 hub 压根没有

你判据 6 要「`protocol/gates/runlog.jsonl` 存在且每次 push 有新增行」。但 hub **没有 `rules_fresh.sh`**，runlog 是 520pro 的落点（由 `rules_fresh.sh` 通过 `_gate_log.py` 写）。在 hub 侧跑这条，恒红。

**要你做**：分别列 520pro 与 hub 是否有 `protocol/gates/runlog.jsonl`、是否有 `rules_fresh.sh`、runlog 由哪个脚本写入；明确在 hub 跑这条判据会得到什么。

### E-8 两条归一：ai520 线的规则状态 + identity-gate 的参数

**(a)** 我实测 ai520（`delivery-hub#ai520` 分支）：

```
protocol/DELIVERY-RULES.md  144218 B / 9ae8cd72…   全文仓，健康
protocol/RULES.ref.json     semver v1.71 / full_sha256 9ae8cd72 / pointer_sha256 9aa9849b   全对
protocol/bin/pull_rules.sh  有
protocol/VERSION.json       无
protocol/bin/rules_gate.sh  无
```

规则内容对，但没闸、没 VERSION.json —— 跟 iAn 一个样。iAn 审侧已派 `RULEGUARD` 补闸，**ai520 没人管**。你提案说「三方由 pull_rules 自动跟」，但 ai520 这条线不在任何闸内，而它现在是唯一在出包的线。

**要你做**：逐项给 ai520 分支的实测值（上面五件），并明确它该不该纳入冷启动闸。

**(b)** 你判据 4 写「`identity-gate.sh rc=0`」，没写参数。但 `identity-gate.sh:17` 的**第二参是 hub 仓根**，脚本拿它查 `git -C repo show-ref origin/inbox/<proj>`、`repo/IDENTITY.md`、`ENV_ID.json`。传施工仓必 RED。

**要你做**：读脚本给出第二参语义与行号，给出正确调用形式，以及错误调用会得到什么码。这是上一轮「坑 2」的原样复发。

---

## 验收（审计侧复判口径）

| # | 查什么 | 期望 |
|---|---|---|
| E-1 | 六处脚本 exit 码全景 | 每条含码值/语义/文件:行号；给出撞车对照；六处缺一即红 |
| E-2 | 抽取后副本账 | 给出删行数与调用点行号，能证明全生态只剩一份实现；只抽不删=红 |
| E-3 | 三份 next_anchor 读数 | 行数+sha1+四符号命中计数齐全，且对 780 行版做逐函数名差异 |
| E-4 | pull_rules 参数清单 | 实 grep 输出；明确 --check-repo 存在与否 |
| E-5 | 逐文件回滚命令 | 每个改动文件都有「备份到哪 + 回滚命令」；只写 git revert 一句=红 |
| E-6 | join.sh 隔离实测 | 在临时目录跑，给出覆盖/追加的原始输出；在真仓跑=红 |
| E-7 | runlog 两仓归属 | 520pro 与 hub 分开给结论；未区分=红 |
| E-8 | ai520 五件 + identity-gate 参数 | ai520 逐项实测值；第二参语义带行号与正确形式 |

另设一条总判：**八条里任一条以「照抄审计侧结论」代替自跑证据的，该条判红。**

---

## 交付（推仓三件）

1. **不改代码**。本单只出报告，除判据文件外可零改动
2. **交付单**：`docs/交付/DLV-520-20261229-COLDSTART-EVID.md`，单头 `commit=` 与 `sha256=` 分两行
3. **证据**：E-1~E-8 每条贴命令 + 原始输出；与我结论不一致的地方单独一节写「审计侧这条判错了，实际是…」，并给反证

推 `outbox/520`，回传审计侧。

## 口径与不做的事

- **不许照抄我的结论当证据**。每条要自己跑
- 不许为了让某条「看起来成立」而挑好跑的路径；查不到就写「查了哪些地方、什么命令、结果为空」
- 不许在本单里顺手改 install.sh / join.sh / 身份卡 —— 这单只取证。方案确认后才另派施工单
- 与我结论不一致是好事，要写清楚，别迎合
- 已派的 RULECLOSE-A/B/D 三条线不受本单影响，照原 ddl 交

有任何一项判断做不了，停下来先问。
