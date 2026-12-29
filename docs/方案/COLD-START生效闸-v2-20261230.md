---
type: PLAN
project: "520"
doc_id: COLD-START生效闸-v2-20261230
instr_id: INSTR-520-20261230-COLDSTARTV2
actor: 520
repo: 520
rules_version: v1.72
ts: 2026-12-30T00:35+08:00
status: PROPOSAL_ONLY
---

# COLD-START 生效闸 v2 票面（只出票面，不落实现）

> 一句话：把 v1 冷启动提案按 `COLDSTART-EVID` 与审计侧复核的实测证据重写——修掉退出码撞车、补上断点可复跑命令、隔离纪律、owner 与三态阈值，并更正三条已证伪结论。实现另派一单，本票不改任何代码（V-7）。

**变量约定**：下文命令中的 `<REPO>` 指 `520pro` 仓根、`<HUB>` 指 `delivery-hub` 仓根，`$HOME` 为本机用户目录；把尖括号占位替换为实际路径即可直接复制执行。

## 1. 现网已占码位全表（V-1 依据）

逐码实测七处脚本 + `join.sh` + 本轮 G 段后的 `sync_ref.py`；结论：**0…9 全部被占用或已有明确语义**，v1 提案 `0/2/3/4/5/6/7/8` 至少五处撞车。

| 码 | 语义 | 文件:行号 |
|---|---|---|
| 0 | 通用成功（PASS / OK / FRESH / ENTRY OK） | `<REPO>/install.sh:64,65`；`<REPO>/protocol/bin/rules_gate.sh:54,179`；`<REPO>/protocol/bin/rules_fresh.sh:78`；`<REPO>/protocol/bin/sync_ref.py:189,206`；`<HUB>/protocol/bin/dlv.sh:80`；`<HUB>/protocol/bin/join.sh:42` |
| 1 | 通用失败（参数错 / 校验不过 / 自检红 / 拒绝 push / BEHIND） | `<REPO>/install.sh:63,66,428,645`；`<REPO>/protocol/bin/rules_fresh.sh:87`；`<HUB>/protocol/bin/dlv.sh:102,103,126` |
| 2 | 缺文件 / usage / CANNOT / order_probe / NO_RULES / NO_SEMVER / REF_MISSING | `<REPO>/install.sh:390`；`<REPO>/protocol/bin/rules_gate.sh:19,22`；`<REPO>/protocol/bin/rules_fresh.sh:51`；`<REPO>/protocol/bin/sync_ref.py:159`；`<HUB>/protocol/bin/dlv.sh:18,69,72`；`<HUB>/protocol/bin/join.sh:21`；`<REPO>/hooks/next_anchor.py:815,840` |
| 3 | 身份未认领或越界 / 令道 UNKNOWN / BOOTSTRAP_FAIL / REF_DRIFT | `<HUB>/protocol/bin/dlv.sh:47,82`；`<HUB>/protocol/bin/join.sh:68`；`<REPO>/protocol/bin/sync_ref.py:216` |
| 4 | POINTER_PAGE_GUARD（指针页仓拒写 full_*）；keygate 设备不符（4） | `<REPO>/protocol/bin/sync_ref.py:183,193`；`<HUB>/protocol/bin/join.sh:28` 注释 |
| 5 | NO_VERSION / FAIL（含 STALE_REF、VERSION_DRIFT）/ 身份卡不符 / 判定 FAIL / 副本不一致 | `<REPO>/protocol/bin/rules_gate.sh:57,182`；`<HUB>/protocol/bin/join.sh:53,77,133`；`<HUB>/audit/accept.sh:46,83` |
| 6 | BOOT_STALE / 规则拉不到 / 判定 BLOCKED（账缺）；keygate 断网（6） | `<REPO>/install.sh:251,252`；`<HUB>/protocol/bin/join.sh:81`；`<HUB>/audit/accept.sh:86` |
| 7 | RULES_STALE / next_anchor 硬态 / HUB_ARTIFACT；keygate 签名无效（7） | `<REPO>/install.sh:265,268`；`<REPO>/hooks/next_anchor.py:785`；`<HUB>/audit/accept.sh:42`；`<HUB>/protocol/bin/join.sh:28` 注释 |
| 8 | LIC_DENIED（授权已过期） | `<HUB>/protocol/bin/join.sh:28`（原提案 `8=PROTECTED_WIPE` 直接撞车） |
| 9 | KEY_DENIED（已停手） | `<HUB>/protocol/bin/join.sh:33` |

