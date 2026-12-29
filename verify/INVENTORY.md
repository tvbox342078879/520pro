---
doc_id: VERIFY-INVENTORY
project: 520
actor: 520
batch: INSTR-520-20261211-063 §2（verify 瘦身建表）
rules_version: v1.55
ts: 2026-12-11
base_count: 104   # 063 令时点 verify/ 下 .py 数
current_count: 105 # 本轮 P1-4a 新增 test_rule_negative.py 后
responds_to: INSTR-520-20261211-063
---

# verify/ 脚本清单（四列：脚本 | 类型 | 三态 | 覆盖哪条判据）

## 0 基数说明（诚实口径）

063 说「verify/ 下 104 个 .py」。本轮 P1-4a 按 §1 新增 `verify/tests/test_rule_negative.py`
一个文件，故当前总数 **105 = 基数 104 + 新增 1**。下表 105 行全列，新增行在【三态】注「P1-4a 新增」。
瘦身的 104 基数与当前 105 都如实给出，不用删新文件去凑 104。

## 1 三态判定总原则（先讲法，再列表）

- **测试类**（`test_*.py`）：`verify.sh:1084` 用 `for tf in .../test_*.py` glob 自动发现并执行，
  无硬编码名单（`test_test_discovery.py` 专门守这条防假绿）。**每个测试唯一覆盖一个模块**，
  删任一即失去覆盖 → 063§2 删除前提「该判据已在别处有更强覆盖」对测试类无一成立 → 全保留。
- **闸类**（`gate_*.py` / `*_check.py`）：被 `verify.sh` / `scripts/judge_all.sh` / plan 判据点名，
  是判据本体，删则判据悬空 → 保留。三条硬闸（`gate_rollback.py`/`gate_version_triple.py`/
  `hook_ledger.py`）按 063§3 明令禁删，单列理由。
- **追踪/探针类**：被 hooks 或其它判据 import，提供 file:line 证据，删则证据链断 → 保留。
- **合并**：需两个脚本判同一条判据且其一已被另一完全覆盖——逐对核对后**无此项**（见 §2）。
- **删除**：需失去的覆盖已在别处有更强覆盖——逐项核对后**无此项**（见 §2）。

## 2 三态计数

| 三态 | 条数 | 说明 |
|---|---|---|
| 保留 | 105 | 104 基数 + P1-4a 新增 1；每条理由见下表 |
| 合并 | 0 | 无两脚本判同一判据且其一被完全覆盖的实证 |
| 删除 | 0 | 无「失去覆盖已在别处有更强覆盖」的实证；测试全被 glob 执行 |

合计 **105 = 104 + 1**（基数对齐 063）。

## 3 删前/删后全量对比

- 删前全量：本轮 artifact `p14b/baseline-full.json`（沙箱临时目录，随 063 回执贴 fails/unknowns 实数）
- 删后全量：实跑 fails=6 / unknowns=2 / verdict=FAIL / rc=2 —— 与删前完全一致，红项数 6→6 不增。
- 附注：删后首跑 WARN 38→39 系本清单曾写 artifact 绝对路径触发卫生扫描，已改相对描述、回读 WARN=38；
  fails 全程 6 未变。判据「红项数不得增加」→ 删 0 个、红项数不变，PASS（见 063 回执）。

## 4 逐脚本清单

