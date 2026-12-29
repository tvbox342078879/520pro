# 换模型交接模板（HANDOFF）

> 换模型不是"聊天记录交接"，是交一张 `type=HANDOFF` 单并过 `handoff_ledger.py`。聊天记录会过期、会被压缩、会被不同模型误读；单不会。

## 一 四值（缺一即 BLOCK）

```yaml
remote_head: <40位或7位 sha>      # 远端该分支当前多少
local_head:  <sha>                # 我交出去时本地多少
behind:      <整数>               # 本地落后几个提交
deadline:    <时间+时区>          # 最晚什么时候必须推上去
owner:       <谁负责推>
```

校验：

```bash
$ python3 protocol/gates/handoff_ledger.py docs/交付/DLV-iAn-20261208-003.md
rc=0
```

只写"用户已授权不推"而无四值 → rc=1 BLOCK，接手模型据此**拒开工**（这是 520 侧 B-22 的 i安 版本，先有闸再有规则）。

## 二 三条"接手必知"

写法要求：每条一行，必须能落地（带 `path:line` 或命令），不许写"注意安全"这种废话。

```
1) 本仓 build.gradle.kts:27-33 硬编码 ~/.codebuddy/security/irelease-key，换机器必构建失败 → 先按 example 配。
2) 远端 main 比本地多 boot/ 与 PROJECT.md（520 集成），本地多 ShellGuard/MusicScreen → 任何 merge 前先跑双向对账。
3) 交付单只认 hub inbox/，聊天里说的不算（D-01）。
```

## 三 三条"接手禁做"

```
1) 禁止 git push --force / rebase 已外溢历史（改回滚语义）。
2) 禁止在没跑 dlv.sh enter 的情况下开工（D-09）。
3) 禁止拿旧 rules_version 的规矩干活（D-12）。
```

## 四 交接顺序（固定，不许跳）

1. 旧模型：`dlv.sh new <工程> HANDOFF <当前阶段>` → 填四值 + 3+3 → `handoff_ledger.py` rc=0 → `dlv.sh push`
2. 审计员：核四值是否与 `git ls-remote` 实测一致（不一致即退回，这是最容易被糊弄的一格）
3. 新模型：`dlv.sh enter <工程>` → 首屏报 A/B 两数 → 声明"已知四值" → 才开工
4. 新模型第一张 FT 单必须 `responds_to` 指回交接单

## 五 为什么四值里要"到期点+责任人"

因为"授权不推"是合法例外，但合法例外必须带义务（520 侧 B-17 被退役就是这个教训：无锚点的例外会烂掉）。到期点 = 什么时候必须补推；责任人 = 谁来补。两项缺一，例外就变成永久欠账。
