#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本仓令道落点闸：bootstrap / PENDING / 伪 sha 三态，且不得 fetch 外部 hub。"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
GATE = os.path.join(ROOT, 'protocol', 'bin', 'landing_gate.py')
fails = []


def run(args, cwd):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=60)
    return p.stdout + p.stderr, p.returncode


def check(name, cond, detail=''):
    print(('  ✓ ' if cond else '  ✗ ') + name + (f' ｜ {detail}' if detail and not cond else ''))
    if not cond:
        fails.append(name)


def main():
    tmp = tempfile.mkdtemp(prefix='landing-local-')
    try:
        run(['git', 'init', '-q'], tmp)
        run(['git', 'config', 'user.name', 't'], tmp)
        run(['git', 'config', 'user.email', 't@t'], tmp)
        inbox = os.path.join(tmp, 'docs', '入单')
        os.makedirs(inbox)
        with open(os.path.join(inbox, 'README.md'), 'w', encoding='utf-8') as f:
            f.write('# 入单\n')
        run(['git', 'add', '.'], tmp)
        run(['git', 'commit', '-qm', 'init'], tmp)
        cmd = [sys.executable, GATE, '--local', '--proj', '520', '--landing-repo', tmp]

        out, rc = run(cmd, tmp)
        check('bootstrap 无 DLV：SKIP 且不阻断', rc == 0 and 'SKIP' in out, out)

        dlv = os.path.join(inbox, 'DLV-test.md')
        with open(dlv, 'w', encoding='utf-8') as f:
            f.write('---\ncommit: PENDING\ninstr_sha: PENDING\n---\n')
        run(['git', 'add', '.'], tmp)
        run(['git', 'commit', '-qm', 'pending'], tmp)
        out, rc = run(cmd, tmp)
        check('随单提交 PENDING：如实 SKIP 且不阻断', rc == 0 and out.count('SKIP') == 2, out)

        with open(dlv, 'w', encoding='utf-8') as f:
            f.write('---\ncommit: deadbeef00000000000000000000000000000000\ninstr_sha: PENDING\n---\n')
        run(['git', 'add', '.'], tmp)
        run(['git', 'commit', '-qm', 'ghost'], tmp)
        out, rc = run(cmd, tmp)
        check('伪 sha：落点闸 rc=2', rc == 2 and '不可达' in out, out)

        hook = open(os.path.join(ROOT, 'hooks', 'pre-push'), encoding='utf-8').read()
        check('推送钩本仓模式无外部 hub 拉令', 'delivery-hub' not in hook and 'git fetch' not in hook)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f'结果：{4 - len(fails)} ✓ / {len(fails)} ✗')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
