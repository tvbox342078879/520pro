---
type: REPORT
project: 520
report_id: RPT-520-20261217-RULES-UNIFY
dlv_id: RPT-520-20261217-RULES-UNIFY
actor: 520
author: 520
phase: 规则多份普查 / 归属裁决 / 审计侧消化方案（交审计侧）
commit: cfc2c734dd21710f1c34d0888debe6a88f2ca1e3
parent: cfc2c734dd21710f1c34d0888debe6a88f2ca1e3
rollback_ref: refs/tags/pre-rpt-rules-audit-20261217
verdict: PARTIAL
unknown: 2
rules_version: v1.63
progress_ref: cfc2c734dd21710f1c34d0888debe6a88f2ca1e3:docs/交付/PROGRESS.json
ts: 2026-12-17T13:20+08:00
responds_to: 用户令 2026-12-17「把以上所有调查结论统一起来，交审计侧」
criteria: [{"id":"C1规则为何多份","result":"PASS","why":"真源+安装副本+审计侧clone+历史快照四类,指纹与条数实查,判定真源.md §0②/§0③自述佐证"},{"id":"C2审计侧规则落点","result":"PASS","why":"zhiyuan-app仓三处实查,含docs旧副本19/9与boot已同步22/17与wip分支"},{"id":"C3归属裁决","result":"PASS","why":"core-8.md M1/M2/M5/M6+copy_consistency_check rc=0,裁决真源归520pro"},{"id":"C4消化方案","result":"PASS","why":"四步方案每步带判据与授权边界,依据M1/M2/M6"},{"id":"C5本地落后086","result":"UNKNOWN","why":"B=1,086令为独立双档制任务DDL12-19,本轮不改规则文件故未merge,是否并入待审计/用户裁决"},{"id":"C6wip分支判定真源内容","result":"UNKNOWN","why":"git show取不到该文件(分支树无判定真源.md),历史提交d603c59/8a5bad1未展开读取"}]
---

# 规则统一调查结论汇总（交审计侧 · 2026-12-17）

> 一句话：规则多份是「一真源 + 三类副本」的设计结果，非异常；但存在**两处未统一**——判定真源自封的审计侧"原始发布落点"是断链指针，审计侧 docs 旧副本（19/9）已漂移。裁决真源唯一归 `520pro/通用层/rules/`，其余降级为副本/指针，按四步消化。本轮为调查汇报，**未改任何规则文件**。

## 一 为何规则同时存在多份

真源纪律写明「一个事实一个真源，别处只留指针」（`通用层/rules/core-8.md` 第 9/16 行 M1）。多份来自四类，非各自为政：

| 类别 | 落点 | 指纹/条数 | 性质 |
|---|---|---|---|
| 真源 | `520pro/通用层/rules/` | `c5ccaf94` B=22 / `f09273b7` S=17 / `3111dd5e` 判定真源 | 唯一权威；`copy_consistency_check.py .` **rc=0 判绿** |
| 用户级安装副本 | `$HOME/.codebuddy/rules/` | 同上三指纹，逐字节一致（cmp rc=0） | `install.sh` 第 214-216 行复制，跨项目/手机加载 |
| 审计侧判据副本 | `zhiyuan-app/boot/rules/`、`boot/judge/通用层/rules/` | core-8 `c5ccaf94` B=22、施工纪律 `f09273b7` S=17 | 已同步一致 |
| 审计侧漂移旧副本 | zhiyuan-app 仓 docs 目录下的 core-8.md（`0c78112f` B=19）与施工纪律.md（`9db32aa16` S=9） | tracked | 历史基线（提交 `b57315f`），判定真源.md 第 19/178/179 行点名曾据此误判「B-20 不存在」「S-10 空号」 |
| 历史快照 | `artifact/` 下 520zip/bk/rollback/handover 等 | 19/21/22 条不等 | 备份、回滚点、交接解包 |

三态：`新生态/通用层/rules/core-8.md` 用 `^[0-9]+\. \*\*B-` 未匹配到条目，**无法判定其内容形态**，不下「空/无效」结论。

## 二 本会话用的是哪一份规则

注入的是用户级安装副本 `$HOME/.codebuddy/rules/` 三件（core-8.md、判定真源.md、施工纪律.md）。逐字节比对：`cmp -s` 三件对 `$REPO/通用层/rules/` **全部一致（rc=0）**。按 M1，权威真源仍是 `$REPO/通用层/rules/`。

## 三 审计侧规则放在哪里

审计侧 = `zhiyuan-app` 仓（`$WS/zhiyuan-app`，`HEAD=7564f1f`）。三处落点：