**v1 提案撞车核对**：`6=HOOK_NOT_ACTIVE` ↔ `BOOT_STALE`；`7=GATE_STALE` ↔ `RULES_STALE`；`3=IDENTITY_MISMATCH` ↔ `dlv.sh` 身份/UNKNOWN；`5=VERSION_DRIFT` ↔ `rules_gate` FAIL；`2=NO_PROJ` ↔ `NO_RULES`/`usage`；`8=PROTECTED_WIPE` ↔ `LIC_DENIED`。**撞车数 6 > 0，v1 码表作废。**

## 2. 冷启动闸专用码表（撞车数 = 0）

成功沿用通用 `0=COLD_PASS`（与现网 0 同义、不构成错误语义撞车）；**全部错误码取 40…49 空档**，在上表七处 + `join.sh` + `sync_ref.py` 中 0 命中。

| 码 | 语义 | 对应断点 |
|---|---|---|
| `0` | `COLD_PASS` 八项全 SYNCED | 全部 |
| `40` | `COLD_NO_PROJ` 工程未登记 / 仓根缺 | C4 |
| `41` | `COLD_IDENTITY_MISMATCH` 身份卡在册名不符 | C4 |
| `42` | `COLD_RULES_BEHIND` 全文/指针页规则或 `full_*` 落后 | C1、C8 |
| `43` | `COLD_USER_RULES_STALE` 用户级三件规则落后 | C2 |
| `44` | `COLD_VERSION_DRIFT` VERSION / VERSION.json / 头 semver 不一致 | C3 |
| `45` | `COLD_HOOK_NOT_ACTIVE` 真实工具调用后心跳 calls 无增量 | C5 |
| `46` | `COLD_GATE_STALE` 闸判据过期 / GATE_STUCK | C6、C7 |
| `47` | `COLD_PROTECTED_WIPE` 保护路径缺失或被清空 | 隔离纪律 |
| `49` | `COLD_CANNOT` 客观不可测（远端不可达 / 文件缺失 / 非本仓形态） | 全部 |

> 三态映射：`SYNCED→0`；`BEHIND→40..47`；`CANNOT→49`。执行器遇多个 BEHIND 取最小码，遇任一 CANNOT 且无 BEHIND 取 49（B-02 三态不折叠）。

## 3. 八项断点：文件:行号 + 复跑命令 + 期望输出 + 三态阈值（V-2 / V-6）

