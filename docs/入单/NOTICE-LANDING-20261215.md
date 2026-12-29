# NOTICE-LANDING-20261215 · 闸 v1.1（修 instr_sha=blob 恒 FAIL）

发出：2026-12-14 23:55 +08:00
affects: inbox/520、AppV2、iAn（三份 vendor 同一版）

## 一 修了什么

`landing_gate.py` 的 `reachable()` 原来只试 `git cat-file -e {sha}^{commit}`，
而真实交付单的 `instr_sha` 填的是**令文件的 blob sha** → 所有真实单 INSTR 判恒 FAIL。
现改两段式：`cat-file -e <sha>` + `cat-file -t` 判类型，**只收 commit / blob，tree 拒收**。

## 二 新版本值（旧值作废）

```
新 sha256 = 6fb74030749231a8c6acf30a84df3c1df204030a7a3f392e1dca664a83ab622d
selftest   = 10 ok / 0 fail（新增：instr是blob→PASS、instr是tree→FAIL、instr是PENDING→FAIL）
真实对象复核：92600a6(blob)=可达、HEAD^{tree}=不可达、deadbeef=不可达
```

INSTR-089 里写的 `49170886c6758d6f…` **作废**，以 6fb74030 为准。

## 三 你要做的（一次性）

```
取 inbox/<proj>/vendor/landing_gate.py 覆盖你仓内 protocol/bin/landing_gate.py
落地后报：sha256sum protocol/bin/landing_gate.py
期望逐字等于 6fb74030749231a8c6acf30a84df3c1df204030a7a3f392e1dca664a83ab622d
```

## 四 口径小改（不影响判据数）

```
instr_sha 允许填两种：commit（令文与落点同批时）或 blob（令文件单独入库时）。
tree 一律 FAIL——拿目录 sha 蒙过去不行。
```
