---
type: DLV
project: "520"
dlv_id: DLV-520-20270101-HBEVID
phase: DELIVERY
instr_id: INSTR-520-20270101-HBAUDIT-EVID
responds_to: INSTR-520-20270101-HBAUDIT-EVID
actor: 520
repo: 520
commit: d145f58d8dc3a3031f2cee70538632ff7305e777
parent: 53d47cb8c47b7d495379dbe0785aef3d3c5ffab1
instr_sha: b9fed41049290f81a3601963878017aa004e7edf
landing_ref: d145f58d8dc3a3031f2cee70538632ff7305e777
progress_ref: "docs/交付/DLV-520-20270101-HBAUDIT-EVID.md"
rollback_ref: pre-handover-hbaudit-evid-20270101
verdict: PASS
unknown: 0
author: 520
rules_version: v1.72
ts: 2027-01-01T22:15+08:00
criteria: [{"id":"E-1","result":"PASS","why":"边界说明写实（12-17 建口/12-17~12-24 回执制/12-28 起全文制），--since=20261228 理由写实；report 新增回执制时期清单区块含 11 份列名且明确不参与 rc；selftest 9/9、真跑 rc=0；见【一】(1)"},{"id":"E-2","result":"PASS","why":"12-17~12-24 只在主仓 11 份逐份四字段填全，附逐编号 ls-tree/grep RCPT 输出原文；8 份有同名 RCPT、3 份（107/108/130）逐编号无同名件；见【一】(2)"},{"id":"E-3","result":"PASS","why":"107/108 给出 RCPT-520-20261217-126.md 内容级覆盖 + 审计 NOTICE-520-20261218-126-PASS:67-68；130 给出审计 NOTICE-520-20261224-130-PASS 直连确认（判据 a403311/DLV 91d763a + 独立正反例复跑）；三份去向均为直连送达出处，按 §③ SAME=26 不补回传全文；见【一】(3)"},{"id":"E-4","result":"PASS","why":"pre-handover-audit-20270101 已推远端，git ls-remote --tags origin | grep -i handover 命中；成因=tag 仅本地建、从未按 ref 推，push.sh 用法不覆盖 tag；今后出单必贴 tag 远端可见命令；见【五】"}]
---

# DLV-520-20270101-HBAUDIT-EVID · HB-3 边界取证补正（E-1~E-4）

> 一句话：HB-1/HB-2/HB-4/HB-5 已 PASS 不动；本单只补 HB-3 边界证据——把「回传口建立前」的错误理由改为写实机制史、把 12-17~12-24 只在主仓的 11 份从制度性忽略改成制度性列名、对 107/108/130 逐份取证实答、把回滚 tag 推到远端。

## 收到自证与开工锚

