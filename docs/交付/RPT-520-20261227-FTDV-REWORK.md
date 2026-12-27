---
type: RPT
project: 520
instr_id: INSTR-520-20261227-FTDV-REWORK
instr_blob_sha: d514c3b9f3cef177b4c077123ff6d77337d929f0
instr_sha256: 0954887a13793c1d581d3b703f1e50d38a2465f3f7e7c137abf35bfb1bd1f293
author: 520
ts: 2026-12-27T16:00+08:00
verdict: PARTIAL_FIXED
responds_to: INSTR-520-20261227-FTDV-REWORK
---

# RPT-520-20261227-FTDV-REWORK · 补证 C 归因更正与 R1–R5 再取证

## 0 即时回执（§9）与结论

- 重读 `B-09` 后对该条是否包含「落库去处授权」的即时判断：**有**。
- `INSTR-099 R1` commit 短哈希：`6e56cd3`（全哈希 `6e56cd3cc1de66b2840655a1bc008fcae2951213`，提交时间 `2026-12-13 00:53:32 +0800`）。
- §5 R1–R5 五项要求：**R1 复核归因 / R2 补齐时序链 / R3 修法分叉三方案 / R4 补证 B 三项 UNKNOWN 复跑条件写死 / R5 补证 A 四家 warn 落到行号**，齐全。

**核心更正**：原报告 `RPT-520-20261227-FT-DELIVERY-VERIFY.md:92` 写「12-14 之后 13 天零落库归因＝规则本身矛盾导致跳过」，**归因错误，予以更正**为「**闸降级（commit `6e56cd3`，2026-12-13）+ `B-09` 后半句被读漏**」。`B-09` 与 `S-19` 同向不矛盾，审计侧 §4 判定成立。

**附带进展**：令 §3 所列三项 UNKNOWN 的导出锁于本轮复跑时已释放，`cloud_delivery_gate.py --verify-cloud-selftest` 实测 **4/4 GREEN rc=0**（原 1/4 GREEN + 3 项 `CLOUD_PROBE_UNAVAILABLE`），三项 UNKNOWN 全部消解；详见 §4 R4。

**令指纹比对**（§6 同口径）：

```
$ git -C ~/520pro hash-object docs/入单/INSTR-520-20261227-FTDV-REWORK.md
d514c3b9f3cef177b4c077123ff6d77337d929f0
$ sha256sum docs/入单/INSTR-520-20261227-FTDV-REWORK.md
0954887a13793c1d581d3b703f1e50d38a2465f3f7e7c137abf35bfb1bd1f293  docs/入单/INSTR-520-20261227-FTDV-REWORK.md
$ git -C ../delivery-hub rev-parse origin/main:inbox/520/INSTR-520-20261227-FTDV-REWORK.md
d514c3b9f3cef177b4c077123ff6d77337d929f0
$ git -C ../delivery-hub show origin/main:inbox/520/INSTR-520-20261227-FTDV-REWORK.md | sha256sum
0954887a13793c1d581d3b703f1e50d38a2465f3f7e7c137abf35bfb1bd1f293  -
```

## 1 R1 · 复核归因（四条问答，逐条附原文行号）

**命令**：

