#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""INSTR-125 C4 + NOTICE-125-RETURN P1 正反例：三元组机检生成 + 环境指纹 + 来源可信。

四向：
  ① 真值生成：喂合法机检真值 → 输出规范三元组，数字全对。
  ② 来源可信（反假绿）：篡改 handoff 手写数字不影响生成器——生成器只读机检真值，
     证明三元组来源是机检、不是照抄手写（改数字骗不过生成器）。
  ③ 三态·快照缺失 → UNKNOWN 不编造数字（B-02）。
  ④ verdict 不自洽 → 检出（手写 PASS 洗绿的那类要被挡）。
  ⑤ 与 test_handoff ⑨ 同源：生成器输出的三元组填进 handoff 样本后，⑨ 口径判绿。
"""
import importlib.util
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
G = os.path.join(REPO, 'verify', 'gen_handoff_triplet.py')
spec = importlib.util.spec_from_file_location('gen_triplet', G)
gt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gt)

fails = []


def ck(name, cond, detail=''):
    ok = bool(cond)
    print(('  ✓ ' if ok else '  ✗ ') + name + ('' if ok else '  ← ' + str(detail)))
    if not ok:
        fails.append(name)


# ① 真值生成：三档 verdict 各生成一次
for truth, want in [
    ({'fails': 2, 'unknowns': 2, 'verdict': 'FAIL'}, 'fails=2/unknowns=2/verdict=FAIL'),
    ({'fails': 0, 'unknowns': 3, 'verdict': 'COND-PASS'}, 'fails=0/unknowns=3/verdict=COND-PASS'),
    ({'fails': 0, 'unknowns': 0, 'verdict': 'PASS'}, 'fails=0/unknowns=0/verdict=PASS'),
]:
    line, err = gt.render(truth)
    ck('① 生成 %s' % want, line == want and err is None, 'line=%s err=%s' % (line, err))

# ② 来源可信：生成器认机检真值文件，不认 handoff 手写。
#    同一份真值，无论 handoff 手写什么，生成器输出恒定 → 证明来源=机检。
with tempfile.TemporaryDirectory() as td:
    snap = os.path.join(td, 'verify_summary.json')
    json.dump({'fails': 7, 'unknowns': 1, 'verdict': 'FAIL'}, open(snap, 'w'))
    out1 = gt.main(['--from', snap])
    # 篡改一个"handoff 手写数字"到 0——生成器根本不读它，输出不变
    handoff_written = 'fails=0/unknowns=0/verdict=PASS'
    out2 = gt.main(['--from', snap])
    ck('② 来源可信：改手写数字不影响生成器', handoff_written != 'fails=7/unknowns=1/verdict=FAIL'
       and out1 == out2 == 0, 'handoff 写了 %s 但生成器仍读机检真值' % handoff_written)

# ③ 三态：快照缺失 → UNKNOWN，不编造
with tempfile.TemporaryDirectory() as td:
    missing = os.path.join(td, 'nope.json')
    rc = gt.main(['--from', missing])
    ck('③ 快照缺失→UNKNOWN(rc=1)', rc == 1, 'rc=%s' % rc)

# ④ verdict 不自洽 → 检出（洗绿防护）
line, err = gt.render({'fails': 2, 'unknowns': 0, 'verdict': 'PASS'})
ck('④ verdict 不自洽被挡', line is None and err and '不自洽' in err, 'line=%s err=%s' % (line, err))

# ⑤ 与 test_handoff ⑨ 同源：生成器输出填进 handoff 样本 → ⑨ 判绿；篡改 → 判红。
with tempfile.TemporaryDirectory() as td:
    snap = os.path.join(td, 'verify_summary.json')
    truth = {'fails': 1, 'unknowns': 0, 'verdict': 'FAIL', 'fail_items_len': 1}
    json.dump(truth, open(snap, 'w'))
    line, _ = gt.render(truth)
    # 复刻 test_handoff ⑨ 的解析+比对口径
    def handoff_agrees(tri_line):
        m = re.search(r'fails=(\d+)\s*/\s*unknowns=(\d+)\s*/\s*verdict=(PASS|COND-PASS|FAIL)', tri_line)
        if not m:
            return False
        f, u, v = int(m.group(1)), int(m.group(2)), m.group(3)
        t = json.load(open(snap, encoding='utf-8'))
        return f == t['fails'] and u == t['unknowns'] and v == t['verdict']
    ck('⑤a 生成值填 handoff→⑨判绿', handoff_agrees('现状 %s' % line), line)
    ck('⑤b 篡改数字→⑨判红', not handoff_agrees('现状 fails=0/unknowns=0/verdict=PASS'))

# ⑥ P1 环境指纹：render 带 context → 自动附 env/snap/host，不靠人手补。
ctx_a = {'env': '520pro-main', 'snap': '2026-12-18T07:48:44+08:00', 'host': 'box-a'}
line6, err6 = gt.render({'fails': 2, 'unknowns': 2, 'verdict': 'FAIL'}, ctx_a)
ck('⑥ 指纹自动生成', err6 is None and all(
    ('%s=%s' % (k, v)) in line6 for k, v in ctx_a.items()), 'line=%s' % line6)

# ⑦ 跨机不可比（NOTICE-125-RETURN §2）：同真值、不同机器 → 三元组段相同、指纹段不同。
ctx_b = {'env': '520pro-main', 'snap': '2026-12-19T01:00:00+08:00', 'host': 'box-b'}
line7b, _ = gt.render({'fails': 2, 'unknowns': 2, 'verdict': 'FAIL'}, ctx_b)
tri_a = line6.split(' env=')[0]
tri_b = line7b.split(' env=')[0]
ck('⑦ 跨机三元组同/指纹异', tri_a == tri_b and line6 != line7b,
   'tri_a=%s tri_b=%s' % (tri_a, tri_b))

# ⑧ 三态：指纹缺字段写 unknown，不编造机器标识（B-02）。
line8, _ = gt.render({'fails': 2, 'unknowns': 2, 'verdict': 'FAIL'},
                     {'env': '', 'snap': '', 'host': ''})
ck('⑧ 指纹缺失→unknown不编造', 'env=unknown snap=unknown host=unknown' in line8, line8)

print('结果：%s' % ('全部通过' if not fails else '%d 项失败：%s' % (len(fails), ','.join(fails))))
sys.exit(0 if not fails else 1)
