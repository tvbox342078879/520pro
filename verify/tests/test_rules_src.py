#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_rules_path 选源留痕的正反 fixture（D-26 附八 · v1.71）

要证明的不是"能选中一个文件"，而是**选错的时候看得见**。

v1.70 的真事：本机 `~/work/rules-priv/DELIVERY-RULES.md` 存着 v1.68 旧全文（45 条），
它过得了 `st_size > 3000` 那道门，于是被当正文拿去比 v1.71 的 47 条台账，
报 `REGISTRY_MISMATCH`；quiet 模式下连报都不报，只剩 rc=5。
结果是"台账错"和"用了旧副本"长得一模一样——查错方向完全错。

所以本测试的判据是三条：
  ① 每个候选的裁决必须打出来（RESOLVED / REJECT + reason）
  ② 指针页不许当正文（施工方机器上只有指针页，6833 字节也过得了 >3000 的门）
  ③ 一致性失败时，缺哪些条号必须打出来，quiet 也不例外

用法：python3 verify/tests/test_rules_src.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RULES_AUDIT = os.path.join(REPO, 'protocol', 'bin', 'rules_audit.py')
PASS, FAIL = [], []

IDS = ['D-%02d' % i for i in range(1, 46)]
FILLER = ''.join('%s 这是该条规则的正文占位段落，用于把文件撑过 3000 字节门槛以便走完选源判定流程。\n' % x
                 for x in IDS)
BODY_FULL = 'rules_version: v1.71\n' + FILLER
# 指针页必须 >3000 字节、<6000 字符：这才落在「长得像正文」的窗口里，
# 也是施工方机器上真实指针页（6833 字节）会踩的那个坑。
POINTER_BODY = ('# 交付纪律（指针页）\n\n正文不在这里。请跑 pull_rules.sh 从真源拉全文。\n'
                + ''.join('%s 见真源，本节只有条号没有判据。\n' % x for x in IDS)
                + ''.join('%s 补充行%d。\n' % (x, i) for i, x in enumerate(IDS)))


def reg_for(extra=()):
    """造与正文对齐的台账；extra 用来人为制造「台账有、正文无」。"""
    rules = {x: {"detect": None} for x in IDS}
    for e in extra:
        rules[e] = {"detect": None}
    return {"rules": rules}


def check(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('  ✓ ' if cond else '  ✗ ') + name + ('' if cond else '  ← ' + str(detail)[:400]))


def make_hub(base, body=None, registry=None, private=None):
    h = os.path.join(base, 'h')
    os.makedirs(os.path.join(h, 'protocol', 'bin'), exist_ok=True)
    shutil.copy(RULES_AUDIT, os.path.join(h, 'protocol', 'bin', 'rules_audit.py'))
    if body is not None:
        open(os.path.join(h, 'protocol', 'DELIVERY-RULES.md'), 'w', encoding='utf-8').write(body)
    if registry is not None:
        json.dump(registry, open(os.path.join(h, 'protocol', 'RULES-REGISTRY.json'), 'w',
                                 encoding='utf-8'), ensure_ascii=False)
    if private is not None:
        p = os.path.join(base, 'home', 'work', 'rules-priv')
        os.makedirs(p, exist_ok=True)
        open(os.path.join(p, 'DELIVERY-RULES.md'), 'w', encoding='utf-8').write(private)
    return h


