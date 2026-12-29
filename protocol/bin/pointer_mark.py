#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""指针页标记共享常量（INSTR-520-20261230-SYNCREFGUARD G-1 / G-6）。

mk_pointer.py（生成器）与 sync_ref.py（守卫）必须共同引用本模块，
禁止两边各写一份字面量：改生成器的标记文字就自动改守卫的判据。

历史教训：v1.68 起 sync_ref.py 写死 POINTER_MARK='本页为指针页'，
而 mk_pointer.py HEADER 实际输出「# 规则正文（指针页）/ **正文不在这里。**」，
两处从无交集 → 护栏三道判据全瞎（另两道拿 ref.pointer_* 自举）。
"""
POINTER_TITLE = '# 规则正文（指针页）'
POINTER_BODY = '**正文不在这里。**'
POINTER_MARK = POINTER_TITLE          # 守卫主标记，与 HEADER 首行同源
POINTER_TRUNC_MARK = '摘要截断，全文见私有仓'  # mk_pointer.build 长 note 截断后缀
POINTER_SIZE_LIMIT = 6000             # 不依赖 ref 的硬判据体积上限

# 生成器 HEADER 全文亦由此常量唯一提供；mk_pointer.HEADER 直接引用本常量。
# 同源断言（G-6）：改 mk_pointer.py 的 HEADER 任一个字即翻红，改本文件则两侧同步变。
POINTER_HEADER = f"""{POINTER_TITLE}

{POINTER_BODY} 这是指针页：只列条号与标题，不含任何判据文字。

```
指  针   protocol/RULES.ref.json（semver / full_sha1 / full_sha256 / pointer_sha256）
正  文   tvbox342078879/520pro 的 protocol/DELIVERY-RULES.md（git 真源，全文只此一份）
下  发   git 真源（v1.68 · FT-20261224-03：keysrv 的 manifest/action=rules 已降历史只读，不再分发规则）
拉取     bash protocol/bin/pull_rules.sh <repo>
校验     本页 sha256 必须等于 RULES.ref.json 的 pointer_sha256，不等判 STALE_RULES
校验补充（v1.54）：无 git 仓的自包含包靠 pointer_sha256 / pointer_bytes 验副本时效。

```
"""

__all__ = ('POINTER_TITLE', 'POINTER_BODY', 'POINTER_MARK',
           'POINTER_TRUNC_MARK', 'POINTER_SIZE_LIMIT', 'POINTER_HEADER')
