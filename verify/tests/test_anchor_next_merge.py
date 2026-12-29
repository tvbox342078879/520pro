#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""判据：进度锚点穿透 merge commit（2026-12-12 回归固化）

背景（真坑）：`_next_line` 原实现 `git log -1 --format=%B` 只看顶 commit。
`git merge` 自动生成的 merge commit 没有 `Next:` 行（实测 3dec8d7 为 0 行），
顶上一 merge，UserPromptSubmit 就整段不注入、静默假死——test_env_anchor 的
端到端断言抓到（"UserPromptSubmit 注入身份自报 ← Expecting value: line 1"）。

判据对象：真跑真 git 仓（不是看源码里有没有 -n 30 字样）。
正反两向：
  ① merge 顶在 HEAD，父 commit 有 Next → 必须取到父的 Next（不许空）
  ② 全仓无 Next → 必须返回空串（不许编造一个"看起来合理"的值）
两条同时成立才算判据有效（只绿不红 = 判据悬空）。
"""
import importlib.util
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'protocol', 'bin'))
from _gitenv import clean_env, scrub_os_env  # noqa: E402  CI-027：清 GIT_ 防 git -C 被 GIT_DIR 劫持
scrub_os_env()  # 入口先抹 os.environ，被测模块 next_anchor 的 git 调用才继承干净环境
spec = importlib.util.spec_from_file_location('next_anchor', os.path.join(ROOT, 'hooks', 'next_anchor.py'))
na = importlib.util.module_from_spec(spec)
spec.loader.exec_module(na)

fails = []


def ck(label, cond, detail=''):
    ok = bool(cond)
    print(('  ✓ ' if ok else '  ✗ ') + label + ('' if ok else '  ← ' + str(detail)))
    if not ok:
        fails.append(label)


def git(repo, *args):
    return subprocess.run(['git', '-C', repo,
                           '-c', 'user.name=t', '-c', 'user.email=t@t',
                           '-c', 'commit.gpgsign=false'] + list(args),
                          capture_output=True, text=True, env=clean_env())


def commit(repo, msg, fn):
    with open(os.path.join(repo, fn), 'a', encoding='utf-8') as f:
        f.write('x\n')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-q', '-m', msg)


print('── ① merge 顶在 HEAD：取父 commit 的 Next ──')
with tempfile.TemporaryDirectory() as td:
    git(td, 'init', '-q', '-b', 'main')
    commit(td, 'feat: 有锚点\n\nNext: 甲任务 — 起点：a1 — 完成判据：p1', 'a.txt')
    git(td, 'checkout', '-q', '-b', 'side')
    commit(td, 'side: 无锚点', 'b.txt')
    git(td, 'checkout', '-q', 'main')
    commit(td, 'main: 无锚点', 'c.txt')
    r = git(td, 'merge', '-q', '--no-ff', 'side', '-m', 'Merge branch side')
    top = git(td, 'log', '-1', '--format=%B').stdout
    ck('前置：顶部确为 merge commit 且无 Next', 'Merge branch side' in top and 'Next:' not in top, top[:80])
    ck('merge 顶住仍取到父的 Next', na._next_line(td) == '甲任务 — 起点：a1 — 完成判据：p1',
       repr(na._next_line(td)))

print('── ② 全仓无 Next：返回空串，不编造 ──')
with tempfile.TemporaryDirectory() as td2:
    git(td2, 'init', '-q', '-b', 'main')
    commit(td2, 'chore: 无锚点一', 'x.txt')
    commit(td2, 'chore: 无锚点二', 'y.txt')
    ck('无 Next 返回空串', na._next_line(td2) == '', repr(na._next_line(td2)))

print('\n结果：%s' % ('全部通过' if not fails else str(len(fails)) + ' 项失败：' + ','.join(fails)))
sys.exit(0 if not fails else 2)
