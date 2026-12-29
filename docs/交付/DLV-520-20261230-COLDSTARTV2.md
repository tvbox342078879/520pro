---
type: DLV
project: "520"
dlv_id: DLV-520-20261230-COLDSTARTV2
phase: DELIVERY
instr_id: INSTR-520-20261230-COLDSTARTV2
responds_to: INSTR-520-20261230-COLDSTARTV2
actor: 520
repo: 520
commit: bd81b067a9395c19de84e0e8504e019ecb4ade7f
sha256: 30e0ec6aa34b896e4c54984d965562b330f7131d6fa9590e62d64022dbe9cedc
parent: 37851fa63a8cc2cd3f0163eca8adf1fba4da9948
instr_sha: 71b6c5c138cb72b49b5f19878302979bb47a5c32
landing_ref: bd81b067a9395c19de84e0e8504e019ecb4ade7f
progress_ref: "docs/交付/DLV-520-20261230-COLDSTARTV2.md"
rollback_ref: pre-syncrefguard-20261230
verdict: PASS
unknown: 0
author: 520
rules_version: v1.72
ts: 2026-12-30T00:42+08:00
criteria: [{"id":"V-1","result":"PASS","why":"票面 §1 附现网已占码位全表（0..9 逐码带文件:行号），§2 冷启动码表取空档 40..49，撞车数 0；见【一 V-1】"},{"id":"V-2","result":"PASS","why":"C1~C8 每断点均给文件:行号+可直接复制执行的复跑命令+期望输出；见【一 V-2】"},{"id":"V-3","result":"PASS","why":"§4 明列 join.sh 双写点（$HUB/AGENTS.md 与 $HOME/.codebuddy/hooks/next_anchor.py）、install.sh 快照与 pull_rules.sh 无 --check-repo，验收含跑完 join 后本机钩子 sha1 未变断言；见【一 V-3】"},{"id":"V-4","result":"PASS","why":"C1~C8 每行 owner 列 + §5 分派表，凡 520pro 仓内文件 owner=520；见【一 V-4】"},{"id":"V-5","result":"PASS","why":"§6 三条历史误判（ai520 全分支 0 命中 / 790 行 cc347e22 / 心跳路径与挂法）均标历史误判并给更正实测值；见【一 V-5】"},{"id":"V-6","result":"PASS","why":"C1~C8 每行三态 SYNCED/BEHIND/CANNOT 阈值对应具体命令输出；见【一 V-6】"},{"id":"V-7","result":"PASS","why":"只交 docs/方案/COLD-START生效闸-v2-20261230.md 与本交付单，代码零改动；git diff --stat 37851fa..bd81b06 核对；见【一 V-7】"}]
---
# DLV-520-20261230-COLDSTARTV2 · 冷启动生效闸 v2 票面（只出票面不落实现）

## 【〇 收到自证】

- `instr_id`: `INSTR-520-20261230-COLDSTARTV2`（P0，ddl 2026-12-31 18:00，v2.1 补 ③-bis 第三条误判）
- `git hash-object "docs/入单/INSTR-520-20261230-COLDSTARTV2.md"` → `c1e9d0ef458446ebe93d2ca1c3a2ce9363f217f0`；`wc -l` → `134`
- `git rev-parse HEAD && git rev-parse origin/main`（追平后）→ `c1a59669621fc93171f64d393b2615a91ff353bd` / `c1a59669621fc93171f64d393b2615a91ff353bd`
- `instr_sha` 填 hub 派单落地 commit `$HUB origin/main=71b6c5c138cb72b49b5f19878302979bb47a5c32`（`INSTR-520-20261230-COLDSTARTV2 v2.1: 补 ③-bis 第三条误判`）；本令 blob sha1 为 `c1e9d0ef458446ebe93d2ca1c3a2ce9363f217f0`
- 判据真源：`verify/criteria/coldstartv2.json`（V-1~V-7）
- 开工两数：fetch 后 `A=0 B=6`，回滚 tag `pre-syncrefguard-20261230`→`d01d8d8...`，stash→rebase 追平 `c1a5966`；本单开工锚=`784a26b95efe24e068d8fecf83bda95cbb0b9a32`（SYNCREFGUARD G/H 段提交后）

## 【一 V-1~V-7 逐条取证】

### V-1 码表零撞车

票面 §1 附「现网已占码位」全表，逐码 `0…9` 带 `文件:行号`（七处脚本 + `join.sh` + `sync_ref.py`）：

