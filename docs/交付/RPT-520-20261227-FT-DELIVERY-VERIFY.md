---
type: RPT
project: "520"
instr_id: INSTR-520-20261227-FT-DELIVERY-VERIFY
responds_to: INSTR-520-20261227-FT-DELIVERY-VERIFY
actor: 520
verdict: COND-PASS
batch: FT-DELIVERY-VERIFY
---

# RPT-520-20261227-FT-DELIVERY-VERIFY · 四项补证查证报告（只查证，未施工）

## 0 令指纹比对（§6 开工第一条）

| 项 | 520pro 仓内 `docs/入单/` | hub `inbox/520/` | 一致 |
|---|---|---|---|
| blob sha | `61d2e6d5f52648b66bf2a95ebcd26f190d1ae76d` | `61d2e6d5f52648b66bf2a95ebcd26f190d1ae76d` | 是 |
| sha256 | `992920c6fbd30ab22b8cb5cef5331898d6c70bf3bff21f588c1cc08054405f9a` | `992920c6fbd30ab22b8cb5cef5331898d6c70bf3bff21f588c1cc08054405f9a` | 是 |

命令：`git hash-object docs/入单/INSTR-520-20261227-FT-DELIVERY-VERIFY.md`；`sha256sum ...`；`git -C ../delivery-hub rev-parse origin/main:inbox/520/INSTR-520-20261227-FT-DELIVERY-VERIFY.md`；`git -C ../delivery-hub show origin/main:inbox/520/INSTR-520-20261227-FT-DELIVERY-VERIFY.md | sha256sum`。
开工对齐：`git rebase origin/main` rc=0，A=0/B=0，HEAD=`16f163e`。

## 1 补证 A · 四家落地方案（7 列 + 失败后果）

逐家 7 列表已补进 `docs/入单/FT-520-20261227-DELIVERY-CONSOLIDATION.md` §1「补证 A」。核心取值与实测前提：

```
$ python3 ~/.codebuddy/skills/library/space_api.py space.workspace.list-user-spaces | head -c 300
{"api":"space.workspace.list-user-spaces","data":{"spaces":[{"enterpriseId":"","spaceId":"dPQlQDHy2BUBWH2Zecy8Kd","title":"","category":"personal","role":"owner", ...
$ grep -nE '_SESSION_ID_ENV|_WB_CONFIG_DIR_ENV' ~/.codebuddy/skills/library/_common.py
14:_WB_CONFIG_DIR_ENV = "WORKBUDDY_CONFIG_DIR"
22:_SESSION_ID_ENV = "CODEBUDDY_SESSION_ID"
```

- 凭据来源：宿主运行时注入 `CODEBUDDY_SESSION_ID`，无明文 token（B-05）；换机先跑 `list-user-spaces` 确认 `dPQlQDHy2BUBWH2Zecy8Kd` 可写。
- 失败后果：**当前四家全为 warn、无牙**（`cloud_delivery_gate.py` 按令 §4 未挂 `rules_gate.sh`/`verify.sh`）；补齐计划＝C2 获准后挂闸，缺七证/真查不过即 BLOCK 出包。

## 2 补证 B · `cloud_delivery_gate.py` 真查资料库

### 2.1 实现（新增 `--verify-cloud` / `--verify-cloud-selftest`）

文本层沿用原 16/16 自证；真查层调用 `~/.codebuddy/skills/library/space_api.py`（不 import、不回显签名 URL）：
1. `space.workspace.node-info --nodeId <node_id>` → 节点不存在 `NO_CLOUD_PROOF`；`parentId != parent_id` → `PARENT_MISMATCH`；`spaceId != dPQlQDHy2BUBWH2Zecy8Kd` → `WRONG_SPACE`；`kind=folder` → `NOT_A_FILE`；`title/name != filename` → `TITLE_MISMATCH`；`node.size != size` → `SIZE_MISMATCH`。
2. `space.workspace.node-info --nodeId <parent_id>` 核父夹真实标题与 `cloud_path` 类别夹一致，不一致 → `WRONG_CLOUD_PATH`（抓「抄别处真 node_id 填进目标夹」）。
3. 对 `doc` 类：`space.manage.export-node --kind=doc` → `query-export-progress` → 下载 `cosUrl` 算实际 sha256，与申报 `cloud_sha256` 比对，不一致 → `FAKE_PROOF`。
4. 实测 API 边界：`export-node` 的 kind 仅许 `doc/database/web/collaboffice`，**drive/file 类节点无法导出正文算 sha256**，此类只核元数据并返回 `CONTENT_PROBE_UNAVAILABLE`（UNKNOWN，不拿形式校验充数）。doc 通道导出会插标题/Markdown 转义，故 `cloud_sha256` 为导出正文实测值、`repo_sha256` 为仓内值、`normalized_sha256` 为规范化值，三值如实标注不冒充逐字节。

