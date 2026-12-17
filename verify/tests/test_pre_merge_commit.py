#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C3 / GAP-MERGE-MSG-01 封口判据（INSTR-126 C3 甲方案）。

判据对象：真 git 仓跑真 pre-merge-commit 钩子（独立子进程，非 import）。
四向：
  ① 本地落后+分叉 → merge 被拒（rc 非 0）且输出打印原因行（含「拒 merge」「本地落后」）
  ② 快进合并（本地不落后）→ 不被拒（ff 本不触发钩子，也不误伤）
  ③ 普通 commit（无 MERGE_HEAD）→ 钩子 exit 0 放行
  ④ 元变异：把钩子改成永远 exit 0 → ①的分叉 merge 溜过（证明判据真在守，非永远 deny）
①② 同时成立才算有效（只红不绿=环境坏；只绿不红=判据悬空）。
"""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOOK_SRC = os.path.join(ROOT, 'hooks', 'pre-merge-commit')
fails = []


def ck(label, cond, detail=''):
    ok = bool(cond)
    print(('  ✓ ' if ok else '  ✗ ') + label + ('' if ok else '  ← ' + str(detail)))
    if not ok:
        fails.append(label)


def git(repo, *args, check=True):
    r = subprocess.run(['git', '-C', repo, '-c', 'user.name=t', '-c', 'user.email=t@t',
                        '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=.githooks'] + list(args),
                       capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError('git %s: %s' % (' '.join(args), r.stderr[:200]))
    return r


def mkrepo(td, hook_text=None):
    git(td, 'init', '-q', '-b', 'main')
    hd = os.path.join(td, '.githooks')
    os.makedirs(hd, exist_ok=True)
    h = os.path.join(hd, 'pre-merge-commit')
    with open(h, 'w', encoding='utf-8') as f:
        f.write(hook_text if hook_text is not None else open(HOOK_SRC, encoding='utf-8').read())
    os.chmod(h, 0o755)
    return td


def commit(td, fn, msg):
    with open(os.path.join(td, fn), 'a', encoding='utf-8') as f:
        f.write('x\n')
    git(td, 'add', '-A')
    git(td, 'commit', '-q', '-m', msg)


print('── ① 本地落后+分叉 → 拒 merge 且打印原因行 ──')
with tempfile.TemporaryDirectory() as td:
    mkrepo(td)
    commit(td, 'a.txt', 'base')
    git(td, 'checkout', '-q', '-b', 'side')
    commit(td, 'b.txt', 'side only')
    git(td, 'checkout', '-q', 'main')
    commit(td, 'c.txt', 'main only')
    r = git(td, 'merge', '--no-edit', 'side', check=False)
    ck('①a 分叉 merge 被拒（rc 非 0）', r.returncode != 0, 'rc=%d' % r.returncode)
    combined = r.stdout + r.stderr
    ck('①b 输出打印原因行（拒 merge + 本地落后）',
       '拒 merge' in combined and '本地落后' in combined, combined[:200])
    log = git(td, 'log', '-1', '--format=%s').stdout.strip()
    ck('①c 未生成 merge commit', not log.startswith('Merge '), log)

print('── ② 快进合并（本地不落后）→ 不误伤 ──')
with tempfile.TemporaryDirectory() as td:
    mkrepo(td)
    commit(td, 'a.txt', 'base')
    git(td, 'checkout', '-q', '-b', 'feature')
    commit(td, 'b.txt', 'feature only')
    git(td, 'checkout', '-q', 'main')
    r = git(td, 'merge', '--no-edit', 'feature', check=False)  # 本地无独有提交 → ff
    ck('②a 快进 merge 成功（rc=0）', r.returncode == 0, r.stderr[:200])

print('── ③ 普通 commit（无 MERGE_HEAD）→ 放行 ──')
with tempfile.TemporaryDirectory() as td:
    mkrepo(td)
    commit(td, 'a.txt', 'base')
    r = git(td, 'commit', '--allow-empty', '-q', '-m', 'normal commit', check=False)
    ck('③ 普通 commit 不被拦（rc=0）', r.returncode == 0, r.stderr[:200])

print('── ④ 元变异：钩子永远 exit 0 → 分叉 merge 溜过 ──')
with tempfile.TemporaryDirectory() as td:
    mkrepo(td, hook_text='#!/usr/bin/env bash\nexit 0\n')
    commit(td, 'a.txt', 'base')
    git(td, 'checkout', '-q', '-b', 'side')
    commit(td, 'b.txt', 'side only')
    git(td, 'checkout', '-q', 'main')
    commit(td, 'c.txt', 'main only')
    r = git(td, 'merge', '--no-edit', 'side', check=False)
    ck('④ 变异钩子下分叉 merge 溜过（证明判据真在守）', r.returncode == 0, r.stderr[:200])

print('\n结果：%s' % ('全部通过' if not fails else str(len(fails)) + ' 项失败：' + ','.join(fails)))
sys.exit(0 if not fails else 2)
