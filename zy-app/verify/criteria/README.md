# iAn 判据集（INSTR-520-20261224-130 交付包）

> **落点**：本目录为 520pro 仓内给 iAn 的交付包（`zy-app/verify/criteria/`）。iAn 仓 `origin/main`（`8717849`）的 `judge.py` 取 `--repo <iAn 树>` 即读本套判据；520 侧未直写 iAn 仓。
> **引擎实测格式**：`judge.py` 逐个读取 `verify/criteria/*.json`，每文件须为**单个对象**，含 `id` / `issue` / `assert`；`assert` 顶层为 `{"file": "<相对路径>", "all_of": ["字面量", ...]}` 或 `{"any_of": [...]}` 或 `{"ast": {...}}`。无 `static`、无否定断言、无跨文件调用链推理。派单 §6.C 样例的 `{"all_of": {"file":..., "strings":[...]}}` 与引擎不符，已按引擎实码落盘。
> **取证基准**：iAn `origin/main` 树对象 `8717849f37b52ef07f49745d3459c929930659dc`（codeload tarball，逐字节取自远端 main）。正例 `iAn 仓 judge.py --repo <iAn树>`：**绿 12 / 红 0，rc=0**；12 条逐条反例均 `rc=1` 且还原复跑 `rc=0`，原文见 本批交付单 `DLV-520-20261224-130`。

## 一、判据逐条一行（咬什么 / 对应 verify/*.py 或源码行 / 正例 / 反例）

