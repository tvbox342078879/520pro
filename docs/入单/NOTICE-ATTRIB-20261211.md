---
type: NOTICE
project: 520
ts: 2026-12-11
actor: audit
---

# NOTICE · 交付单头新增两行（round / criteria）

从下一张单起，front-matter 必须带：

```yaml
round: 1
criteria: [{"id":"D-102","result":"FAIL","why":"..."}]
```

原因与写法见 `docs/instr/M0-交付细则-v3.md` 第 9 节（sha 前16 = de77842deb3717dd）。

不带 → 验收 `accept.sh --require-attrib` 直接 BLOCK，不判。已交的历史单不倒罚。
