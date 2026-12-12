#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_guard.py · 令龄量测前的同步体检（INSTR-092 / 089-T3）

为什么存在（裁定 092 原文）：
  「sync_guard 先跑（没同步时令龄也可能量错）」——instr_intake_guard 靠
  docs/入单/ 的 ts 与 docs/交付/ 的回执判令龄。若本地落后远端，回执可能
  已在远端而本地没拉到，令龄被高估 → 误 BLOCK；故判令龄前先做一次同步体检。

三态纪律（B-02）+ 裁定硬约束：
  - sync_guard 失败（无网 / 无凭据 / STALE）只告警，不堵开工。
  - 只有 instr_intake_guard 判 BLOCK 才真拦。
  因此本脚本退出码对"告警态"一律 0（把是否拦的决定权完全交给 intake 闸），
  但 stdout 输出 SYNC verdict=FRESH|STALE|UNKNOWN，供入口/出口显式打印告警。

动作（--fetch）：
  git fetch --quiet <remote> <branch>。本仓令道已收归 docs/入单/，不 fetch 外部
  delivery-hub（纪律）。失败不抛、不重试、不堵，记为 UNKNOWN 告警。
  离线模式（无 --fetch）：只读比 A/B，不触网。

用法：
  python3 verify/sync_guard.py --repo . --fetch --remote origin --branch main
  python3 verify/sync_guard.py --repo .                 # 只读比
输出：SYNC verdict=FRESH|STALE|UNKNOWN detail=...
"""
import argparse
import subprocess
import sys


def git(repo, *args, timeout=30):
    try:
        p = subprocess.run(
            ['git', '-C', repo] + list(args),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            timeout=timeout, text=True,
        )
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except subprocess.TimeoutExpired:
        return 124, '', 'TIMEOUT'
    except OSError as e:
        return 127, '', str(e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', required=True)
    ap.add_argument('--fetch', action='store_true', help='先 git fetch 再比对')
    ap.add_argument('--remote', default='origin')
    ap.add_argument('--branch', default='main')
    ap.add_argument('--fetch-timeout', type=int, default=30)
    a = ap.parse_args()

    rc_dir, _, err = git(a.repo, 'rev-parse', '--git-dir')
    if rc_dir != 0:
        print('SYNC verdict=UNKNOWN detail=not_a_git_repo:%s' % err[:80])
        return 0  # 只告警，不堵

    if a.fetch:
        frc, _, ferr = git(a.repo, 'fetch', '--quiet', a.remote, a.branch,
                           timeout=a.fetch_timeout)
        if frc != 0:
            # 无网/无凭据/STALE 一律告警、不堵（裁定）
            print('SYNC verdict=UNKNOWN detail=fetch_failed rc=%s:%s'
                  % (frc, (ferr or 'no-credential')[:80]))
            return 0

    # 比 A/B（领先/落后）。取不到远端记 UNKNOWN，不折叠成一致。
    rc_b, out_b, err_b = git(a.repo, 'rev-list', '--count',
                             'HEAD..%s/%s' % (a.remote, a.branch))
    if rc_b != 0:
        print('SYNC verdict=UNKNOWN detail=behind_unreadable:%s' % err_b[:80])
        return 0
    behind = out_b
    if behind.isdigit() and int(behind) > 0:
        print('SYNC verdict=STALE detail=behind=%s（告警：令龄可能高估；不堵开工）'
              % behind)
        return 0
    print('SYNC verdict=FRESH detail=behind=%s' % behind)
    return 0


if __name__ == '__main__':
    sys.exit(main())