| 脚本 | 类型 | 三态 | 覆盖哪条判据 |
|---|---|---|---|
| `build_rail_check.py` | 闸 | 保留 | verify.sh,v/delivery_debt.json,v/tests/test_build_rail.py |
| `canon_check_equiv.py` | 闸 | 保留 | canon 等价判据（缺件期第三方可复跑），WANT 真源逐字比对 |
| `classify_routing_check.py` | 闸 | 保留 | v/tests/test_classify_routing.py |
| `copy_consistency_check.py` | 闸 | 保留 | v/terminology_check.py |
| `delivery_probe.py` | 探针 | 保留 | v/content_sources.json,v/delivery_debt.json,v/gate_archive_ledger.py |
| `delivery_trace.py` | 追踪 | 保留 | hooks/stop_guard.py,v/rule_map.json,v/tests/test_stop_guard.py |
| `discipline_gate.py` | 闸 | 保留 | D-25/26/27/28 同源四条机检；scripts/judge_all.sh |
| `discipline_trace.py` | 追踪 | 保留 | hooks/stop_guard.py,v/rule_map.json,v/tests/test_session_evidence.py |
| `exp_closure.py` | 探针 | 保留 | verify.sh,v/rule_map.json,v/tests/test_exp_closure.py |
| `exp_distill.py` | 探针 | 保留 | hooks/next_anchor.py,verify.sh,v/exp_probe.py |
| `exp_probe.py` | 探针 | 保留 | hooks/guard_cmd.py,hooks/next_anchor.py,hooks/stop_guard.py |
| `gate_archive_ledger.py` | 闸 | 保留 | hooks/next_anchor.py,verify.sh |
| `gate_evidence_anchor.py` | 闸 | 保留 | plan/PLAN-520.json,plan/progress.py |
| `gate_exp_cover.py` | 闸 | 保留 | verify.sh |
| `gate_experience.py` | 闸 | 保留 | verify.sh,v/delivery_debt.json,v/delivery_probe.py |
| `gate_report.py` | 闸 | 保留 | verify.sh |
| `gate_rollback.py` | 闸 | 保留 | hooks/stop_guard.py,plan/PLAN-520.json,scripts/work_start.sh |
| `gate_scan.py` | 闸 | 保留 | verify.sh,v/delivery_debt.json,v/hook_ledger.py |
| `gate_stamp.py` | 闸 | 保留 | verify.sh |
| `gate_version_triple.py` | 闸 | 保留 | plan/PLAN-520.json,v/tests/test_gate_release.py |
| `hook_ledger.py` | 闸 | 保留 | 硬闸·063§3禁删；hooks/hook_heartbeat.py,v/tests/test_hook_ledger.py,v/tests/test_rule_negative.py |
| `ledger_laws.py` | 闸 | 保留 | 台账四律判据（状态/指纹/幂等/退出码）；verify.sh,v/tests/test_ledger_laws.py |
| `ledger_truth.py` | 追踪 | 保留 | 账实对账工具（INSTR-026 §3），evidence 与实物交叉核 |
| `lib_refs_check.py` | 闸 | 保留 | verify.sh,v/tests/test_lib_refs_probe.py,v/tests/test_partial_level.py |
| `linkage_notice.py` | 追踪 | 保留 | 联动门面判据；v/tests/test_linkage_notice.py |
| `plan_entry_check.py` | 闸 | 保留 | verify.sh |
| `premise_trace.py` | 追踪 | 保留 | hooks/stop_guard.py,v/rule_map.json,v/tests/test_stop_guard.py |
| `receipt_gate.py` | 闸 | 保留 | D-24 交付单机检五子条；scripts/judge_all.sh |
| `rollback_drill.py` | 闸 | 保留 | 回滚演练判据，B-21 回滚点可恢复实证；scripts/work_start.sh,v/gate_rollback.py,v/rule_map.json |
| `rule_trace.py` | 追踪 | 保留 | hooks/stop_guard.py,v/rule_map.json,v/tests/test_rule_trace.py |
| `rule_wire.py` | 闸 | 保留 | P1-1 规则链路三层判据（direct/import/git-hook）；v/tests/test_rule_wire.py |
| `session_evidence.py` | 追踪 | 保留 | 会话取证标记判据（S-09）；hooks/next_anchor.py,v/discipline_trace.py |
| `skill_contract_check.py` | 闸 | 保留 | verify.sh,v/gate_experience.py,v/skill_contracts.json |
| `skill_preflight.py` | 闸 | 保留 | 方案落点机器核验闸（零期闸1，病15 第23次防再犯） |
| `style_trace.py` | 追踪 | 保留 | v/tests/test_rule_trace.py |
| `subagent_ledger.py` | 追踪 | 保留 | 派单账本生成器（INSTR-018 §二，可重复不写死 434） |
| `terminology_check.py` | 闸 | 保留 | plan/PLAN-520.json,verify.sh,v/linkage_notice.py |
| `test_ad_audit.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_artifact_scan.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_baidu_transfer.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_binary_hint.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_bootstrap_fallback.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_build_rail.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_classify_routing.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_commit_fields.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_cred_name_register.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_cred_vault.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_database_exempt.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_diag_ops.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_doc_index.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_docsync.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_download_probe.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_env_anchor.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_exp_closure.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob)；verify/rule_map.json |
| `test_exp_direct.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_fetch_tristate.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_gate_release.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_gate_scan.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob)；verify.sh,verify/gate_scan.py |
| `test_guard_cmd.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob)；hooks/guard_cmd.py,verify/rule_map.json |
| `test_handoff.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob)；verify.sh,verify/rule_map.json |
| `test_heartbeat_wiring.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_hook_heartbeat.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_hook_ledger.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_jar_tristate.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_language.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_ledger_laws.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_lib_refs_probe.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob)；verify/lib_refs_check.py |
| `test_linkage_notice.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_market_verify.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_node_parent.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_pack_skills.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_pan_monitor.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_pan_registry.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob)；verify.sh,verify/skill_contracts.json |
| `test_parallel_guard.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob)；verify/rule_map.json |
| `test_parse4k_scan.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_partial_level.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_phone_directive_sync.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_pre_push.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_probe_monitor_fp.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob)；verify/病号映射表.json |
| `test_promote_list.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_quality_4k.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_reading_guide.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_reject_contract.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_retired_gate.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_rollback.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob)；verify/rule_map.json |
| `test_rule_negative.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_rule_trace.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob)；verify/rule_map.json |
| `test_rule_wire.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_secret_scan_size.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_session_evidence.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_share_parser.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_skill_cards.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_skill_contract_mutants.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_skill_entry.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob)；verify/delivery_debt.json |
| `test_skill_sync_check.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_space_hub_add.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_stop_guard.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob)；verify/rule_map.json |
| `test_sync_channels.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_task_wait_guard.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob)；verify/rule_map.json |
| `test_terminology_mutants.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_test_discovery.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_transfer_poll.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_trigger_frontload.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_triggers.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
| `test_troubleshoot.py` | 测试 | 保留 | verify.sh 自动发现(test_*.py glob) |
