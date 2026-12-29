#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rollback_drill.py — B-21 演练（总册 3.1④）

只碰 /tmp，不碰工作区：
  git archive wip/<ticket> | tar -x -C /tmp/drill-<ticket>
  导出树逐文件算 git blob sha1，与 ls-tree 的 blob sha 比对
  演练前后 git status --porcelain 必须完全一致
>60s 或任一失败 → FAIL；结果写回票 rollback_drill 字段（gate_rollback 读它）。

用法: python3 verify/rollback_drill.py <ticket_id>
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime

HOME = os.path.expanduser('~')
TICKET = sys.argv[1] if len(sys.argv) > 1 else ''
T = os.path.join(HOME, '.codebuddy', 'tickets', TICKET + '.json')


def run(cmd, cwd=None, timeout=60):
    p = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


def main():
    if not TICKET or not os.path.isfile(T):
        print(json.dumps({'verdict': 'BLOCK', 'reason': '无票 ' + TICKET}, ensure_ascii=False))
        return 2
    d = json.load(open(T, encoding='utf-8'))
    P = d.get('project_path', '')
    ref = (d.get('rollback') or {}).get('ref', '')
    if not ref or not os.path.isdir(P):
        print(json.dumps({'verdict': 'BLOCK', 'reason': '票缺 rollback.ref 或 project_path 不存在'}, ensure_ascii=False))
        return 2
    t0 = time.time()
    _, sb, _ = run('git status --porcelain', cwd=P)
    drill = '/tmp/drill-' + TICKET
    if os.path.isdir(drill):
        shutil.rmtree(drill)
    os.makedirs(drill)
    try:
        c, _, e = run('git -C %s archive %s | tar -x -C %s' % (P, ref, drill), timeout=60)
    except subprocess.TimeoutExpired:
        c, e = 124, 'timeout>60s'
    if c != 0:
        res = {'pass': False, 'verdict': 'FAIL', 'reason': 'archive 失败: ' + e.strip()[:200]}
        _save(d, res)
        print(json.dumps(res, ensure_ascii=False))
        return 1
    # -c core.quotepath=false：中文路径默认被 git 转成 \345\205\250 八进制串，
    # 与 tar 解出的真实 UTF-8 文件名比对会全判 missing（首版 820 文件假缺失）。
    lc, ls, _ = run('git -c core.quotepath=false -C %s ls-tree -r %s' % (P, ref))
    blobs = {}
    for line in (ls or '').splitlines():
        meta, _, path = line.partition('\t')
        parts = meta.split()
        if len(parts) >= 3 and parts[1] == 'blob':
            blobs[path] = parts[2]
    mismatch = []
    for path, sha in blobs.items():
        fp = os.path.join(drill, path)
        if not os.path.isfile(fp):
            mismatch.append(path + ':missing')
            continue
        raw = open(fp, 'rb').read()
        calc = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        if calc != sha:
            mismatch.append(path + ':sha')
    _, sa, _ = run('git status --porcelain', cwd=P)
    dt = time.time() - t0
    ok = (not mismatch) and sb == sa and dt <= 60
    res = {'pass': bool(ok), 'verdict': 'PASS' if ok else 'FAIL',
           'files_checked': len(blobs), 'mismatch': mismatch[:10],
           'status_before': sb, 'status_after': sa, 'seconds': round(dt, 2),
           'method': 'git archive -> /tmp, blob sha1 vs ls-tree, git status 前后一致',
           'ts': datetime.now().astimezone().isoformat(timespec='seconds')}
    _save(d, res)
    print(json.dumps(res, ensure_ascii=False))
    return 0 if ok else 1


def _save(d, res):
    d['rollback_drill'] = res
    tmp = T + '.tmp'
    json.dump(d, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, T)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as ex:
        print(json.dumps({'verdict': 'UNKNOWN', 'reason': '演练自身异常: %s' % ex}, ensure_ascii=False))
        sys.exit(1)  # fail-closed
