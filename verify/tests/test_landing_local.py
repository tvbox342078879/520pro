#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""落点闸（INSTR-089 收敛版 49170886）回归：selftest / 写单前置 --dlv-file 正反 / 接法不回归。

背景：hub 收敛版闸移除了旧的 --local 接口，新增 --dlv-file（写单前置，INBOX 记 LOCAL）。
INSTR-089 §四：landing 判定不在 pre-push（pre-push 只留禁非快进 + 密钥扫描），
写单前硬调挂 hooks/commit-msg（--dlv-file，rc≠0 不出单）。
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
GATE = os.path.join(ROOT, 'protocol', 'bin', 'landing_gate.py')
fails = []
GIT_ENV = dict(os.environ,
               GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@t',
               GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@t')


def run(args, cwd):
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=60, env=GIT_ENV)
    return p.stdout + p.stderr, p.returncode


def git(cwd, *args):
    return subprocess.run(['git', *args], cwd=cwd, capture_output=True, text=True, env=GIT_ENV)


def check(name, cond, detail=''):
    print(('  ✓ ' if cond else '  ✗ ') + name + (f' ｜ {detail}' if detail and not cond else ''))
    if not cond:
        fails.append(name)


def main():
    # T1 闸自带 selftest（7 例：全过/只在feat/instr不可达/假sha/悬空/没入库/本地单LOCAL）
    out, rc = run([sys.executable, GATE, '--selftest'], ROOT)
    check('T1 闸 selftest 7 ok / 0 fail rc=0', rc == 0 and '7 ok / 0 fail' in out, out[-300:])

    tmp = tempfile.mkdtemp(prefix='landing-089-')
    try:
        hub = os.path.join(tmp, 'hub')
        biz = os.path.join(tmp, 'biz')
        os.makedirs(hub)
        os.makedirs(biz)
        git(hub, 'init', '-q')
        git(hub, 'commit', '-q', '--allow-empty', '-m', 'init')
        git(biz, 'init', '-q')
        git(biz, 'commit', '-q', '--allow-empty', '-m', 'init')
        hsha = git(hub, 'rev-parse', 'HEAD').stdout.strip()
        bsha = git(biz, 'rev-parse', 'HEAD').stdout.strip()
        # 落点 ref：origin/main 指向 bsha（LANDING 判据按 branch -r --contains 查）
        git(biz, 'update-ref', 'refs/remotes/origin/main', bsha)

        base = [sys.executable, GATE, '--proj', '520',
                '--hub', hub, '--landing-repo', biz,
                '--check-repo', biz, '--check-repo', hub,
                '--against', 'origin/main', '--dlv-file']

        # T2 本地单不存在 → rc=2，INBOX FAIL
        missing = os.path.join(tmp, 'DLV-missing.md')
        out, rc = run(base + [missing], tmp)
        check('T2 单不存在：INBOX FAIL rc=2', rc == 2 and 'INBOX' in out and 'FAIL' in out, out)

        # T3 写单前置正向：本地单 LOCAL + REACH/LANDING/REF/INSTR 全过 → rc=0
        ok_note = os.path.join(tmp, 'DLV-ok-local.md')
        with open(ok_note, 'w', encoding='utf-8') as f:
            f.write(f'---\ncommit: {bsha}\ninstr_sha: {hsha}\n---\n')
        out, rc = run(base + [ok_note], tmp)
        check('T3 写单前置全过 rc=0（LOCAL+四判据）',
              rc == 0 and 'PASS(LOCAL)' in out and '汇总：PASS' in out, out)
        check('T3b 五判据行齐（INBOX/REACH/LANDING/REF/INSTR）',
              all(k in out for k in ('INBOX', 'REACH', 'LANDING', 'REF', 'INSTR')), out)

        # T4 伪 commit sha → REACH FAIL rc=2（闸真会拦）
        bad_note = os.path.join(tmp, 'DLV-bad-local.md')
        with open(bad_note, 'w', encoding='utf-8') as f:
            f.write('---\ncommit: deadbeefdeadbeefdeadbeefdeadbeefdeadbeef\n'
                    f'instr_sha: {hsha}\n---\n')
        out, rc = run(base + [bad_note], tmp)
        check('T4 伪 commit：REACH FAIL rc=2', rc == 2 and 'REACH' in out and 'FAIL' in out, out)

        # T5 接法：pre-push 不再碰 landing（令 §四：只留禁非快进 + 密钥扫描）
        pre = open(os.path.join(ROOT, 'hooks', 'pre-push'), encoding='utf-8').read()
        pre_code = '\n'.join(l.split('#', 1)[0] for l in pre.splitlines())
        check('T5 pre-push 代码正文无 landing_gate 真调用', 'landing_gate.py' not in pre_code, pre_code[-300:])
        check('T5b pre-push 无外部 hub 拉令', 'delivery-hub' not in pre and 'git fetch' not in pre)

        # T6 接法：commit-msg 有写单前硬调（--dlv-file + rc 判定 → fail）
        cm = open(os.path.join(ROOT, 'hooks', 'commit-msg'), encoding='utf-8').read()
        cm_code = '\n'.join(l.split('#', 1)[0] for l in cm.splitlines())
        check('T6 commit-msg 含 landing_gate 硬调（--dlv-file + rc 判定）',
              'landing_gate.py' in cm_code and '--dlv-file' in cm_code and '落点闸 rc=' in cm_code,
              cm_code[-300:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print(f'结果：{7 - len(fails)} ✓ / {len(fails)} ✗')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