| # | 断点与 `文件:行号` | 可直接复制执行的复跑命令 | 期望输出 | SYNCED / BEHIND / CANNOT 阈值 | owner |
|---|---|---|---|---|---|
| C1 | 全文/指针页规则一致性：`<REPO>/protocol/bin/rules_gate.sh:84-112`（STALE_REF 段）、`<REPO>/protocol/bin/sync_ref.py:91-108`（`is_pointer_page` 四道判据）、`<HUB>/protocol/RULES.ref.json` | `bash "$REPO/protocol/bin/rules_gate.sh"; echo "RG_RC=$?"; python3 "$REPO/protocol/bin/sync_ref.py" --check; echo "SR_RC=$?"` | `RULES_GATE PASS semver=v1.72 ... mode=full`；`REF_OK semver=v1.72 sha256=f0097df278e5 bytes=147136`；两 rc=0 | SYNCED=两 rc=0 且四字段全对；BEHIND=`RG_RC=5` 或 `SR_RC=3`；CANNOT=`RG_RC=2` / `SR_RC=2` 或缺件 | 520 |
| C2 | 用户级三件规则：`<REPO>/protocol/bin/rules_fresh.sh:6-12,55-87`、`<REPO>/通用层/rules/{core-8.md,施工纪律.md,判定真源.md}` | `bash "$REPO/protocol/bin/rules_fresh.sh"; echo "FRESH_RC=$?"` | `RULES_FRESH FRESH 三件规则与真源一致（behind_streak=0）`，rc=0 | SYNCED=`FRESH_RC=0`；BEHIND=`FRESH_RC=1`；CANNOT=`FRESH_RC=2`（真源目录/缺件，不退化 BEHIND） | 本机环境（真源 owner=520） |
| C3 | 版本四处：`<REPO>/VERSION`、`<REPO>/protocol/VERSION.json`、`<REPO>/protocol/DELIVERY-RULES.md:3` | `head -1 "$REPO/VERSION"; grep '^rules_version:' "$REPO/protocol/DELIVERY-RULES.md" \| head -1; grep '"semver"' "$REPO/protocol/VERSION.json"; bash "$REPO/protocol/bin/rules_gate.sh"; echo "RG_RC=$?"` | `0.8.92-dev` / `rules_version: v1.72` / `"semver": "v1.72"` / `RG_RC=0` | SYNCED=四处一致且 rc=0；BEHIND=`RG_RC=5` 或任一 semver 不等；CANNOT=VERSION 或 VERSION.json 缺失 | 520 |
| C4 | 身份卡：`<HUB>/protocol/bin/identity-gate.sh:9,28`、`<HUB>/AGENTS.md`（在册名）、`<REPO>/ENV_ID.json` | `bash "$HUB/protocol/bin/identity-gate.sh" 520 "$HUB"; echo "ID_RC=$?"` | rc=0，在册名=520（第二参必须是 `<HUB>` 仓根，传 `<REPO>` 会 rc=5） | SYNCED=`ID_RC=0`；BEHIND=`ID_RC=5` IDENTITY_MISMATCH；CANNOT=`ID_RC=3` 或 `<HUB>` 不可达 | audit（闸）/ 本机环境（执行）/ 520（`<REPO>/ENV_ID.json`） |
| C5 | D-30 hooks 活性：`<HOME>/.codebuddy/hooks/.hook_heartbeat.json`（**不是** `~/.codebuddy/.hook_heartbeat.json`）、`hook_heartbeat.py:36,114`、`guard_cmd.py:671`、`parallel_guard.py:235`、`stop_guard.py:675`、`agent_turns_guard.py:70`（均为 `import` 调用，不注册进 settings.json） | `probe(){ python3 "$HOME/.codebuddy/hooks/hook_heartbeat.py" --probe \| python3 -c 'import sys,json;d=json.load(sys.stdin);print(d["calls"],d["missed"])'; }; B=$(probe); <执行一次真实 Bash 工具调用>; A=$(probe); echo "BEFORE=$B AFTER=$A"` | 基线实测 `hit=14323/calls=76874/missed=0`；真实工具调用后 `calls` 严格递增（Δ≥1），`missed` 不增 | SYNCED=Δ≥1 且 `missed=0`；BEHIND=连续 2 次真实调用 Δ=0；CANNOT=账本或 `hook_heartbeat.py` 不可读 | 本机环境 |
| C6 | runlog 留痕：`<REPO>/protocol/gates/runlog.jsonl`（140 行）、`<REPO>/protocol/bin/_gate_log.py`、`<REPO>/protocol/bin/rules_fresh.sh:40-44`（**hub 两者皆无，不得在 hub 判**） | `wc -l "$REPO/protocol/gates/runlog.jsonl"; tail -1 "$REPO/protocol/gates/runlog.jsonl"` | 行数存在；末行 `ts/rule/gate/rc` 四字段齐全；跑一次真实闸后行数 +1 | SYNCED=行数 +1 且末行四字段齐；BEHIND=闸跑过而行数不变；CANNOT=文件缺失或目标仓不是 520pro（hub 记 CANNOT 而非红） | 520 |
| C7 | `dlv.sh enter`：`<HUB>/protocol/bin/dlv.sh:18,47,69-82`（ENTRY OK=0 / 身份=3 / 令道=2） | `bash "$HUB/protocol/bin/dlv.sh" enter 520 "$HUB"; echo "ENTER_RC=$?"` | A/B 追平后 `ENTRY OK 可开工` rc=0；`NO_FETCH` 明确记账 | SYNCED=`ENTER_RC=0` 且与 `git rev-list --count` 两数一致；BEHIND=`ENTER_RC=2/3` 且确有落后或未认领；CANNOT=探活失败/远端不可达 | audit |
| C8 | 真源空壳护栏（D-5）：`<REPO>/protocol/DELIVERY-RULES.md:3`、`<REPO>/protocol/RULES.ref.json`、`$REPO/protocol/bin/sync_ref.py:91-108`、`<HUB>/protocol/DELIVERY-RULES.md`（5023B 指针页） | `python3 "$REPO/protocol/bin/sync_ref.py" --check; echo "SR_RC=$?"; grep -c '正文不在这里' "$HUB/protocol/DELIVERY-RULES.md"; python3 "$REPO/protocol/bin/sync_ref.py" --write --hub "$HUB"; echo "GUARD_RC=$?"`（末条仅在隔离副本跑，真仓只验 `SR_RC` 与 `GUARD_RC=4` 的测试断言） | `REF_OK semver=v1.72 sha256=f0097df278e5 bytes=147136`；`1`；隔离副本 `POINTER_PAGE_GUARD` rc=4 且 `full_*` 零变动 | SYNCED=全文仓 REF_OK + 指针页仓裸 `--write` rc=4 且四字段不变；BEHIND=full_* 漂移 rc=3 或裸 `--write` 可写指针页数；CANNOT=任一仓不可达 | audit 出判据 / 520 实施 `<REPO>` 内文件 |

