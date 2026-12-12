#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_gate_report_094.py · INSTR-094 D4 四态判据回归（B-13 凭落点）

固化四条令 §3 验收 + 一个反变异（证明判据在读数据不是背答案）：
  T1 进行中 → rc=0
  T2 IN_PROGRESS / 乱值 → rc=2（UNKNOWN 不许 PASS，旧逻辑被云端卡吞成绿）
  T3 不传 --text → rc=2（空默认不判绿）
  T4 传 --text + 缺本地卡 + 云端空 → rc=1（缺卡判定真生效）
  T5 反变异：把云端卡清空后 UNKNOWN 仍在（证明 rc=2 不依赖云端卡存在）
"""
import os, sys, tempfile, json

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import gate_report as g

SCHEMA = g.load_schema()
TF = SCHEMA[2]
TD = '2026-12-12'
ok = True


def case(name, cond, detail=''):
    global ok
    print(('  ✓ ' if cond else '  ✗ ') + name + ((' | ' + str(detail)) if detail and not cond else ''))
    if not cond:
        ok = False


def card(status, path):
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump({'status': status, TF: TD}, fh)
    return path


def quiet(fn):
    import io, contextlib
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        rc = fn()
    return rc, b.getvalue()


d = tempfile.mkdtemp()
cloud = [{'project': 'x', 'status': '进行中', 'updated_at': TD}]

p_ok = card('进行中', os.path.join(d, 'ok.json'))
p_bad = card('乱写的值', os.path.join(d, 'bad.json'))
p_en = card('IN_PROGRESS', os.path.join(d, 'en.json'))
p_none = os.path.join(d, 'no-such.json')

rc, _ = quiet(lambda: g.check(text='交付', local=p_ok, cloud_cards=cloud, text_given=True))
case('T1 进行中 rc=0', rc == 0, rc)

rc, _ = quiet(lambda: g.check(text='交付', local=p_bad, cloud_cards=cloud, text_given=True))
case('T2a 乱值 UNKNOWN rc=2', rc == 2, rc)
rc, _ = quiet(lambda: g.check(text='交付', local=p_en, cloud_cards=cloud, text_given=True))
case('T2b 英文 IN_PROGRESS rc=2', rc == 2, rc)

rc, out = quiet(lambda: g.check(text='', local=p_ok, cloud_cards=cloud, text_given=False))
case('T3 不传 --text rc=2 不判绿', rc == 2 and '未传 --text' in out, (rc, out.strip()))

rc, _ = quiet(lambda: g.check(text='交付', local=p_none, cloud_cards=[], text_given=True))
case('T4 缺本地卡+云端空 rc=1', rc == 1, rc)

rc, _ = quiet(lambda: g.check(text='交付', local=p_bad, cloud_cards=[], text_given=True))
case('T5 反变异：无云端卡时 UNKNOWN 仍 rc=2', rc == 2, rc)

print('结果：' + ('PASS' if ok else 'FAIL'))
sys.exit(0 if ok else 1)
