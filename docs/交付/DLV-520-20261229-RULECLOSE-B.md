---
type: DLV
project: "520"
dlv_id: DLV-520-20261229-RULECLOSE-B
phase: DELIVERY
instr_id: INSTR-520-20261229-RULECLOSE-B
responds_to: INSTR-520-20261229-RULECLOSE-B
actor: 520
repo: 520
commit: ca97ad7c5c9e146e1f7b4b9c94b0effe002dd996
sha256: e052d19cb9bfe92a7c05d8d8dc0a905d1c19ba5b600a2baefa0e79276acf5e0f
parent: df695daa0e6394d64fec1d0f3ca9107f80566cc3
instr_sha: 1b556e16d93903e96635ecfc7d8af6a8ef993478
landing_ref: ca97ad7c5c9e146e1f7b4b9c94b0effe002dd996
progress_ref: "docs/交付/DLV-520-20261229-RULECLOSE-B.md"
rollback_ref: c0454842e0051a952aacec8e3190db70e7f87682
verdict: PASS
unknown: 0
author: 520
rules_version: v1.71
ts: 2026-12-29T23:10+08:00
criteria: [{"id":"B-1","result":"PASS","why":"zy-app origin/main 实物跑 rules_copy_check.py → rc=0 leak=0，docs/core-8.md(1515B) 与 docs/施工纪律.md(1401B) 判 OK；见【二 判据】"},{"id":"B-2","result":"PASS","why":"两份指针页换回真源全文 → FAIL，两条 FULL_COPY_LEAK，rc=5；见【二 判据】"},{"id":"B-3","result":"PASS","why":"指针页改指 other-repo/x.md → POINTER_WRONG_TARGET，rc=5；见【二 判据】"},{"id":"B-4","result":"PASS","why":"不存在仓路径 → CANNOT，rc=2，不报 PASS；见【二 判据】"},{"id":"B-5","result":"PASS","why":"grep -n CORE_CHECKS verify/rules_copy_check.py → 0 命中；未挂 landing_gate；见【二 判据】"},{"id":"B-6","result":"PASS","why":"RULES-SOURCE.json 4 个 sha256 与 git show origin/main:通用层/rules/<f> 逐个相等；见【二 判据】"},{"id":"B-7","result":"PASS","why":"扫 520pro 本仓打印 SKIP 真源仓 且 rc=0 不判红；见【二 判据】"}]
---
# DLV-520-20261229-RULECLOSE-B · 副本机检防复发（RULES-SOURCE.json + rules_copy_check.py）

一句话说明：T3 正文副本已清干净，本单补「以后不许再长出来」的形态机检，只判形态不比 sha 相等。

结果：**PASS**。

## 【一 取证】

拉令自检三行：

```
$ git hash-object "docs/入单/INSTR-520-20261229-RULECLOSE-B.md"
4d1a69624f78e560527807b1c289e9f92166c440
$ git -C "$HUB" ls-tree origin/main inbox/520/INSTR-520-20261229-RULECLOSE-B.md
100644 blob 4d1a69624f78e560527807b1c289e9f92166c440	inbox/520/INSTR-520-20261229-RULECLOSE-B.md
$ git rev-parse HEAD && git rev-parse origin/main
5a025eb319642244919bbae06200d65be1b26855
5a025eb319642244919bbae06200d65be1b26855
```

**开工自证校正**：首次查 `<zy-app>` 本地缓存 `origin/main=67a76fc` 时 `docs/core-8.md=16061 B`、`docs/施工纪律.md=6618 B`（全文），与令 §三.3 不符；按 B-06 实查正门 fetch 后 `origin/main=37d1a9d`，两份为 `1515 B` / `1401 B` 指针页，与令一致，方才开工。

```
$ git -C <zy-app> ls-tree origin/main docs/ --name-only | grep -E 'core-8|施工纪律'
docs/core-8.md
docs/施工纪律.md
$ for f in docs/core-8.md docs/施工纪律.md; do git -C <zy-app> show "origin/main:$f" | wc -c; done
1515
1401
```

## 【二 判据】

B-1 对 zy-app `origin/main` 实物（`git archive origin/main | tar -x` 隔离树）：

```
$ python3 verify/rules_copy_check.py --repo "$TMP"
RULES_COPY OK <tmp> 05-规则与纪律/判定真源/判定真源.md bytes=1932 sha256=ced232efc878
RULES_COPY OK <tmp> docs/core-8.md bytes=1515 sha256=419132ef04b2
RULES_COPY OK <tmp> docs/判定/判定真源.md bytes=1932 sha256=ced232efc878
RULES_COPY OK <tmp> docs/施工纪律.md bytes=1401 sha256=6b49c6cd8c31
RULES_COPY_CHECK=PASS total=4 ok=4 leak=0 shell=0 wrong=0
rc=0
```