## 4. 隔离纪律（V-3）

**双写点实测**——「换个目录跑」不等于隔离：

1. `<HUB>/protocol/bin/join.sh:114` 的 `> "$HUB/AGENTS.md"` 覆盖身份卡（实测 3125B→755B）。
2. `join.sh` 尾部 `bash "$HERE/install-hook.sh"` 写 `$HOME/.codebuddy/hooks/next_anchor.py`，实测输出 `HOOK OK 已安装 34ebbd27aba5` 并生成备份 `.bak.20261229232652`；在 `/tmp` 隔离目录执行仍污染本机 `$HOME`。
3. `<REPO>/install.sh:88` 定义 `SNAP_FILE="$HOME/.codebuddy/.520_state/deploy_snapshot.tar.gz"`，`:91-120` `deploy_snapshot()` 在 `:399` 安装前打整目录快照——同样写 `$HOME`，不是写隔离目录。
4. `<REPO>/protocol/bin/pull_rules.sh:13-21` 只支持 `--quiet`，`grep -c check-repo = 0`；提案里的 `--check-repo` 尚不存在，冷启动实现前不得引用该参数。

**强制规定**：任何隔离复跑必须同时隔离或先备份 `$HOME/.codebuddy/hooks` 与 `$HOME/.codebuddy/.520_state`；**验收断言**——跑完 `join.sh` 后 `sha1sum "$HOME/.codebuddy/hooks/next_anchor.py"` 与跑前逐字相等（不等即 `COLD_PROTECTED_WIPE` rc=47）。备份与恢复命令：`cp -a "$HOME/.codebuddy/hooks" /tmp/hooks.bak.<TS>; cp -a "$HOME/.codebuddy/.520_state" /tmp/state.bak.<TS>`；恢复用 `cp -a` 反向覆盖并复核 sha1。

## 4.5 覆盖范围与逐家逐项三态阈值（V-8）

冷启动闸不只管 `520pro` 一个仓。覆盖清单与当前状态（依据 `INSTR-520-20261230-COLDSTARTV2 v2.2` §4.5，hub `788d1ef`）：

| 仓 | 现状 | 闸怎么判 |
|---|---|---|
| **520pro**（真源） | 全套齐（`VERSION.json` / `rules_gate.sh` / `sync_ref.py` / `landing_gate.py`） | 正常判 `SYNCED` / `BEHIND` / `CANNOT` |
| **iAn** | 本轮 `RULEGUARD` 补齐 `rules_gate.sh` + `sync_ref.py`，正文仍 v1.71 | 可判 `BEHIND`（落后 2918B），跟版后转 `SYNCED` |
| **ai520** | `VERSION.json` / `rules_gate.sh` 都没有，正在补（`INSTR-ai520-20261230-PROTOCOLKIT`） | **补齐前必须判 `CANNOT`（无台账无闸，判不了），不是 `BEHIND`**；补齐后转 `SYNCED` |

`CANNOT` 与 `BEHIND` 严格不混：`BEHIND` = 「有台账、比真源旧」；`CANNOT` = 「没有自证手段」。把没有台账的仓报成 `BEHIND`，等于假装它能自证（B-02 三态不折叠）。

逐家逐项三态阈值（C1~C8 定义与复跑命令见 §3，下表给出每家每项的判定边界；三家共有码表沿用 §2：`SYNCED→0`、`BEHIND→40..47`、`CANNOT→49`）：