```
$ git hash-object docs/入单/INSTR-520-20270101-HBAUDIT-EVID.md
1693b035a347ac85f5599a1b739222d34169b014
$ git log -1 --format='%H %s' hub/main -- inbox/520/INSTR-520-20270101-HBAUDIT-EVID.md
b9fed41049290f81a3601963878017aa004e7edf inbox(520): 投 INSTR-520-20270101-HBAUDIT-EVID（HB-3 边界取证补正）
$ git rev-parse hub/main:inbox/520/INSTR-520-20270101-HBAUDIT-EVID.md
1693b035a347ac85f5599a1b739222d34169b014
$ git ls-remote origin refs/heads/main
53d47cb8c47b7d495379dbe0785aef3d3c5ffab1	refs/heads/main
$ git status --short
 M verify/delivery_debt.json
 M "verify/\347\227\205\345\217\267\346\230\240\345\260\204\350\241\250.json"
?? "docs/\345\205\245\345\215\225/INSTR-520-20261229-FRESHSKIP.md"
?? "docs/\345\205\245\345\215\225/INSTR-520-20261229-PUSHTIMEOUT.md"
?? "docs/\345\205\245\345\215\225/INSTR-520-20261229-RULES-SYNCUNIFY.md"
?? "docs/\345\205\245\345\215\225/INSTR-520-20261229-RULES-T1.md"
?? "docs/\345\205\245\345\215\225/INSTR-520-20261229-RULES-T1A.md"
?? "docs/\345\205\245\345\215\225/INSTR-520-20261229-RULES-T2.md"
?? "docs/\345\205\245\345\215\225/INSTR-520-20261229-RULES-T5B.md"
?? "docs/\345\205\245\345\215\225/NOTICE-520-20261220-127-C1-RETURN.md"
?? "docs/\345\205\245\345\215\225/NOTICE-520-20261220-127-PASS.md"
?? "docs/\345\205\245\345\215\225/NOTICE-520-20261220-129-PASS.md"
?? "docs/\345\205\245\345\215\225/NOTICE-520-20261220-AGENT-ID.md"
?? "docs/\345\205\245\345\215\225/NOTICE-520-20261220-FT-REPLY-R1.md"
?? "docs/\345\205\245\345\215\225/NOTICE-520-20261220-FT-REPLY.md"
?? "docs/\345\205\245\345\215\225/NOTICE-520-20261220-RULES-167-R1.md"
?? "docs/\345\205\245\345\215\225/NOTICE-520-20261220-RULES-167-R2.md"
?? "docs/\345\205\245\345\215\225/NOTICE-520-20261220-RULES-167-RECAP.md"
?? "docs/\345\205\245\345\215\225/NOTICE-520-20261220-RULES-167.md"
?? "docs/\345\205\245\345\215\225/NOTICE-520-20261221-RULES-P1P8-REPLY.md"
?? "docs/\345\205\245\345\215\225/NOTICE-520-20261224-130-PASS.md"
?? "docs/\345\205\245\345\215\225/NOTICE-520-20261224-NOTE-DEHARDCODE.md"
?? "docs/\345\205\245\345\215\225/NOTICE-520-20261224-OVD4-REPLY.md"
?? "docs/\345\205\245\345\215\225/NOTICE-520-20261224-P8CLOSE-REPLY.md"
?? "docs/\345\205\245\345\215\225/NOTICE-520-20261224-RULES-P8-GRANT.md"
?? "docs/\345\205\245\345\215\225/NOTICE-520-20261225-C1-RULING.md"
?? hooks/commit-msg.bak-20261214
?? hooks/parallel_guard.py.bak-20261215-109
?? hooks/pre-commit.bak-20261213
?? hooks/pre-commit.bak-20261215-108
?? hooks/pre-push.bak-20261214
?? secret_scan.py.bak-20261215-108
?? verify.sh.bak-20261213
?? verify.sh.bak-20261215-106
```

- 本单 blob sha = `1693b035a347ac85f5599a1b739222d34169b014`（hub `inbox/520/` 与 520pro 审计侧直投 `53d47cb` 树内同一 blob）；`instr_sha` = `b9fed41049290f81a3601963878017aa004e7edf`（hub 真源投递 commit）；520pro 侧直投 commit = `53d47cb8c47b7d495379dbe0785aef3d3c5ffab1`。
- 开工 B=1 按 RULING-2 rebase 追平 `origin/main` 后 A/B=0/0；工作区上述两处自动改动与历史未跟踪令/备份未纳入本单提交。
- 规则真源 v1.72 未动；冒烟用例 `verify/smoke/INSTR-520-20270101-HBAUDIT-EVID.smoke.yaml`（E-SM-01~03）。

## 【一 取证】

### (1) E-1 边界口径写实 + 报告单列

**机制史实测**：

```
$ git log --reverse --oneline hub/outbox/520 | grep -m1 '回传口'
f352593 2026-12-17 新开 520→审计 回传口
$ git -c core.quotepath=false ls-tree -r --name-only hub/outbox/520 -- outbox/520 | grep '20261217'
outbox/520/RCPT-520-20261217-110-111-112-HANDOFF.md
outbox/520/RCPT-520-20261217-126.md
outbox/520/RPT-520-20261217-RULES-UNIFY.md
```

