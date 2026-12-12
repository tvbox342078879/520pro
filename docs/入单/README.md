# 入单：本仓施工令唯一读取入口

本目录随 `520pro` 仓库一起检出，是 520Pro 新会话、换机和换模型后的施工令入口。

## 开工动作

1. 读 `docs/handoff_latest.md`，确认 `ENV_ID.json` 身份、当前主线和机检实数。
2. 按本目录中的令单编号与交接摘要对齐；没有新令时停在当前主线，不另找外部仓补令。
3. 令单中的路径均按本仓根目录解释；交付仍按既有交付规程执行。

## 收令（依赖 pull 一次，非开工前置）

```bash
HUB_TOKEN=<只读token> bash protocol/bin/pull_instr.sh 520 "$(git rev-parse --show-toplevel)"
```

`pull_instr.sh` 从 hub `inbox/520` 拉 `INSTR-*/NOTICE-*/RK-*` 落到本目录；没 token 时只提示不阻断。

## 边界

- 不再 fetch、show 或读取外部 `delivery-hub` 的 `origin/inbox/520` **作为开工前置条件**；开工只读本仓。新令由 `pull_instr.sh` 落到本目录（收令依赖 pull 一次，090 §T1）。
- 外部 hub 不是新机器开工的硬依赖；缺外部 clone 不得阻塞读取本仓令单。
- **这里只放收到的令**（089-T1 收令口）：本目录只放 `INSTR-*.md` 施工令（供 `verify/instr_intake_guard.py` 扫 `ts` 判令龄）；交付单/回执放 `docs/交付/`，不混放。令单正文由对应责任方写入本仓并提交，不把历史会话或口头记忆当令单真源。
- 令到即响应：收到令后在 `docs/交付/` 落带 `responds_to: <INSTR-ID>` 的回执，否则超 `--hours`（默认 24h）未响应由 `instr_intake_guard` 判 BLOCK。入口（`protocol/bin/dlv.sh enter`）与出口（`hooks/stop_guard.py`）两处都接了该闸令龄会自己喊。