```
$ grep -n 'B-09' ~/.codebuddy/rules/core-8.md
39:9. **B-09 产物纪律**：产出默认**不落产物区**——产物区指宿主 App 的「全部产物」面板（由 `present_files` 生成产物卡）；**默认不生成落盘交付物、不调用 `present_files`**，交付只在回复中给文本（表格/内容），从源头避免往该面板堆文件。唯一授权＝用户本轮明确点名（"落产物 / 生成文件 / 拉面板"），方才落盘并呈现，且授权仅当轮有效、跨轮失效。需留档的经**库务司正门归类落云端资料库**并登记索引（space-hub `archive`/`products`），不进 App 产物面板。交互型面板等必须落盘才能预览的产物，须当轮点名方属合法例外。｜验证 V-PRODUCT

$ grep -n 'S-19' ~/.codebuddy/rules/施工纪律.md
34:17. **S-19 产物区禁落令（520 版）**：用户原话「禁止落产物区，一律进资料库自己名下的文件夹」。520 名下只有一个夹：03-520Pro（名字一字不改）。硬令——①交付物一律进 03-520Pro，会话产物区是禁区不是过路点，连草稿都不许留成附件；②交付成立只看两样：夹内有文件 + 回执里有路径；③只在产物区出现 = 该轮判「未交付」，不许说「先放着回头存」；④判红：本轮产物区新增 > 0 即判红，不看夹里有没有同名兜底；⑤历史存量不删，但不再新增、不再当交付依据；⑥归位按「谁写的」——520 写的进 03、审计方批复进 04、规则进 05，收件方只负责搬进该去的夹，不负责放进自己家。全文由 iAn 代存 05 夹（`交付格式纪律-S15-S19-v2.md`），需要时向他要。｜判据 人工：交付后逐条问「本轮产物区新增是否 = 0？」「交付物进了 03-520Pro 夹吗？」「回执是否给了夹内完整文件名 + 路径？」任一项不满足即判未交付。
```

1. **`B-09` 是否包含落库去处授权？有。** 原文 `core-8.md:39`：「需留档的经**库务司正门归类落云端资料库**并登记索引（space-hub `archive`/`products`），不进 App 产物面板。」该句直接授权并指明落库通道 `space-hub archive/products`。
2. **`S-19` 是否禁「产物区」并要求进 `03-520Pro`？是。** 原文 `施工纪律.md:34`：「禁止落产物区，一律进资料库自己名下的文件夹」「①交付物一律进 03-520Pro，会话产物区是禁区不是过路点」「②交付成立只看两样：夹内有文件 + 回执里有路径」「④判红：本轮产物区新增 > 0 即判红」。
3. **同向还是相反？同向。** 两条禁的是同一对象（宿主 App「全部产物」面板 / `present_files`），去的是同一处（资料库）；`B-09:39` 点名的 `space-hub archive/products` 正是 `S-19:34` 要求的动作。原报告把 `B-09` 前半句与 `S-19` 对列，属**后半句读漏**，不存在「一个说不落、一个说必须落」的对立。
4. **能否拿出比审计侧时序更硬的「矛盾」证据？拿不出。** 全仓检索无任何会话明确援引 `B-09` 作为「不必落库」依据的文字，也无任何条文写「不必落库」：

```
$ grep -rnE '不必落库|无需落库|不需要落库|依据 ?B-09' docs/ protocol/ | head -20
（无输出，rc=1）
```

**更正后的归因**：**闸降级 + 条款后半句被读漏**。时间证据见 §2 R2；`B-09`/`S-19` 原文不动，修法走 R3 分叉方案，不碰条文（§3、§5 R3）。

## 2 R2 · 补齐时序链

### 2.1 `INSTR-099 R1` commit 与降 warn 前后

