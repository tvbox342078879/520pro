# 520 常驻入口 · 开工契约

> **唯一开工入口**：本文件（`AGENTS.md`）是 520 唯一开工入口，顺序固定 **收令 → 判据 → 交单**；其余自称"入口/总入口"的文件一律只作指针（INSTR-096 §2）。
> **真源归属**：本仓（`520pro`）是规则与判据**真源**——`通用层/rules/*`（core-8 / 施工纪律 / 判定真源）与 `verify/*` 为唯一权威；iAn / AppV2 仓内 `boot/judge/` 是**只读镜像**（`judge_sync` 单向覆盖），改判据只改本仓，镜像随同步重盖。
> 依据：INSTR-089/090/092/096（令道收归本仓 `docs/入单/`、治理件入仓、开工入口与真源归属声明）、D-32.7 附（v1.17 开工词/查词表）、INSTR-520-20261210-019 §一/三/四/五（判据前置）。
> 落点：`AGENTS.md`（本仓根，随仓持久，不依赖沙箱家目录）。
> **口径（090 §T1 原文）**：开工**不依赖** hub，收令**依赖 pull 一次**。hub 只是投递渠道，令最终落在本仓 `docs/入单/`；开工只读本仓。路径用 `<仓库根>` 占位，运行时以 `git rev-parse --show-toplevel` 定位，**不写死个人绝对路径**（`secret_scan --strict` 拒个人绝对路径入版本库）。
> **开工入口唯一性（093 D1）**：本文件是唯一开工契约，顺序固定 **收令（§一）→ 判据（§二）→ 交单（§六）**。`docs/入单/README.md` 已降级为目录说明、只指向本文件；其余自称"唯一入口/总入口"的文件一律改为指针。新机只看本文件即可走到收令。

## 一 开工词（开工 / 施工 / 继续 / 接着干 / 开始）

**第一条命令就是读本仓令单**（本仓自足；外部 hub 不是开工前置）——不思考、不读旧锚点、不建任务分工、不说"没有待办"：

```bash
# 开工第一条：本仓自足（090 §T1 指定）
bash "$(git rev-parse --show-toplevel)/protocol/bin/bootstrap.sh" 520
# 令在哪：docs/入单/   收新令（依赖 pull 一次）：bash protocol/bin/pull_instr.sh 520 "$(git rev-parse --show-toplevel)"
```

无仓时先 clone 本仓，再跑上面这条。**开工不 fetch/show 外部 hub 的 `origin/inbox/520`；只有"收新令"时经 `pull_instr.sh` pull 一次落到本目录。**

读令后**一行报三数**，不许写叙述：

```
令入口=docs/入单 ｜ 最新令=<INSTR-ID 或 DLV-ID> ｜ 自仓 HEAD=<sha>
```

**读令失败处理顺序**（不许跳步，不许直接回"无可施工待办"）：

1. `git rev-parse` fatal → 判"无仓"，先 clone 本仓；
2. `docs/入单/` 只有 README 无令单 → 跑一次 `pull_instr.sh` 收令；仍无则读 handoff 当前主线，确认无新令后停；
3. 令单 ts 不可解析 → 写 `UNKNOWN` 并停，不许猜待办。

## 二 开工第二条命令（019 §一 · 判据前置）

```bash
bash "$(git rev-parse --show-toplevel)/protocol/bin/preflight.sh" \
  "$(git rev-parse --show-toplevel)/docs/交付/PROGRESS.json" <项ID> "$(git rev-parse --show-toplevel)"
```

preflight 已版本化进仓（`protocol/bin/preflight.sh`），不再从外部 hub 取。**它同时是开工入口闸**（INSTR-092 重做版）：先 `sync_guard --fetch`（无网/STALE 只告警）再 `instr_intake_guard`（超期未响应令判 BLOCK，rc=2 直接停手）；`PREFLIGHT_SKIP_INTAKE=1` 仅供审计复核显式逃生，用了要写进回执。`cmd:` 判据真跑一次并打 `改前 rc`；`file:line` 判据直接打印那行代码；evidence 为空打 `NO_EVIDENCE`；该项已 PASS 劝你别开。**此刻还不许改代码。**

## 三 三行复述（019 §三 · 每次开工都发，三十秒）

```
做什么：<一句话>
算完的标准：<preflight 打出来的判据原文>
产物路径：docs/交付/logs/<DLV-ID>/
```

## 四 停手三条（019 §五）

同一判据连红 3 次停；15 分钟无命令产出停；同一错重试 2 次仍红 → `UNKNOWN` + 原文，停。

## 五 边界

只动自有仓与 `docs/交付/`；不改 `protocol/`；不改 `/etc/hosts`；不自发产物区文件。

## 六 交单（093 D1：收令 → 判据 → 交单，第三站）

1. 回执落 `docs/交付/DLV-520-<日期>-<号>.md`，front-matter 必带 `responds_to: <INSTR-ID>`（多令合并写全）。
2. 每条以 **命令 + 真实 rc + 原样输出（≤20 行）+ 结论** 形式记账；没有实跑的不许写 PASS（B-02/B-13）。
3. 推闸唯一正门 `bash protocol/bin/push.sh origin main`，`SELFCHECK_CMD` 必填且**必须指带豁免入口** `bash verify/selfcheck_push.sh`（内部 = `precommit_baseline.py --check`，与 commit 闸同一把尺；INSTR-110 C1）。禁填裸 `bash verify.sh --repo-only`（那是另一把尺：baseline.json 7 条不含存量红，会把存量红判"基线外新增"→rc=2 误锁推送，造成 commit 能过、push 被同一批红拦住）。不裸 push、不用 `--no-verify`。
4. 交付单同步归档到资料库 03-520Pro，回执带 `node_id`；推码与归档两头都做完才算交付。
