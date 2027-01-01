# HANDOVER · 520pro（施工方交接单）

> D-41.3 八节，顺序不改。这份文件解决一件事：换人、换 IDE、换设备，零上下文能接手。
> 配套 `KNOWN_ISSUES.md`（坑台账）：本单第②节指 OPEN 项，逐条根因与防复发判据在坑台账里。

---

## ① 当前状态

**一句话**：520pro 主线按 `FT-520-20261230-HANDOVER-MULTI` 落地 D-41.4 附（交接时间滚动追加、findall 多窗口判定），并同步 D-47 登记与 VERSION.json；前序 DLVANCHOR 已交付。

- 最后交付单号：`DLV-520-20261229-DLVANCHOR`（本轮交付 `DLV-520-20261229-HMULTI`）
- 远端 sha：施工前基线 `main = 83e0ca9`（A=0 B=0）；本批提交后见 `git rev-parse HEAD`
- 身份：`ENV_ID.json` env_id=520pro-main，VERSION=0.8.92-dev
- 令道分支：`inbox/520`（审计派单正本）、`outbox/520`（520 回执）；施工令只读本仓 `docs/入单/`
- 工作区：仓根即施工目录，用 `pwd -P` 确认，不写死绝对路径

## ② 未填坑（OPEN 项）

| 编号 | 一句话 | 卡在谁 |
|---|---|---|
| KI-009 | 闸健康度机制未建：长期恒红/恒绿无报警，D-41 段曾被恒假红挡住从未执行 | 审计侧（520 侧两档本批已补） |

其余 KI-001~008 已 FIXED，逐条根因与防复发判据见 `KNOWN_ISSUES.md`。
另有 archive 两条真欠（`D-5425a1e-F02/F06`）：通道未开、无专单号，不越权补造，维持挂账（不属本单）。
`test_rule_wire` 环境依赖（缺 `~/.codebuddy/settings.json` 会翻结论），挂账不阻断，比照 CI-023。

## ③ 文件地图

| 目录 | 管什么 |
|---|---|
| `通用层/rules/` | 铁律真源：`core-8.md`（B-01…B-22）、`判定真源.md`、`施工纪律.md`（S 段） |
| `docs/入单/` | 施工令正本（随仓检出）；开工只读这里，不 fetch 外部 hub |
| `docs/交付/` | 交付单 DLV / 报告 RPT / 判据 DLV / 回执归档 |
| `docs/handoff_latest.md` | 交接摘要（换模型/换会话先读，机检查三项齐全 + 三通道接手条款） |
| `protocol/` | 交付协议：`bin/`（push.sh / dlv_attrib_gate.py / actor_map.json）、`repo_map.json`（五键仓表）、`templates/` |
| `verify/` | 机检：`verify.sh` 总入口、各 `test_*.py`、`gen_handoff_triplet.py`（三元组生成器）、账本判据 |
| `hooks/` | 兜底闸：`pre-commit`（基线对比 + 账本夹带）、`commit-msg`（四字段 + Reuse）、`pre-merge-commit` |
| `identity/` | 身份卡与 actor 映射，不代改 |
| `KNOWN_ISSUES.md` / `HANDOVER.md` | D-41 两档：坑台账 / 交接单（本文件） |

## ④ 构建与自测命令（原样可复制）

```bash
cd "$(git rev-parse --show-toplevel)"

# 全量机检（落真值快照）
bash verify.sh --summary-json

# 三元组真值（生成，禁手写）
python3 verify/gen_handoff_triplet.py --triplet-only

# 交接摘要机检 / repo 字段机检
python3 verify/tests/test_handoff.py
python3 verify/tests/test_gen_doc_repo.py

# 交付单格式闸（本仓口径）
python3 protocol/bin/dlv_attrib_gate.py docs/交付/DLV-520-20261220-129.md

# 提交前基线对比（无新增红即放行）
python3 verify/precommit_baseline.py --target "$(git rev-parse --show-toplevel)" --check

# 推送正门（唯一）
SELFCHECK_CMD="bash verify/selfcheck_push.sh" bash protocol/bin/push.sh origin main
```

环境变量（按需）：
```bash
export ZHIYUAN_REPO_520=<520pro 仓根>   # 跨仓校验注入，不写死路径
export ZHIYUAN_REPO_HUB=<hub 仓根>
export ALLOW_LEDGER_MIX=1               # 仅在确认账本漂移无害、要随包提交时给
```

## ⑤ 凭证位置（只写位置，不写值）

- git push 凭证：`~/.git-credentials`（远端 `tvbox342078879/520pro.git`）
- GitHub API token：环境变量 `GH_TOKEN` / `GITHUB_TOKEN`（`gh api` 用）
- 仓名与 owner 在 `repo_map.json` / `ENV_ID.json`，值不抄进单据

## ⑥ 禁改区（保命文件）

- `通用层/rules/core-8.md`、`判定真源.md`、`施工纪律.md` —— 规则真源，改需回真源改 + 连带核指针
- `hooks/pre-commit`、`hooks/commit-msg`、`hooks/pre-merge-commit` —— 兜底闸，改前先跑反向样本
- `protocol/DELIVERY-RULES.md` —— 交付规程真源，改需用户批
- `docs/入单/` 下已发的单 —— 只增不改；要更正就发新单（RETURN / CLARIFY）
- `verify/gen_handoff_triplet.py` —— 三元组/单头生成器，125/127 两次审计的机检基座，改前跑全套生成测试

## ⑦ 下一步（卡在谁身上）

1. **本批三笔账交付**：两档 + DLV-127 commit/parent + 回滚点推远端，交审计按 129 令 §3 六条复验 —— 卡在 520（本批）
2. **KI-009 闸健康度机制**：红绿分布统计 + 长期单边报警 —— 卡在审计侧
3. archive 两条真欠（`D-5425a1e-F02/F06`）：需审计开通道 + 给专单号 —— 卡在审计侧
4. `test_rule_wire` 环境依赖挂环境指纹或标 ENV-DEPENDENT —— 不阻断，待后续批次

## ⑧ 交接时间

交接时间：2026-12-27
交接时间：2026-12-29T01:45+08:00
交接时间：2027-01-01T10:15+08:00

本日交付 `DLV-520-20261229-DLVANCHOR`（INSTR-520-20261229-DLVANCHOR R2：锚点判据双轨制拆除、A5 `commit`/`landing_ref` 语义对齐并出 FT 票、LEDGER/FTDV 单头勘误、`WEAK-ANCHOR`/`SKIP-NOFILE` 独立码、推闸升级后再分发与 F1 本机安装态 SKIP；9/9 正跑 + 9/9 反例变红；主仓 `dae7dc6`/`1522c4f`/`d917419`）。

本日交付 `DLV-520-20270101-HANDOVER-AUDIT`（回传口取证与补齐：Q1~Q3 + 补推 T5HARD-R1 与三份旧版覆盖 + `verify/outbox_delivery_check.py` 机检 + 冒烟用例；主仓 `accbd50`，回传口 `0da689a`）。

历史交付 `DLV-520-20261224-130`（INSTR-130：为 iAn 从 0 建 12 条真判据与 README，落 `zy-app/verify/criteria/`，正例 12 绿/0 红 rc=0、12 条反例 rc=1 且还原复绿）。

下次交付若超过 2026-12-27 未更新本单，看板标 `STALE`；超 2026-12-31 则 `dlv_check` 报 `STALE_HANDOVER` 红（D-41.5）。
