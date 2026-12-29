---
type: INSTR
project: 520
instr_id: INSTR-520-20261230-COLDSTARTV2
actor: audit
to: 520
repo: 520pro
branch: origin/main
modules: coldstartv2
ts: 2026-12-30T02:10+08:00
ddl: 2026-12-31 18:00
rules_version: v1.72
status: READY
batch: COLDSTARTV2
priority: P0
ref: 你的 COLDSTART-EVID（615a543）自取证结果 + 审计侧复核；用户 2026-12-30 批「按自己证据重出 v2 票面」
---

# INSTR-520-20261230-COLDSTARTV2 · 冷启动生效闸 v2 票面（只出票面，不落实现）

## ① 为什么重出而不是直接派实现

你自己那份 `COLDSTART-EVID` 把 v1 票面打了几个洞，我在复核里又补了两个。现在照 v1 直接派实现，会**照着错的码表施工，然后返工**。所以这单只做一件事：**用你自己的实测证据，把 v1 票面重写成 v2**。

实现另派一单，等这张过了再说。

## ② 你的证据里已经打掉的（必须吸收）

**从【六 待拍板】和 E-1 直接读出来的四条：**

| # | 问题 | 你的证据 |
|---|---|---|
| 1 | **退出码撞车** | 提案 `0/2/3/4/5/6/7/8` 至少四处撞现网：`6=HOOK_NOT_ACTIVE` ↔ `install.sh:251` `6=BOOT_STALE`；`7=GATE_STALE` ↔ `install.sh` `7=RULES_STALE`；`3=IDENTITY_MISMATCH` ↔ `dlv.sh` 的 exit 3（`[0]` 身份 / `[3]` STATE.json / `[4b]` UNKNOWN 三处都用）；`5=VERSION_DRIFT` ↔ `rules_gate.sh` 已有同名码 |
| 2 | **抽件造副本** | `deploy_generic_user()` 在 `install.sh:222-301`（80 行），`228-269` 是 BOOT_CHECK + 规则新鲜度（42 行），`450-470` 是 `core.hooksPath=hooks`（21 行）；抽 `install_runtime.sh` 后**必须从 `install.sh` 删 63 行**，否则立刻是两份副本 |
| 3 | **`--check-repo` 不存在** | `pull_rules.sh` 只支持 `--quiet`（`:13-14` 注释、`:21` `for a in "$@"`），`grep -c check-repo` = 0，不接收仓路径、不自动拉远端 |
| 4 | **runlog 两仓归属不同** | 520pro 有 `protocol/gates/runlog.jsonl`（125 行）+ `rules_fresh.sh`；hub 两者皆无。**在 hub 跑「runlog 存在且每次 push 有新增行」恒红** |

**我这边补的两条：**

| # | 问题 | 落点 |
|---|---|---|
| 5 | **`join.sh:28` 已有 `8=LIC_DENIED`** | 撞你提案里的 `8=PROTECTED_WIPE`。这条 E-1 里你列了六处，join.sh 这处没算进去 |
| 6 | **`join.sh` 有双写点，你的隔离只做了一半** | E-6 实测：除 `$HUB/AGENTS.md`（`join.sh:114` 的 `> "$HUB/AGENTS.md"` 覆盖）外，尾部还写 `$HOME/.codebuddy/hooks/next_anchor.py`（输出 `HOOK OK 已安装 34ebbd27aba5`，备份 `.bak.20261229232652`）——**你在 `/tmp` 隔离目录跑，照样污染了 `$HOME`**，靠备份才恢复 |

第 6 条是这张票最值钱的一条：**「换个目录跑」不等于隔离。**

## ③ 你 E-8a 那条判错，重出时别带进去

你写「遍历全部远端分支，0 分支命中 `144218B / 9ae8cd72`」。但你的命令是 `git fetch origin main inbox/520` ——**没 fetch `ai520`**，你拿的是陈旧的 remote-tracking ref。

实测：`origin/ai520` 上 `protocol/DELIVERY-RULES.md` 只有两个提交

```
905f94c  2026-12-29 21:39:18  RULEPACK 交付       144218B / 9ae8cd72
6c40e56  2026-12-29 23:20:14  规则三件套同步       145472B / a813eaef
```

**我在 12-29 23:xx 写的 `144218B / 9ae8cd72` 就是 905f94c 那一版，读数没错。** 你没 fetch 就断言「全分支 0 命中」，方法上有洞。

重出时：这条要么删掉，要么标成「历史误判 + 更正后实测」。同理你 E-3 里我那个「790 行 `cc347e22`」也是过期读数——实为 **780 行 `457efe5e`**，我认这笔账。

## ③-bis 第三条误判：心跳账本我自己也查错了

v1 票面第 5 项验收写着「`hook_heartbeat.py --probe calls` 有增量」，把心跳当**缺口**在提。2026-12-30 02:30 我在本机实测，这条也是错的，而且错了两处：

| v1 票面写的 | 实测 |
|---|---|
| 账本 `~/.codebuddy/.hook_heartbeat.json` 不存在 | **路径错了**。实际在 `~/.codebuddy/hooks/.hook_heartbeat.json`，932B，12-29 23:52 还在更新 |
| 心跳探针没接、要注册进 `settings.json.hooks` | **注册本身就是错做法**。`hook_heartbeat.py` 不是钩子入口，是被钩子 `import` 的模块：`guard_cmd.py:671`、`agent_turns_guard.py:70` 各有一处 `import hook_heartbeat → beat_from_payload(..., blocked=True)`；它自己的 `__main__` 写明「无参 fail-open：不记账」。挂进 `PreToolUse` 每次白跑一次 python、一笔账不记 |
| 无增量 | 实测 `hit=837 / calls=3892 / missed=0`，三条钩子在记账（`guard_cmd.py` 251/251、`parallel_guard.py` 142/3197、`stop_guard.py` 444/444） |

