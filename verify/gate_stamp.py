#!/usr/bin/env python3
"""G2 印记一致判据（v4 S4）：包印记 commit 可解析 + 三方差黄 + 版本分叉红。

三态：
  ① boot_commit（来自 BOOT_MANIFEST.json 或 ENV_ID.json）可被 git 解析，否则红
  ② boot_commit / 本机 HEAD / 远端 main 三者不一致 → 黄并打印差几个
  ③ probe-hub 版本 vs 真源、core-8 条数 vs judge 副本 → 分叉即红
     （当前 1.28.12 vs 1.28.13、19 vs 20 两处都是红的历史病）

用法: python3 verify/gate_stamp.py [--manifest PATH] [--envid PATH] [--repo PATH]
退出码：0=绿（黄不阻断）；1=红；2=无法判定
"""
import json, os, sys, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return None


def _git(repo, *args, timeout=12):
    try:
        return subprocess.run(['git', '-C', repo] + list(args),
                              capture_output=True, text=True, timeout=timeout).stdout.strip()
    except Exception:
        return ''


def check(manifest=None, envid=None, repo=None, probe_version=None, core_counts=None):
    repo = repo or ROOT
    reds, yellows, unknowns = [], [], []
    man = _load(manifest) if manifest else _load(os.path.join(repo, 'boot', 'BOOT_MANIFEST.json'))
    ev = _load(envid) if envid else None
    commit = (ev or {}).get('boot_commit') or (man or {}).get('commit') or ''

    # ① 可解析
    if not commit:
        unknowns.append('无 boot_commit 印记（无法判定）')
    else:
        r = subprocess.run(['git', '-C', repo, 'cat-file', '-e', commit + '^{commit}'],
                           capture_output=True)
        if r.returncode != 0:
            reds.append('boot_commit %s 不可 git 解析' % commit[:12])
        else:
            head = _git(repo, 'rev-parse', 'HEAD')
            remote = (_git(repo, 'ls-remote', 'origin', 'refs/heads/main').split() or [''])[0]
            # ② 三方差
            refs = {'印记': commit[:12], '本机HEAD': head[:12], '远端main': remote[:12]}
            distinct = {v for v in refs.values() if v}
            if len(distinct) > 1:
                detail = ' '.join('%s=%s' % (k, v) for k, v in refs.items())
                yellows.append('印记/HEAD/远端三方不一致：' + detail)
                if remote and remote != commit:
                    n = _git(repo, 'rev-list', '--count', commit + '..' + remote)
                    if n:
                        yellows[-1] += '（落后 %s）' % n

    # ③ 版本/条数分叉（注入 probe_version/core_counts 供隔离测试；否则读真源）
    if probe_version is None:
        sp = os.path.join(repo, '能力层', 'tvbox', 'skills', 'probe-hub', 'SKILL.md')
        try:
            import re
            mt = re.search(r'version:\s*"?([0-9.]+)', open(sp, encoding='utf-8').read())
            probe_version = mt.group(1) if mt else ''
        except Exception:
            probe_version = ''
    if probe_version and probe_version != '1.28.13':
        reds.append('probe-hub 版本 %s ≠ 真源 1.28.13' % probe_version)

    if core_counts is None:
        def cnt(p):
            try:
                return sum(1 for l in open(p, encoding='utf-8')
                           if l.startswith('**B-') or (len(l) > 2 and l[0].isdigit() and '**B-' in l[:6]))
            except Exception:
                return 0
        a = cnt(os.path.join(repo, '通用层', 'rules', 'core-8.md'))
        b = cnt(os.path.join(repo, 'boot', 'judge', '通用层', 'rules', 'core-8.md'))
        core_counts = (a, b)
    if core_counts and core_counts[0] != core_counts[1]:
        reds.append('core-8 条数分叉：真源=%s judge副本=%s' % core_counts)

    for r in reds:
        print('  ✗ [gate-stamp] ' + r)
    for y in yellows:
        print('  ⚠ [gate-stamp] ' + y)
    for u in unknowns:
        print('  · [gate-stamp] ' + u)
    if not reds and not unknowns:
        print('  ✓ [gate-stamp] 印记可解析%s' % (('（' + yellows[0] + '）') if yellows else ''))
    if reds:
        return 1
    if unknowns:
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(check())
