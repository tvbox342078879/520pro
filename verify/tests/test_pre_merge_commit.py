#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""C3 / GAP-MERGE-MSG-01 封口判据（INSTR-126 C3 → NOTICE-126-C3-REVIEW 返工）。

判据对象：真 git 仓 + 真 bare 远端（做 upstream）跑真 pre-merge-commit 钩子（独立子进程）。
判据从 GIT_REFLOG_ACTION=merge* 改为 behind=HEAD..@{upstream}——堵住 git pull --no-rebase。
六向：
  ① 分叉 + behind>0，git merge origin/main → 被拒（rc 非 0）+ 原因行（拒 merge/本地落后）
  ② 快进合并（本地不落后）→ 不误伤（ff 不触发钩子，rc=0）
  ③ 普通 commit（无 merge 动作）→ 放行 rc=0
  ④ 元变异：钩子永远 exit 0 → ①的分叉 merge 溜过（证明判据真在守，非永远 deny）
  ⑤〔审计新增·主路径〕git pull --no-rebase 分叉 → 必被拒 + 打印原因行（旧钩子在此穿透）
  ⑥〔审计新增·不误伤〕git merge --no-ff <behind=0> → 放行（证明 behind=0 不误拦）
①⑤ 必红、②⑥ 必绿、④ 证明非假绿；红绿同时成立才算有效。
"""
import os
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
        raise RuntimeError('git %s: %s' % (' '.join(args), r.stderr[:300]))
    return r


def mkrepo(td, hook_text=None):
    """建 bare 远端 origin.git + 工作仓 work（装钩子），返回 work 路径。"""
    bare = os.path.join(td, 'origin.git')
    git(td, 'init', '-q', '--bare', '-b', 'main', bare)
    work = os.path.join(td, 'work')
    git(td, 'clone', '-q', bare, work)
    hd = os.path.join(work, '.githooks')
    os.makedirs(hd, exist_ok=True)
    h = os.path.join(hd, 'pre-merge-commit')
    with open(h, 'w', encoding='utf-8') as f:
        f.write(hook_text if hook_text is not None else open(HOOK_SRC, encoding='utf-8').read())
    os.chmod(h, 0o755)
    git(work, 'commit', '--allow-empty', '-q', '-m', 'init')  # 空仓先建根提交
    git(work, 'push', '-q', '-u', 'origin', 'main')  # 建立 upstream 跟踪
    return work


def commit(td, fn, msg):
    with open(os.path.join(td, fn), 'a', encoding='utf-8') as f:
        f.write('x\n')
    git(td, 'add', '-A')
    git(td, 'commit', '-q', '-m', msg)


def diverge(work, td):
    """造分叉：peer 在远端推一笔（远端前进），work 本地再推一笔（本地 ahead）。"""
    peer = os.path.join(td, 'peer')
    git(td, 'clone', '-q', os.path.join(td, 'origin.git'), peer)
    commit(peer, 'peer.txt', 'peer only')
    git(peer, 'push', '-q', 'origin', 'main')
    commit(work, 'work.txt', 'work only')
    git(work, 'fetch', '-q')  # @{upstream} 已前进 → behind=1 ahead=1


print('── ① 分叉 + behind>0，git merge origin/main → 拒 + 原因行 ──')
with tempfile.TemporaryDirectory() as td:
    work = mkrepo(td)
    commit(work, 'a.txt', 'base')
    git(work, 'push', '-q', '-u', 'origin', 'main')
    diverge(work, td)
    r = git(work, 'merge', '--no-edit', 'origin/main', check=False)
    ck('①a 分叉 merge 被拒（rc 非 0）', r.returncode != 0, 'rc=%d' % r.returncode)
    combined = r.stdout + r.stderr
    ck('①b 打印原因行（拒 merge + 本地落后）',
       '拒 merge' in combined and '本地落后' in combined, combined[:300])
    log = git(work, 'log', '-1', '--format=%s').stdout.strip()
    ck('①c 未生成 merge commit', not log.startswith('Merge '), log)

print('── ② 快进合并（behind=0）→ 不误伤 ──')
with tempfile.TemporaryDirectory() as td:
    work = mkrepo(td)
    commit(work, 'a.txt', 'base')
    git(work, 'push', '-q', '-u', 'origin', 'main')
    git(work, 'checkout', '-q', '-b', 'feature')
    commit(work, 'b.txt', 'feature only')
    git(work, 'checkout', '-q', 'main')
    r = git(work, 'merge', '--no-edit', 'feature', check=False)  # 本地无独有 → ff
    ck('②a 快进 merge 成功（rc=0）', r.returncode == 0, r.stderr[:300])

print('── ③ 普通 commit（无 merge 动作）→ 放行 ──')
with tempfile.TemporaryDirectory() as td:
    work = mkrepo(td)
    r = git(work, 'commit', '--allow-empty', '-q', '-m', 'normal commit', check=False)
    ck('③ 普通 commit 不被拦（rc=0）', r.returncode == 0, r.stderr[:300])

print('── ④ 元变异：钩子永远 exit 0 → 分叉 merge 溜过 ──')
with tempfile.TemporaryDirectory() as td:
    work = mkrepo(td, hook_text='#!/usr/bin/env bash\nexit 0\n')
    commit(work, 'a.txt', 'base')
    git(work, 'push', '-q', '-u', 'origin', 'main')
    diverge(work, td)
    r = git(work, 'merge', '--no-edit', 'origin/main', check=False)
    ck('④ 变异钩子下分叉 merge 溜过（证明判据真在守）', r.returncode == 0, r.stderr[:300])

print('── ⑤〔审计新增·主路径〕git pull --no-rebase 分叉 → 必拒 + 原因行 ──')
with tempfile.TemporaryDirectory() as td:
    work = mkrepo(td)
    commit(work, 'a.txt', 'base')
    git(work, 'push', '-q', '-u', 'origin', 'main')
    diverge(work, td)
    r = git(work, 'pull', '--no-rebase', check=False)
    ck('⑤a pull --no-rebase 分叉被拒（rc 非 0）', r.returncode != 0, 'rc=%d' % r.returncode)
    combined = r.stdout + r.stderr
    ck('⑤b 打印原因行（拒 merge + 本地落后）',
       '拒 merge' in combined and '本地落后' in combined, combined[:300])
    log = git(work, 'log', '-1', '--format=%s').stdout.strip()
    ck('⑤c 未生成 merge commit', not log.startswith('Merge '), log)

print('── ⑥〔审计新增·不误伤〕git merge --no-ff <behind=0> → 放行 ──')
with tempfile.TemporaryDirectory() as td:
    work = mkrepo(td)
    commit(work, 'a.txt', 'base')
    git(work, 'push', '-q', '-u', 'origin', 'main')
    git(work, 'checkout', '-q', '-b', 'side')
    commit(work, 'b.txt', 'side only')
    git(work, 'checkout', '-q', 'main')  # main 与 origin/main 同步 → behind=0
    r = git(work, 'merge', '--no-ff', '--no-edit', 'side', check=False)  # 触发钩子但 behind=0
    ck('⑥a behind=0 的 --no-ff merge 放行（rc=0）', r.returncode == 0, r.stderr[:300])
    log2 = git(work, 'log', '-1', '--format=%s').stdout.strip()
    ck('⑥b 确实生成了 merge commit（钩子真触发非绕过）', log2.startswith('Merge '), log2)

print('── ⑦〔先红对照〕旧钩子（GIT_REFLOG_ACTION 版）跑 pull --no-rebase → 穿透 ──')
OLD_HOOK = '''#!/usr/bin/env bash
set -uo pipefail
_act="${GIT_REFLOG_ACTION:-}"
case "$_act" in
  merge\\ *) _other="${_act#merge }" ;;
  *) echo "OLD 放行：非 merge 动作（$_act）"; exit 0 ;;
esac
_other_sha="$(git rev-parse -q --verify "$_other^{commit}" 2>/dev/null || true)"
_behind="$(git rev-list --count HEAD.."$_other_sha" 2>/dev/null || echo 0)"
[ "$_behind" -gt 0 ] && { echo "OLD 拒 merge" >&2; exit 1; }
exit 0
'''
with tempfile.TemporaryDirectory() as td:
    work = mkrepo(td, hook_text=OLD_HOOK)
    commit(work, 'a.txt', 'base')
    git(work, 'push', '-q', '-u', 'origin', 'main')
    diverge(work, td)
    r = git(work, 'pull', '--no-rebase', check=False)
    log = git(work, 'log', '-1', '--format=%s').stdout.strip()
    ck('⑦ 旧钩子下 pull 分叉穿透（生成 merge commit，先红成立）',
       r.returncode == 0 and log.startswith('Merge '), 'rc=%d log=%s' % (r.returncode, log))

print('\n结果：%s' % ('全部通过' if not fails else str(len(fails)) + ' 项失败：' + ','.join(fails)))
sys.exit(0 if not fails else 2)
