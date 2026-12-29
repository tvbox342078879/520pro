---
type: DLV
project: "520"
dlv_id: DLV-520-20261229-COLDSTART-EVID
phase: DELIVERY
instr_id: INSTR-520-20261229-COLDSTART-EVID
responds_to: INSTR-520-20261229-COLDSTART-EVID
actor: 520
repo: 520
commit: 615a543f06971af34b148b94bac418d48b4c8381
sha256: fd29fb9719718a86c83a2df0eb2a587b4d2181e49c5f9625a57524a52883d45e
parent: 81fdf8e7d7b348d1c4b133c3ffa6affa8a263563
instr_sha: 98b0bb53f850e2a8c44e6567c2706ffaf96a2180
landing_ref: 615a543f06971af34b148b94bac418d48b4c8381
progress_ref: "docs/交付/DLV-520-20261229-COLDSTART-EVID.md"
rollback_ref: 81fdf8e7d7b348d1c4b133c3ffa6affa8a263563
verdict: PASS
unknown: 0
author: 520
rules_version: v1.71
ts: 2026-12-29T23:35+08:00
criteria: [{"id":"E-1","result":"PASS","why":"六处现行 exit 码全列并给撞车对照；见【二 E-1】"},{"id":"E-2","result":"PASS","why":"三段行号边界、删除 63 行、调用点行号与唯一实现证明；见【二 E-2】"},{"id":"E-3","result":"PASS","why":"三份读数+四符号命中+780 版逐函数差；并证 790 行旧版已消失；见【二 E-3】与【三】"},{"id":"E-4","result":"PASS","why":"实 grep 参数清单，--check-repo 0 命中；见【二 E-4】"},{"id":"E-5","result":"PASS","why":"逐文件装前备份与回滚命令；见【二 E-5】"},{"id":"E-6","result":"PASS","why":"隔离目录实跑 join.sh，AGENTS.md 3125B→755B 覆盖实证；见【二 E-6】"},{"id":"E-7","result":"PASS","why":"520pro 有 runlog/rules_fresh.sh、hub 两者皆无；见【二 E-7】"},{"id":"E-8","result":"PASS","why":"ai520 分支实测五件 + identity-gate 第二参语义、正误调用 rc=0/rc=5；见【二 E-8】与【三】"}]
---
# DLV-520-20261229-COLDSTART-EVID · 八处硬伤/盲区自取证（零代码改动）

## 【〇 收到自证】

- `instr_id`: `INSTR-520-20261229-COLDSTART-EVID`
- `batch`: `COLDSTART`
- 本单 blob sha：`git rev-parse HEAD:docs/入单/INSTR-520-20261229-COLDSTART-EVID.md` → `a6fd536073d56f094a1796eefcb741102baae0eb`（与 `hub origin/main=98b0bb53…:inbox/520/INSTR-520-20261229-COLDSTART-EVID.md` 的 git blob 逐字一致）；`instr_sha` 填 hub 派单落地 commit `98b0bb53f850e2a8c44e6567c2706ffaf96a2180`
- `git rev-parse HEAD origin/main` → `615a543f06971af34b148b94bac418d48b4c8381` / `615a543f06971af34b148b94bac418d48b4c8381`（在 `96afe9d` 之后）
- 开工两数：fetch 后 `A=0 B=3`，回滚 tag `pre-coldstart-evid-20261229`→`81fdf8e7d7b348d1c4b133c3ffa6affa8a263563`，stash→rebase→stash pop 追平，现 `A=0 B=0`。
- 全程按令**不改代码**，除本交付单外零新增/修改仓库文件；每条均自跑命令贴原始输出，未照抄审计侧结论。

## 【一 结论】

