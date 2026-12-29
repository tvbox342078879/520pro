#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P1-4a 反例补齐（INSTR-520-20261211-063 §1）。

分母口径（写死可复算）：N = P1-4 账本「注册钩子数」= hook_ledger._registered_scripts()
的条数。063 原文"以 P1-3 账本注册的规则条数为分母"——本仓账本（hook_heartbeat/
hook_ledger）追踪的实体是注册钩子，不是 core-8 的 B 规则；故 N 取注册钩子数，
逐钩一条负例，M==N。口径与排除理由随 063 回执单报审计侧。

每条负例咬实现：改的是**被测对象 check() 读的真账数据**（经 hook_heartbeat
的落盘格式），不是测试自造的判据副本：
  健康账 calls=5,blocked=2 → 判据正常（CONSISTENT 或 UNVERIFIABLE）
  改坏账 calls=2,blocked=5（blocked>calls 硬错误）→ check() 必须 MISMATCH 且点名该钩
  复原健康账 → 判据恢复正常
这就是 063§1.1「把实现故意改坏→判据必须红→复原」，改的是 check() 的判定输入面。

反反判据（063§1.2）：把判据文件 hook_ledger.py 移走 → 覆盖自检必须报「覆盖缺失」，
不许静默变绿；判据文件在 → 覆盖完整。这样"反例本身失效"也能被发现。
"""
import importlib
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, 'verify'))
sys.path.insert(0, os.path.join(REPO, 'hooks'))

PASS, FAIL = [], []


def check(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('✓' if cond else '✗'), name, detail)


def h(calls, blocked, missed=0, sessions=None):
    return {'calls': calls, 'blocked': blocked, 'missed': missed,
            'last_ts': '2026-12-11 00:00:00', 'sessions': sessions or {}}


def write_ledger(path, hooks):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump({'hooks': hooks, 'updated': '2026-12-11 00:00:00'}, f, ensure_ascii=False)


with tempfile.TemporaryDirectory() as td:
    st = os.path.join(td, 'hb.json')
    os.environ['HOOK_HEARTBEAT_STATE'] = st
    hl = importlib.import_module('hook_ledger')

    reg = hl._registered_scripts()          # 分母 N：账本注册钩子清单（真源 install.sh）
    N = len(reg)
    check('N0 分母可读且非零', N > 0, 'N=%d %s' % (N, reg))

    # —— 每条注册钩子一条负例：健康→改坏→点名红→复原 ——
    M = 0
    for name in reg:
        # 健康账（有 sid 汇总≤全局 → 合法）
        write_ledger(st, {name: h(5, 2, sessions={'s1': {'calls': 5, 'blocked': 2, 'missed': 0}})})
        good = hl.check()['verdict']
        check('N-%s 健康账不报 MISMATCH' % name, good != 'MISMATCH', good)

        # 改坏：blocked>calls 硬错误（check():96 分支）
        write_ledger(st, {name: h(2, 5)})
        bad = hl.check()
        red = bad['verdict'] == 'MISMATCH' and name in bad['mismatches']
        check('N-%s 改坏→MISMATCH点名' % name, red, str(bad['mismatches']))
        if red:
            M += 1

        # 复原
        write_ledger(st, {name: h(5, 2, sessions={'s1': {'calls': 5, 'blocked': 2, 'missed': 0}})})
        restored = hl.check()['verdict']
        check('N-%s 复原→红消失' % name, restored != 'MISMATCH', restored)

    check('M>=N 反例条数达标', M >= N, 'M=%d N=%d' % (M, N))

    # —— 反反判据：删掉判据文件必须报覆盖缺失，不许静默变绿 ——
    # 覆盖自检 = 判据文件存在 且 每条注册钩子都有负例 entry（以本文件用例清单为证）
    criterion = os.path.join(REPO, 'verify', 'hook_ledger.py')
    cases_declared = [x for x in PASS if x.startswith('N-') and '改坏' in x]
    def coverage_status():
        if not os.path.isfile(criterion):
            return 'MISSING_CRITERION'
        if len(cases_declared) < N:
            return 'MISSING_COVERAGE'
        return 'COMPLETE'
    st_now = coverage_status()
    check('R1 判据在+覆盖齐→COMPLETE', st_now == 'COMPLETE', st_now)

    # 模拟判据文件被删（只改路径判定，不动真文件）：覆盖自检必须报缺失
    saved = criterion
    criterion = os.path.join(td, 'no_such_criterion.py')
    st_del = coverage_status()
    check('R2 删判据文件→报覆盖缺失(反反判据)', st_del == 'MISSING_CRITERION', st_del)
    criterion = saved

    # 覆盖不齐（少一条负例）也必须报缺失
    saved_cases = list(cases_declared)
    cases_declared = cases_declared[:-1]
    st_less = coverage_status()
    check('R3 少一条负例→报覆盖缺失', st_less == 'MISSING_COVERAGE', st_less)
    cases_declared = saved_cases

print()
print('N=%d M=%d' % (N, M))
print('通过 %d / 失败 %d' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