B-2 正例（两份指针页换回真源全文）：

```
$ python3 verify/rules_copy_check.py --repo "$TMP"
RULES_COPY OK <tmp> 05-规则与纪律/判定真源/判定真源.md bytes=1932 sha256=ced232efc878
RULES_COPY FULL_COPY_LEAK <tmp> docs/core-8.md bytes=18857 sha256=c5ccaf94108a
RULES_COPY OK <tmp> docs/判定/判定真源.md bytes=1932 sha256=ced232efc878
RULES_COPY FULL_COPY_LEAK <tmp> docs/施工纪律.md bytes=9526 sha256=f09273b780fe
RULES_COPY_CHECK=FAIL total=4 ok=2 leak=2 shell=0 wrong=0
rc=5
```

B-3 反例（单变量：core-8.md 指针改指 `other-repo/x.md`）：

```
$ python3 verify/rules_copy_check.py --repo "$TMP"
RULES_COPY OK <tmp> 05-规则与纪律/判定真源/判定真源.md bytes=1932 sha256=ced232efc878
RULES_COPY POINTER_WRONG_TARGET <tmp> docs/core-8.md bytes=1472 sha256=11a0e384595c
RULES_COPY OK <tmp> docs/判定/判定真源.md bytes=1932 sha256=ced232efc878
RULES_COPY OK <tmp> docs/施工纪律.md bytes=1401 sha256=6b49c6cd8c31
RULES_COPY_CHECK=FAIL total=4 ok=3 leak=0 shell=0 wrong=1
rc=5
```

B-4 不存在路径：

```
$ python3 verify/rules_copy_check.py --repo "$TMP/NO_SUCH_REPO"
RULES_COPY_CHECK=CANNOT 扫描根不存在 <tmp>/NO_SUCH_REPO
rc=2
```

B-5 / B-6 / B-7：

```
$ grep -n "CORE_CHECKS" verify/rules_copy_check.py
(0 命中)
$ python3 - <<'PY'   # B-6：逐字段比 git show origin/main:<f> 字节 sha256
core-8.md True c5ccaf94108a
施工纪律.md True f09273b780fe
判定真源.md True 3111dd5efa3c
zh-style.md True ece1f265b1fd
PY
$ python3 verify/rules_copy_check.py --repo "$REPO"
RULES_COPY_CHECK=SKIP 真源仓 $REPO（本仓即规则真源，不扫自己）
RULES_COPY_CHECK=PASS total=0 ok=0 leak=0 shell=0 wrong=0
rc=0
```

B-1~B-7 逐条对应 `verify/criteria/ruleclose.json`。

## 【三 改动】

| 文件 | 内容 |
|---|---|
| `protocol/RULES-SOURCE.json` | 登记 4 真源路径、实算 `sha256`/`sha1`/`bytes`、`truth_repo=520pro`、`pointer_max_bytes=4000` |
| `verify/rules_copy_check.py` | 全仓扫描（排除 520pro 自身与 `.git`），按「无 / 指针页 / 全文 / 空壳」三态判，指针页额外核 `truth_repo` 与 `files[].path`；退出码 0/5/2；不挂落地闸 |

代码提交 `ca97ad7`。四条禁令全守：不比 sha 相等放行、不扫 520pro、不挂 `landing_gate`、`pointer_max_bytes=4000`。

## 【四 未做与UNKNOWN】

无。zy-app 两份指针页的存量已是合规形态，本单未改 zy-app 一个字节。

## 【五 回滚】

- `rollback_ref: c0454842e0051a952aacec8e3190db70e7f87682`（`git cat-file -e` 验证 OK）
- 恢复命令：`git -C "$REPO" rebase --onto c0454842e0051a952aacec8e3190db70e7f87682 5a025eb319642244919bbae06200d65be1b26855`

卡点自报：① zy-app 本地缓存 origin/main 落后（67a76fc 全文），fetch 到 37d1a9d 后与令一致；② 脚本首版 TRUTH_REPO 多取一层 dirname 致 CANNOT、注释含 CORE_CHECKS 致 B-5 命中，均当场修正，约 5 分钟，未改判据。

## 【六 待拍板】

无。请审计侧复判 B-1~B-7 并回传 `outbox/520`。

## 【七 入池经验】

入池条目：0

卡点自报：① zy-app 本地缓存 origin/main 落后（67a76fc 全文），fetch 到 37d1a9d 后与令一致；② 脚本首版 TRUTH_REPO 多取一层 dirname 致 CANNOT、注释含 CORE_CHECKS 致 B-5 命中，均当场修正，约 5 分钟，未改判据。