| id | 咬什么（已实现能力） | 对应 `verify/*.py` 或源码行 | 正例证据 | 反例证据（破坏 → rc → 还原） |
|---|---|---|---|---|
| `IAN-VER-1` | 版本唯一真源：`build.gradle.kts` 读 `version.properties` 的 `versionCode`/`versionName`，不写死 | `release_check.py`（T2）；`app/build.gradle.kts:13,57-58` | PASS；`version.properties` 在 `:13`、两处 `versionProps[...]` 在 `:57-58` | `version.properties` → `__BROKEN130__`：`FAIL 缺失:version.properties`，`rc=1` → 还原 `rc=0` |
| `IAN-ID-1` | 身份认领真源：`env_id` 含 `zhiyuan-app-main`、`version: v`、`repo` 指向本仓 | `gate_version_triple.py`；`ENV_ID.json:2-5` | PASS；三字段齐 | `"env_id": "zhiyuan-app-main"` → `__BROKEN130__`：`FAIL 缺失`，`rc=1` → 还原 `rc=0` |
| `IAN-CORE8-1` | core-8 主本条数声明（`条目已扩到 B-20`）与元规则 M1/M2 | `core8_sync_check.py`；`boot/rules/core-8.md:12,19,21` | PASS；三串齐 | `条目已扩到 B-20` → `__BROKEN130__`：`FAIL 缺失`，`rc=1` → 还原 `rc=0` |
| `IAN-CORE8-2` | core-8 只读副本带 `[自动生成]` 派生声明与「禁止手改」 | `core8_sync_check.py`（Z3）；`docs/core-8.md:1` | PASS；声明在位 | `> [自动生成] 本文件由主本 boot/rules/core-8.md 派生` → `__BROKEN130__`：`FAIL 缺失`，`rc=1` → 还原 `rc=0` |
| `IAN-SEC-1` | SEC-1 L3 传输默认禁明文 + 仅音源域逐域放行 | `sec1_layer_check.py`（L3）；`network_security_config.xml:6-7` | PASS；`base-config=false` + `domain-config=true` + `a.kuwo.cn` | `cleartextTrafficPermitted="false"` → `true`：`FAIL 缺失:<base-config ...="false" />`，`rc=1` → 还原 `rc=0` |
| `IAN-UI-1` | UI 内容卡统一基准 `PanelTokens`（米色底/米黄描边/14dp/PanelCard） | `ui_token_check.py`；`PanelCards.kt:26-31,38` | PASS；五串齐 | `val RADIUS_DP = 14` → `val RADIUS_DP = 12`：`FAIL 缺失:val RADIUS_DP = 14`，`rc=1` → 还原 `rc=0` |
| `IAN-PASTE-1` | P0.72 粘贴即整理净化真源 `share_parser.clean` 与平台规则表 | `paste_clean_check.py`；`share_parser.py:10,45` | PASS；`PLATFORM_RULES`/`def clean(text)`/夸克百度正则齐 | `PLATFORM_RULES = {` → `__BROKEN130__`：`FAIL 缺失`，`rc=1` → 还原 `rc=0` |
| `IAN-MAN-1` | 治理件清单唯一真源 schema `governance-manifest/v1` 与 `files` | `manifest_complete.py`；iAn 仓 `manifest_governance.json:2,7` | PASS；schema + files + `AGENTS.md` 齐 | `"schema": "governance-manifest/v1"` → `__BROKEN130__`：`FAIL 缺失`，`rc=1` → 还原 `rc=0` |
| `IAN-NAV-1` | 底栏默认顺序与 `tabs` 构建一致（首页/云盘/工坊…） | `nav_align_check.py`；`MainActivity.kt:616,628-629` | PASS；`OrderStore.read(navCtx,"nav"` + `val tabs = buildList {` + 三项齐 | `OrderStore.read(navCtx, "nav"` → `__BROKEN130__`：`FAIL 缺失`，`rc=1` → 还原 `rc=0` |
| `IAN-CHK-1` | 签到/积分/补签卡核心常量与状态结构 | `account_gate.py`；`CheckInEngine.kt:15-17,21` | PASS；`UNLOCK_DAYS=7`、`PERMANENT_DAYS=30`、`data class State(` 齐 | `const val UNLOCK_DAYS = 7` → `const val UNLOCK_DAYS = 14`：`FAIL 缺失:const val UNLOCK_DAYS = 7`，`rc=1` → 还原 `rc=0` |
| `IAN-DIAG-1` | 全功能诊断探针三态接口 `ProbeResult.Status{PASS,FAIL,SKIP}` 与 `probe()` | **无对应 verify/*.py**；直接咬源码 `DiagProbe.kt:20,31,62,66` | PASS；接口与三态枚举齐 | `interface DiagProbe` → `__BROKEN130__`：`FAIL 缺失`，`rc=1` → 还原 `rc=0` |
| `IAN-PROBE-1` | 测活判据单一真源：分享胶囊走端侧 `probe_alive.batch_judge` 且分批 30 | `probe_align_check.py`（C1/C1b）；`LedgerStore.kt:383,385` | PASS；两串齐 | `"batch_judge"` → `"batch_judge_old"`：`FAIL 缺失:PythonBridge.call("probe_alive", "batch_judge"`，`rc=1` → 还原 `rc=0` |

## 二、剔除的 `verify/*.py`（32 个，均不可由当前引擎的 JSON 断言表达）

> 42 个脚本中，**10 个被 11 条判据对应**（`core8_sync_check` 对应 2 条），另 1 条 `IAN-DIAG-1` 无对应脚本、直接咬 `DiagProbe.kt` 源码行；其余 **32 个剔除**。
> 引擎只有字符串包含（`all_of`/`any_of`）与专用 `ast`（咬 `emit_event` 的 `extra` 字典），**无否定断言、无跨文件调用链推理、无运行时/真机执行**。下列脚本按「纯流程/纯人工/运行时/多分支算法」剔除；逐条理由见交付单 §三。

`account_gate` 已由 `IAN-CHK-1` 咬其签到引擎常量（非脚本本身）；`b5b_behavior`、`capability_check`、`cert_fp`、`claim_gate`、`confirmation_gate`、`deliver_gate`、`eventlog_recent_check`、`handoff_identity_check`、`handoff_ledger`、`harvest_kernel_check`、`history_align_check`、`judge`、`key_backup_drill`、`landing_gate_full`、`landing_guard`、`loadout_selfcheck`、`migrate_progress_status`、`panel_align_check`、`preflight_ledger`、`progress_contract`、`rollback_drill`、`rollback_gate`、`shell_guard_check`、`ship_delivery`、`ship_order_gate`、`signing_gate`、`stall_guard`、`sync_guard`、`test_progress_contract`、`ticket_gate`、`ui_word_check`、`undefined_check`。