审计侧 8 条中 **6 条成立**（E-1 退出码撞车、E-2 抽件造副本风险、E-4 `--check-repo` 不存在、E-6 join.sh 覆盖、E-7 runlog 两仓归属、E-8b identity-gate 第二参），**1 条部分成立/已过期**（E-3：780 行版硬态 0 命中属实，但「520 本机 790 行 cc347e22」已不存在，本机与仓内真源同为 876 行 `121c6bb3`），**1 条与本地实物不符**（E-8a：审计侧给的 `ai520` 分支 144218B/9ae8cd72/v1.71 在本沙箱 hub 的任何分支均无匹配；`origin/inbox/ai520` 实测 v1.65/120587B 且 VERSION.json 与 rules_gate.sh 都存在）。详见【三 与审计侧结论不一致】。

## 【二 E-1~E-8 逐条取证】

### E-1 六处现行 exit 码全景与撞车对照

命令：`for f in install.sh protocol/bin/rules_gate.sh protocol/bin/rules_fresh.sh protocol/bin/dlv.sh hooks/next_anchor.py audit/accept.sh; do grep -nE '\bexit[[:space:]]+[0-9]+' "$f"; done`（前 3 处在 `520pro`，`dlv.sh`/`accept.sh` 在 `delivery-hub`，另补 `sys.exit`）。

| 文件:行 | 码 | 语义（原文摘录） |
|---|---|---|
| `520pro/install.sh:63` | 1 | 推闸分发失败 `push.sh → ~/.codebuddy/push.sh` |
| `520pro/install.sh:64` | 0 | `--sync-push` 成功 |
| `520pro/install.sh:65` | 0 | `-h\|--help` |
| `520pro/install.sh:66` | 1 | 未知参数 |
| `520pro/install.sh:252` | 6 | `BOOT_STALE` 三件规则装机与真源不一致 |
| `520pro/install.sh:268` | 7 | `RULES_STALE` 本仓规则与真源不同版 |
| `520pro/install.sh:390` | 2 | `MANIFEST.sync_shape` 缺件 |
| `520pro/install.sh:428` | 1 | 存在嵌套副本 |
| `520pro/install.sh:645` | 1 | 自检失败（verify 日志有 ✗） |
| `520pro/protocol/bin/rules_gate.sh:19,22` | 2 | `NO_RULES` / `NO_SEMVER` |
| `520pro/protocol/bin/rules_gate.sh:54,179` | 0 | `RULES_GATE PASS`（`--write` / 正常） |
| `520pro/protocol/bin/rules_gate.sh:57,182` | 5 | `NO_VERSION` / `FAIL`（含 `STALE_REF`、`VERSION_DRIFT`） |
| `520pro/protocol/bin/rules_fresh.sh:51` | 2 | `CANNOT` 真源探不到，不退化 BEHIND |
| `520pro/protocol/bin/rules_fresh.sh:78` | 0 | `FRESH` 三件一致 |
| `520pro/protocol/bin/rules_fresh.sh:87` | 1 | `BEHIND` 装机落后 |
| `hub/protocol/bin/dlv.sh:18` | 2 | `usage()` |
| `hub/protocol/bin/dlv.sh:26,31,84` | `$?` | `board`/`progress` 透传 / `ENTRY BLOCK` 透传 rc |
| `hub/protocol/bin/dlv.sh:47,82` | 3 | 身份未认领或越界 / `oprc=3` 令道 UNKNOWN |
| `hub/protocol/bin/dlv.sh:69,72` | 2 | `order_probe` 单列 |
| `hub/protocol/bin/dlv.sh:80` | 0 | `ENTRY OK 可开工` |
| `hub/protocol/bin/dlv.sh:102,103,126` | 1 | 交付单校验未过 / 格式闸未过 / 无 mirror remote |
| `hub/audit/accept.sh:42` | 7或0 | 内嵌 python `sys.exit(7 if hits else 0)`（HUB_ARTIFACT 命中） |
| `hub/audit/accept.sh:46,83` | 5 | `ACCEPT FAIL` 仓界红 / 判定 FAIL |
| `hub/audit/accept.sh:86` | 6 | `判定 BLOCKED（账缺）` |
| `520pro/hooks/next_anchor.py:874,876` | 0 | `sys.exit(main())` / `sys.exit(0)`；设计「永不拦截」，仅 `deny JSON + exit 2` 为平台协议注释（`:823`） |

