#!/usr/bin/env python3
"""裸指纹口径机检（RULECLOSE-D · D-3）：扫描书写指纹却未标算法的位置，输出 WARN 明细。

判定：形如 8 位十六进制、上下文（同行 ±80 字符）含「指纹/哈希/sha/hash/blob」，
且未紧邻算法前缀（sha256: / sha1: / full_sha256 / sha256= 等），即报 WARN。
所属算法通过与 RULES-SOURCE.json / RULES.ref.json 的已知指纹前缀碰撞判定，
查不到记 unknown。WARN 不影响退出码（恒 0），只作口径提示，不拦正常流程。

用法：
    python3 verify/bare_fingerprint_check.py [--dir docs/交付 --dir protocol ...]
"""
import argparse
import collections
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DIRS = ('docs/交付', 'protocol', 'HANDOVER.md', 'docs/入单')
HEX8 = re.compile(r'(?<![0-9A-Za-z_])[0-9a-f]{8}(?![0-9A-Za-z])')
CTX = re.compile(r'指纹|哈希|sha|SHA|hash|blob', re.I)
ALGO_PREFIX = re.compile(r'(?:sha256|sha1|full_sha256|full_sha1|pointer_sha256|rules_blob|sha256sum|crc32)\s*[:=]?\s*$', re.I)


def known_algos():
    known = {}
    for rel in ('protocol/RULES-SOURCE.json', 'protocol/RULES.ref.json'):
        p = os.path.join(ROOT, rel)
        if not os.path.isfile(p):
            continue
        d = json.load(open(p, encoding='utf-8'))
        def walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if isinstance(v, str) and re.fullmatch(r'[0-9a-f]{8,64}', v):
                        algo = 'sha256' if ('256' in k.lower() or len(v) == 64) else ('sha1' if ('1' in k.lower() or len(v) == 40) else 'unknown')
                        known.setdefault(v[:8], algo)
                    else:
                        walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(d)
    return known


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument('--dir', action='append', default=[], help='扫描目标（文件或目录，可重复）')
    a = ap.parse_args()
    targets = a.dir or list(DEFAULT_DIRS)
    known = known_algos()
    rows = []
    for t in targets:
        p = t if os.path.isabs(t) else os.path.join(ROOT, t)
        if os.path.isfile(p):
            files = [p]
        elif os.path.isdir(p):
            files = []
            for dp, dns, fns in os.walk(p):
                dns[:] = [d for d in dns if d != '.git']
                files.extend(os.path.join(dp, f) for f in sorted(fns))
        else:
            print('WARN BARE_FINGERPRINT_SCAN_MISS %s' % t)
            continue
        for f in sorted(files):
            if os.path.splitext(f)[1] not in ('.md', '.json', '.txt', '.yml', '.yaml'):
                continue
            try:
                lines = open(f, encoding='utf-8', errors='replace').read().splitlines()
            except OSError:
                continue
            rel = os.path.relpath(f, ROOT)
            for lineno, line in enumerate(lines, 1):
                prev_line = lines[lineno - 2] if lineno >= 2 else ''
                next_line = lines[lineno] if lineno < len(lines) else ''
                for m in HEX8.finditer(line):
                    val = m.group(0)
                    if not re.search('[a-f]', val):
                        continue  # 纯数字日期（如 20261209）不是指纹
                    pre = line[max(0, m.start() - 80):m.start()]
                    post = line[m.end():m.end() + 80]
                    if ALGO_PREFIX.search(pre):
                        continue
                    if not CTX.search(prev_line + pre + val + post + next_line):
                        continue
                    algo = known.get(val, 'unknown')
                    if algo == 'unknown' and re.search(r'commit|HEAD|instr_sha|令头|令文|merge', pre + post, re.I):
                        algo = 'git-sha1?'
                    rows.append((rel, lineno, val, algo, line.strip()[:140]))
    for rel, lineno, val, algo, ctx in rows:
        print('WARN BARE_FINGERPRINT %s:%d %s algo=%s | %s' % (rel, lineno, val, algo, ctx))
    dist = collections.Counter(r[0] for r in rows)
    print('BARE_FINGERPRINT_CHECK total=%d warn=%d files=%d' % (len(rows), len(rows), len(dist)))
    for rel, n in dist.most_common():
        print('  DIST %s %d' % (rel, n))
    return 0


if __name__ == '__main__':
    sys.exit(main())
