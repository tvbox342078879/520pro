---
type: DLV
project: "520"
dlv_id: DLV-520-20261229-RULECLOSE-D-空壳护栏
phase: DELIVERY
instr_id: INSTR-520-20261229-RULECLOSE-D
responds_to: INSTR-520-20261229-RULECLOSE-D
actor: 520
repo: 520
commit: abef63039f5a3563bda4599e9117d6ec6e1001f0
sha256: 729623f8d4f416dcafbb37fbbe4722cca6cfaf12
parent: ca97ad7c5c9e146e1f7b4b9c94b0effe002dd996
instr_sha: ee1552af18abe5400790427c1679291c55ae1d7a
landing_ref: abef63039f5a3563bda4599e9117d6ec6e1001f0
progress_ref: "docs/交付/DLV-520-20261229-RULECLOSE-D-空壳护栏.md"
rollback_ref: c0454842e0051a952aacec8e3190db70e7f87682
verdict: PASS
unknown: 0
author: 520
rules_version: v1.71
ts: 2026-12-29T23:10+08:00
criteria: [{"id":"D-4","result":"PASS","why":"82d89dc/87ec7b9/07d653b 三提交时间线、推送通道、钩子版本与未拦原因逐条附可复现命令；见【二 判据】"},{"id":"D-5","result":"PASS","why":"护栏方案含长度阈值、删除行数阈值、挂点、白名单留痕与绕过留痕；本单零代码落地（护栏未实现）；见【三 改动】与【四】"},{"id":"D-6","result":"PASS","why":"列明与全文重写/退役裁撤/批量重排/全文切指针页四类正常操作的冲突与处理建议；见【四 未做与UNKNOWN】"}]
---
# DLV-520-20261229-RULECLOSE-D-空壳护栏 · D-4 时间线复盘 + D-5 护栏方案（未实现）+ D-6 风险

一句话说明：真源曾被外部平行链空壳覆盖 15 分钟，本地钩子没有机会触发；本单只交复盘与护栏方案，不落地护栏代码。

结果：**PASS**（三判据均为报告/方案，按令 D-5 禁止实现）。

## 【一 取证】

拉令自检三行（instr_sha / 本地 head / ahead-behind）：

```
$ git hash-object "docs/入单/INSTR-520-20261229-RULECLOSE-D.md"
c4961667e53d0ffa4c015b97d4a3cef189dac8d9   # 令文件 blob
$ git rev-parse HEAD
5a025eb319642244919bbae06200d65be1b26855   # 本地 head
$ git rev-list --count origin/main..HEAD && git rev-list --count HEAD..origin/main
0 0
instr_sha（hub 派单令落地 commit）= ee1552af18abe5400790427c1679291c55ae1d7a
```

```
$ git hash-object "docs/入单/INSTR-520-20261229-RULECLOSE-D.md"
c4961667e53d0ffa4c015b97d4a3cef189dac8d9
$ git rev-parse HEAD && git rev-parse origin/main
5a025eb319642244919bbae06200d65be1b26855
5a025eb319642244919bbae06200d65be1b26855
$ git show --no-patch --format='%h parents=%p author=%an/%ae/%ad committer=%cn/%ce/%cd s=%s' --date=iso <三提交>
82d89dc parents=b95186c author=audit/a@b/2026-12-29 10:14:17 +0800 committer=t/t@t/2026-12-29 10:22:22 +0800 s=feat: 有锚点
87ec7b9 parents=eb21421 author=t/t@t/2026-12-29 10:14:17 +0800 committer=t/t@t/2026-12-29 10:22:53 +0800 s=onmain
07d653b parents=87ec7b9 author=t/t@t.t/2026-12-29 10:29:39 +0800 committer=t/t@t.t/2026-12-29 10:29:39 +0800 s=revert: 恢复 520pro main 内容树至 a5a62af（撤销 87ec7b9 空壳覆盖）
```

## 【二 判据】

### D-4 时间线复盘（每条结论附可复现命令）