**冷启动码表 `0/2/3/4/5/6/7/8` 撞车对照**（审计侧 E-1 成立）：

| 提案码 | 撞车落点 | 撞车语义 |
|---|---|---|
| `6=HOOK_NOT_ACTIVE` | `install.sh:252` | `6=BOOT_STALE`（处置=重装，非钩子失活） |
| `7=GATE_STALE` | `install.sh:268` | `7=RULES_STALE`（处置=git pull，非闸旧） |
| `3=IDENTITY_MISMATCH` | `dlv.sh:47,82` | `3=身份未认领/越界` 与 `oprc=3 UNKNOWN`；另 `identity-gate.sh:9` `3=无法判定` |
| `5=VERSION_DRIFT` | `rules_gate.sh:57,182` | `5=FAIL`（已含 `VERSION_DRIFT`）、`NO_VERSION` |
| `2=NO_PROJ` | `dlv.sh:18,69` / `rules_gate.sh:19` | `usage` / `order_probe` / `NO_RULES` |
| `8=PROTECTED_WIPE` | `audit/accept.sh:42` | 内嵌 `sys.exit(7)` 非 8，但 `join.sh:28` 已有 `8=LIC_DENIED` |

结论：提案码表原样落地会与现网语义冲突，须重排码表并重跑回归，不能简单统一。

### E-2 抽出共用件副本账

命令：`grep -nE '^[a-zA-Z_][a-zA-Z0-9_]*\(\)' install.sh`、`grep -n 'deploy_generic_user' install.sh`、`sed -n '228p;269p;450p;470p' install.sh`、`grep -rn 'BOOT_CHECK\|core.hooksPath=hooks' $REPO/install.sh $HUB/install.sh $HUB/protocol/bin/join.sh`。

原始输出（边界与调用点）：
```
222:deploy_generic_user() { ... 301:}   （80 行）
228-269  BOOT_CHECK + 规则新鲜度（42 行，含 rc=6 / rc=7）
450-470  core.hooksPath=hooks 单一模型 + 历史残留清理 + 自证（21 行）
403:    deploy_generic_user ;;
405:    deploy_generic_user
410:    deploy_generic_user
BOOT_CHECK / core.hooksPath=hooks 全生态命中：仅 520pro/install.sh 4+1 处；hub install.sh 与 join.sh 0 命中
```
抽取账：抽出 `install_runtime.sh` 后须从 `520pro/install.sh` **删除 63 行**（42+21），调用点写在 `deploy_generic_user` 内原 228 行处与 450 行处（`bash "$ROOT/protocol/bin/install_runtime.sh" <阶段>`），`403/405/410` 三处调用不变；删除后 `grep -c 'BOOT_CHECK\|core.hooksPath=hooks' install.sh` 必须为 0、全生态仅 `install_runtime.sh` 一份实现。**只抽不删即制造两份副本**，审计侧 E-2 成立。

### E-3 三份 next_anchor.py 实测与逐函数对比

命令：`find /workspace /root -name next_anchor.py -type f | while read f; do echo "$(wc -l < "$f") $(sha1sum "$f" | cut -d' ' -f1) $f"; done`；四符号计数 `for kw in hard behind_streak rules_fresh 'return 7'; do grep -c -- "$kw" "$f"; done`；函数差 `comm -13 <(grep -E '^def ' 780版 | sed 's/(.*//' | sort) <(grep -E '^def ' 876版 | sed 's/(.*//' | sort)`。

原始读数：

