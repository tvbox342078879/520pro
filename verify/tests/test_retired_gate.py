#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_retired_gate.py — P0-0b 退役登记判据的反判据（必须真红，证明"不是开缺口"）。

a) core-8 造未登记跳号（删 B-18 正文、不入退役表）→ T1 红
b) rule_retired 塞 superseded_by="H-99"（不存在）→ T1b 红
c) 删退役表 B-17 记录但保留墓碑行 → T1b 红；把退役条目计入预算 → T4 红
d) 正判据：当前真源 T1/T1b/T4 全绿
隔离 repo 夹具，不碰工作区。
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHECK = os.path.join(ROOT, 'verify', 'terminology_check.py')
TD = tempfile.mkdtemp(prefix='retired_gate_')
N = [0]
FAIL = []


def check(name, ok, detail=''):
    N[0] += 1
    (print('  ✓', name) if ok else (FAIL.append(name), print('  ✗', name, detail)))


def fixture():
    d = tempfile.mkdtemp(dir=TD)
    for sub in ('通用层/rules', 'verify', 'docs', 'hooks'):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    for rel in ('通用层/rules/core-8.md', 'verify/rule_map.json',
                'verify/rule_retired.json', 'docs/软规则硬化矩阵.md'):
        shutil.copy2(os.path.join(ROOT, rel), os.path.join(d, rel))
    return d


def run_check(repo):
    r = subprocess.run([sys.executable, CHECK, '--repo', repo], capture_output=True, text=True)
    return r.stdout + r.stderr


def red_on(out, cid):
    return any(('✗' in l and cid in l) for l in out.splitlines())


try:
    # d) 正判据
    out = run_check(ROOT)
    # 脆弱断言修正（INSTR-004 B-22 退役）：绿的本质是 0 红，不是恰好 9 项绿。
    # 规则集增减会改变 ✓ 条数（B-22 退役后 10 ✓）；写死 '9 ✓' 会让真绿被误判红。
    m = re.search(r'(\d+)\s*✓\s*｜\s*(\d+)\s*✗', out)
    all_green = bool(m) and int(m.group(2)) == 0 and int(m.group(1)) >= 9
    check('d) 真源 T1/T1b/T4 全绿', not red_on(out, 'T1') and not red_on(out, 'T1b')
          and not red_on(out, 'T4') and all_green,
          '\n'.join(l for l in out.splitlines() if '✗' in l))

    # a) 未登记跳号：删 B-18 正文行（不留墓碑、不入表）→ T1 红
    d = fixture()
    p = os.path.join(d, '通用层/rules/core-8.md')
    s = open(p, encoding='utf-8').read()
    s2 = '\n'.join(l for l in s.splitlines() if not re.match(r'^18\.\s+\*\*B-18', l))
    open(p, 'w', encoding='utf-8').write(s2)
    out = run_check(d)
    check('a) 未登记跳号 → T1 红', red_on(out, 'T1'), out[:200])

    # b) superseded_by 指向不存在 H-99 → T1b 红
    d = fixture()
    rp = os.path.join(d, 'verify/rule_retired.json')
    r = json.load(open(rp, encoding='utf-8'))
    r['retired'][0]['superseded_by'] = 'H-99'
    json.dump(r, open(rp, 'w', encoding='utf-8'), ensure_ascii=False)
    out = run_check(d)
    check('b) superseded_by=H-99 不存在 → T1b 红', red_on(out, 'T1b'), out[:200])

    # c1) 删退役表 B-17 但保留墓碑行 → T1b 红 + T4 红（墓碑无登记，预算不可豁免）
    d = fixture()
    rp = os.path.join(d, 'verify/rule_retired.json')
    r = json.load(open(rp, encoding='utf-8'))
    r['retired'] = []
    json.dump(r, open(rp, 'w', encoding='utf-8'), ensure_ascii=False)
    out = run_check(d)
    check('c1) 删退役表保留墓碑 → T1b 红', red_on(out, 'T1b'), out[:200])
    check('c2) 删退役表保留墓碑 → T4 红（预算不可据此豁免）', red_on(out, 'T4'), out[:200])
finally:
    shutil.rmtree(TD, ignore_errors=True)

print('test_retired_gate：%d 例，失败 %d' % (N[0], len(FAIL)))
sys.exit(1 if FAIL else 0)
