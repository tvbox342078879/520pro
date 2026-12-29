#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""manifest_complete.py · 清单完整性判据（INSTR-093 D3）

为什么有：`MANIFEST.json` 的 `sync_shape` 是稀疏检出的**单一真源**（090-T3 已删手写
fallback）。清单里写了、仓里却取不到 → 新机 bootstrap 缺件，装到一半才炸，且缺件名要靠
人肉比对。本判据逐条 `git cat-file -e <rev>:<path>` 取证，缺一件即 rc=2 并列缺件名；
`install.sh` 在**写盘之前**调用它，缺件早期 FAIL（093 D3「缺件必须在 install 早期就报」）。

三态（B-02）：
  rc=0 清单条目全部可取
  rc=2 有缺件（列名，可机器消费）
  rc=3 无法判定（MANIFEST 不可读/无 sync_shape/不是 git 仓）——不冒充通过，也不冒充缺件

用法:
  python3 verify/manifest_complete.py [--repo R] [--rev HEAD] [--shape both|full|lite] [--json]
"""
import argparse
import json
import os
import subprocess
import sys


def cat_file_ok(repo, rev, path):
    """git cat-file -e <rev>:<path>；目录带尾斜杠时去掉（tree 同名对象）。"""
    p = path.rstrip('/') or path
    try:
        r = subprocess.run(['git', '-C', repo, '-c', 'core.quotepath=false',
                            'cat-file', '-e', f'{rev}:{p}'],
                           capture_output=True, text=True, timeout=20)
        return r.returncode == 0
    except Exception:
        return False


def load_manifest(repo):
    p = os.path.join(repo, 'MANIFEST.json')
    try:
        d = json.load(open(p, encoding='utf-8'))
    except Exception:
        return None, f'MANIFEST.json 不可读（{p}）'
    shape = d.get('sync_shape')
    if not isinstance(shape, dict) or not shape:
        return None, 'MANIFEST.sync_shape 缺失或为空'
    return shape, ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument('--rev', default='HEAD')
    ap.add_argument('--shape', default='both', choices=['both', 'full', 'lite'])
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()

    repo = os.path.abspath(a.repo)
    if not os.path.isdir(os.path.join(repo, '.git')):
        print(f'MANIFEST 判据无法判定：{repo} 不是 git 仓（分发副本无 .git，本判据跳过）')
        return 3
    shape, err = load_manifest(repo)
    if shape is None:
        print(f'MANIFEST 判据无法判定：{err}')
        return 3

    names = ['full', 'lite'] if a.shape == 'both' else [a.shape]
    report, missing_all = {}, []
    for n in names:
        items = shape.get(n) or []
        if not items:
            print(f'MANIFEST 判据无法判定：sync_shape.{n} 为空')
            return 3
        miss = [p for p in items if not cat_file_ok(repo, a.rev, p)]
        report[n] = {'total': len(items), 'missing': miss}
        missing_all.extend(miss)

    if a.json:
        print(json.dumps({'rev': a.rev, 'shapes': report}, ensure_ascii=False))
    else:
        for n in names:
            r = report[n]
            if r['missing']:
                print(f'✗ {n} 缺 {len(r["missing"])}/{r["total"]} 件：' + '、'.join(r['missing']))
            else:
                print(f'✓ {n} {r["total"]}/{r["total"]} 全在（git cat-file -e {a.rev}:<path>）')
    return 2 if missing_all else 0


if __name__ == '__main__':
    sys.exit(main())