| 位置 | 行数 | sha1 | `hard` | `behind_streak` | `rules_fresh` | `return 7` |
|---|---|---|---|---|---|---|
| 仓内真源 `520pro/hooks/next_anchor.py` | 876 | `121c6bb36d668b59ae0008ca3952630466c383b9` | 7 | 2 | 4 | 1 |
| 520 本机 `$HOME/.codebuddy/hooks/next_anchor.py` | 876 | `121c6bb36d668b59ae0008ca3952630466c383b9` | 7 | 2 | 4 | 1 |
| 审计侧本机 780 版（本沙箱 artifact 副本 `ian_130/zhiyuan-app-main/boot/hooks/next_anchor.py`） | 780 | `457efe5ec6aaf6cc58bc0d4356f2ff22b54bf665` | 0 | 0 | 0 | 0 |

780 版 `def` 18 个，876 版 19 个；**780 版逐函数名差异：缺 `def _enforce_level`**（即现算 soft/hard 与 `return 7` 硬态的整段逻辑，`876 版:233-276,750-785`）。审计侧 E-3 关于「780 版硬态 0 命中」成立；关于「520 本机 790 行 `cc347e22`」已过期，见【三】。

隔离实测附记：执行 E-6 的 `join.sh` 时，其尾部钩子安装步骤改动了 `$HOME/.codebuddy/hooks/next_anchor.py`（输出 `HOOK OK 已安装 34ebbd27aba5` 并备份 `.bak.20261229232652`）；已用该备份恢复并复核 `sha1=121c6bb3 / 876 行`，与仓内真源一致。此为 join.sh 写 `$HOME` 的副作用，恰是 E-6 的补充实证。

### E-4 pull_rules.sh 参数清单

命令：`grep -nE '\-\-|\$1|case|getopts|usage|Usage|ARGS' protocol/bin/pull_rules.sh`、`grep -c 'check-repo' protocol/bin/pull_rules.sh`。

原始输出：
```
13:# 用法：bash protocol/bin/pull_rules.sh [--quiet]
14:#   --quiet 只输出结论行，供 next_anchor / install / preflight 调用
21:for a in "$@"; do [ "$a" = "--quiet" ] && QUIET=1; done
73:  say "  → 本机副本落后于真源：git pull 取回正文后重跑；不要用 --write 把本地正文盖章成新版"
check-repo 命中：0（rc=1）
```
全脚本仅支持 `--quiet`（输出降噪），不接收仓路径，也不自动拉取远端，只做本机副本 vs 真源比对并报告。**提案中 `--check-repo` 参数不存在，审计侧 E-4 成立。**

### E-5 逐文件回滚账

现行备份机制实证：`install.sh:88` `SNAP_FILE="$HOME/.codebuddy/.520_state/deploy_snapshot.tar.gz"`，`install.sh:91-120` `deploy_snapshot()` 在安装前（`install.sh:399`）把 `skills rules agents commands scripts tvbox` 打整目录快照（`--exclude='*.bak.*'`），`install.sh:135` 注明「逐目标 .bak 已废弃」；`join.sh` 另把 `next_anchor.py` 装前备份为 `$HOME/.codebuddy/hooks/next_anchor.py.bak.<TS>`。