```
$ git show --format='%H%n%ai%n%s' --stat 6e56cd3 | head -8
6e56cd3cc1de66b2840655a1bc008fcae2951213
2026-12-13 00:53:32 +0800
op: 落库欠账降为装机提示 + 钩子写仓移出提交路径（INSTR-099 R1 T1+T2）
 hooks/pre-commit       | 60 ++++++++++++++++++++++++++++++--------------------
 hooks/sync_channels.sh |  9 ++++++++
 secret_scan.baseline   | 21 ++++++++++++++++++++++
 verify.sh              | 11 ++++++++-
 4 files changed, 76 insertions(+), 25 deletions(-)

$ git log --oneline -S '落库欠账' -- verify.sh
6e56cd3 op: 落库欠账降为装机提示 + 钩子写仓移出提交路径（INSTR-099 R1 T1+T2）

$ git show 6e56cd3^:verify.sh | sed -n '997,1005p'
# ★ v0.8.64（方案v3 梯度④）：交付落库对账——每轮交付必落资料库，有 bump 无回执=假交付
# 判据与三态见 verify/gate_archive_ledger.py（--selftest 内置正反向）。
echo
echo "[交付落库对账（v0.8.64 起·方案v3：archive_ledger 数据基座）]"
if python3 "$TARGET/verify/gate_archive_ledger.py" > /tmp/_arch_ledger.out 2>&1; then
  ok "交付落库对账：近期版本 bump 均有落库回执（或无可判对象）"
  grep -c '  ✓ \[archive-ledger\]' /tmp/_arch_ledger.out >/dev/null 2>&1
else
  no "交付落库对账有红项（假交付/ledger 损坏）："     ← 降级前：阻断（进 FAILS/rc）

$ sed -n '1026,1037p' verify.sh
echo "[交付落库对账（v0.8.64 起·方案v3：archive_ledger 数据基座）]"
if python3 "$TARGET/verify/gate_archive_ledger.py" > /tmp/_arch_ledger.out 2>&1; then
  ok "交付落库对账：近期版本 bump 均有落库回执（或无可判对象）"
  grep -c '  ✓ \[archive-ledger\]' /tmp/_arch_ledger.out >/dev/null 2>&1
else
  # ★ INSTR-099 R1 任务1（2026-12-13）：落库欠账从「装机阻断」降为「提示」。
  #   只降 verify.sh 的接法（warn 不进 FAILS/rc），gate_archive_ledger.py 判定强度不变：
  #   单跑 `python3 verify/gate_archive_ledger.py` 仍 rc=2，CI/交单照旧判红。
  #   理由（审计侧实证）：提交本身会产生欠账 → 欠账又阻断下一次 install.sh，机制自锁
  #   （从 6a27851 起干净 clone 跑 install.sh 恒 rc=1，而 6a27851^ 绿）。
  warn "交付落库对账有红项（提示，不阻断装机；判据强度不变，单跑 gate 仍 rc≠0）："
```

`git log -S` 确认仅 `6e56cd3` 一次改动；此前为 `no` 阻断，此后为 `warn` 提示。`gate_archive_ledger.py` 判定强度未变，单跑实测：

```
$ python3 verify/gate_archive_ledger.py
  ✗ [archive-ledger] 落库欠账 4 条未还（账本制，不随窗口消失）：
       D-5425a1e-F02  01-方法论  ← 5425a1e  龄 4  应为「方法论条目（形态+修法+实例坐标）」
       D-5425a1e-F06  05-复盘与判例  ← 5425a1e  龄 4  应为「判例文档（含事件指针 event_ref）」
       D-83094dd-F02  01-方法论  ← 83094dd  龄 3  应为「方法论条目（形态+修法+实例坐标）」
       D-def40ae-F02  01-方法论  ← def40ae  龄 2  应为「方法论条目（形态+修法+实例坐标）」
     修法：把该轮交付经 space-hub archive / evolve-log 正门落库 → 探测器自动核销
rc=2
```

### 2.2 12-10 至 12-27 逐日落库件数（资料库节点 `updatedAt` 实查）

命令（`space=dPQlQDHy2BUBWH2Zecy8Kd`，递归遍历全部项目夹文件节点）：

```
$ cd ~/.codebuddy/skills/space-hub/scripts && python3 - <<'PY'
import space_hub as sh, datetime
from collections import Counter
sh.SPACE='dPQlQDHy2BUBWH2Zecy8Kd'
allnodes=[]
def walk(pid):
    for n in sh._kids(pid):
        allnodes.append(n)
        if n.get('kind')=='folder': walk(n.get('id'))
for r in sh._kids(''):
    if r.get('kind')=='folder': walk(r.get('id'))
files=[n for n in allnodes if n.get('kind')!='folder']
c=Counter()
for n in files:
    t=int(n.get('updatedAt') or 0)
    if t: c[datetime.datetime.fromtimestamp(t/1000).strftime('%Y-%m-%d')]+=1
for d in [f'2026-12-{i:02d}' for i in range(10,28)]:
    print(d, c.get(d,0))
PY
```

