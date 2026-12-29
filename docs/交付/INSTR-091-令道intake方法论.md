# 令道静默躺平（B-520-002）根因与 intake 闸方法论

> 供 091 RCA 配套入池。形态 / 修法 / 实例三段，删链接仍可读。

## 形态

施工令安静躺在 `docs/入单/`，超过 N 小时无人动，所有既有闸全绿——因为同步闸只量"仓和远端一致"，不量"令到了有没有响应"。这是 12-11 拉令停 064 的形态：令在、权限在、身份在，但没人喊，直到用户催。

## 修法

判据 `verify/instr_intake_guard.py` 扫 `docs/入单/INSTR-*.md` 的 ts，对照 `docs/交付/` 是否有对应回执：
- `age > hours` 且无回执 → BLOCK rc=2；
- ts 不可解析/目录缺 → UNKNOWN rc=3（三态诚实，不折叠成绿）；
- 无超期 → PASS rc=0；已响应令精准放行。

挂在 `scripts/judge_all.sh` 第 3 项，rc=2 置整体红。正反例：12-01 超期令必红（267h）、12-11 已响应令必绿、当日令边界仍绿、ts=BOGUS 报 UNKNOWN。

**残留缺口**：judge_all 当前无自动调用者（bootstrap/dlv/hook 都不调它），新机 clone 后令堆两天不会自己喊；须把 judge_all 接进自动触发点（stop_guard 或 dlv enter），与 089 T3 同步闸同一接线，待审计拍板。

## 实例

- `docs/交付/RCA-520-20261212-004.md`，提交 `452ad04`，actor=520 亲笔，cid=B-520-002 六问逐条。
- 三态实测：绿 rc=0 / 红 rc=2 / UNKNOWN rc=3；judge_all 本闸 rc=0（整体 rc=1 属既有 receipt_gate 历史账 84 条）。