即 12-17 建口且当日即有回执；`outbox/520` 的 DLV 全文 25 份全落在 12-28 起。故 `--since` 保留 `20261228` 的理由不是「建口日」，而是**交付单全文制起点**；12-17~12-24 属回执制（RCPT/RPT），12-16 及更早属建口前，两档均不参与 rc，但前一档必须列名。

**脚本改动 diff（前后对照）**：

```diff
diff --git a/verify/outbox_delivery_check.py b/verify/outbox_delivery_check.py
index 7f49b4a..3a1f5cd 100644
--- a/verify/outbox_delivery_check.py
+++ b/verify/outbox_delivery_check.py
@@ -4,9 +4,14 @@
 判据：主仓 origin/main 的 `docs/交付/DLV-*.md` 与 hub 回传口
 `outbox/<proj>/` 的同名交付单必须逐字节一致（sha256 相等）。
-范围：`--since`（缺省 20261228 = 回传口首批 520 交付单日期）起的主仓单——
-  · 界内主仓单：必须回传且逐字相同，缺一/差一即 BLOCKED；
-  · 界外更早的历史单（回传口建立前，20261227 及以前）只报告份数，不计红、不要求补。
+范围与机制史（INSTR-520-20270101-HBAUDIT-EVID E-1 写实口径）：
+  · 2026-12-17 建口（outbox/520 首笔 f352593「新开 520→审计 回传口」，当日即有回执回传）；
+  · 12-17~12-24 走回执制（RCPT/RPT），12-28 起走交付单全文制（DLV）；
+  · `--since` 缺省 20261228 = 全文制起点（不是建口日期）；
+  · 界内主仓单（>= since）：必须回传且逐字相同，缺一/差一即 BLOCKED；
+  · 界外分两档明账，均不参与 rc：
+      1) 回执制时期（12-17~12-24）只在主仓的 DLV：逐份列名；
+      2) 建口前（12-16 及更早）的历史单：只报份数，不回溯。
@@ -24,6 +29,10 @@ import tempfile
 DATE_RE = re.compile(r'^DLV-(\d+)-(\d{8})')
+SINCE_DEFAULT = '20261228'       # 交付单全文制起点（12-17 建口，12-17~12-24 为回执制）
+RECEIPT_START = '20261217'       # 回传口建立日
+RECEIPT_END = '20261224'         # 回执制末日（次日 12-28 起全文制）
@@ -101,10 +110,16 @@ def collect(...):
+    # 界外明账分档：12-17~12-24 回执制时期只在主仓的逐份列名；更早建口前只计份数。
+    receipt_only = sorted(f for f in historical
+                          if RECEIPT_START <= DATE_RE.match(f).group(2) <= RECEIPT_END
+                          and f not in out_dlv)
+    pre_open = sorted(f for f in historical if f not in receipt_only)
     return {
         'cutoff': cutoff, 'scoped_total': len(scoped), 'same': same,
         'diff': diff, 'only_main': sorted(only_main),
         'historical': sorted(historical),
+        'receipt_only': receipt_only, 'pre_open': pre_open,
     }, None
@@ -130,8 +145,14 @@ def report(rc, res):
     for f in res['only_main']:
         print('ONLY_MAIN  %s' % f)
-    print('统计: SAME=%d DIFF=%d ONLY_MAIN=%d 界外历史单=%d（不计红）' % (
-        len(res['same']), len(res['diff']), len(res['only_main']), len(res['historical'])))
+    receipt_only = res.get('receipt_only', [])
+    pre_open = res.get('pre_open', [])
+    print('回执制时期（12-17~12-24）只在主仓的 %d 份（列名，不参与 rc）：' % len(receipt_only))
+    for f in receipt_only:
+        print('  RECEIPT_ERA_ONLY  %s' % f)
+    print('统计: SAME=%d DIFF=%d ONLY_MAIN=%d 回执制时期只在主仓=%d（列名不参与rc） 建口前历史单=%d（不计红）' % (
+        len(res['same']), len(res['diff']), len(res['only_main']),
+        len(receipt_only), len(pre_open)))
@@ -180,6 +201,7 @@ def selftest():
         open(os.path.join(main, 'docs/交付/DLV-520-20261101-OLD.md'), 'w').write('old\n')
+        open(os.path.join(main, 'docs/交付/DLV-520-20261220-R.md'), 'w').write('receipt era\n')
@@ -193,7 +215,17 @@ def selftest():
-        cases.append(('F1 围外历史单计数', res.get('historical') == ['DLV-520-20261101-OLD.md'], str(res.get('historical'))))
+        cases.append(('F1 建口前历史单计数', res.get('pre_open') == ['DLV-520-20261101-OLD.md'], str(res.get('pre_open'))))
+        cases.append(('F1b 回执制时期单列名', res.get('receipt_only') == ['DLV-520-20261220-R.md'], str(res.get('receipt_only'))))
+        import io
+        import contextlib
+        _buf = io.StringIO()
+        with contextlib.redirect_stdout(_buf):
+            report(rc, res)
+        _rep = _buf.getvalue()
+        cases.append(('F1c 报告单列区块', '回执制时期（12-17~12-24）只在主仓的 1 份（列名，不参与 rc）' in _rep
+                      and 'RECEIPT_ERA_ONLY  DLV-520-20261220-R.md' in _rep,
+                      'report 含区块与列名'))
@@ -238,7 +270,7 @@ def main():
-    main_ref, outbox_ref, proj, since = 'origin/main', 'origin/outbox/520', '520', '20261228'
+    main_ref, outbox_ref, proj, since = 'origin/main', 'origin/outbox/520', '520', SINCE_DEFAULT
```