1. **boot 判据副本（在用）**：`boot/rules/core-8.md`(B=22)、`boot/rules/施工纪律.md`(S=17)、`boot/judge/通用层/rules/` 三件——指纹与 520pro 真源一致，tracked。
2. **docs 旧副本（漂移）**：zhiyuan-app 仓 docs 目录下 core-8.md（B=19）、施工纪律.md（S=9），tracked；判定真源.md 第 4/19/178/179 行标为不可据以判条数。
3. **原始真源分支**：`origin/wip/judge-source-v1.0`（远端分支，已确认存在）。判定真源.md 第 4 行自述「原始发布落点在审计侧 zhiyuan-app 仓 `wip/judge-source-v1.0` 分支」。**但实查该分支树内无判定真源.md**（`git ls-tree -r` 只列 core-8/施工纪律/zh-style 等；`git show ...boot/judge/通用层/rules/判定真源.md` 报 path not in branch）——该自述指向为断链，列 C6 UNKNOWN。
4. 另：`boot/judge/通用层/rules/判定真源.md` 指纹 `3111dd5e`（与真源一致）但 **untracked**。

## 四 归属裁决：真源唯一归 520pro

所有规则只在 `520pro/通用层/rules/` 权威定义；用户级、审计侧、新生态全部降级为副本或指针，不允许第二处自称真源。依据：

- M1 真源唯一：core-8.md 第 16/19 行；M2 引用不复制：第 20 行。
- M5 变更连带+机检：第 27 行；M6 违规回真源改、不在副本打补丁：第 28 行。
- 分发正门现成：`install.sh`、`verify/copy_consistency_check.py`、`verify/terminology_check.py` 三件均在，rc 可复跑。

## 五 must-fix：消化审计侧规则四步

1. **收回判定真源自述**：判定真源.md 第 4 行「原始发布落点在审计侧 wip 分支」与 M1 冲突，且该分支实无此文件（断链）。改为真源落点 = `520pro/通用层/rules/判定真源.md`，wip 分支降为历史归档。
2. **docs 旧副本降级**：zhiyuan-app 仓 docs 目录下 core-8.md(19)/施工纪律.md(9) 改为指针「见 520pro 真源 §x」（M2）或删除；杜绝再次据旧副本误判。
3. **boot 副本接入单向分发**：`zhiyuan-app/boot/rules/`、`boot/judge/通用层/rules/` 纳入「改真源→`install.sh` 单向推送→`copy_consistency_check.py` 校验」链，禁止反向写回。
4. **机检守门**：条数/编号/词表漂移由 `copy_consistency_check.py` + `terminology_check.py` 判红，跑通才算交付（M5）。

## 六 卡点与授权边界

- **改动未执行**：本轮纯调查 + 出报告，未改判定真源.md、未动 zhiyuan-app（跨审计侧仓，按边界须审计侧/用户授权）。四步消化方案待裁决后按 B-21 建回滚点执行。
- **C5 本地落后 086**：`A=0 B=1`，远端 `7589e2c` 是审计侧 12-16 投递的 `INSTR-520-20261216-086.md`（双档制，DDL 12-19，改 KNOWN_ISSUES.md/HANDOVER.md/verify/selfcheck_onboard.sh，禁改业务代码）。与本次规则统一无关，本轮未 merge；是否并入主线待裁决。本单未执行 086，不冒充其自证。
- **C6 wip 分支内容**：判定真源.md 在 wip 分支取不到，历史提交未展开；「原始发布落点」是否另有其文无法判定。
- **完成态说明**：本报告 verdict=PARTIAL——C1-C4 全有 file:行号/指纹/rc 落点且 PASS；C5/C6 两项 verdict: UNKNOWN（客观不可展开：独立令 + 远端分支取证受限），不掩盖、不冒充 PASS。

## 七 待审计侧拍板

1. 裁决归属：真源是否唯一归 `520pro/通用层/rules/`（建议：是，依 M1）。
2. 授权四步消化中的跨仓动作（判定真源第 4 行改写、zhiyuan-app/docs 旧副本降级、boot 副本接分发）。
3. 086 令是否与本轮并行并入主线，还是按 DDL 12-19 单独窗口执行。

## 八 取证命令与 rc（可复跑）

```
pwd -P && git log --oneline -1 && git fetch          → fetch_rc=0; HEAD=cfc2c73; A=0 B=1
python3 verify/copy_consistency_check.py .           → rc=0 判绿（B=22/S=17）
cmp -s 用户级副本 vs 520pro 真源 ×3                → 全一致 rc=0
find $WS/zhiyuan-app -name '*.md' +sha256sum  → docs旧19/9、boot同步22/17、wip分支确认存在
git -C zhiyuan-app branch -a | grep judge-source       → 命中 origin/wip/judge-source-v1.0
git show 'origin/wip/judge-source-v1.0:boot/judge/通用层/rules/判定真源.md' → fatal path not in branch
curl -sG <云函数> action=progress op=list            → HTTP 200, count=15（520卡停 12-08 c946f19，⚠过期）
git tag -f pre-rpt-rules-audit-20261217 <HEAD> + cat-file -e → 两仓 rc=0
```

## 【九 入池经验】

入池条目：0

> 本轮为调查汇报，未申请 EXP 编号。