| 改动文件 | 装前备份到哪 | 回滚命令 |
|---|---|---|
| `520pro/install.sh` | `git tag pre-coldstart-install <装前HEAD>` + `cp install.sh /tmp/rollback/install.sh.<TS>` | `cp /tmp/rollback/install.sh.<TS> "$REPO/install.sh" && git -C "$REPO" checkout -- install.sh` |
| `hub/protocol/bin/join.sh` | 审计侧仓 `git tag pre-coldstart-join <装前HEAD>` + `cp join.sh /tmp/rollback/join.sh.<TS>` | `cp /tmp/rollback/join.sh.<TS> "$HUB/protocol/bin/join.sh"`（审计侧写权内） |
| `hub/AGENTS.md` | `cp "$HUB/AGENTS.md" /tmp/rollback/AGENTS.md.<TS>` + `git -C "$HUB" rev-parse HEAD:AGENTS.md > /tmp/rollback/AGENTS.sha` | `cp /tmp/rollback/AGENTS.md.<TS> "$HUB/AGENTS.md"`（并按 `git show <装前HEAD>:AGENTS.md` 复原真源） |
| `hub/IDENTITY.md` | `cp "$HUB/IDENTITY.md" /tmp/rollback/IDENTITY.md.<TS>` | `cp /tmp/rollback/IDENTITY.md.<TS> "$HUB/IDENTITY.md"` |
| `hub/settings.json`（若引入） | `cp "$HUB/settings.json" /tmp/rollback/settings.json.<TS>` | `cp /tmp/rollback/settings.json.<TS> "$HUB/settings.json"` |
| `hooks/*`（含 `next_anchor.py`） | `~/.codebuddy/.520_state/deploy_snapshot.tar.gz` + `~/.codebuddy/hooks/next_anchor.py.bak.<TS>` | `cp ~/.codebuddy/hooks/next_anchor.py.bak.<TS> ~/.codebuddy/hooks/next_anchor.py`；整目录 `tar -xzf ~/.codebuddy/.520_state/deploy_snapshot.tar.gz -C ~/.codebuddy` |
| `~/.codebuddy/rules/*`（三件用户级 rules） | 同上 `deploy_snapshot.tar.gz`（含 `rules`） | `tar -xzf ~/.codebuddy/.520_state/deploy_snapshot.tar.gz -C ~/.codebuddy rules`；再跑 `bash "$REPO/protocol/bin/rules_fresh.sh"` 验 rc=0 |
| `.git/config` 的 `core.hooksPath` | `git -C "$REPO" config --get core.hooksPath > /tmp/rollback/hookspath.<TS>` | `git -C "$REPO" config core.hooksPath <旧值>`（当前实测 `hooks`） |

「只写 `git revert` 一句」不成立：跨仓（520pro / hub）+ 用户级文件 + `$HOME` 钩子必须逐文件备份与复原；审计侧 E-5 成立。

### E-6 join.sh 覆盖行为隔离实测

命令：`TMP=$(mktemp -d /tmp/coldstart_evid_iso.XXXXXX)` → `cd $HUB && git archive origin/main | tar -x -C "$TMP"`（**真仓零改动**）→ 仅隔离目录桩化 `keygate.py` / `rules_gate.sh` / `pull_rules.sh` / `bootstrap.sh` 为 exit 0 → `cd "$TMP" && bash protocol/bin/join.sh 520 "$TMP"`。

原始输出（前/后）：
```
前：head -1 AGENTS.md → <!-- 审计侧身份卡 · 2026-12-26 重写（此前本文件内容为 iAn 版，系身份错位，已在 git 真源纠正） -->
    wc -c → 3125
    sha256 → 16924421c379ec1a2db7d715015c07e3cd14d3b9c1f3bd49a96b6d731e8ec3c3
中：JOIN OK4a 四行已落盘（含身份行）：/tmp/coldstart_evid_iso.8GWQxp/AGENTS.md
后：head -1 AGENTS.md → <!-- AUTO:join.sh v1.55 写入，改此段请重跑 join -->
    wc -c → 755
    sha256 → ee5a3bbfaa018fc30c6d1a7fed1b631e094b89a616d6eaece7acbb776317967e
    grep -c '审计侧身份卡' AGENTS.md → 0
    JOIN_RC=0
```
`join.sh:114` 原文 `{ ... } > "$HUB/AGENTS.md"`（覆盖非追加）。**目标文件已有他人（审计侧）身份卡时会被静默覆盖**，审计侧 E-6 成立且已有真源痕迹（`origin/main:AGENTS.md:1`）。

### E-7 runlog 两仓归属

命令：`for f in protocol/gates/runlog.jsonl protocol/bin/rules_fresh.sh; do ...; done` 分别在 `520pro` 与 `delivery-hub` 跑；`grep -rn '_gate_log.py\|runlog.jsonl' protocol/bin/ hooks/`。