- `0` 成功：`<REPO>/install.sh:64,65`、`<REPO>/protocol/bin/rules_gate.sh:54,179`、`<REPO>/protocol/bin/rules_fresh.sh:78`、`<REPO>/protocol/bin/sync_ref.py:189,206`、`<HUB>/protocol/bin/dlv.sh:80`、`<HUB>/protocol/bin/join.sh:42`
- `1` 通用失败/BEHIND：`<REPO>/install.sh:63,66,428,645`、`<REPO>/protocol/bin/rules_fresh.sh:87`、`<HUB>/protocol/bin/dlv.sh:102,103,126`
- `2` 缺件/usage/CANNOT：`<REPO>/install.sh:390`、`<REPO>/protocol/bin/rules_gate.sh:19,22`、`<REPO>/protocol/bin/rules_fresh.sh:51`、`<REPO>/protocol/bin/sync_ref.py:159`、`<HUB>/protocol/bin/dlv.sh:18,69,72`、`<HUB>/protocol/bin/join.sh:21`、`<REPO>/hooks/next_anchor.py:815,840`
- `3` 身份/令道/REF_DRIFT：`<HUB>/protocol/bin/dlv.sh:47,82`、`<HUB>/protocol/bin/join.sh:68`、`<REPO>/protocol/bin/sync_ref.py:216`
- `4` `POINTER_PAGE_GUARD`：`<REPO>/protocol/bin/sync_ref.py:183,193`；`<HUB>/protocol/bin/join.sh:28` 注（设备不符 4）
- `5` `NO_VERSION`/`FAIL`/身份卡不符/判定 FAIL：`<REPO>/protocol/bin/rules_gate.sh:57,182`、`<HUB>/protocol/bin/join.sh:53,77,133`、`<HUB>/audit/accept.sh:46,83`
- `6` `BOOT_STALE`/规则拉不到/判定 BLOCKED：`<REPO>/install.sh:251,252`、`<HUB>/protocol/bin/join.sh:81`、`<HUB>/audit/accept.sh:86`
- `7` `RULES_STALE`/next_anchor 硬态/HUB_ARTIFACT：`<REPO>/install.sh:265,268`、`<REPO>/hooks/next_anchor.py:785`、`<HUB>/audit/accept.sh:42`、`<HUB>/protocol/bin/join.sh:28` 注
- `8` `LIC_DENIED`：`<HUB>/protocol/bin/join.sh:28`
- `9` `KEY_DENIED`：`<HUB>/protocol/bin/join.sh:33`

票面 §2 冷启动闸错误码取空档 **40..49**（`40 COLD_NO_PROJ` / `41 COLD_IDENTITY_MISMATCH` / `42 COLD_RULES_BEHIND` / `43 COLD_USER_RULES_STALE` / `44 COLD_VERSION_DRIFT` / `45 COLD_HOOK_NOT_ACTIVE` / `46 COLD_GATE_STALE` / `47 COLD_PROTECTED_WIPE` / `49 COLD_CANNOT`；`0=COLD_PASS` 仅共用成功语义），与上表**撞车数 = 0**。v1 提案六处撞车逐条作废。

### V-2 断点可复跑

票面 §3 表内 C1~C8 每行均含 `文件:行号` + 一条可直接复制执行的命令 + 期望输出（变量 `<REPO>` / `<HUB>` / `$HOME` 在票面开头约定替换方法）：