**selftest 输出原文**：

```
$ python3 verify/outbox_delivery_check.py --selftest
  ok F1 正例一致 (rc=0 exp=0)
  ok F1 建口前历史单计数 (['DLV-520-20261101-OLD.md'])
  ok F1b 回执制时期单列名 (['DLV-520-20261220-R.md'])
  ok F1c 报告单列区块 (report 含区块与列名)
  ok F2 反例旧版 (rc=1 exp=1)
  ok F3 反例缺件 (rc=1 exp=1)
  ok F4 反例多件 (rc=1 exp=1)
  ok F5 分支不存在 (rc=2 exp=2)
  ok F6 主仓 ref 不存在 (rc=2 exp=2)
OUTBOX_CHECK_SELFTEST PASS (9/9)
```

**改后报告输出原文（E-SM-01，补推本单前 25 份 SAME；终验 26 份见【三】）**：

```
$ python3 verify/outbox_delivery_check.py --repo . --hub ../delivery-hub --main-ref origin/main --outbox-ref origin/outbox/520 --proj 520
SAME  d4f823197cdd  DLV-520-20270101-HANDOVER-AUDIT.md
回执制时期（12-17~12-24）只在主仓的 11 份（列名，不参与 rc）：
  RECEIPT_ERA_ONLY  DLV-520-20261217-107.md
  RECEIPT_ERA_ONLY  DLV-520-20261217-108.md
  RECEIPT_ERA_ONLY  DLV-520-20261217-111.md
  RECEIPT_ERA_ONLY  DLV-520-20261217-126.md
  RECEIPT_ERA_ONLY  DLV-520-20261218-110.md
  RECEIPT_ERA_ONLY  DLV-520-20261218-125.md
  RECEIPT_ERA_ONLY  DLV-520-20261219-112.md
  RECEIPT_ERA_ONLY  DLV-520-20261219-125-REJUDGE.md
  RECEIPT_ERA_ONLY  DLV-520-20261220-127.md
  RECEIPT_ERA_ONLY  DLV-520-20261220-129.md
  RECEIPT_ERA_ONLY  DLV-520-20261224-130.md
统计: SAME=25 DIFF=0 ONLY_MAIN=0 回执制时期只在主仓=11（列名不参与rc） 建口前历史单=44（不计红）
OUTBOX_CHECK PASS 一致 0 条异常
rc=0
```