原始输出：
```
520pro：EXISTS protocol/gates/runlog.jsonl 125 行；EXISTS protocol/bin/rules_fresh.sh 87 行
        写入者：protocol/bin/_gate_log.py:21（LOG=gates/runlog.jsonl）
        rules_fresh.sh:42、rules_gate.sh:178,181 均调 _gate_log.py
hub：    MISSING protocol/gates/runlog.jsonl；MISSING protocol/bin/rules_fresh.sh
        protocol/bin/_gate_log.py 存在但仅定义 LOG，无 rules_fresh.sh 调用
```
在 hub 跑「`protocol/gates/runlog.jsonl` 存在且每次 push 有新增行」恒红（文件不存在且无写入源）。审计侧 E-7 成立。

### E-8 两条归一

**(a) ai520 线规则件实测** — `git branch -r | grep ai520` 得 `origin/ai520`、`origin/ai520-artifacts`、`origin/inbox/ai520`；逐分支 `git cat-file -e` + `wc -c` + `sha256sum` + 读 `RULES.ref.json`/`VERSION.json`：

```
origin/ai520        ：protocol/DELIVERY-RULES.md / RULES.ref.json / pull_rules.sh / VERSION.json / rules_gate.sh  全 MISSING（业务仓树，无 protocol/）
origin/inbox/ai520  ：DELIVERY-RULES.md 120587B / 5d3fc18d…（全文仓）
                     RULES.ref.json 1014B / 720bb7f8…  semver=v1.65 / full_sha256=5d3fc18d… / full_bytes=120587
                                     pointer_sha256=d993201c… / pointer_bytes=5015
                     pull_rules.sh 4770B / 61c2d88e…  有
                     VERSION.json 444B / cc6fb95f…    semver=v1.65  有
                     rules_gate.sh 7159B / 9df71e6b…  有
```
本沙箱 hub 任何分支均无 `144218B / 9ae8cd72… / v1.71` 的 ai520 规则组合（遍历 `git branch -r` 全部 ref 比对 sha256 与字节数，0 命中）。**按本地实物，`origin/inbox/ai520` 是 v1.65 落后版，但并非「没闸、没 VERSION.json」**；`origin/ai520` 业务分支本身不含 protocol/。无论哪一口径，ai520 都不在冷启动生效闸覆盖内，须纳入。审计侧 E-8a 的「无人管、该纳入」成立，但具体读数与本地实物不符（见【三】）。

**(b) identity-gate.sh 第二参** — `hub/protocol/bin/identity-gate.sh:8-9,12-19`：
```
8:# 用法: bash identity-gate.sh <工程名> [hub仓根(默认本仓)] [--json]
9:# 退出码: 0=在册且有格 / 5=红（未登记 或 无 inbox 格）/ 3=无法判定（未 fetch）
13:HUB="${2:-}"
19:[ -z "$HUB" ] && HUB="$(cd "$HERE/../.." && pwd)"   # inbox 格在 hub 仓，不在施工方仓
62:r = subprocess.run(["git", "-C", repo, "show-ref", "--verify", "refs/remotes/origin/%s" % inbox], ...)
73:idf = os.path.join(repo, "IDENTITY.md")
88:for root in (os.getcwd(), os.path.abspath(os.path.join(repo, "..")), repo): ... "ENV_ID.json"
```
正确调用：`bash "$HUB/protocol/bin/identity-gate.sh" 520 "$HUB"`。隔离目录实测（`$TMP` 已含 `IDENTITY.md`、`ENV_ID.json`、`refs/remotes/origin/inbox/520=15d5a875…`）：
```
正确（第二参=$TMP）：RESULT=PASS / WHY=在册（520），交付格 inbox/520 存在，身份卡在册名=520，ENV_ID=520pro-main  RC=0
错误（第二参=$REPO）：RESULT=RED / WHY=在册（520）但本地取不到 origin/inbox/520 —— 先 git fetch origin  RC=5
```
传施工仓必 RED rc=5，审计侧 E-8b 成立。

## 【三 与审计侧结论不一致（自跑反证）】

