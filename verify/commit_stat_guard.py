#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CI-005 防复发机检：机器写产物（账本）不得与业务改动同批提交。

根因（RCA-520-20261219-CI005）：早版 pre-commit 直接调 sync_channels.sh /
sync_phone_directive.py --repo 在提交路径写文件，把 verify/病号映射表.json 夹带进
fae8adc/6f4092c/ab19167 三个无关提交。099 已把写仓改成只读 --check；本脚本把
「账本不夹带」判据从 hook 内联抽成单一真源，hook ②c 转调本脚本（不在 hook 重写判据）。

判据（fail-closed）：
  白名单文件（机器写产物）与白名单外文件同批 → BLOCK rc=2
  只有白名单文件（单独提交）→ 放行 rc=0
  无白名单文件 → 放行 rc=0
  显式豁免 ALLOW_LEDGER_MIX=1 → 放行（须在提交信息写明原因，留审计痕）

用法：
  python3 verify/commit_stat_guard.py                 # 读 git 暂存清单
  python3 verify/commit_stat_guard.py --files a b     # 指定文件清单（复核）
  python3 verify/commit_stat_guard.py --selftest      # 正反例：红样本必须 BLOCK
"""
import argparse
import os
import subprocess
import sys

LEDGER = ('archive_ledger.json', 'verify/delivery_debt.json', 'verify/病号映射表.json')


def is_ledger(path):
    return path.strip().lstrip('./') in LEDGER


def judge(files):
    """返回 (rc, 账本清单, 同批业务清单)。"""
    led = [f for f in files if is_ledger(f)]
    other = [f for f in files if not is_ledger(f) and f.strip()]
    if led and other and os.environ.get('ALLOW_LEDGER_MIX') != '1':
        return 2, led, other
    return 0, led, other


def staged_files():
    out = subprocess.run(
        ['git', '-c', 'core.quotepath=false', 'diff', '--cached', '--name-only'],
        capture_output=True, text=True).stdout
    return [l for l in out.splitlines() if l.strip()]


def selftest():
    cases = [
        ('红·账本夹带业务→BLOCK', ['verify/病号映射表.json', 'docs/交付/DLV-520-20261218-125.md'], 2),
        ('红·delivery_debt 夹带业务→BLOCK', ['verify/delivery_debt.json', 'verify.sh'], 2),
        ('绿·单独账本→放行', ['verify/病号映射表.json'], 0),
        ('绿·无账本→放行', ['verify.sh', 'docs/handoff_latest.md'], 0),
        ('绿·夹带但显式豁免→放行', ['verify/病号映射表.json', 'verify.sh'], 0),
    ]
    bad = []
    for i, (name, files, want) in enumerate(cases):
        if i == 4:
            os.environ['ALLOW_LEDGER_MIX'] = '1'
        else:
            os.environ.pop('ALLOW_LEDGER_MIX', None)
        rc, _, _ = judge(files)
        ok = rc == want
        print(('  ✓ ' if ok else '  ✗ ') + name + ('  ← rc=%d want=%d' % (rc, want) if not ok else ''))
        if not ok:
            bad.append(name)
    os.environ.pop('ALLOW_LEDGER_MIX', None)
    print('结果：%s' % ('全部通过' if not bad else '%d 项失败：%s' % (len(bad), ','.join(bad))))
    return 0 if not bad else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--files', nargs='*', help='指定文件清单（复核用）')
    ap.add_argument('--selftest', action='store_true')
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    files = args.files if args.files is not None else staged_files()
    rc, led, other = judge(files)
    if rc == 2:
        print('✗ 提交被拒：账本文件与业务改动同批暂存（CI-005 夹带）')
        for f in led:
            print('   账本：' + f)
        for f in other[:5]:
            print('   同批：' + f)
        print('   处置：① 分两笔（先账本、后业务）；② 确需同批，ALLOW_LEDGER_MIX=1 并在提交信息写明原因')
    return rc


if __name__ == '__main__':
    sys.exit(main())