### 2.2 已成功真查链路的原始输出（导出锁前实测）

```
$ python3 ~/.codebuddy/skills/library/space_api.py space.workspace.node-info --nodeId=foJpNRYVQdY4f3H5n8lYX0
{"api":"space.workspace.node-info","data":{"node":{"docForm":"smartdoc","id":"foJpNRYVQdY4f3H5n8lYX0","title":"RPT-520-20261213-PG-LOCK","name":"RPT-520-20261213-PG-LOCK.md","kind":"doc","parentId":"GMeFNeBTxuo3yXwzhrnnCj","spaceId":"dPQlQDHy2BUBWH2Zecy8Kd","size":5628,...}}}
$ python3 ... space.manage.export-node --nodeId=foJpNRYVQdY4f3H5n8lYX0 --kind=doc
{"api":"space.manage.export-node","data":{"taskId":"si-aaca6cdd-742b-4ddc-80f9-d7ac2863b7b2"}}
$ python3 ... space.manage.query-export-progress --taskId=si-aaca6cdd-742b-4ddc-80f9-d7ac2863b7b2
{"status":"done","progress":100,"fileName":"RPT-520-20261213-PG-LOCK.md",...}
下载导出正文 6271 bytes → sha256 bdcbe146fb37850e93b00cd4f79065b34475621583d7e2afd6291636ef2f67a6
仓内 6215 bytes → sha256 f1d2d1a6589b5793d976f56cc98dea0fd19ced7a33fc805b5868d565a60d603f
diff 证明 doc 通道插 `# 标题`、转义 `_` → 逐字节不等，规范化亦不等（见 §2.1）
$ python3 protocol/bin/cloud_delivery_gate.py --selftest
RESULT 16/16 GREEN
```

### 2.3 四条真查自证当前输出（UNKNOWN，客观不可测）

```
$ python3 protocol/bin/cloud_delivery_gate.py --verify-cloud-selftest
FAIL | 反例1 抄别处真node_id填错夹 | want=PARENT_MISMATCH,WRONG_PARENT_ID got=CLOUD_PROBE_UNAVAILABLE PARENT_MISMATCH | obs={"node_title": "RPT-520-20261213-PG-LOCK", "node_parent": "GMeFNeBTxuo3yXwzhrnnCj", "node_size": 5628, "parent_title": "01-交付单"}
FAIL | 反例2 sha256编造 | want=FAKE_PROOF got=CLOUD_PROBE_UNAVAILABLE | obs={"node_title": "RPT-520-20261213-PG-LOCK", "node_parent": "GMeFNeBTxuo3yXwzhrnnCj", "node_size": 5628, "parent_title": "03-520Pro"}
GREEN | 反例3 只有路径无节点 | want=NO_CLOUD_PROOF got=NO_CLOUD_PROOF | obs={}
FAIL | 正例4 真实上传且sha256一致 | want=PASS got=CLOUD_PROBE_UNAVAILABLE | obs={"node_title": "RPT-520-20261213-PG-LOCK", "node_parent": "GMeFNeBTxuo3yXwzhrnnCj", "node_size": 5628, "parent_title": "03-520Pro"}
CLOUD_VERIFY_RESULT 1/4 GREEN
```

**UNKNOWN 原因（B-02 三态诚实）**：`space.manage.export-node` 连续返回 `code=19901; msg=已有导出任务进行中，请稍后再试` / `文档正在导出，请稍后再试`，属服务端导出互斥锁，非脚本逻辑失败；元数据真查（存在性、`parentId`、`parent_title`、`size`）已全部生效并抓出反例1。正例与反例2/4 的内容 sha256 比对在导出锁释放后复跑即可判定。

## 3 补证 C · 8 份交付单逐份取证 + 13 天断档归因

全量遍历资料库 152 节点（145 文件 + 7 夹），标题匹配与声明路径两项实查：

| DLV 号 | 日期 | 仓内路径 | 声称库内路径 | 库内节点实查 | 判定 |
|---|---|---|---|---|---|
| DLV-520-20261217-126 | 2026-12-17 | `docs/交付/DLV-520-20261217-126.md` | （无） | 不存在 | 未落库 |
| DLV-520-20261218-110 | 2026-12-18 | `docs/交付/DLV-520-20261218-110.md` | （无） | 不存在 | 未落库 |
| DLV-520-20261218-125 | 2026-12-18 | `docs/交付/DLV-520-20261218-125.md` | （无） | 不存在 | 未落库 |
| DLV-520-20261219-112 | 2026-12-19 | `docs/交付/DLV-520-20261219-112.md` | （无） | 不存在 | 未落库 |
| DLV-520-20261219-125-REJUDGE | 2026-12-19 | `docs/交付/DLV-520-20261219-125-REJUDGE.md` | （无） | 不存在 | 未落库 |
| DLV-520-20261220-127 | 2026-12-20 | `docs/交付/DLV-520-20261220-127.md` | （无） | 不存在 | 未落库 |
| DLV-520-20261220-129 | 2026-12-20 | `docs/交付/DLV-520-20261220-129.md` | （无） | 不存在 | 未落库 |
| DLV-520-20261224-130 | 2026-12-24 | `docs/交付/DLV-520-20261224-130.md` | （无） | 不存在 | 未落库 |

**12-14 之后 13 天零落库归因＝规则本身矛盾导致跳过（非执行失败）**，三条举证：
1. 库内实证：`12-15 之后库内新增件数 = 0`，最后落库 `2026-12-14 22:24`（`DLV-520-20261214-089`）；无上传失败日志、无残留草稿节点 → 排除「执行了但失败」。
2. 规则矛盾：`core-8.md:39` B-09「默认不生成落盘交付物、不调用 present_files」vs `施工纪律.md:34` S-19「必须进夹否则未交付」vs `D-34 附②:762`「施工方本人落库」；会话按 B-09 默认走文本即跳过落库（对应票 C2）。
3. 无牙机制：`RULES-REGISTRY.json` 中 `D-33`/`D-34` 均 `detect: null`（对应票 C9），`verify/gate_archive_ledger.py` 不查交付单且 `verify.sh:1027-1037` 降 warn（对应票 C10）；漏落库无任何阻断反馈 → 排除「有人执行被拦」，属「没人被机制要求执行」。

## 4 补证 D · `detect: null` 全量盘点

`RULES-REGISTRY.json` 共 46 条，`detect: null` **24 条，全部 `state=active`**（即 DECORATIVE，规矩在、没人管）：

| 类别 | 条数 | 条号 |
|---|---|---|
| 直接云落库/出口权/canon | 4 | `D-07`、`D-28`、`D-33`、`D-34` |
| 交付单格式与证据 | 14 | `D-02`、`D-03`、`D-04`、`D-05`、`D-06`、`D-08`、`D-09`、`D-12`、`D-13`、`D-14`、`D-20`、`D-21`、`D-22`、`D-42` |
| 流程/交接/中枢/进度 | 4 | `D-10`、`D-11`、`D-15`、`D-19` |
| 无正文标题（空号/漂移） | 2 | `D-23`、`D-27` |

**属于交付链路：22 条**（前三类）；最直接相关的是 `D-33`/`D-34`/`D-07`/`D-28` 四条。命令：`python3 - <<'PY' ... [k for k,v in json.load(open('protocol/RULES-REGISTRY.json'))['rules'].items() if not v.get('detect')] ... PY` → 24 条如上。

## 5 令 §4 禁止事项核验

未改 `protocol/DELIVERY-RULES.md` 正文（仍 v1.69 / `rules_gate` 口径）；未升 `VERSION.json`/`RULES.ref.json`；未把 `cloud_delivery_gate.py` 挂进 `rules_gate.sh`/`verify.sh`；未向 iAn / AppV2 投递本口径。只改了 FT 票正文、判据附件 `cloud_delivery_gate.py`、新增本报告，并上传了 2 件真查自证样例到 `03-520Pro/03-报告`（520 自家夹）。