| 断点 | 文件:行号 | 命令（摘要，票面 §3 全文可复制） | 期望输出 |
|---|---|---|---|
| C1 规则一致性 | `<REPO>/protocol/bin/rules_gate.sh:84-112`、`sync_ref.py:91-108` | `bash "$REPO/protocol/bin/rules_gate.sh"; python3 "$REPO/protocol/bin/sync_ref.py" --check` | `RULES_GATE PASS semver=v1.72` + `REF_OK sha256=f0097df278e5 bytes=147136` |
| C2 用户级三件 | `rules_fresh.sh:6-12,55-87` | `bash "$REPO/protocol/bin/rules_fresh.sh"` | `RULES_FRESH FRESH ... behind_streak=0` |
| C3 版本四处 | `<REPO>/VERSION`、`VERSION.json`、`DELIVERY-RULES.md:3` | `head -1 "$REPO/VERSION"; grep '^rules_version:' ...; grep '"semver"' ...` | `0.8.92-dev` / `v1.72` / `v1.72` |
| C4 身份卡 | `<HUB>/protocol/bin/identity-gate.sh:9,28`、`<HUB>/AGENTS.md` | `bash "$HUB/protocol/bin/identity-gate.sh" 520 "$HUB"` | rc=0，在册名=520 |
| C5 hooks 活性 | `$HOME/.codebuddy/hooks/.hook_heartbeat.json`、`hook_heartbeat.py:36,114` | `python3 "$HOME/.codebuddy/hooks/hook_heartbeat.py" --probe` 前后取 `calls` 增量 | 实测基线 `hit=14323/calls=76874/missed=0`，真实调用后 Δ≥1 |
| C6 runlog | `<REPO>/protocol/gates/runlog.jsonl`（140 行）、`_gate_log.py` | `wc -l "$REPO/protocol/gates/runlog.jsonl"; tail -1 ...` | 闸跑后行数 +1，末行四字段齐 |
| C7 `dlv.sh enter` | `<HUB>/protocol/bin/dlv.sh:18,47,69-82` | `bash "$HUB/protocol/bin/dlv.sh" enter 520 "$HUB"` | `ENTRY OK 可开工` rc=0 |
| C8 真源空壳护栏 | `<REPO>/protocol/DELIVERY-RULES.md:3`、`RULES.ref.json`、`sync_ref.py:91-108` | `python3 "$REPO/protocol/bin/sync_ref.py" --check; grep -c '正文不在这里' "$HUB/protocol/DELIVERY-RULES.md"` | `REF_OK` + `1` + 隔离副本裸 `--write` rc=4 |

### V-3 隔离纪律

票面 §4 明列并取证：

- `join.sh:114` 的 `> "$HUB/AGENTS.md"` 覆盖身份卡（E-6 实测 3125B→755B）；
- `join.sh` 尾部 `install-hook.sh` 写 `$HOME/.codebuddy/hooks/next_anchor.py`（E-6 实测输出 `HOOK OK 已安装 34ebbd27aba5` + 备份 `.bak.20261229232652`），在 `/tmp` 跑照样污染 `$HOME`；
- `<REPO>/install.sh:88` `SNAP_FILE="$HOME/.codebuddy/.520_state/deploy_snapshot.tar.gz"`、`:91-120` `deploy_snapshot()`、`:399` 调用；
- `<REPO>/protocol/bin/pull_rules.sh:13-21` 只支持 `--quiet`，`grep -c 'check-repo' = 0`。

规定复跑前备份 `$HOME/.codebuddy/hooks` 与 `.520_state`，**验收断言**：跑完 `join.sh` 后 `sha1sum "$HOME/.codebuddy/hooks/next_anchor.py"` 与跑前逐字相等（不等记 `COLD_PROTECTED_WIPE` rc=47）。

### V-4 owner 齐全

票面 §3 owner 列 + §5 分派表逐项标注：`C1/C3/C6/C8 中 <REPO> 内文件 owner=520`；`C2 用户级执行=本机环境（真源 owner=520）`；`C4 identity-gate.sh 与 <HUB>/AGENTS.md owner=audit、<REPO>/ENV_ID.json owner=520`；`C5 本机 hooks 与账本 owner=本机环境`；`C7 dlv.sh enter owner=audit`；`C8 判据 owner=audit、<REPO> 内实现 owner=520`。审计侧只出判据与 patch，不自任施工方仓内文件 owner。

### V-5 无误判残留

票面 §6 三条历史误判均标「历史误判 + 更正实测」：

1. `ai520` 全分支 0 命中 `144218B/9ae8cd72` → 当时未 fetch `ai520` 分支；实测 `origin/ai520` 的 `905f94c`（2026-12-29 21:39:18）确为 `144218B/9ae8cd72`，后一提交 `6c40e56` 为 `145472B/a813eaef`。原读数没错、方法有误。
2. 审计侧本机 `790 行 cc347e22` → 实为 **780 行 `457efe5e`**（`ian_130/zhiyuan-app-main/boot/hooks/next_anchor.py`），缺 `def _enforce_level`，硬态四符号 0 命中；520 本机现 876 行 `121c6bb3` 与真源一致。
3. 心跳账本 `~/.codebuddy/.hook_heartbeat.json` 不存在、探针没接、需注册进 `settings.json` → 路径错（实际 `$HOME/.codebuddy/hooks/.hook_heartbeat.json`），注册做法本身错（`hook_heartbeat.py` 是 `guard_cmd.py:671`、`parallel_guard.py:235`、`stop_guard.py:675`、`agent_turns_guard.py:70` 等 import 的模块，无参 fail-open「不记账」，挂 `PreToolUse` 只白跑 python）；实测 `--probe`：`hit=14323 / calls=76874 / missed=0`。票面明确禁止把 `hook_heartbeat.py` 挂进 `settings.json`。

