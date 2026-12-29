#!/usr/bin/env python3
"""规则副本形态机检（RULECLOSE-B · 防复发，只判形态不比 sha 相等）

为什么只判形态：三道假绿闸（boot_snapshot.sh / pack_boot.sh / check_boot_fresh.sh）
全是副本互比，两本一起旧也全绿。本脚本**只判「全文 / 指针 / 无 / 空壳」**与指针指向，
不判内容新旧；内容新鲜度由 pull_rules.sh 与 STALE_REF/STALE_RULES 负责，职责不混。

用法：
    python3 verify/rules_copy_check.py --repo /path/to/zy-app [--repo /path/to/other]
    python3 verify/rules_copy_check.py --repo /path/to/520pro   # 真源仓 → SKIP

退出码：0=PASS（全 OK 或 SKIP 真源仓）｜ 5=FAIL（有红）｜ 2=CANNOT（扫描根不存在）
不挂交付落地闸：这是全仓治理扫描，不是单仓交付判据。
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TRUTH_REPO = os.path.dirname(HERE)
SOURCE = os.path.join(TRUTH_REPO, 'protocol', 'RULES-SOURCE.json')
POINTER_MARKS = ('正文不在这里', '真源在', '本页为指针页', '真源：`')


def load_source():
    if not os.path.isfile(SOURCE):
        print('RULES_COPY_CHECK=CANNOT 缺真源登记表 %s' % SOURCE)
        sys.exit(2)
    with open(SOURCE, encoding='utf-8') as f:
        return json.load(f)


def scan_repo(repo, src, stats):
    root = os.path.realpath(repo)
    if not os.path.isdir(root):
        print('RULES_COPY_CHECK=CANNOT 扫描根不存在 %s' % repo)
        return 2
    if root == os.path.realpath(TRUTH_REPO):
        print('RULES_COPY_CHECK=SKIP 真源仓 %s（本仓即规则真源，不扫自己）' % repo)
        return 0
    truth_repo = src['truth_repo']
    limit = int(src.get('pointer_max_bytes', 4000))
    names = {os.path.basename(e['path']): e for e in src['files']}
    hits = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != '.git']
        for fn in filenames:
            if fn in names:
                hits.append(os.path.join(dirpath, fn))
    for p in sorted(hits):
        rel = os.path.relpath(p, root)
        data = open(p, 'rb').read()
        size = len(data)
        sha = hashlib.sha256(data).hexdigest()[:12]
        entry = names[os.path.basename(p)]
        status = None
        if size == 0:
            status = 'EMPTY_SHELL'
            stats['shell'] += 1
        else:
            text = data.decode('utf-8', 'replace')
            is_pointer = size <= limit and any(m in text for m in POINTER_MARKS)
            if not is_pointer:
                status = 'FULL_COPY_LEAK'
                stats['leak'] += 1
            elif truth_repo not in text or entry['path'] not in text:
                status = 'POINTER_WRONG_TARGET'
                stats['wrong'] += 1
            else:
                status = 'OK'
                stats['ok'] += 1
        stats['total'] += 1
        print('RULES_COPY %s %s %s bytes=%d sha256=%s' % (status, os.path.basename(root), rel, size, sha))
    return 0


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument('--repo', action='append', default=[], help='待扫仓路径（可重复）')
    a = ap.parse_args()
    src = load_source()
    stats = dict(total=0, ok=0, leak=0, shell=0, wrong=0)
    for repo in a.repo:
        rc = scan_repo(repo, src, stats)
        if rc == 2:
            return 2
    if not a.repo:
        print('RULES_COPY_CHECK=CANNOT 未指定 --repo，须显式给扫描根（不默认当 PASS）')
        return 2
    verdict = 'FAIL' if (stats['leak'] or stats['wrong']) else 'PASS'
    print('RULES_COPY_CHECK=%s total=%d ok=%d leak=%d shell=%d wrong=%d'
          % (verdict, stats['total'], stats['ok'], stats['leak'], stats['shell'], stats['wrong']))
    return 5 if verdict == 'FAIL' else 0


if __name__ == '__main__':
    sys.exit(main())
