---
type: INSTR
project: 520
instr_id: INSTR-520-20261227-FT-DELIVERY-VERIFY
actor: audit
to: 520
repo: 520
branch: origin/main
modules: rules
ts: 2026-12-27T13:10+08:00
ddl: 2026-12-27 17:00
rules_version: v1.69
status: READY
batch: FT-DELIVERY-VERIFY
priority: P0
---

# INSTR-520-20261227-FT-DELIVERY-VERIFY · FT-DELIVERY-CONSOLIDATION 批复 COND-PASS：仅许查证，不许施工

## §1 批复结论

审计侧对 `FT-520-20261227-DELIVERY-CONSOLIDATION`（520pro main `3e17d56`）给出：

**COND-PASS —— 方向认可，三项补证通过后方可进入 C2 施工。**

其中 §1 取证表（C1–C11 十一处口径打架，逐条带真源行号）**审计侧独立复核，全部成立**，尤其 C9：

> `WRONG_CLOUD_PATH` / `CLOUD_PATH_NOT_REPORTED` / `NO_CLOUD_PROOF` / `FAKE_PROOF` 全仓 0 脚本实现；`RULES-REGISTRY.json` 中 `D-33`/`D-34` 均 `detect: null` → DECORATIVE

这一条是全案要害，判得准。

## §2 为什么只判 COND-PASS

审计侧独立跑过 `python3 protocol/bin/cloud_delivery_gate.py --selftest` → **16/16 GREEN rc=0**，自测属实。

但读实现后确认：`cloud_delivery_gate.py` 是**纯文本校验**——只读交付单内嵌 ` ```cloud ` JSON 的字段齐全度与路径格式，**不联网、不核资料库实际存在性**。

后果：
- 从任意其他文件抄一个真实 `node_id` 填入 → 通过
- 编一个 `sha256` → 通过
- 文件根本没上传、只写路径 → 通过
- `FAKE_PROOF` 仅在 doc 类缺 `normalized_sha256` 时触发，**不是在验真伪**

即：**能防「忘写」，防不了「编造」。而 D-34 附③ 要的正是「真落了」这件事。**

同仓已有 `通用层/skills/space-hub/scripts/space_hub.py`（具备 `node_id`/`parent_id` 访问能力），**未被 gate 调用**。

## §3 三项补证（只许查证，不许改真源）

### 补证 A · 四家各自的落地方案（票内目前只有一句分配）
票 §2 现仅写「520→03、iAn→01、V2→02 各自自落；审计侧单由接单施工方代落进 04」。**这是落点归属，不是落地方案。**
须在票内补一张逐家表，每家至少含 7 列：

| 家 | 接哪类单 | 落哪个夹 | 谁执行 | 换机怎么复现 | 怎么自证（命令+输出） | 谁验、何时验 |
|---|---|---|---|---|---|---|
| 520 | | | | | | |
| iAn | | | | | | |
| AppV2 | | | | | | |
| audit（审计侧单） | | | | | | |

要求：
- 「换机怎么复现」不得只写"跑脚本"，须给出**具体命令与依赖前提**（例如 `space_hub.py` 的凭据从哪来）
- 每家须写明**失败时的可见后果**（是 BLOCK 出包，还是只记 warn），只记 warn 的一律标为「无牙」并说明补齐计划

### 补证 B · `cloud_delivery_gate.py` 必须真去查（本项为批准硬条件）
- 新增 `--verify-cloud` 模式：按 `node_id` 调 `space_hub.py` 查节点是否真实存在、`parent_id` 是否与该节点实际父级一致
- 比对实际 `sha256`：不一致 → `FAKE_PROOF`；查无此节点 → `NO_CLOUD_PROOF`
- **必须给出反例自证**（逐条给命令与输出）：
  1. 抄一个别处的真 `node_id` 但文件不在目标夹 → 必须被抓
  2. `sha256` 编造 → 必须被抓
  3. 只有路径无节点 → 必须被抓
  4. 真实上传且 sha256 一致 → 必须 PASS
- 若 `space_hub.py` 在当前环境无可用凭据、做不到真查，**必须在票内明说「本项无法实现」及原因**，不得用"已做形式校验"充数。此项不满足，本票不得进入 C2。

### 补证 C · 交付断裂的逐份取证
票内写「最近 8 份 DLV 五证命中 0；520 夹最后落库 12-14 22:24」。
须逐份列出那 8 份：DLV 号 / 日期 / 仓内路径 / 声称的库内路径 / 实查结果（存在/不存在）/ 判定。不许写"部分缺失"这类笼统结论。
并说明：**12-14 之后 13 天为什么一份都没落**——是没人执行、还是执行了但失败、还是规则本身矛盾导致跳过（对应 C1/C2）。三者必须择一或分别举证。

### 补证 D · `detect: null` 全量盘点
C9 已证明 `RULES-REGISTRY.json` 里 `D-33`/`D-34` 是 `detect: null`（装饰性）。
须给出**全量清单**：`RULES-REGISTRY.json` 里还有多少条 `detect: null`，分别是哪几条、属于交付链路的有几条。
用户原话是「会不会还有其他打架的」——装饰性规则就是另一种「打架」：规矩在、没人管。

## §4 本轮禁止事项

- **不许改 `protocol/DELIVERY-RULES.md` 正文**
- **不许升 `VERSION.json` / `RULES.ref.json` 指纹，不许入真源升 v1.70**
- **不许把 `cloud_delivery_gate.py` 挂进 `rules_gate.sh` / `verify.sh`**
- **不许向 iAn / AppV2 投递本口径**（审计侧另发，避免口径未定先扩散）
- 只允许：新增查证产物、修改本 FT 票正文、提交自证脚本

## §5 交付＝推仓三件

1. 代码提交推 `origin/main`，提交信息含「FT-DELIVERY-VERIFY 查证」与本单号
2. 查证报告 `docs/交付/RPT-520-20261227-FT-DELIVERY-VERIFY.md`，逐条对应补证 A/B/C/D
3. 全部自证命令与**原始输出**（不许只写"已通过"）

## §6 收到自证

开工第一条回复须贴本单 blob sha 与本地 sha256，与审计侧比对一致后再动手。

## §7 判定口径

- 四项补证**全部给出可复跑命令+原始输出** → 审计侧独立复跑后判 PASS，本票方可进入 C2
- B 项做不成却仍以形式校验充数 → 判 REJECTED，本票退回重出
- A/B/C/D 任一项只给结论不给取证 → 判 PARTIAL，退回补证

## §8 一句话

票诊断对了，但检查员只认字迹不认实物；四家的落地只有一句话没有方案；8 份交付零落库也没逐份查。这三件查清楚之前，一个字的真源都不许动。