输出原文：

```
2026-12-10 3
2026-12-11 25
2026-12-12 18
2026-12-13 4
2026-12-14 1
2026-12-15 0
2026-12-16 0
2026-12-17 0
2026-12-18 0
2026-12-19 0
2026-12-20 0
2026-12-21 0
2026-12-22 0
2026-12-23 0
2026-12-24 0
2026-12-25 0
2026-12-26 0
2026-12-27 2
```

**精确读数（不硬套"当天归零"）**：`6e56cd3` 于 12-13 00:53 降级；降级后 12-13 仍有 4 件（01:20 的 101/101R/102 等惯性落库）、12-14 有 1 件（22:24 `DLV-520-20261214-089`），**12-15 至 12-26 连续 12 天整齐归零**；12-27 的 2 件为本轮补证 B 真查正例 `_520_cloud_positive.json`（`aQn4DYKPLYRDZYHMlFIqba`，12:51）与 `_520_cloud_doc_positive.md`（`crw7G0YyWQiiy1iK8VRICG`，12:52），**不是交付单**。故因果方向上「先降级、后归零」成立（降级早于归零 39 小时），归零起点是 12-15 而非 12-14 当日；这是比审计侧 §4 时序表更精确的读数。

## 3 R3 · 修法分叉三方案（只出方案，未施工）

三案共同前提：**不改 `B-09`/`S-19`/`core-8.md`/`施工纪律.md` 任何条文**（令 §7.1、V-4）。

| 方案 | 做法 | 影响面 | 回滚方式 | 风险 |
|---|---|---|---|---|
| **甲：恢复 `verify.sh` 落库对账为阻断** | 将 `verify.sh:1036` `warn` 改回 `no`（等价 `git revert 6e56cd3` 的 verify.sh 单点），使欠账进 FAILS/rc | 仅 520pro `verify.sh`、`pre-commit` ④、`push.sh` 自检；不触其他三账号 | `git revert <该提交>` 或把 `:1036` 改回 `warn` | **高**：重演 6a27851 装机自锁（见下）；且 `gate_archive_ledger.py` 只查 8 个技能 bump，查不到交付单漏落库 |
| **乙：保留 warn，改在 CI / 交单侧硬闸** | 保持 `verify.sh:1036` warn 不动；在 `protocol/bin/dlv_check.py` 与 `protocol/bin/push.sh` 自检点调 `cloud_delivery_gate.py --verify-cloud <DLV单>`，缺七证或真查不过即 BLOCK 交单/推送 | 520pro 交单路径；iAn/AppV2/audit 需在各自侧接同一个 gate；装机 `install.sh` 不受影响 | 摘除新增调用点，`dlv_check.py`/`push.sh` 回退 | 中：需要跑闸环境有资料库凭据（宿主 `CODEBUDDY_SESSION_ID`）；审计侧办公租户不可达，只能由接单施工方侧跑 |
| **丙：补 `D-33`/`D-34` 的 `detect`，走 registry 机制** | 仅在 `RULES-REGISTRY.json` 把 `D-33`/`D-34` 的 `detect: null` 填为 `protocol/bin/cloud_delivery_gate.py`（其余 22 条 `detect:null` 不动），并由 `rules_gate.sh` 按同样四点一致性接线 | 登记表 + `rules_gate.sh`；与 FT 票 C9/C10 对齐；需与正文升版同批以保四处一致 | 恢复两行 `detect: null` 与 `rules_gate.sh` 原接线 | 中：registry 与 `DELIVERY-RULES.md`/`VERSION.json`/`RULES.ref.json` 四处一致约束，必须同批升版，不能单独热改；不解决装机欠账对象问题 |

### 3.1 正面回答 12-13 降级的原始理由与「恢复阻断会不会重演自锁」

