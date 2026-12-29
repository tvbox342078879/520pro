#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rules_fresh.sh 正反 fixture（T5② / v1.71 · D-26 附八）

正例：三件一致 → rc=0 FRESH，streak 归零
反例①：装机目录不存在 → rc=1 BEHIND，streak 累加
反例②：内容不同 → rc=1，streak 继续累加
反例③：真源缺件 → rc=2 CANNOT，streak 不动（不退化 BEHIND）
判据：streak 跨多次累加正确、修好后归零、rc=2 不清零、runlog 真记 behind_streak

测试整体搬到临时仓（只带 通用层/rules + protocol/bin），不污染真仓 runlog。
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FILES = ('core-8.md', '施工纪律.md', '判定真源.md')

ok = 0
total = 0


def make_repo():
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, '通用层', 'rules'))
    os.makedirs(os.path.join(tmp, 'protocol', 'bin'))
    for f in FILES:
        shutil.copy(os.path.join(ROOT, '通用层', 'rules', f),
                    os.path.join(tmp, '通用层', 'rules', f))
    for s in ('rules_fresh.sh', '_gate_log.py'):
        shutil.copy(os.path.join(ROOT, 'protocol', 'bin', s),
                    os.path.join(tmp, 'protocol', 'bin', s))
    return tmp


def run(repo, rules_dir):
    env = os.environ.copy()
    env['RULES_DIR'] = rules_dir
    p = subprocess.run(['bash', os.path.join(repo, 'protocol', 'bin', 'rules_fresh.sh')],
                       capture_output=True, text=True, env=env)
    return p.returncode, p.stdout + p.stderr


def streak(repo):
    f = os.path.join(repo, 'protocol', 'gates', '.rules_fresh.streak')
    if not os.path.isfile(f):
        return None
    return open(f, encoding='utf-8').read().strip()


def case(name, cond, detail=''):
    global ok, total
    total += 1
    print('[%s] %s%s' % ('ok' if cond else 'fail', name, '' if cond else '  ' + detail))
    ok += bool(cond)


r = make_repo()
dst = tempfile.mkdtemp()
for f in FILES:
    shutil.copy(os.path.join(r, '通用层', 'rules', f), os.path.join(dst, f))

# 1 正例
rc, out = run(r, dst)
case('正例 一致 → FRESH', rc == 0 and 'RULES_FRESH FRESH' in out and streak(r) == '0',
     'rc=%s streak=%s out=%s' % (rc, streak(r), out.strip()[:120]))

# 2 装机目录不存在 → BEHIND streak=1
rc, out = run(r, '/tmp/_no_such_dir_xyz')
case('反例 装机目录不存在 → BEHIND streak=1',
     rc == 1 and 'BEHIND' in out and '装机目录不存在' in out and streak(r) == '1',
     'rc=%s streak=%s' % (rc, streak(r)))

# 3 内容不同 → streak=2
open(os.path.join(dst, '施工纪律.md'), 'a', encoding='utf-8').write('\n改动\n')
rc, out = run(r, dst)
case('反例 内容不同 → BEHIND streak=2',
     rc == 1 and '内容不同：施工纪律.md' in out and streak(r) == '2',
     'rc=%s streak=%s' % (rc, streak(r)))

# 4 连续第三次 → streak=3
rc, out = run(r, dst)
case('判据 streak 连续累加到 3', rc == 1 and streak(r) == '3', 'streak=%s' % streak(r))

# 5 修好后归零
for f in FILES:
    shutil.copy(os.path.join(r, '通用层', 'rules', f), os.path.join(dst, f))
rc, out = run(r, dst)
case('正例 修好 → FRESH 且 streak 归零', rc == 0 and streak(r) == '0',
     'rc=%s streak=%s' % (rc, streak(r)))

# 6 真源缺件 → CANNOT，streak 不动
os.remove(os.path.join(r, '通用层', 'rules', '判定真源.md'))
rc, out = run(r, dst)
case('反例 真源缺件 → CANNOT rc=2 且 streak 不累加',
     rc == 2 and 'CANNOT' in out and '真源缺件' in out and streak(r) == '0',
     'rc=%s streak=%s out=%s' % (rc, streak(r), out.strip()[:120]))

# 7 先造 streak=3，再 CANNOT，验证不清零
shutil.copy(os.path.join(ROOT, '通用层', 'rules', '判定真源.md'),
            os.path.join(r, '通用层', 'rules', '判定真源.md'))
os.remove(os.path.join(dst, 'core-8.md'))
for _ in range(3):
    run(r, dst)
s_before = streak(r)
os.remove(os.path.join(r, '通用层', 'rules', 'core-8.md'))
rc, out = run(r, dst)
case('判据 rc=2 不清零 streak', rc == 2 and s_before == '3' and streak(r) == '3',
     'before=%s after=%s rc=%s' % (s_before, streak(r), rc))

# 8 runlog 真记 behind_streak
log = os.path.join(r, 'protocol', 'gates', 'runlog.jsonl')
rows = [json.loads(l) for l in open(log, encoding='utf-8') if l.strip()]
has = any(rw.get('gate') == 'rules_fresh.sh' and 'behind_streak=3' in str(rw.get('note', ''))
          for rw in rows)
case('判据 runlog 记下 behind_streak=3', has, 'rows=%d' % len(rows))

print('\n%d/%d passed' % (ok, total))
sys.exit(0 if ok == total else 1)