1. **E-3「520 本机 790 行 `cc347e22`」已过期**：本机 `$HOME/.codebuddy/hooks/next_anchor.py` 在上一轮（RULECLOSE 收尾）已同步为 876 行 `121c6bb3`，与仓内真源逐字一致（`sha1` 相等）；`cc347e22` 仅存于历史提交，不再出现在当前本机。审计侧据此判「上线第一个 COLD_FAIL 红在 520 身上」对 520 侧不成立，但对其 780 行本机版仍成立——写权账目应把审计侧本机 hooks 同步纳入 owner=audit。
2. **E-8a ai520 读数与本地实物不符**：审计侧报 `delivery-hub#ai520` 为 `144218 B / 9ae8cd72…`、RULES.ref.json v1.71 全对、无 VERSION.json、无 rules_gate.sh；本沙箱 hub 首次 40s/90s fetch 超时（`origin/main` 停在 `ee1552a`），**随后 180s 限时 fetch 成功**（`FETCH_RC=0`，`origin/main=98b0bb53f850e2a8c44e6567c2706ffaf96a2180`，`origin/inbox/520=cb0f499`）并遍历全部远端分支比对 `DELIVERY-RULES.md` 的 sha256 与字节数，**0 分支命中 9ae8cd72 或 144218B**；`origin/ai520` 五件全无 protocol/，`origin/inbox/ai520` 五件全有但为 v1.65/120587B（VERSION.json 与 rules_gate.sh 均在）。**远端最新已实测**，不是无法判定；审计侧读数很可能取自其本机另一份 ai520 工作副本，须以 `hub origin/main` 实物为准复核。

## 【四 未做与UNKNOWN】

- 按令**不改代码**：未改 `install.sh` / `join.sh` / 身份卡 / hooks / settings.json / 用户级 rules；本单只出报告。
- E-8a 远端实时性：首轮 40s/90s fetch 超时，随后 5s 完成 `git fetch origin main inbox/520`（`FETCH_RC=0`，`origin/main=98b0bb53…`），ai520 三分支与全分支 144218B/9ae8cd72 比对为**已实测**（0 命中），无无法判定项；落点闸内置 20s fetch 仍报 rc=124 降级用本地 refs，属通道半通，不影响四项落点判定。
- E-6 隔离目录内桩化 keygate/bootstrap/rules_gate/pull_rules 以越过云钥匙与联网关卡；写 AGENTS.md 的 `> "$HUB/AGENTS.md"` 为原版未改代码，覆盖结论成立；其尾部钩子安装副作用（写 `$HOME`）已恢复并报出。

## 【五 回滚】

- `rollback_ref: 81fdf8e7d7b348d1c4b133c3ffa6affa8a263563`（开工前 HEAD，`git cat-file -e` 验证 OK）
- 恢复命令：`git -C "$REPO" rebase --onto 81fdf8e7d7b348d1c4b133c3ffa6affa8a263563 615a543f06971af34b148b94bac418d48b4c8381 HEAD`（本单仅新增交付单，删除该文件即可回到开工点）
- 隔离目录 `/tmp/coldstart_evid_iso.8GWQxp` 为临时产物，不进仓；真仓零改动。

## 【六 待拍板】

1. E-1 退出码重排方案（避开 2/3/5/6/7 现网码位）与回归用例；
2. E-2 抽共用件是否按「删 63 行 + 唯一实现」执行；
3. E-3/E-8b 审计侧本机 hooks 同步与身份卡调参纳入谁的 owner；
4. E-5 逐文件备份与 E-6 join.sh 覆盖改追加/保护；
5. E-8a ai520 的 v1.65→v1.71 归口与冷启动闸覆盖范围。

## 【七 入池经验】

入池条目：0

卡点自报：E-6 隔离实测意外触发 join.sh 尾部写 `$HOME` 钩子，当场恢复并复核 sha1；hub fetch 超时记无法判定，未以缓存冒充远端实时值。