def run(h, base, *args, rules_src=None):
    e = dict(os.environ)
    e['HOME'] = os.path.join(base, 'home')
    e.pop('RULES_SRC', None)
    if rules_src is not None:
        e['RULES_SRC'] = rules_src
    r = subprocess.run([sys.executable, os.path.join(h, 'protocol', 'bin', 'rules_audit.py')] + list(args),
                       capture_output=True, text=True, env=e)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def main():
    tmp = tempfile.mkdtemp()
    try:
        # 正例-1：只有仓内全文 → 选中 tag=repo
        base = os.path.join(tmp, 'a'); os.makedirs(os.path.join(base, 'home'))
        h = make_hub(base, body=BODY_FULL, registry=reg_for())
        rc, out = run(h, base, '--consistency')
        check('正例-1 仅仓内正文 → RESOLVED tag=repo 且 rc=0',
              rc == 0 and 'RULES_SRC_RESOLVED tag=repo' in out, out)

        # 正例-2：对污染源的存在必须报 SHADOWED（同类文件，告警）
        base = os.path.join(tmp, 'b'); os.makedirs(os.path.join(base, 'home'))
        h = make_hub(base, body=BODY_FULL, private=BODY_FULL.replace('v1.71', 'v1.68'))
        rc, out = run(h, base, '--consistency')
        check('反例-1 private 旧全文抢先 → RESOLVED tag=private + SHADOWED（选错看得见）',
              'RULES_SRC_RESOLVED tag=private' in out and 'RULES_SRC_SHADOWED' in out, out)

        # 正例-3：RULES_SRC 指向仓内同一份 → 不报 SHADOWED（同文件不是遮蔽）
        base = os.path.join(tmp, 'c'); os.makedirs(os.path.join(base, 'home'))
        h = make_hub(base, body=BODY_FULL, registry=reg_for())
        rc, out = run(h, base, '--consistency',
                      rules_src=os.path.join(h, 'protocol', 'DELIVERY-RULES.md'))
        check('正例-3 RULES_SRC 指向仓内同文件 → RESOLVED tag=RULES_SRC 且不误报 SHADOWED',
              'RULES_SRC_RESOLVED tag=RULES_SRC' in out and 'SHADOWED' not in out, out)

        # 反例-2：RULES_SRC 路径不存在 → ABSENT，回落 repo
        base = os.path.join(tmp, 'd'); os.makedirs(os.path.join(base, 'home'))
        h = make_hub(base, body=BODY_FULL, registry=reg_for())
        rc, out = run(h, base, '--consistency', rules_src=os.path.join(base, 'nope.md'))
        check('反例-2 RULES_SRC 不存在 → REJECT reason=ABSENT 且回落 repo',
              'reason=ABSENT' in out and 'RULES_SRC_RESOLVED tag=repo' in out, out)

        # 反例-3：RULES_SRC 是小文件（<3000）→ TOO_SMALL
        base = os.path.join(tmp, 'e'); os.makedirs(os.path.join(base, 'home'))
        h = make_hub(base, body=BODY_FULL, registry=reg_for())
        small = os.path.join(base, 'small.md')
        open(small, 'w', encoding='utf-8').write('rules_version: v1.71\n太短\n')
        rc, out = run(h, base, '--consistency', rules_src=small)
        check('反例-3 RULES_SRC 过小 → REJECT reason=TOO_SMALL 且回落 repo',
              'reason=TOO_SMALL' in out and 'RULES_SRC_RESOLVED tag=repo' in out, out)

        # 反例-4（核心）：指针页不许当正文
        base = os.path.join(tmp, 'f'); os.makedirs(os.path.join(base, 'home'))
        h = make_hub(base, body=BODY_FULL, registry=reg_for())
        ptr = os.path.join(base, 'pointer.md')
        open(ptr, 'w', encoding='utf-8').write(POINTER_BODY)
        rc, out = run(h, base, '--consistency', rules_src=ptr)
        check('反例-4 指针页（%d 字节 >3000）→ POINTER_PAGE_REJECT，不当正文' % len(POINTER_BODY.encode()),
              'reason=POINTER_PAGE_REJECT' in out and 'RULES_SRC_RESOLVED tag=repo' in out, out)

        # 反例-5：全部不可用 → NO_RULES_BODY
        base = os.path.join(tmp, 'g'); os.makedirs(os.path.join(base, 'home'))
        h = make_hub(base, body=None)   # 仓内无正文
        open(os.path.join(h, 'protocol', 'DELIVERY-RULES.md'), 'w').write('')
        rc, out = run(h, base, '--consistency', rules_src=ptr)
        check('反例-5 全部候选不可用 → NO_RULES_BODY（不静默拿空壳）',
              'NO_RULES_BODY' in out, out)

        # 反例-6（核心）：quiet 模式下一致性失败必须点名缺哪条
        base = os.path.join(tmp, 'i'); os.makedirs(os.path.join(base, 'home'))
        h = make_hub(base, body=BODY_FULL, registry=reg_for(extra=("D-99",)))
        rc, out = run(h, base, '--consistency')
        check('反例-6 quiet(--consistency) 下仍点名"台账有、正文无：D-99"',
              rc == 5 and '台账有、正文无' in out and 'D-99' in out, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print('\n结果：正反 %d/%d 通过' % (len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print('失败：' + '; '.join(FAIL))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
