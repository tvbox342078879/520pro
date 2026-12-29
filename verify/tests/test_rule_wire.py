#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_rule_wire.py — P0-2 双闸接线正反判据（隔离 HOME，不污染真实票）。

① rule_wire：真实 settings 有注册 → L3 ✓；删注册 → L3 ✗（证明之前确实没通）
② guard_cmd 通道：force push 命令 → --check deny（rc=2）
③ judge_rollback：在途票 + 无凭据 → deny；有 PASS 凭据 → 放行；过期 → deny
④ 反判据：凭据损坏 → deny（无法判定不冒充已跑）
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TD = tempfile.mkdtemp(prefix='rule_wire_')
N = [0]
FAIL = []


def check(name, ok, detail=''):
    N[0] += 1
    if not ok:
        FAIL.append('%s | %s' % (name, detail))
        print('  ✗', name, detail)
    else:
        print('  ✓', name)


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

rw = load('rule_wire', os.path.join(ROOT, 'verify', 'rule_wire.py'))
sg_path = os.path.join(ROOT, 'hooks', 'stop_guard.py')
gc_path = os.path.join(ROOT, 'hooks', 'guard_cmd.py')

try:
    real = os.path.expanduser('~/.codebuddy/settings.json')

    # ① rule_wire L3 可达性正反（A 纠正：直接注册 OR import 链调用判据函数）
    r = rw.judge_rules(real)
    check('①正：真实态 L3 ✓ 且假 S1=0', r['L3'] == '✓' and r['fake_s1_count'] == 0,
          'fake=%s' % r['fake_s1'])
    check('①正：guard_cmd 五规则经 import 链可达',
          all(x['channel'] == 'import' and x['真跑'] == '真跑' for x in r['rows']
              if x['rule'] in ('B-05', 'B-11', 'B-16', 'B-19', 'B-21')),
          str([(x['rule'], x['channel']) for x in r['rows']]))

    # ①反判据：把 next_anchor 两处 import/call 注释掉 → 相关规则转未跑、L3 红；恢复 → 绿
    na_src = open(os.path.join(ROOT, 'hooks', 'next_anchor.py'), encoding='utf-8').read()
    mut = re.sub(r'^\s*import guard_cmd\s*$', '        # import guard_cmd  [反判据注释]',
                 na_src, flags=re.M)
    mut = re.sub(r'^\s*_w = guard_cmd\.check_write\(fp, _content\)\s*$',
                 '            # _w = guard_cmd.check_write(...)  [反判据注释]', mut, flags=re.M)
    mut = re.sub(r'^\s*_hit = guard_cmd\.check\(command\)\s*$',
                 '        # _hit = guard_cmd.check(...)  [反判据注释]', mut, flags=re.M)
    mut_hooks = os.path.join(TD, 'hooks_mut')
    os.makedirs(mut_hooks, exist_ok=True)
    open(os.path.join(mut_hooks, 'next_anchor.py'), 'w', encoding='utf-8').write(mut)
    r2 = rw.judge_rules(real, hooks_dir=mut_hooks)
    gc_ids = [x['rule'] for x in r['rows'] if x['channel'] == 'import']
    after = {x['rule']: x['真跑'] for x in r2['rows']}
    check('①反：注释 next_anchor import/call → 五规则转未跑、L3 ✗',
          r2['L3'] == '✗' and gc_ids and all(after.get(x) == '未跑' for x in gc_ids),
          'L3=%s gc=%s fake=%s' % (r2['L3'], gc_ids, r2['fake_s1']))

    # 恢复原始 hooks 目录 → 绿
    r3 = rw.judge_rules(real)
    check('①恢复：原始 next_anchor → L3 ✓', r3['L3'] == '✓', str(r3['fake_s1']))

    # ② guard_cmd 通道：force push 被拦（用 --check，不真发）
    # 必须隔离 HOME：真实 HOME 的活动票可能有审批痕（收尾期），那样强推会被正当放行——
    # 本用例测的是「无审批时通道真拦」，不是在测「票状态」（病15：识别范围≠对象范围）。
    ISO_HOME = os.path.join(TD, 'iso_home')
    os.makedirs(ISO_HOME, exist_ok=True)
    iso_env = dict(os.environ, HOME=ISO_HOME)
    p = subprocess.run([sys.executable, gc_path, '--check', 'git push origin dev --force'],
                       capture_output=True, text=True, env=iso_env)
    check('②正：无审批时 force push 通道 deny rc=2', p.returncode == 2 and '"rule": "G10"' in p.stdout,
          'rc=%d %s' % (p.returncode, p.stdout[:120]))
    p2 = subprocess.run([sys.executable, gc_path, '--check', 'git log --oneline -1'],
                        capture_output=True, text=True, env=iso_env)
    check('②反：普通命令放行 rc=0', p2.returncode == 0, 'rc=%d' % p2.returncode)

    # ③ judge_rollback 正反（隔离 tickets + cred）
    sg = load('stop_guard_x', sg_path)
    tdir = os.path.join(TD, 'tickets')
    os.makedirs(tdir)
    json.dump({'ticket': 'T1', 'rollback': {'ref': 'wip/T1', 'sha': 'abc'}},
              open(os.path.join(tdir, 'T1.json'), 'w'))
    cdir = os.path.join(TD, 'state')
    os.makedirs(cdir)
    cred = os.path.join(cdir, 'last_gate_rollback.json')

    d, why = sg.judge_rollback('收工', cred_path=cred, tickets_dir=tdir)
    check('③反：在途票无凭据 → deny', d is True, why)

    now = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S%z')
    json.dump({'ticket': 'T1', 'verdict': 'PASS', 'ts': now}, open(cred, 'w'))
    d, why = sg.judge_rollback('收工', cred_path=cred, tickets_dir=tdir)
    check('③正：有 PASS 凭据 → 放行', d is False, why)

    old = (datetime.now(timezone.utc) - timedelta(minutes=45)).strftime('%Y-%m-%dT%H:%M:%S%z')
    json.dump({'ticket': 'T1', 'verdict': 'PASS', 'ts': old}, open(cred, 'w'))
    d, why = sg.judge_rollback('收工', cred_path=cred, tickets_dir=tdir)
    check('③反：凭据过期 → deny', d is True, why)

    open(cred, 'w').write('{bad json')
    d, why = sg.judge_rollback('收工', cred_path=cred, tickets_dir=tdir)
    check('④反：凭据损坏 → deny（无法判定不冒充已跑）', d is True, why)

    # 无票在途 → 放行（没活不要求闸）
    empty = os.path.join(TD, 'empty_tickets')
    os.makedirs(empty)
    d, why = sg.judge_rollback('收工', cred_path=cred, tickets_dir=empty)
    check('③反：无票在途 → 放行', d is False, why)
finally:
    shutil.rmtree(TD, ignore_errors=True)

print('test_rule_wire：%d 例，失败 %d' % (N[0], len(FAIL)))
if FAIL:
    for f in FAIL:
        print('  FAIL', f)
sys.exit(1 if FAIL else 0)