**所以 v2 票面里这一条要反过来写：心跳账本不是缺口，是已有能力**。真要写，写的是「验收时读 `hooks/.hook_heartbeat.json` 的 `calls` 增量」——路径是 `hooks/` 子目录，不是 `~/.codebuddy/` 根。

**别照着 v1 把 `hook_heartbeat.py` 往 `settings.json` 里塞。**

## ④ v2 票面必须写成什么样

### 4.1 码表

先摊「现网已占码位」全表（你 E-1 那六处 + `join.sh:28`），再给冷启动闸自己的码表，**撞车数必须为 0**。可用的空档自己找，别硬挤 `2/3/5/6/7/8`。

### 4.2 断点

每个断点给 `文件:行号` + **一条能直接复制执行的复跑命令** + 期望输出。v1 那种「我判断入口分裂」不算。

### 4.3 隔离纪律

单列一节：`join.sh` 双写点、`install.sh` 的 `deploy_snapshot.tar.gz`（`install.sh:88`、`91-120`，`399` 调用）、`pull_rules.sh` 无 `--check-repo`。规定「任何复跑必须先备份 `~/.codebuddy/hooks` 与 `.520_state`」。

### 4.4 验收三态

每项给判定阈值：什么实测值算 `SYNCED`、什么算 `BEHIND`、什么算 `CANNOT`，各自对应哪条命令的输出。v1 只有「检查是否一致」，等于没判据。

### 4.5 覆盖范围

冷启动闸不是只管 520pro 一个仓。票面必须写清覆盖清单与各家的当前状态：

| 仓 | 现状 | 闸怎么判 |
|---|---|---|
| **520pro**（真源） | 全套齐（`VERSION.json`/`rules_gate.sh`/`sync_ref.py`/`landing_gate.py`） | 正常判 `SYNCED`/`BEHIND` |
| **iAn** | 这轮 `RULEGUARD` 补齐 `rules_gate.sh` + `sync_ref.py`，正文仍 v1.71 | 可判 `BEHIND`（落后 2918B），跟版后转 `SYNCED` |
| **ai520** | `VERSION.json` / `rules_gate.sh` 都没有，正在补（`INSTR-ai520-20261230-PROTOCOLKIT`） | **补齐前必须判 `CANNOT`（无台账无闸，判不了），不是 `BEHIND`**；补齐后转 `SYNCED` |

`CANNOT` 与 `BEHIND` 不能混——`BEHIND` 是「有台账、比真源旧」，`CANNOT` 是「没有自证手段」。把没有台账的仓报成 `BEHIND`，等于假装它能自证。

### 4.6 owner

每个施工项标 owner：`audit`（hub 侧文件）/ `520`（520pro 侧文件）/ `本机环境`（settings.json、hooks 目录）。**施工方仓内文件一律 owner=520，审计侧只出判据和 patch。**

## ⑤ 口径（不做的事）

- **只交票面文档，代码零改动**：`sync_ref.py` / `install.sh` / `join.sh` / `accept.sh` / `VERSION.json` 一个字节不动。这单是方案，不是施工。
- **不把 v1 的码表原样搬过来改语义**，撞就是撞。
- **不带 `ai520` 的误判和 790 行读数**。
- **不代改他仓**。
- **不用 `--no-verify`**。

## ⑥ 验收

| # | 查什么 | 期望 |
|---|---|---|
| V-1 | 码表零撞车 | 附「现网已占码位」全表，撞车数 = 0 |
| V-2 | 断点可复跑 | 每个断点有 `文件:行号` + 命令 + 期望输出 |
| V-3 | 隔离纪律 | 写明 `join.sh` 双写点，验收含「跑完 join 后本机钩子 sha1 未变」断言 |
| V-4 | owner 齐全 | 每施工项有 owner，520pro 文件 owner=520 |
| V-5 | 无误判残留 | 三条误判（ai520 全分支 0 命中 / 790 行 cc347e22 / 心跳路径与挂法）已删或已标更正 |
| V-6 | 三态阈值 | 每项有 SYNCED/BEHIND/CANNOT 的实测阈值 |
| V-7 | 零实现改动 | `git diff` 只有新增票面文档 |
| V-8 | 覆盖范围含 ai520 | 票面须界定覆盖仓清单 `520pro / iAn / ai520` 三家，逐家逐项给三态阈值；ai520 因 `VERSION.json` / `rules_gate.sh` 尚在补（`INSTR-ai520-20261230-PROTOCOLKIT`），须明确标注「补齐前判 `CANNOT` 而不是 `BEHIND`」，补齐后转 `SYNCED` |

判据文件：`verify/criteria/coldstartv2.json`（V-1~V-8，共 8 项）。

## ⑦ 交付（推仓三件）

1. **票面**：`docs/方案/COLD-START生效闸-v2-20261230.md`，推 `520pro origin/main`。
2. **交付单**：`docs/交付/DLV-520-20261230-COLDSTARTV2.md`，逐条对 V-1~V-7，`unknown` 计数。
3. **零改动自证**：`git diff --stat <开工点>..HEAD`，须只有票面与交付单两个新文件。

## ⑧ 收到自证（开工第一条）

```
$ git hash-object "docs/入单/INSTR-520-20261230-COLDSTARTV2.md"
$ wc -l "docs/入单/INSTR-520-20261230-COLDSTARTV2.md"
$ git rev-parse HEAD && git rev-parse origin/main
```

三条对上再动手。`A/B` 未追平先 stash → `rebase origin/main`。