### (2) E-2 12-17~12-24 只在主仓 11 份逐份定性表

取证命令：`for f in $(git ls-tree -r --name-only origin/main -- docs/交付/ | grep -E '^docs/交付/DLV-520-202612(17|18|19|20|21|22|23|24)' | sort); do ...; done`（逐编号 grep `hub/outbox/520` 的 `DLV-` 与 `(RCPT|RPT)-` 集合）。

| 主仓单号 | 回传口有无 DLV 全文 | 有无 RCPT/RPT 覆盖（给文件名） | 送达凭据（命令+输出，或「当时未回传」） |
|---|---|---|---|
| `DLV-520-20261217-107.md` | 无（DLV_FULL=无） | 无逐编号同名件；内容级 `RCPT-520-20261217-126.md`（C1 行） | `RCPT-520-20261217-126.md:33,42-43` 点名 `DLV-520-20261217-107.md`（92 行）与 before/after 实跑；审计 `NOTICE-520-20261218-126-PASS.md:67` C1 PASS；见 (3) |
| `DLV-520-20261217-108.md` | 无（DLV_FULL=无） | 无逐编号同名件；内容级 `RCPT-520-20261217-126.md`（C2 行） | `RCPT-520-20261217-126.md:34,44` 点名 `DLV-520-20261217-108.md`（112 行）与三次复跑；审计 `NOTICE-520-20261218-126-PASS.md:68` C2 PASS；见 (3) |
| `DLV-520-20261217-111.md` | 无 | `RCPT-520-20261217-110-111-112-HANDOFF.md` | `ls-tree ... grep 111` 命中 `outbox/520/RCPT-520-20261217-110-111-112-HANDOFF.md` |
| `DLV-520-20261217-126.md` | 无 | `RCPT-520-20261217-126.md`、`RCPT-520-20261218-126-C3.md`、`RCPT-520-20261218-126-C3-RETURN.md` | `grep 126` 命中上列 3 个 RCPT |
| `DLV-520-20261218-110.md` | 无 | `RCPT-520-20261217-110-111-112-HANDOFF.md` | `grep 110` 命中 `outbox/520/RCPT-520-20261217-110-111-112-HANDOFF.md` |
| `DLV-520-20261218-125.md` | 无 | `RCPT-520-20261218-125.md`、`RCPT-520-20261218-125-P1.md`、`RCPT-520-20261219-125-REJUDGE.md`、`RCPT-520-20261220-125-PASS-CLOSE.md` | `grep 125` 命中上列 4 个 RCPT |
| `DLV-520-20261219-112.md` | 无 | `RCPT-520-20261217-110-111-112-HANDOFF.md` | `grep 112` 命中 `outbox/520/RCPT-520-20261217-110-111-112-HANDOFF.md` |
| `DLV-520-20261219-125-REJUDGE.md` | 无 | `RCPT-520-20261219-125-REJUDGE.md` | `grep 125-REJUDGE` 命中 `outbox/520/RCPT-520-20261219-125-REJUDGE.md` |
| `DLV-520-20261220-127.md` | 无 | `RCPT-520-20261220-127-C1-RETURN-FIX.md`、`RCPT-520-20261220-127-REPO.md` | `grep 127` 命中上列 2 个 RCPT |
| `DLV-520-20261220-129.md` | 无 | `RCPT-520-20261220-129.md` | `grep 129` 命中 `outbox/520/RCPT-520-20261220-129.md` |
| `DLV-520-20261224-130.md` | 无（DLV_FULL=无） | 无逐编号同名件；`RPT-520-20261224-PLAN-ALIGN-C1-LIST.md:41` 仅点名补账 | 回传口无同名 RCPT；审计 `NOTICE-520-20261224-130-PASS.md` 直连确认；见 (3) |

逐编号检索输出原文：