| 项 | 520pro（真源） | iAn | ai520 |
|---|---|---|---|
| C1 全文/指针规则 | §3 C1：`RG_RC=0` 且 `SR_RC=0` 四字段全对→SYNCED；`RG_RC=5` 或 `SR_RC=3`→BEHIND(42)；`RG_RC=2`/`SR_RC=2`/缺件→CANNOT(49) | 已有 `rules_gate.sh`+`sync_ref.py`，有自证手段：正文 v1.71 ≠ 真源 v1.72→BEHIND(42，现状落后 2918B)；跟版后两闸 rc=0 且四字段全对→SYNCED；两闸或台账缺失/不可达→CANNOT(49) | `VERSION.json`/`rules_gate.sh` 补齐前一律 CANNOT(49)，禁报 BEHIND；补齐后按 520pro 同阈值判 |
| C2 用户级三件规则 | §3 C2：`FRESH_RC=0`→SYNCED；`1`→BEHIND(43)；`2`→CANNOT(49) | 以 iAn 真源三件 vs 装机目录比：字节一致→SYNCED；不一致→BEHIND(43)；真源或装机目录缺件→CANNOT(49) | 补齐前 CANNOT(49)；补齐后按同口径判 |
| C3 版本四处 | §3 C3：四处一致且 `RG_RC=0`→SYNCED；`RG_RC=5` 或任一 semver 不等→BEHIND(44)；缺件→CANNOT(49) | 四处一致且 rc=0→SYNCED；任一 semver 落后真源 v1.72→BEHIND(44)；`VERSION` 或 `VERSION.json` 缺失→CANNOT(49) | `VERSION.json` 补齐前 CANNOT(49)；补齐后按同口径判 |
| C4 身份卡 | §3 C4：`ID_RC=0`→SYNCED；`5`→BEHIND(41)；`3`/不可达→CANNOT(49) | 按 `<HUB>/AGENTS.md` 在册名对 iAn 身份卡：`ID_RC=0`→SYNCED；`5`→BEHIND(41)；`3`/不可达→CANNOT(49) | 补齐前无在册自证卡→CANNOT(49)；补齐后按同口径判 |
| C5 本机 hooks 活性 | §3 C5：Δ≥1 且 `missed=0`→SYNCED；连续 2 次 Δ=0→BEHIND(45)；账本或探针不可读→CANNOT(49) | 与 520pro 共享同一本机环境，同阈值 | 与 520pro 共享同一本机环境，同阈值 |
| C6 runlog 留痕 | §3 C6：行数 +1 且末行四字段齐→SYNCED；闸跑过行数不变→BEHIND(46)；缺件→CANNOT(49) | `<REPO>/protocol/gates/runlog.jsonl` 与 `rules_fresh.sh` 属 520pro 专属形态，非本仓证据→CANNOT(49)，不判 BEHIND | 同 iAn：非 520pro runlog 形态→CANNOT(49)，不判 BEHIND |
| C7 `dlv.sh enter` | §3 C7：`ENTER_RC=0` 且 A/B 一致→SYNCED；`2/3` 且确有落后或未认领→BEHIND(46)；探活失败→CANNOT(49) | 按 iAn 自身 `dlv.sh enter <iAn> <HUB>`：`ENTER_RC=0`→SYNCED；`2/3`→BEHIND(46)；探活失败→CANNOT(49) | 补齐前无在册施工令道自证→CANNOT(49)；补齐后按同口径判 |
| C8 空壳护栏（D-5） | §3 C8：全文仓 `REF_OK` + 指针页仓裸 `--write` rc=4 且 `full_*` 不变→SYNCED；漂移或裸写成功→BEHIND(42)；任一仓不可达→CANNOT(49) | 按 iAn 自身 `sync_ref.py` 判：正文仍 v1.71→BEHIND(42)；跟版且裸写拒收→SYNCED；闸或仓不可达→CANNOT(49) | `sync_ref.py` 补齐前 CANNOT(49)；补齐后按同口径判 |

> 执行器汇总仍按 §2：执行时逐仓逐项判定，遇多个 BEHIND 取最小码，遇任一 CANNOT 且无 BEHIND 取 49；**不得把 ai520 的 CANNOT 折叠成 BEHIND 或 SYNCED**。

## 5. owner 分派（V-4）

| 施工项 | owner | 边界 |
|---|---|---|
| C1 / C3 / C6 / C8 中 `<REPO>` 内全部文件 | **520** | 审计侧只出判据与 patch，不代改 520pro |
| C2 用户级 rules 三件刷新执行 | **本机环境**（真源 `<REPO>/通用层/rules` owner=520） | 判据 `rules_fresh.sh` owner=520 |
| C4 `identity-gate.sh` 与 `<HUB>/AGENTS.md` | **audit**；`<REPO>/ENV_ID.json` owner=520 | 520 只读复核，不写 hub |
| C5 本机 hooks / 心跳账本 | **本机环境** | 禁止把 `hook_heartbeat.py` 注册进 `settings.json.hooks` |
| C7 `dlv.sh enter` 与 `<HUB>` 侧退出码 | **audit** | 520 只读复核 |
| C8 判据与空壳护栏方案 | **audit** 出判据；`<REPO>` 内实现 owner=520 | 实现另单派工 |