`verify.sh:1032-1035` 原文已列于 §2.1：**「提交本身会产生欠账 → 欠账又阻断下一次 `install.sh`，机制自锁（从 `6a27851` 起干净 clone 跑 `install.sh` 恒 rc=1，而 `6a27851^` 绿）」**。实证：

```
$ git show --stat --oneline 6a27851 | head -6
6a27851 Chore: 账本同步 + 交接切 099（RPT 汇报已推 3a85bb2）
 archive_ledger.json                                | 33 ++++++++++++++++++++
 docs/handoff_latest.md                             |  6 ++--
 verify/delivery_debt.json                          | 36 +++++++++++++++++++++
```

**结论：方案甲直接恢复阻断会重演自锁，不可单独采用。**

自锁根因不是"warn 太软"，而是**欠账判定对象选错**：`verify/gate_archive_ledger.py:3-5` 的判据是「各技能 CHANGELOG 近 3 天内新增的版本条目，必须在 `archive_ledger.json` 有落库回执」，于是「提交 CHANGELOG bump」这个动作本身就制造欠账，下一次装机立刻被自己刚提交的改动卡死。

**可验证破法（供用户拍板后选乙/丙落地，本轮不动手）**：把欠账对象从「技能 CHANGELOG bump / 未落库的提交」改为「**已入库的 `docs/交付/DLV-*.md` 内嵌七证 + `cloud_delivery_gate.py --verify-cloud` 真查**」，交付顺序写死为「先落库取 `node_id`/`parent_id` 与导出实测 sha256 → 再写 DLV 单入仓」。任何 commit 落盘瞬间欠账恒为 0，装机不被自锁；漏落库的 DLV 单则在交单侧被硬闸抓出。

三条可复跑验证：

1. 干净 clone + 隔离 HOME 跑 `bash install.sh` → 期望 `INSTALL_RC=0`（不自锁）；
2. 造一份只有路径、无真实 `node_id` 的假 DLV 单跑 `python3 protocol/bin/cloud_delivery_gate.py --verify-cloud <假单>` → 期望 `NO_CLOUD_PROOF` 且 rc≠0（能抓假交付）；
3. 造一份抄别处真 `node_id` 但父级/内容不符的单跑同一命令 → 期望 `PARENT_MISMATCH` / `FAKE_PROOF` 且 rc≠0。

## 4 R4 · 补证 B 三项 UNKNOWN 的复跑条件（写成可执行判定）

### 4.1 `19901` 锁判定式

- **「锁仍在」**：`space.manage.export-node` 返回 JSON 不含 `data.taskId` 且响应含 `code:19901`（或消息含 `19901` / 导出互斥锁）；或 `space.manage.query-export-progress` 连续 10 次轮询（间隔 0.2s）后 `data.status != "done"` 或无 `cosUrl`；或下载 `cosUrl` 抛异常/非 200。
- **「已释放」**：`space.manage.export-node` 返回 `{"api":"space.manage.export-node","data":{"taskId":"si-<uuid>"},...}`，且 `space.manage.query-export-progress` 返回 `{"api":"space.manage.query-export-progress","data":{"status":"done","progress":100,"fileName":"<目标标题>","cosUrl":"..."}}`，且该 `cosUrl` 下载字节可算得 sha256。

本轮实测原文（仅记状态与字节，不记录含临时签名的 URL，遵 B-05）：

```
$ python3 ~/.codebuddy/skills/library/space_api.py space.manage.export-node --nodeId=foJpNRYVQdY4f3H5n8lYX0 --kind=doc
{"api":"space.manage.export-node","data":{"taskId":"si-7c38b436-b34c-465f-87e8-8ecacf37d524"},"traceid":"1df0fc1ada5a4a262ca0507e4a1346a4"}

$ python3 ~/.codebuddy/skills/library/space_api.py space.manage.query-export-progress --taskId=si-7c38b436-b34c-465f-87e8-8ecacf37d524 | head -c 260
{"api":"space.manage.query-export-progress","data":{"status":"done","progress":100,"fileName":"RPT-520-20261213-PG-LOCK.md","fileType":"md","mimeType":"text/markdown","cosUrl":"https://...（签名 URL 略）"}}

$ python3 - <<'PY'
# 下载 cosUrl 并算 sha256（同上两 API 串联），输出：
PY
status done fileName RPT-520-20261213-PG-LOCK.md
bytes 6271 sha256 bdcbe146fb37850e93b00cd4f79065b34475621583d7e2afd6291636ef2f67a6
```