| 时刻 | 提交 | 事实与推送通道 | 复现命令 |
|---|---|---|---|
| 03:50:48 | `a5a62af` | 正常主线末态（HMULTI 交付单），四真源完整 | `git show --no-patch a5a62af` |
| 10:14:17（author）/ 10:21:58–10:22:22（committer） | `b95186c` → `82d89dc` | 作者 `audit <a@b>`、提交者 `t <t@t>`；`feat: 有锚点` 含 `Next:` 行；`git diff --numstat 82d89dc~1 82d89dc \| wc -l` = **1135** 文件，`protocol/DELIVERY-RULES.md -1179`、`protocol/RULES-REGISTRY.json -519` 及一批 RPT 全删 | `git show --stat 82d89dc`、`git diff --numstat 82d89dc~1 82d89dc \| wc -l` |
| 10:14:17（author）/ 10:22:53（committer） | `1d57605` → `eb21421` → `87ec7b9` | 另一条 `audit base/dlv → t init/onmain` 平行链，`onmain` 树**仅 6 文件**（`HANDOVER.md`、`KNOWN_ISSUES.md`、两份 HM1 DLV、`x.txt`、`y.txt`），四真源均为 **0 字节空文件**（`da39a3ee`）；`git merge-base 82d89dc 87ec7b9` = `82d89dc`，两条链经 `221cc2b` merge 汇合 | `git ls-tree -r --name-only 87ec7b9`、`for f in 通用层/rules/*.md; do git show 87ec7b9:$f \| wc -c; done`、`git log --graph --oneline 82d89dc..87ec7b9` |
| 10:29:39 | `07d653b` | `t <t@t.t>` 恢复内容树至 `a5a62af`，四真源 sha256 与事发前逐位一致（`c5ccaf94` / `f09273b7` / `3111dd5e` / `ece1f265`） | `git show --stat 07d653b`、`git show origin/main:通用层/rules/core-8.md \| sha256sum` |

**推送通道判定**：本地 reflog 中 `82d89dc` **0 命中**、`87ec7b9` 仅 `refs/remotes/origin/main@{31}: fetch origin +refs/heads/main:refs/remotes/origin/main: fast-forward`，`a5a62af` 与 `07d653b` 各为 `update by push`。可证结论：**空壳内容经远端外部通道进入 `origin/main`（非 520 正门 `hooks/git_push_safe.sh` 发起的本地提交推送），本地 `fetch` 被动接收后由 `07d653b` 恢复**。不可判定部分：外部具体推送方式（直接 `git push --force`、GitHub API 写文件，还是审计侧另一 clone）无服务端审计日志可查，记 **UNKNOWN**，不臆断。

**当时钩子版本与为何未拦**：`git diff --stat a5a62af HEAD -- hooks/pre-commit hooks/pre-push` 输出 `(空)`，即事发时与当前逐字节一致：`hooks/pre-commit` 94 行、`hooks/pre-push` 38 行。`grep -nE '非空|空文件|da39a3ee|内容长度|阈值' hooks/pre-commit hooks/pre-push` → `(0 命中)`；`pre-commit` 只查 DLV 暂存单与基线、`pre-push` 只查「禁非快进推 main」，均无「真源非空 / 受保护路径删除行数」校验。更关键：外部直接推远端 **根本不经过本地 pre-commit/pre-push**，因此即便本地钩子有校验也拦不住这一条通道。

```
$ git reflog show --all | grep -E '82d89dc|87ec7b9|07d653b|a5a62af'
07d653b refs/heads/main@{34}: reset: moving to 07d653b
07d653b HEAD@{48}: reset: moving to 07d653b
07d653b refs/remotes/origin/main@{30}: update by push
87ec7b9 refs/remotes/origin/main@{31}: fetch origin +refs/heads/main:refs/remotes/origin/main: fast-forward
a5a62af refs/remotes/origin/main@{32}: update by push
a5a62af refs/heads/main@{35}: commit: DLV-520-20261229-HMULTI ...
$ git diff --stat a5a62af HEAD -- hooks/pre-commit hooks/pre-push
(空)
$ grep -nE '非空|空文件|da39a3ee|内容长度|阈值' hooks/pre-commit hooks/pre-push
(0 命中)
```

### D-5 护栏方案（**只出方案，本单不实现**）

1. **真源内容长度硬下限**（按当前实物留余量）：`通用层/rules/*.md` ≥ **4000 B**（当前最小 `zh-style.md` 7073 B，余量 43%）；`protocol/DELIVERY-RULES.md` ≥ **100000 B**（当前 145472 B，余量 31%）；受保护路径出现 0 B 或 `da39a3ee` 空 blob 一律拒。
2. **受保护路径单次删除行数阈值**：对 `protocol/DELIVERY-RULES.md`、`protocol/RULES-REGISTRY.json`、`通用层/rules/`，单次提交累计删除 > **300 行**即拒。事发 `82d89dc` 删 1179 行、全树 1135 文件变动，远超阈值；正常规则修订单次增删 < 100 行。
3. **挂点（三层，缺一不可）**：
   - `pre-commit`：对 `git diff --cached --numstat` 精确判暂存内容（本地提交第一道）；
   - `pre-push`：推送前按最终 commit 树复判（防 `commit --no-verify` 漏网）；
   - **服务端 CI（`.github/workflows/verify.yml` required check）**：本次空壳来自远端外部推送，只有服务端校验才覆盖该通道；须配分支保护「required check 通过才可合入 main」。
