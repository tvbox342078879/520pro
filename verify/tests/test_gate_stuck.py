#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_gate_stuck 两档判据 fixture（T5② / v1.71 · D-26 附八）

核心口径：
  · 普通闸：同日连续 3 条 rc≠0 → GATE_STUCK；跨日断、rc=0 断、一串只报一次
  · rules_fresh.sh（点名豁免）：连续 5 条 rc=1 → RULES_BEHIND_STUCK，且不进 GATE_STUCK
  · 豁免是点名制：别的闸 rc=1 连 3 条照样亮 GATE_STUCK
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
os.environ.setdefault('RULES_SRC', os.path.join(ROOT, 'protocol', 'DELIVERY-RULES.md'))
sys.path.insert(0, os.path.join(ROOT, 'protocol', 'bin'))

import rules_audit as ra  # noqa: E402

ok = 0
total = 0


def rows(gate, rcs, day='2026-12-29', note=''):
    return [{'ts': '%sT%02d:00:00+0800' % (day, i), 'gate': gate, 'rc': rc,
             'note': (note % i if note else '')} for i, rc in enumerate(rcs)]


def case(name, cond, detail=''):
    global ok, total
    total += 1
    print('[%s] %s%s' % ('ok' if cond else 'fail', name, '' if cond else '  ' + detail))
    ok += bool(cond)


# 1 连 5 条 rules_fresh rc=1 → behind 亮，stuck 不亮
st, be = ra.check_gate_stuck(rows('rules_fresh.sh', [1] * 5))
case('连5条 rc=1 → RULES_BEHIND_STUCK 亮、GATE_STUCK 不亮',
     len(be) == 1 and be[0]['behind_streak'] == 5 and not st,
     'st=%s be=%s' % (st, be))

# 2 连 4 条 → 不亮
st, be = ra.check_gate_stuck(rows('rules_fresh.sh', [1] * 4))
case('连4条 rc=1 → 不亮（阈值 5）', not st and not be, 'st=%s be=%s' % (st, be))

# 3 rc=2 既不清零也不累加：3 条 1 + 2 条 2 → streak=3，不亮
st, be = ra.check_gate_stuck(rows('rules_fresh.sh', [1, 1, 1, 2, 2]))
case('rc=2 不清零：3红+2CANNOT → 仍 3 不亮', not be, 'be=%s' % be)

# 4 3 红 + 1 CANNOT + 2 红 → 5 → 亮
st, be = ra.check_gate_stuck(rows('rules_fresh.sh', [1, 1, 1, 2, 1, 1]))
case('判据 rc=2 不打断累加：3红+1CANNOT+2红 → 5 亮',
     len(be) == 1 and be[0]['behind_streak'] == 5, 'be=%s' % be)

# 5 note 里的 behind_streak 优先（闸自记最准）
r5 = rows('rules_fresh.sh', [1, 1])
r5[-1]['note'] = 'behind_streak=7'
st, be = ra.check_gate_stuck(r5)
case('判据 note.behind_streak 优先取值', len(be) == 1 and be[0]['behind_streak'] == 7, 'be=%s' % be)

# 6 rc=0 归零
st, be = ra.check_gate_stuck(rows('rules_fresh.sh', [1, 1, 1, 1, 0, 1]))
case('判据 rc=0 归零：4红+1绿+1红 → 1 不亮', not be, 'be=%s' % be)

# 7 别的闸连 3 条 rc=1 → GATE_STUCK 亮（豁免是点名制）
st, be = ra.check_gate_stuck(rows('copy_norm.py', [1, 1, 1]))
case('判据 copy_norm 连3红 → GATE_STUCK 亮（豁免点名制）',
     len(st) == 1 and st[0]['gate'] == 'copy_norm.py' and st[0]['count'] == 3, 'st=%s' % st)

# 8 别的闸连 2 条 → 不亮
st, be = ra.check_gate_stuck(rows('copy_norm.py', [1, 1]))
case('判据 连2红不亮（阈值 3）', not st, 'st=%s' % st)

# 9 跨日断：2 条 + 次日 2 条 → 不亮
r9 = rows('copy_norm.py', [1, 1], day='2026-12-29') + rows('copy_norm.py', [1, 1], day='2026-12-30')
st, be = ra.check_gate_stuck(r9)
case('判据 跨日断：2+2 不亮', not st, 'st=%s' % st)

# 10 rc=0 打断普通闸
st, be = ra.check_gate_stuck(rows('copy_norm.py', [1, 1, 0, 1]))
case('判据 普通闸 rc=0 断：1,1,0,1 不亮', not st, 'st=%s' % st)

# 11 一串只报一次：连 6 条 → 只 1 条
st, be = ra.check_gate_stuck(rows('copy_norm.py', [1] * 6))
case('判据 一串只报一次', len(st) == 1, 'st=%s' % st)

# 12 空账 → 都不亮
st, be = ra.check_gate_stuck([])
case('判据 空 runlog 全绿', not st and not be)

print('\n%d/%d passed' % (ok, total))
sys.exit(0 if ok == total else 1)