## 6. 历史误判更正（V-5）

以下三条均**不得**再作为现行事实依据，仅作历史误判登记：

| # | 原误判 | 更正后实测 |
|---|---|---|
| 1 | 「`delivery-hub#ai520` 遍历全分支 0 命中 `144218B / 9ae8cd72`」 | 根因是当时只 `git fetch origin main inbox/520`、未 fetch `ai520` 分支，用了陈旧 remote-tracking ref。审计侧实测 `origin/ai520` 的 `905f94c`（2026-12-29 21:39:18，RULEPACK 交付）确为 `144218B / 9ae8cd72`；后一提交 `6c40e56` 为 `145472B / a813eaef`。原读数没错，方法有误。 |
| 2 | 「审计侧本机 `790 行 cc347e22`」 | 实为 **780 行 `457efe5e`**（`ian_130/zhiyuan-app-main/boot/hooks/next_anchor.py`），与 876 版相比缺 `def _enforce_level`，硬态四符号 0 命中。520 本机现为 876 行 `121c6bb3`，与仓内真源一致。 |
| 3 | 「心跳账本 `~/.codebuddy/.hook_heartbeat.json` 不存在、探针没接、需注册进 `settings.json`」 | 路径错：实际在 `$HOME/.codebuddy/hooks/.hook_heartbeat.json`；注册本身错：`hook_heartbeat.py` 是被 `guard_cmd.py:671`、`parallel_guard.py:235`、`stop_guard.py:675`、`agent_turns_guard.py:70` 等 import 的模块，`__main__` 无参 fail-open「不记账」，挂进 `PreToolUse` 只白跑 python 不记一笔账。实测 `--probe`：`hit=14323 / calls=76874 / missed=0`，三条钩子均正常记账；冷启动验收读的是 `calls` 增量。 |

## 7. 零实现改动自证（V-7）

本单开工锚 = `784a26b95efe24e068d8fecf83bda95cbb0b9a32`（SYNCREFGUARD G/H 段提交后）；v2.2 修订承接 hub `788d1ef03603f08a530d67249d4fb9b7fc46cbcd`（`INSTR-520-20261230-COLDSTARTV2 v2.2` §4.5 + V-8），R1 开工锚 = `327f361102cd8f989672d3b85090ecf98ca262dc`。`sync_ref.py` / `install.sh` / `join.sh` / `accept.sh` / `VERSION.json` 一个字节不动；v2.1 首交 `git diff --stat 784a26b..bd81b06` 只出现票面与首交交付单两个新增文件；v2.2 R1 `git diff --stat 327f361..HEAD` 只新增/修改本票面、`verify/criteria/coldstartv2.json`（补 V-8 判据）与本令 R1 交付单三件，实现文件 0 改动。

## 8. 验收对照（V-1~V-8）

| 判据 | 落点 | 结论 |
|---|---|---|
| V-1 码表零撞车 | §1 全表（码 0…9 逐项 `文件:行号`）+ §2 空档 40…49，撞车数 `0` | 满足 |
| V-2 断点可复跑 | §3 表每行含 `文件:行号` + 可复制命令 + 期望输出 | 满足 |
| V-3 隔离纪律 | §4 明列 `join.sh` 双写点、`install.sh` 快照、`pull_rules.sh` 无 `--check-repo`，并给「跑完 join 后本机钩子 sha1 未变」断言 | 满足 |
| V-4 owner 齐全 | §3 owner 列 + §5 分派表，凡 `<REPO>` 内文件 owner=520 | 满足 |
| V-5 无误判残留 | §6 三条历史误判均标更正与实测值 | 满足 |
| V-6 三态阈值 | §3 每行 SYNCED / BEHIND / CANNOT 阈值对应具体命令输出 | 满足 |
| V-7 零实现改动 | §7 开工锚与 diff 预期 | 满足 |
| V-8 覆盖范围含 ai520 | §4.5 覆盖清单 `520pro / iAn / ai520` 三家 + 逐家逐项 C1~C8 三态阈值；ai520 `VERSION.json` / `rules_gate.sh` 补齐前（`INSTR-ai520-20261230-PROTOCOLKIT`）一律判 `CANNOT` 而非 `BEHIND`，补齐后转 `SYNCED` | 满足 |