4. **合法大改动白名单（留痕，不静默）**：需携带用户/审计侧 `AUTHZ` 票号并在提交信息写 `WIDE_DELETE_OK <AUTHZ_ID>`；闸把该票号写进 `protocol/gates/runlog.jsonl`（`rule=PROTECTED_WIPE` + `note=AUTHZ_ID`），审计账本可查；无票号一律拒。
5. **误拦绕过**：显式 `BYPASS_PROTECTED_WIPE <AUTHZ_ID>` + `--allow-protected-wipe`，仅用户 AUTHZ 或审计侧可签发，施工方不得自签；每次绕过记 `BYPASS` 到 runlog 并在交付单披露；禁止默认放行与静默 `--no-verify`。
6. **落地顺序建议**：先加服务端 CI + 分支保护（堵外部通道），再加本地两钩，最后跑「空壳 / 大删除 / 合法改动 / AUTHZ 白名单」四类正反 fixture。

**本单零落地护栏代码**：`git diff --name-only` 中除 D-2 条文与 D-3 机检（属同批指纹口径单）外，无 `pre-commit`/`pre-push`/`verify.yml` 改动。

## 【三 改动】

无代码改动（按令边界，D-5 方案等审计侧与用户确认后单独派单）。`commit=abef630` 为同批 D-指纹口径单落点，`sha256=729623f8d4f416dcafbb37fbbe4722cca6cfaf12` 为该提交 tree sha256，仅作报告所依据内容树的溯源锚。

## 【四 未做与UNKNOWN】

**D-6 可行性风险（冲突与处理建议）**：

| 正常操作 | 冲突点 | 建议 |
|---|---|---|
| 全文大版本重写（如 v1.55→v1.71 一次性重排） | 删除 > 300 行、正文长度临时跌破下限 | 拆分为「新增新版 → 校验 → 删旧版」多笔提交；或走 `AUTHZ` + `WIDE_DELETE_OK` 留痕白名单 |
| 规则退役裁撤大量条目 | 受保护路径单次删除超限 | 退役走 D-28 附 FT 票 + 台账，凭票号入白名单；禁止静默豁免 |
| 批量重排 / 格式化（如全文切指针页） | 全文仓正文骤降到 < 4000 B，会被误判空壳 | 指针页仓应显式在 `RULES.ref.json` 登记 `pointer_sha256`，护栏按「全文仓 / 指针页仓」分叉判，不把合规指针页当空壳 |
| `sync_ref.py --write` / `rules_gate.sh --write` 自动写回 | 只改 JSON 指纹，不触删除阈值 | 无冲突，但 `updated_at` 变化须进 runlog 留痕 |
| 外部 GitHub API 直改文件 / force push | 本地两钩完全不触发 | 必须服务端 CI required check + 分支保护；否则护栏仍可被外部通道绕过 |

**UNKNOWN**：外部推送具体通道（force push / API / 另一 clone）无服务端日志，记无法判定；当时钩子是否触发无法取证（本地 reflog 无 `82d89dc`/`87ec7b9` commit 记录），但可证其判定面不含非空/删除阈值校验。

## 【五 回滚】

- `rollback_ref: c0454842e0051a952aacec8e3190db70e7f87682`（`git cat-file -e` 验证 OK）
- 恢复命令：`git -C "$REPO" rebase --onto c0454842e0051a952aacec8e3190db70e7f87682 5a025eb319642244919bbae06200d65be1b26855`

卡点自报：外部推送通道无服务端日志，D-4 判为 UNKNOWN 并如实标注，不臆断；其余三提交时间线均附可复现命令。

## 【六 待拍板】

请审计侧与用户确认 D-5 护栏方案（阈值 / 三层挂点 / 白名单留痕 / 绕过办法），确认后单独派单实现；本单不落地。

## 【七 入池经验】

入池条目：0

卡点自报：外部推送通道无服务端日志，D-4 判为 UNKNOWN 并如实标注，不臆断；其余三提交时间线均附可复现命令。