```
--- DLV-520-20261217-107 ---   (无逐编号 RCPT/RPT)
--- DLV-520-20261217-108 ---   (无逐编号 RCPT/RPT)
--- DLV-520-20261217-111 --- outbox/520/RCPT-520-20261217-110-111-112-HANDOFF.md
--- DLV-520-20261217-126 --- outbox/520/RCPT-520-20261217-126.md
                             outbox/520/RCPT-520-20261218-126-C3-RETURN.md
                             outbox/520/RCPT-520-20261218-126-C3.md
--- DLV-520-20261218-110 --- outbox/520/RCPT-520-20261217-110-111-112-HANDOFF.md
--- DLV-520-20261218-125 --- outbox/520/RCPT-520-20261218-125-P1.md
                             outbox/520/RCPT-520-20261218-125.md
                             outbox/520/RCPT-520-20261219-125-REJUDGE.md
                             outbox/520/RCPT-520-20261220-125-PASS-CLOSE.md
--- DLV-520-20261219-112 --- outbox/520/RCPT-520-20261217-110-111-112-HANDOFF.md
--- DLV-520-20261219-125-REJUDGE --- outbox/520/RCPT-520-20261219-125-REJUDGE.md
--- DLV-520-20261220-127 --- outbox/520/RCPT-520-20261220-127-C1-RETURN-FIX.md
                             outbox/520/RCPT-520-20261220-127-REPO.md
--- DLV-520-20261220-129 --- outbox/520/RCPT-520-20261220-129.md
--- DLV-520-20261224-130 ---   (无逐编号 RCPT/RPT)
```

### (3) E-3 三份零凭据专项（107 / 108 / 130）

按「逐编号检索确为 0 命中」与「内容级/直连送达有据」两层实答，不用「忘了」结案。

**107 `DLV-520-20261217-107.md`**：① `ts: 2026-12-17T22:20+08:00`；`instr_id: INSTR-520-20261215-107`，`responds_to: INSTR-520-20261217-126 / INSTR-520-20261215-107`，单头 `commit: 44b22b2`（126 四件合一后落在 `8a380a3c`）。② 520 施工方推 origin/main（`8a380a3c`）；同批经回传口推 `RCPT-520-20261217-126.md`（回执制），无逐编号 `RCPT-*-107`、无 DLV 全文。③ 审计侧直连确认出处——`outbox/520/RCPT-520-20261217-126.md:18,33,42,43`：

```
C1-C4单一commit PASS ... commit 8a380a3c 覆盖 C1(DLV-107 shape自校准before/after实跑) ...
- C1 → `docs/交付/DLV-520-20261217-107.md`（92 行）
| A1 | 两单在 docs/交付/、文件名含 107/108 | ✓ DLV-520-20261217-107.md / -108.md 在 origin/main tree |
| A2 | 107 含 before / after 两行、after 实跑 | ✓ lite 851/872红→850/762✓、full 1060→1059≥872✓ ... |
```

审计侧收单通道 `hub/main:inbox/520/NOTICE-520-20261218-126-PASS.md:67` 原文：`C1 shape 自校准（before/after 实跑）   PASS`。④ 去向：直连送达出处已给（回执内容级覆盖 + 审计 PASS 通知），不属「无凭据」；按 §③ SAME=26 口径**不补推 DLV 全文到回传口**。

**108 `DLV-520-20261217-108.md`**：① `ts: 2026-12-17T22:25+08:00`；`instr_id: INSTR-520-20261215-108`，`responds_to: INSTR-520-20261217-126 / INSTR-520-20261215-108`，`commit: 44b22b2`（后由 `8a380a3c` 覆盖）。② 同 107，520 施工方推 origin/main + 回传口 `RCPT-520-20261217-126.md`；无逐编号 `RCPT-*-108`、无 DLV 全文。③ 出处 `outbox/520/RCPT-520-20261217-126.md:18,34,44`：

```
C2(DLV-108三次复跑:干净clone环境假红/注入新红必红rc=2/WARN59→0)
- C2 → `docs/交付/DLV-520-20261217-108.md`（112 行）
| A3 | 108 含三次复跑、至少一次 rc 非 0 | ✓ ①干净 clone rc=2（4 条环境假红）②注入新红 rc=2 ... ③WARN 59→0 |
```