### 4.2 复跑命令原文、want 值、记账口径

**复跑命令**：

```
$ python3 protocol/bin/cloud_delivery_gate.py --verify-cloud-selftest; echo "rc=$?"
```

**want 值（四项逐条）**：

| 成功标准 | want |
|---|---|
| 反例1 抄别处真 `node_id` 填错夹 | `PARENT_MISMATCH`（`obs.node_parent=GMeFNeBTxuo3yXwzhrnnCj`、`obs.parent_title=01-交付单`） |
| 反例2 `cloud_sha256` 编造 | `FAKE_PROOF`（`obs.actual_sha256=bdcbe146fb37850e93b00cd4f79065b34475621583d7e2afd6291636ef2f67a6`、`obs.actual_bytes=6271`） |
| 反例3 只有路径无节点 | `NO_CLOUD_PROOF`（`obs={}`） |
| 正例4 真实上传且 sha256 一致 | `PASS`（同上 actual sha256/bytes） |
| 总判定 | `CLOUD_VERIFY_RESULT 4/4 GREEN`、`rc=0`；文本层 `RESULT 16/16 GREEN`、`rc=0` |

**本轮实测输出原文**（两处自证用例声明错误已修正，见下）：

```
GREEN | 反例1 抄别处真node_id填错夹 | want=PARENT_MISMATCH got=PARENT_MISMATCH | obs={"node_title": "RPT-520-20261213-PG-LOCK", "node_parent": "GMeFNeBTxuo3yXwzhrnnCj", "node_size": 5628, "parent_title": "01-交付单", "actual_sha256": "bdcbe146fb37850e93b00cd4f79065b34475621583d7e2afd6291636ef2f67a6", "actual_bytes": 6271}
GREEN | 反例2 sha256编造 | want=FAKE_PROOF got=FAKE_PROOF | obs={"node_title": "RPT-520-20261213-PG-LOCK", "node_parent": "GMeFNeBTxuo3yXwzhrnnCj", "node_size": 5628, "parent_title": "03-520Pro", "actual_sha256": "bdcbe146fb37850e93b00cd4f79065b34475621583d7e2afd6291636ef2f67a6", "actual_bytes": 6271}
GREEN | 反例3 只有路径无节点 | want=NO_CLOUD_PROOF got=NO_CLOUD_PROOF | obs={}
GREEN | 正例4 真实上传且sha256一致 | want=PASS got=PASS | obs={"node_title": "RPT-520-20261213-PG-LOCK", "node_parent": "GMeFNeBTxuo3yXwzhrnnCj", "node_size": 5628, "parent_title": "03-520Pro", "actual_sha256": "bdcbe146fb37850e93b00cd4f79065b34475621583d7e2afd6291636ef2f67a6", "actual_bytes": 6271}
CLOUD_VERIFY_RESULT 4/4 GREEN
rc=0
$ python3 protocol/bin/cloud_delivery_gate.py --selftest
RESULT 16/16 GREEN
rc=0
```

**修正的两处自证用例声明错误**（`protocol/bin/cloud_delivery_gate.py:255-256`，非判据逻辑改动）：① 反例1 原 `want=["PARENT_MISMATCH","WRONG_PARENT_ID"]`，`WRONG_PARENT_ID` 是文本层 `check()` 标签（`:111`），真查层 `verify_cloud()` 在 `if errs: return`（`:143`）后只报 `PARENT_MISMATCH`（`:158`），故 want 改为 `["PARENT_MISMATCH"]`；② 反例2 原改 `sha256="0"*64`，但 `POSITIVE` 声明 `match_mode=NORMALIZED_MATCH`，`verify_cloud()` 在 `:205` 比对的是 `cloud_sha256` 而非 `sha256`，故改为 `cloud_sha256="0"*64`。