### V-6 三态阈值

票面 §3 每行给出 SYNCED / BEHIND / CANNOT 阈值与对应命令输出，例如 C2：`FRESH_RC=0` → SYNCED，`FRESH_RC=1` → BEHIND，`FRESH_RC=2` → CANNOT（真源探不到不退化 BEHIND）；C5：`calls` 增量 Δ≥1 且 `missed=0` → SYNCED，连续 2 次真实调用 Δ=0 → BEHIND，账本不可读 → CANNOT；C6：目标仓非 520pro（如 hub）记 CANNOT 而非红。退出码映射见 §2（`SYNCED→0 / BEHIND→40..47 / CANNOT→49`）。

### V-7 零实现改动

开工锚 `784a26b95efe24e068d8fecf83bda95cbb0b9a32`；因审计侧追派 SYNCREFGUARD 修订令（B=2）已 stash→rebase 追平，票面提交 `bd81b06` 的父变为 `37851fa63a8cc2cd3f0163eca8adf1fba4da9948`；`sync_ref.py` / `install.sh` / `join.sh` / `accept.sh` / `VERSION.json` 一个字节未动；`git diff --stat 37851fa..bd81b06` 仅 `docs/方案/COLD-START生效闸-v2-20261230.md` 1 个文件 116 增 0 删；`git archive bd81b06 | sha256sum` = `30e0ec6aa34b896e4c54984d965562b330f7131d6fa9590e62d64022dbe9cedc`。

## 【二 未做与边界】

- 实现另派一单：本单**不写**冷启动闸代码、**不改** `settings.json`、**不注册** `hook_heartbeat.py`、**不实现** D-5 空壳护栏代码。
- `C7` 的 `dlv.sh` 参数以 hub 现网 usage 为准，520 仅作只读复核；`C4/C7` 中 hub 侧文件 owner=audit。

## 【三 卡点与自报】

卡点：无。COLDSTARTV2 票面提交时 pre-commit ④ 仓库级自检耗时较长，按 B-11 后台执行并等完成凭据，未前台死等、未 `--no-verify`。

## 【四 三态与未越权】

- `unknown: 0`；全部命令均为自跑原始输出，未照抄审计侧结论；三条历史误判均按更正后实测值入票。
- 未改 `docs/入单/` 令文、判据文件、hub 侧任何文件与 iAn / ai520 仓。
- 回滚点：`pre-syncrefguard-20261230`→`d01d8d8`，已演练 PASS。

## 【七 入池经验】

入池条目：0

```json
{
  "source_head": "bd81b067a9395c19de84e0e8504e019ecb4ade7f",
  "commands": [
    "git hash-object docs/入单/INSTR-520-20261230-COLDSTARTV2.md",
    "grep -nE '(sys\\.)?exit[[:space:]]+[0-9]+' install.sh protocol/bin/rules_gate.sh protocol/bin/rules_fresh.sh hooks/next_anchor.py",
    "python3 ~/.codebuddy/hooks/hook_heartbeat.py --probe",
    "python3 secret_scan.py --staged --strict",
    "git diff --stat 37851fa..bd81b06"
  ],
  "observed_output": [
    "c1e9d0ef458446ebe93d2ca1c3a2ce9363f217f0 / 134 行",
    "码 0..9 七处 + join.sh + sync_ref.py 全占，冷启动空档 40..49 撞车数 0",
    "hit=14323 / calls=76874 / missed=0（账本在 ~/.codebuddy/hooks/.hook_heartbeat.json）",
    "✓ 未发现明文密钥 [default]",
    "1 file changed, 116 insertions(+) —— 仅 docs/方案/COLD-START生效闸-v2-20261230.md"
  ],
  "minimal_repro": "在 520pro HEAD=bd81b06 核对票面 §1 码表与 §3 八断点命令；执行 hook_heartbeat.py --probe 得 calls 增量，并跑 git diff --stat 37851fa..bd81b06 验零实现改动"
}
```

卡点自报：详见【三】。