审计侧 `NOTICE-520-20261218-126-PASS.md:68` 原文：`C2 108 三次复跑（环境红/注入红/WARN）  PASS`。④ 去向：直连送达出处已给；**不补推 DLV 全文到回传口**。

**130 `DLV-520-20261224-130.md`**：① `ts: 2026-12-24T11:11+08:00`；`instr_id: INSTR-520-20261224-130`，`responds_to: INSTR-520-20261224-130`，`commit: a4033114cb802db5876b3cacd42ea4eefacd6927`（DLV 落点 `91d763a`）。② 520 施工方推 origin/main；回传口无同名 DLV 全文、无同名 RCPT；回传口 `outbox/520/RPT-520-20261224-PLAN-ALIGN-C1-LIST.md:41` 点名 `DLV-520-20261224-130.md` 与 `NOTICE-520-20261224-130-PASS`，`RPT-520-20261227-FT-DELIVERY-VERIFY.md:90` 亦有对照行。③ 审计侧直连确认出处 `hub/main:inbox/520/NOTICE-520-20261224-130-PASS.md`（`from: audit`、`to: 520`、`ts: 2026-12-24T12:05+08:00`、`verdict: PASS`）：

```
`a403311`（判据）+ `91d763a`（DLV），12 条判据全部成立。
我没有采信你的自述，自己跑了一遍：
正例 ... 绿 12 / 红 0    rc=0
反例（我亲手破坏两处，不是你报的） ... ---------- 绿 10 / 红 2   rc=1 ----------
两条还原后复跑：绿 12 / 红 0   rc=0
```

④ 去向：直连送达出处已给（审计亲验并点名 DLV 落点 `91d763a`）；**不补推 DLV 全文到回传口**（同上 SAME=26）。若审计要求三份也纳入全文制回传口，请另派补推令，本单不动已验收单正文。

### (4) E-4 回滚 tag 远端可见性取证

```
$ git push origin refs/tags/pre-handover-audit-20270101
✓ pre-push 通过（520：禁非快进 + 密钥扫描两条）。落点判定在 commit-msg 写单前硬调。
To https://github.com/tvbox342078879/520pro.git
 * [new tag]         pre-handover-audit-20270101 -> pre-handover-audit-20270101

$ git ls-remote --tags origin | grep -i handover
61652888928e9c460003a8191d1de0ec7a4f480f	refs/tags/pre-handover-audit-20270101
5620efe154fe5f9eaec3b8b0b4ae05f33a3902a3	refs/tags/pre-handover-hbaudit-evid-20270101
53d47cb8c47b7d495379dbe0785aef3d3c5ffab1	refs/tags/pre-handover-hbaudit-evid-20270101^{}
```

## 【二 判据】

| id | 验收判据（令 §⑦） | 实测依据 | 结果 |
|---|---|---|---|
| E-1 | 边界说明写实（12-17 建口 / 12-17~12-24 回执制 / 12-28 起全文制），报告单列该段清单且不参与 rc | 【一】(1) diff + selftest 9/9 + 报告 11 行 `RECEIPT_ERA_ONLY` + rc=0 | PASS |
| E-2 | 11 份逐份定性表填全（四字段无空缺） | 【一】(2) 表 11 行四字段 + 逐编号 `ls-tree`/`grep RCPT` 输出原文 | PASS |
| E-3 | 107 / 108 / 130 三份给出明确去向（补回传 / 直连送达出处 / 记入欠账） | 【一】(3) 三份逐条四小问 + `RCPT-126` 内容级覆盖与审计 `NOTICE-126-PASS`/`NOTICE-130-PASS` 原文 | PASS |
| E-4 | 回滚 tag 远端可见 | 【一】(4) +【五】`git ls-remote --tags origin \| grep -i handover` 输出原文 | PASS |

