#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""T3-A 副本生成器三形态 正反 fixture（T3A-8）

正例：pointer / full / digest 三形态均可生成，同输入两次产物 sha256 相同（幂等）。
反例①：pointer 产物不得含判据正文（'**D-' 零命中）。
反例②：--check 按 mode 校验，篡改一行必须 rc=5。
反锁：full 指纹仅对正文部分算（不含头）；生成器源码不得含时间/随机源，
      否则谁改坏 HEADER 或加生成时间戳，本 fixture 立刻报红。
"""
import hashlib
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MK = os.path.join(ROOT, 'protocol', 'bin', 'mk_pointer.py')
SRC = open(os.path.join(ROOT, 'protocol', 'DELIVERY-RULES.md'), encoding='utf-8').read()
MK_SRC = open(MK, encoding='utf-8').read()

ok = 0
total = 0


def check(cond, label):
    global ok, total
    total += 1
    if cond:
        ok += 1
        print('  ✓', label)
    else:
        print('  ✗', label)


def run(*args):
    return subprocess.run([sys.executable, MK] + list(args),
                          capture_output=True, text=True)


with tempfile.TemporaryDirectory() as d:
    # 合成小全文：含版本头、变更历正文、判据正文，确保 pointer 真没搬正文
    full = ('rules_version: v1.71\n'
            'rules_version_note: v1.71 变更历全文不截断测试\n'
            '\n'
            '## D-01 测试条\n'
            '**D-01.1** 判据正文必须只出现在 full 形态。\n')
    src = os.path.join(d, 'src.md')
    open(src, 'w', encoding='utf-8').write(full)

    for mode in ('pointer', 'full', 'digest'):
        a = os.path.join(d, mode + '_a.md')
        b = os.path.join(d, mode + '_b.md')
        ra = run('--from', src, '--mode', mode, '--out', a)
        rb = run('--from', src, '--mode', mode, '--out', b)
        check(ra.returncode == 0 and rb.returncode == 0, '%s 生成 rc=0' % mode)
        if os.path.exists(a) and os.path.exists(b):
            ta = open(a, encoding='utf-8').read()
            tb = open(b, encoding='utf-8').read()
            check(hashlib.sha256(ta.encode()).hexdigest() ==
                  hashlib.sha256(tb.encode()).hexdigest(), '%s 幂等' % mode)
            if mode == 'pointer':
                check('**D-' not in ta, 'pointer 无判据正文')
                check('判据正文必须只出现在 full 形态。' not in ta and len(ta.encode()) < 8000,
                      'pointer 不搬判据正文')
            if mode == 'full':
                sep = '--- 以下为正文 ---\n'
                check(sep in ta, 'full 头尾分隔符在位')
                if sep in ta:
                    head, body = ta.split(sep, 1)
                    bx = body.encode('utf-8')
                    check(body == full, 'full 去头后等于原全文')
                    check(re.search(r'^> full_sha256: (\S+)', head, re.M).group(1) ==
                          hashlib.sha256(bx).hexdigest(), 'full_sha256 仅对正文算')
                    check(re.search(r'^> full_sha1:\s+(\S+)', head, re.M).group(1) ==
                          hashlib.sha1(bx).hexdigest(), 'full_sha1 仅对正文算')
                    check(re.search(r'^> full_bytes:\s+(\S+)', head, re.M).group(1) ==
                          str(len(bx)), 'full_bytes 仅对正文算')
            if mode == 'digest':
                check('rules_version_note: v1.71 变更历全文不截断测试' in ta, 'digest 变更历全文不截断')

        # 反锁 --check 按 mode 分派
        if os.path.exists(a):
            rc_ok = run('--from', src, '--mode', mode, '--check', a).returncode
            bad = os.path.join(d, mode + '_bad.md')
            open(bad, 'w', encoding='utf-8').write(open(a, encoding='utf-8').read().replace('# ', '# X ', 1))
            rc_bad = run('--from', src, '--mode', mode, '--check', bad).returncode
            check(rc_ok == 0 and rc_bad == 5, '%s --check 同步 0 / 篡改 5' % mode)

# 反锁真源全文形态（非合成）
with tempfile.TemporaryDirectory() as d:
    out = os.path.join(d, 'real_ptr.md')
    r = run('--from', os.path.join(ROOT, 'protocol', 'DELIVERY-RULES.md'),
            '--mode', 'pointer', '--out', out)
    check(r.returncode == 0, '真源全文 pointer 生成 rc=0')
    if os.path.exists(out):
        t = open(out, encoding='utf-8').read()
        check('**D-' not in t and len(t.encode()) < 8000, '真源 pointer 无判据正文')

# 反锁无生成时间戳/随机源
check(not any(k in MK_SRC for k in ('import time', 'import datetime', 'strftime',
                                    'generated_at', 'uuid', 'random')),
      '生成器无时间戳/随机源')

print('\n%d/%d passed' % (ok, total))
sys.exit(0 if ok == total else 1)