**若复跑仍 19901 的记账口径**：记 `UNKNOWN（CLOUD_PROBE_UNAVAILABLE，客观不可测，服务端导出互斥锁）`，**不记 PASS 也不记 FAIL**；元数据真查层（`node-info` 存在性/父级/父夹标题/size，`verify_cloud():149-175`）可独立判 `NO_CLOUD_PROOF`/`PARENT_MISMATCH`/`WRONG_CLOUD_PATH`，但内容一致性项不得宣称已验。本轮锁已释放且 4/4 GREEN，三项 UNKNOWN 全部消解，无需按此口径记账。

## 5 R5 · 补证 A「四家全 warn、无牙」落到行号

四家实名：**520 / iAn / AppV2（V2） / audit（审计侧单）**。

| 家 | warn / 提醒行号（原文） | 挂闸缺口（该挂没挂的调用点） |
|---|---|---|
| **520** | `verify.sh:1036` `warn "交付落库对账有红项（提示，不阻断装机；判据强度不变，单跑 gate 仍 rc≠0）："`；`hooks/next_anchor.py:655` `msg += '｜📦 提醒：archive_ledger 今日无落库回执——本轮交付完成后走 space-hub archive 正门落库'` | `verify.sh:1027`（原 `6e56cd3^:verify.sh:1005` 为 `no` 阻断，降级后 else 分支不入 FAILS）；`protocol/bin/rules_gate.sh` 全文仅 112 行，末段调用 `rules_audit.py --consistency`（`:112`），**无 `cloud_delivery_gate.py` 调用点**；`protocol/bin/dlv_check.py` 检索 `node_id`/`parent_id`/`我的资料` 命中 0 |
| **iAn** | **无自有 warn 行**；仅共享 520 仓 `verify.sh:1036` / `hooks/next_anchor.py:655`（且 `:648` `_led = os.path.join(root, 'archive_ledger.json')` 只读 520 仓账本，实际不覆盖 iAn）；`施工纪律.md:34` S-19 判据为「人工问法」，不进机检 | `DELIVERY-RULES.md:756` `WRONG_CLOUD_PATH` 正则列出 `01-知源App-iAn` 但全仓零脚本实现（`D-33`/`D-34` `detect:null`）；iAn 交付单不在 520pro `docs/交付/` 树，`verify.sh:1027` 覆盖不到 |
| **AppV2（V2）** | **无自有 warn 行**；同上仅共享 `verify.sh:1036` / `hooks/next_anchor.py:655`，实际不覆盖 AppV2 | `DELIVERY-RULES.md:750,756` 列出 `02-知源App-AppV2` 但零脚本执行；同上缺口（V2 侧未接 `cloud_delivery_gate.py`） |
| **audit（审计侧单）** | **无自有 warn 行**；同上仅共享 `verify.sh:1036` / `hooks/next_anchor.py:655`，且审计侧单由接单施工方代落进 `04-交付中枢-审计`（`DELIVERY-RULES.md:741,762-765`），无独立提醒 | 代落单无校验入口：`cloud_delivery_gate.py` 文本层虽有 `DELEGATE_PROOF_MISSING`/`AUDIT_SELF_PUBLISH`（`:106,108`），但按令 §7.3 **未挂进 `rules_gate.sh`/`verify.sh`**；`D-33.1:687`「只能由审计方交付」与 `D-34 附②:762` 冲突未收口 |

**取证命令原文**：

