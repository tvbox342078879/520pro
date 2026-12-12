# 520 常驻入口 · 开工契约

> 依据：INSTR-089/090/092（令道收归本仓 `docs/入单/`、治理件入仓）、D-32.7 附（v1.17 开工词/查词表）、INSTR-520-20261210-019 §一/三/四/五（判据前置）。
> 落点：`AGENTS.md`（本仓根，随仓持久，不依赖沙箱家目录）。
> **口径（090 §T1 原文）**：开工**不依赖** hub，收令**依赖 pull 一次**。hub 只是投递渠道，令最终落在本仓 `docs/入单/`；开工只读本仓。路径用 `<仓库根>` 占位，运行时以 `git rev-parse --show-toplevel` 定位，**不写死个人绝对路径**（`secret_scan --strict` 拒个人绝对路径入版本库）。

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

preflight 已版本化进仓（`protocol/bin/preflight.sh`），不再从外部 hub 取。`cmd:` 判据真跑一次并打 `改前 rc`；`file:line` 判据直接打印那行代码；evidence 为空打 `NO_EVIDENCE`；该项已 PASS 劝你别开。**此刻还不许改代码。**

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