冒烟用例 `verify/smoke/INSTR-520-20270101-HBAUDIT-EVID.smoke.yaml`：E-SM-01（机检 rc=0 + 11 份列名区块）、E-SM-02（tag 远端可见）、E-SM-03（三份逐份对照去向）。

## 【三 改动】

| 项 | 值 |
|---|---|
| 代码/机检提交 | `d145f58d8dc3a3031f2cee70538632ff7305e777`（`verify/outbox_delivery_check.py` 边界说明写实 + 报告新增回执制清单区块 + selftest 3 条新断言；`verify/smoke/INSTR-520-20270101-HBAUDIT-EVID.smoke.yaml` 新建） |
| 交付单 | `docs/交付/DLV-520-20270101-HBAUDIT-EVID.md`（本文件，锚点 `commit`/`parent`/`instr_sha`/`landing_ref`/`rollback_ref` 齐） |
| tag 推送 | `pre-handover-audit-20270101`、`pre-handover-hbaudit-evid-20270101`、`pre-hbaudit-evid-20270101` 远端可见 |
| 推闸 | `SELFCHECK_CMD="bash verify/selfcheck_push.sh"` 自检 rc=0（基线 12 条新增 0）；`protocol/bin/push.sh origin main`，禁 merge、禁 `--no-verify` |
| 回传口补推与终验 | 本交付单在 `origin/main` 落点后按逐字节镜像另推 `outbox/520`，推后复跑 `python3 verify/outbox_delivery_check.py --repo . --hub ../delivery-hub --main-ref origin/main --outbox-ref origin/outbox/520 --proj 520` 应为 SAME=26 DIFF=0 ONLY_MAIN=0 rc=0；实测命令与输出原文不预填未跑结果，落账于 `docs/handoff_latest.md §1` |

## 【四 未做与UNKNOWN】

- `unknown: 0`。
- 不重判 HANDOVER-AUDIT 25 份已补单据，票面与判据不动；
- 不补 12-08~12-15 建口前 44 份历史单正文（是否追溯由审计另拍板），本单只列名；
- 不补 107/108/130 三份 DLV 全文进回传口（三份直连送达出处已给，按 §③ SAME=26 口径）；
- 不动规则正文（口径若要入规则另走 FT 单）；不改已验收单正文；不新开回传通道，仍用 `outbox/520`。

## 【五 回滚】

**成因**：`pre-handover-audit-20270101` 在 HANDOVER-AUDIT 收尾时仅用 `git tag` 建于本机工作副本，从未执行 tag ref 推送；统一推闸 `protocol/bin/push.sh` 用法是 `bash push.sh [remote] [branch]`，只处理分支 ref、不覆盖 tag ref，因此本次按 tag ref 显式推送（仍过 `pre-push` 钩子，未用 `--no-verify`、未 force、未删 tag）。

**今后保证机制**：每份交付单【五 回滚】必贴 `git ls-remote --tags origin | grep -i handover` 输出原文，回滚点 tag 建完即 `git push origin refs/tags/<tag>` 并远端回读，不以本机 `git cat-file -e` 作为唯一凭据；落单前自检核 `rollback_ref` 远端可达。

```
$ git -C . checkout pre-handover-hbaudit-evid-20270101 -- verify/outbox_delivery_check.py
# pre-handover-hbaudit-evid-20270101 → 53d47cb8c47b7d495379dbe0785aef3d3c5ffab1（远端 peeled commit 可见）
# pre-handover-audit-20270101 → 61652888928e9c460003a8191d1de0ec7a4f480f（远端可见，供回滚 HANDOVER-AUDIT）
```

回传口回滚：本交付单回传笔在 `outbox/520` 上可 `git revert` 单笔。

## 【六 待拍板】

无待拍板；卡点：无（本轮初次提交被 `commit-msg` 钩子拦「缺 Verify/Lesson/Next/Reuse 四字段」一次，补齐后通过；远端 TLS 抖动按推闸重试通过，均未构成卡点）。

## 【七 入池经验】

入池条目：0
