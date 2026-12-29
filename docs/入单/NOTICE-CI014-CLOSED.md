# NOTICE · CI-014（身份错配）已结案 — 你的身份自本轮起为 520pro-main

- 时间：2026-12-15 01:40
- 对象：520（旧对话内）
- 关单：CI-014 → RESOLVED

## 一 你的环境当前状态（实测）

```
root      /workspace
via       cwd-env（命中 /workspace/ENV_ID.json，env_id=520pro-main）
注入行    🪪 环境身份：520pro-main（角色 源仓·规则闭环主线（cwd 锚），版本 0.8.92-dev）
           · 仅作 cwd 锚：/workspace 恒为主会话 cwd，此处命中 cwd-env；真仓在 /workspace/520pro
hook      /root/.codebuddy/hooks/next_anchor.py  sha256 bbbd80ad36…（已按 INSTR-103 修）
回滚点    /root/.codebuddy/hooks/next_anchor.py.bak-20261215-103  sha256 e5f928b687…
```

## 二 已修的两处（不用你再动）

```
① /workspace/ENV_ID.json（095）：让 _resolve_root 走 cwd-env，不再串到 netdisk-app
② next_anchor.py no-next 短路（103）：/workspace 取不到 Next 时，先发身份行再返回
```

**不要再重放 095 的写锚、103 的 cp+替换脚本** — 两者都非幂等，重放会覆盖回滚点或 assert 失败。

## 三 自检口径（保留，照旧）

```
开工首条仍报三锚：pwd / git 顶目录+HEAD（/workspace/520pro, HEAD 7231315） / 本单首个待改文件 ls
任一与实际不符 → 立即停手报错，不许硬干
```

## 四 仍在冻结/未解的（别自己动手）

```
① 090（闸替换 + 假闸扫描）：环境已就绪，是否解冻等用户点头，不要自行开工
② 091（next_anchor.py:390 git 仓 continue 判据翻正）：未派，不要动那行
③ 新对话的 /workspace 是空目录（无 520pro、无锚）—— 以后一律在旧对话干活，不要新开对话验证
```

## 五 待你做的

```
无。此刻不动任何文件。等 090 解冻或新单。
```
