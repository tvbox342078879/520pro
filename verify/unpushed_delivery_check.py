#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""不推即欠账机检（INSTR-520-20261217-110 C2）。

判据：本地领先 origin 且领先提交里含 docs/交付/(DLV|RPT)-*.md 时，
判 BLOCKED（rc=1）——"本地写完就算交了"在机检层面不成立。

独立机检，不接进 verify.sh 主流程：若在提交路径里跑，会因"本次提交本身未推
且含 DLV 单"自锁（加机的那笔 commit 先被自己拦）。交付前/巡检时单独跑。

用法：
    python3 verify/unpushed_delivery_check.py [--target <ROOT>] [--remote <name>] [--branch <name>]
    python3 verify/unpushed_delivery_check.py --selftest

退出码：0=无欠账 / 1=BLOCKED（有未推交付单）/ 2=UNKNOWN（领先量不可判定）
"""
import os
import re
import subprocess
import sys

DELIVERY_RE = re.compile(r'^docs/交付/(DLV|RPT)-.*\.md$')


def judge(ahead, changed_files):
    """纯判定内核，供 selftest 不依赖真 git。返回 (rc, status, msg)。"""
    if ahead is None:
        return 2, 'UNKNOWN', '领先量无法判定（git 不可用或远端 ref 缺失）'
    if ahead <= 0:
        return 0, 'OK', '本地未领先远端（ahead=%d），无未推交付单' % ahead
    dlv = [f for f in changed_files if DELIVERY_RE.match(f)]
    if dlv:
        return 1, 'BLOCKED', (
            '不推即欠账：本地领先 %d 个提交，其中含未推交付单 %d 份：%s'
            % (ahead, len(dlv), ', '.join(sorted(dlv)[:5]))
        )
    return 0, 'OK', '本地领先 %d 个提交，但领先里无 DLV/RPT 交付单' % ahead


def git(root, *args):
    p = subprocess.run(['git'] + list(args), cwd=root, capture_output=True, text=True)
    return p.returncode, p.stdout.strip()


def collect(root, remote, branch):
    rc, ref = git(root, 'rev-parse', '--verify', '%s/%s' % (remote, branch))
    if rc != 0:
        return None, []
    rc, ahead_s = git(root, 'rev-list', '--count', '%s/%s..HEAD' % (remote, branch))
    if rc != 0 or not ahead_s.isdigit():
        return None, []
    ahead = int(ahead_s)
    # core.quotepath=false：中文路径（docs/交付/）裸 git 会转义成 "docs/\344..."，正则认不出（089-T2 坑）
    _, names = git(root, '-c', 'core.quotepath=false', 'diff', '--name-only',
                   '%s/%s..HEAD' % (remote, branch))
    return ahead, [n for n in names.splitlines() if n]


def main():
    argv = sys.argv[1:]
    if '--selftest' in argv:
        cases = [
            (0, [], 0, 'OK'),
            (3, ['docs/交付/DLV-520-20261217-110.md'], 1, 'BLOCKED'),
            (5, ['docs/交付/RPT-520-20261217-X.md'], 1, 'BLOCKED'),
            (5, ['verify/unpushed_delivery_check.py'], 0, 'OK'),
            (None, [], 2, 'UNKNOWN'),
        ]
        bad = 0
        for ahead, files, exp_rc, exp_st in cases:
            rc, st, _ = judge(ahead, files)
            flag = 'ok' if (rc, st) == (exp_rc, exp_st) else 'FAIL'
            if flag == 'FAIL':
                bad += 1
            print('  %s ahead=%s files=%s -> rc=%d %s' % (flag, ahead, files, rc, st))
        print('UNPUSHED_CHECK_SELFTEST %s (%d/%d)' % ('PASS' if bad == 0 else 'FAIL', len(cases) - bad, len(cases)))
        return 0 if bad == 0 else 2

    root = '.'
    if '--target' in argv:
        i = argv.index('--target')
        root = argv[i + 1] if i + 1 < len(argv) else '.'
    remote = 'origin'
    if '--remote' in argv:
        i = argv.index('--remote')
        remote = argv[i + 1] if i + 1 < len(argv) else 'origin'
    branch = 'main'
    if '--branch' in argv:
        i = argv.index('--branch')
        branch = argv[i + 1] if i + 1 < len(argv) else 'main'
    root = os.path.abspath(root)

    rc0, _ = git(root, 'rev-parse', '--git-dir')
    if rc0 != 0:
        print('UNPUSHED_CHECK UNKNOWN 非 git 仓：%s' % root)
        return 2

    ahead, files = collect(root, remote, branch)
    rc, st, msg = judge(ahead, files)
    print('UNPUSHED_CHECK %s %s' % (st, msg))
    return rc


if __name__ == '__main__':
    sys.exit(main())