```
$ grep -nE 'warn .*(落库|archive|资料库)|提醒：archive_ledger|产出出口未接线' verify.sh hooks/next_anchor.py
verify.sh:5:#   只改本脚本的接法（warn 不进 FAILS/rc）；verify/gate_archive_ledger.py 判定强度不变，
verify.sh:389:      || no "  └ 产出出口未接线（学习成品不会进资料库）"
verify.sh:1032:  #   只降 verify.sh 的接法（warn 不进 FAILS/rc），gate_archive_ledger.py 判定强度不变：
verify.sh:1033:  #   单跑 `python3 verify/gate_archive_ledger.py` 仍 rc=2，CI/交单照旧判红。
verify.sh:1036:  warn "交付落库对账有红项（提示，不阻断装机；判据强度不变，单跑 gate 仍 rc≠0）："
hooks/next_anchor.py:655:                    msg += '｜📦 提醒：archive_ledger 今日无落库回执——本轮交付完成后走 space-hub archive 正门落库'

$ grep -nE 'cloud_delivery|archive_ledger|receipt_gate|conclusion_gate|rules_audit|canon_check' protocol/bin/rules_gate.sh
112:  if ! python3 "$HUB/protocol/bin/rules_audit.py" --consistency >/tmp/rg_reg.txt 2>&1; then

$ grep -nE 'cloud|node_id|parent_id|Library|我的资料' protocol/bin/dlv_check.py
（无输出，rc=1）
```

## 6 禁止事项自检（§7 / V-4 / V-7 / V-8）

| 项 | 状态 | 凭据 |
|---|---|---|
| 不改规则条文（`core-8.md`/`施工纪律.md`/`DELIVERY-RULES.md`） | 未改 | 三文件只读取证 |
| 不升版（`VERSION.json`/`RULES.ref.json`） | 未改 | `rules_gate --check` 仍 v1.69 |
| 不挂 `cloud_delivery_gate.py` 进 `rules_gate.sh`/`verify.sh` | 未挂 | §5 `grep` 命中仅 `rules_audit.py` |
| 不向 iAn / AppV2 投递 | 未投 | 仅投 `outbox/520` 审计侧 |
| 不动 `detect:null` 24 条 | 未动 | `RULES-REGISTRY.json` 未改 |
| R3 只出方案未施工 | 是 | 三方案待用户拍板 |
| `cloud_delivery_gate.py --selftest` 16/16 GREEN | 是 | §4.2 输出原文 |
| 所有结论带命令原文与输出原文 | 是 | §1–§5 逐条附 |

```conclusion
{"source_head": "c5fc867", "commands": ["grep -n 'B-09' ~/.codebuddy/rules/core-8.md", "grep -n 'S-19' ~/.codebuddy/rules/施工纪律.md", "git show --format='%H%n%ai%n%s' --stat 6e56cd3 | head -8", "git log --oneline -S '落库欠账' -- verify.sh", "python3 protocol/bin/cloud_delivery_gate.py --verify-cloud-selftest; echo rc=$?", "python3 protocol/bin/cloud_delivery_gate.py --selftest; echo rc=$?"], "observed_output": ["core-8.md:39 含「需留档的经库务司正门归类落云端资料库并登记索引（space-hub archive/products）」", "施工纪律.md:34「禁止落产物区，一律进资料库自己名下的文件夹」+「交付物一律进 03-520Pro」", "6e56cd3cc1de66b2840655a1bc008fcae2951213 / 2026-12-13 00:53:32 +0800", "6e56cd3 op: 落库欠账降为装机提示 + 钩子写仓移出提交路径", "CLOUD_VERIFY_RESULT 4/4 GREEN rc=0", "RESULT 16/16 GREEN rc=0"], "minimal_repro": "在 520pro main=c5fc867 依次跑上述六条命令，应得 B-09 有落库授权、S-19 禁产物区、099 R1=6e56cd3、真查 4/4 GREEN、文本 16/16 GREEN；判据落点 protocol/bin/cloud_delivery_gate.py、verify.sh:1027-1037、hooks/next_anchor.py:655"}
```
