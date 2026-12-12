# 入单：施工令落盘目录

> **开工入口只有一个：仓根 `AGENTS.md`**（唯一开工契约：收令 → 判据 → 交单）。本目录不是第二入口，只存放**收到的令**；开工不必先读本文件。
>
> 本目录随 `520pro` 仓库一起检出，换机、换模型后由 `AGENTS.md` 指引到这里读令。

## 目录约定

- 本目录只放 `INSTR-*.md` 施工令（供 `verify/instr_intake_guard.py` 扫 `ts` 判令龄）。
- 交付单/回执放 `docs/交付/`，不混放（089-T1 收令口）。
- 令单中的路径均按本仓根目录解释；令单正文由对应责任方写入本仓并提交，不把历史会话或口头记忆当令单真源。

## 收令（依赖 pull 一次，非开工前置）

```bash
HUB_TOKEN=<只读token> bash protocol/bin/pull_instr.sh 520 "$(git rev-parse --show-toplevel)"
```

`pull_instr.sh` 从 hub `inbox/520` 拉 `INSTR-*/NOTICE-*/RK-*` 落到本目录；没 token 时只提示不阻断。

## 边界

- 不再 fetch、show 或读取外部 `delivery-hub` 的 `origin/inbox/520` **作为开工前置条件**；开工只读本仓。新令由 `pull_instr.sh` 落到本目录（收令依赖 pull 一次，090 §T1）。
- 外部 hub 不是新机器开工的硬依赖；缺外部 clone 不得阻塞读取本仓令单。
- 令到即响应：收到令后在 `docs/交付/` 落带 `responds_to: <INSTR-ID>` 的回执，否则超 `--hours`（默认 24h）未响应由 `instr_intake_guard` 判 BLOCK。入口（`protocol/bin/dlv.sh enter`）与出口（`hooks/stop_guard.py`）两处都接了该闸，令龄会自己喊。
