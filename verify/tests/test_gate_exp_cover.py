#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_gate_exp_cover.py — INSTR-096 §1.1 回归：不适用须显式声明，空转仍必红。

正例（放行）：注入类卡带 gate_applicable=false + gate_exempt_reason → 不算红。
反例（必红）四条，逐条锁住闸的一根牙：
  ① 未声明 gate_applicable=false 而缺 symptoms → 红（不许「缺就跳过」洗绿）
  ② 声明 false 但缺 gate_exempt_reason → 红（豁免必须写明理由）
  ③ applicable 卡 symptoms 删空 → 红（空转仍抓）
  ④ applicable 卡 guard 指向不存在的 .py → 红（可跑比例掉下来）
另外验证 ⑤：symptoms 写了但 gate 不命中 → 红（拿真实经验库测）。
"""
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'verify'))

spec = importlib.util.spec_from_file_location(
    'gate_exp_cover', os.path.join(ROOT, 'verify', 'gate_exp_cover.py'))
gec = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gec)

N = [0]
FAIL = []


def ck(name, cond, detail=''):
    N[0] += 1
    if cond:
        print('  ✓', name)
    else:
        FAIL.append(name)
        print('  ✗', name, detail)


def mk(**kw):
    """造单卡最小样本：默认是「合规的注入类卡」。"""
    base = {'id': '病X', 'name': '样本', 'fix': '样本', 'destination': '注入',
            'guard': '', 'tags': [], 'status': 'active',
            'gate_applicable': False, 'gate_exempt_reason': '注入类，无脚本闸'}
    base.update(kw)
    return {'version': 1, 'updated': '2099-01-01', 'diseases': [base], 'counters': {}}


def run(mp):
    import io
    from contextlib import redirect_stdout
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = gec.check(mp=mp)
    return rc, buf.getvalue()


# 正例：显式不适用 → 放行（rc=0 且打印不适用计数）
rc, out = run(mk())
ck('正：注入类显式 gate_applicable=false + 理由 → rc=0', rc == 0, out)
ck('正：不适用单列打印、不折叠成绿', '不适用 1 张' in out and '✓' in out, out)

# 反例①：未声明而缺 symptoms
mp = mk()
del mp['diseases'][0]['gate_applicable']
del mp['diseases'][0]['gate_exempt_reason']
rc, out = run(mp)
ck('反①：未声明不适用且缺 symptoms → 红', rc == 1 and '无 symptoms' in out, out)

# 反例②：声明不适用但没写理由
mp = mk()
del mp['diseases'][0]['gate_exempt_reason']
rc, out = run(mp)
ck('反②：声明不适用但缺 gate_exempt_reason → 红', rc == 1 and 'gate_exempt_reason' in out, out)

# 反例③：applicable 卡删空 symptoms
mp = mk(gate_applicable=True, gate_exempt_reason='',
        symptoms=['白名单判据用子串匹配 FIELDS，WIPED_FIELDS 仍含子串致坏实现假绿'],
        guard='verify/tests/test_probe_monitor_fp.py')
rc0, out0 = run(mp)
ck('正：applicable 卡有可命中 symptoms + 可跑 guard → rc=0', rc0 == 0, out0)
mp2 = mk(gate_applicable=True, gate_exempt_reason='', symptoms=[],
         guard='verify/tests/test_probe_monitor_fp.py')
rc, out = run(mp2)
ck('反③：applicable 卡 symptoms 删空 → 红', rc == 1 and '无 symptoms' in out, out)

# 反例④：guard 指向不存在的 .py
mp = mk(gate_applicable=True, gate_exempt_reason='',
        symptoms=['白名单判据用子串匹配 FIELDS，WIPED_FIELDS 仍含子串致坏实现假绿'],
        guard='verify/tests/__no_such_gate__.py')
rc, out = run(mp)
ck('反④：guard 指向不存在的 .py → 可跑比例红', rc == 1 and '可跑比例' in out, out)

# 反例⑤：symptoms 在但 gate 不命中
mp = mk(gate_applicable=True, gate_exempt_reason='',
        symptoms=['完全无关的一句话没有可命中的词'], guard='verify/gate_scan.py')
rc, out = run(mp)
ck('反⑤：symptoms 在但 gate 未命中 → 红', rc == 1 and '未命中' in out, out)

print('test_gate_exp_cover：%d 例，失败 %d' % (N[0], len(FAIL)))
sys.exit(1 if FAIL else 0)
