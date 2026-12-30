---
name: verify-pack
version: "1.0.0"
description: "当用户说「验包」「验收这轮」「出结论单」时使用：一条命令跑完取物、单-用例对齐、资产对账、包身份、判据自跑、冒烟回执、改动反查，产出 FAIL/PARTIAL/PASS 验包结论单。能力：①取物与单-用例对齐 ②资产 sha256 对账 ③包名/版本/签名证书核验 ④判据自跑 ⑤冒烟回执对账 ⑥结论分档并落盘。正门：scripts/verify_pack.py；触发词：验包、验一下这个包、验收这轮、出结论单、这轮交了啥、冒烟怎么点、包对不对。不要用于替代真机点击验收（ACC 永远由人签）。"
allowed-tools: Read, Grep, Glob, Bash
---

# verify-pack · 验包编排（通用技能 · 自包含）

一句话：**把"这轮包能不能收"从人工翻表变成一条命令 + 一份固定格式的结论单。**

本技能自带 `scripts/`（四支脚本），不依赖某个仓库的 `verify/`；项目只提供配置与项目资产。

## 一 能力边界（先读，别越界）

- 机器能定：资产 sha256、包名/版本/应用名/签名、静态判据三态、回执 id 是否齐、单与用例是否对齐、改了哪个界面没被用例覆盖
- 机器不能定：UI 逐条点击（无真机/模拟器时只能出回执模板）、根因推理、ACC
- **结论单只给 `FAIL / PARTIAL / PASS`；`PASS` 不等于验收通过，ACC 永远由人签**
- `SKIPPED` / `UNVERIFIED` 不计入通过，只能在结论单里显式列出，不许吞

## 二 四支脚本（随技能：`scripts/`）

| 脚本 | 干什么 | 命令（在项目根跑，自动找项目 verify 目录的 `pack.config.json`） |
|---|---|---|
| `scripts/verify_pack.py` | 主编排，七步出结论单 | `python3 <技能目录>/scripts/verify_pack.py INSTR-xxx` |
| `scripts/smoke_cover_check.py` | 单与用例双向对齐、改动点必须点回用例 | `... smoke_cover_check.py docs/入单/INSTR-xxx.md` |
| `scripts/change_cover_check.py` | 反查：这轮改了哪个界面却没用例点回来 | `... change_cover_check.py --instr INSTR-xxx` |
| `scripts/smoke_run.py` | 出真机回执模板 / 对账回执 json | `... smoke_run.py --instr INSTR-xxx [--receipt x.json]` |

换项目/不在项目根时显式指定：四支都支持 `--repo <项目根>`（或环境变量 `VERIFY_PACK_REPO`）。
四支都支持 `--selftest`（正样本必须放行）与反例集，改判据前后各跑一次。

## 三 七步流程（verify_pack 内部顺序）

1. **取物**：`git rev-parse` 取 HEAD/分支 + 远端，定位 `docs/交付/DLV-*` 与单文
2. **单-用例对齐**：跑 `smoke_cover_check`，不对齐 → PARTIAL 封顶
3. **资产对账**：实物 sha256 是否在 DLV 文本里有声明（正向比对，不依赖 DLV 排版）
4. **包身份**：`aapt2 dump badging` + `apksigner verify --print-certs` → 包名 / vc / vn / application-label / 证书是否在基线列表
5. **判据**：按用例 yaml 的 `criteria` 自跑（脚本在项目 `verify/`），抓 rc 与 `XXX_CHECK=PASS n/m`（**不抄交付单输出**）
6. **冒烟**：回执优先级 `receipt-<instr>.author.json`（作者实测） > `receipt-<instr>.json`（施工方自填）
7. **落盘**：`docs/验包/<instr>.VERIFY.md`

任一硬项红 → `FAIL`；仅封顶项/未验项 → `PARTIAL`。

## 四 用例怎么来（不写死）

冒烟用例**按单派生**：单里一行验收 → 用例里一条 `SM-xx`，字段固定
`id / name / setup / entry / action / expect / evidence / blocks / files`。

- `blocks: true` 至少一条（全是软项等于没闸）
- `files:` 指向这轮会改到的界面文件——给 `change_cover_check` 反查用
- 一个 App 换一版就换一份 `<instr>.smoke.yaml`，脚本不动

## 五 换项目只改配置

项目侧只放数据与配置，不放本技能的脚本：

```
<项目根>/
├── verify/
│   ├── pack.config.json      # 目录名、证书基线、界面正则、生效域
│   ├── criteria/*.json       # 项目判据脚本清单（脚本在 verify/）
│   └── smoke/<instr>.smoke.yaml
├── docs/入单/ docs/交付/ docs/验包/
```

项目 `pack.config.json` 样例：

```json
{
  "project": "ai520",
  "apk_dir": "docs/交付/apk",
  "mapping_dir": "docs/交付/mapping",
  "deliver_dir": "docs/交付",
  "instr_dir": "docs/入单",
  "smoke_dir": "verify/smoke",
  "evidence_dir": "docs/验包",
  "instr_strip": ["INSTR-AppV2-", "INSTR-ai520-"],
  "baseline_certs": ["<签名证书 SHA-256，可多值>"],
  "ui_pattern": "<界面文件正则>",
  "hard_from": "2027-01-01"
}
```

接新项目 = 技能不动 + 项目准备自己的 `pack.config.json`、判据与用例。

## 六 常踩的坑

- mapping 常在 `docs/交付/mapping/`，不在 `apk/` 里
- 判据输出形如 `SECURITY_CORE_CHECK[seg=S2]=PASS 10/10`，正则要容 `[seg=…]`
- 施工方交付前会 rebase，DLV 里的 commit 可能是变基前的 → 以账实修正后的为准
- 施工方没有真机，回执常是全 `UNVERIFIED`；**别拿它盖掉作者实测到的红**
- 判据只证明"结构在位"，证明不了"跑起来对"；真机项必须真点
- 判据本身会假绿：出现红/绿与现象矛盾时，先怀疑判据（补反例把 bug 模式锁进去）
