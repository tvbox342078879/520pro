#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_fetch_timeout.py — 推闸与落点闸网络终验限时判据（防 12-27 卡死复发）。

病15 防御：判据识别范围 = 对象范围。2026-12-27 卡顿根因是 GitHub git-upload-pack
间歇性不回包（23 次采样 8 次卡死），而 push.sh:79/:121 与 landing_gate.py:242
的 fetch 未套 timeout，导致推送已 rc=0 却卡在终验、子进程变孤儿。
本测试对真源三件做正反 fixture 变异，确认限时覆盖每一条真实 fetch 调用：
  F1a 仓内自洽（不依赖家目录安装态）；F1b 本机安装态一致（SKIP 而非红/绿）；
  F2 去掉 timeout → 红；F3 去掉 HTTP/1.1 → 红；
  F4 升级后再分发告警在位且不阻断；F5 landing_gate 去 timeout → 红。
2026-12-29 DLVANCHOR E2 乙案：拆 F1a/F1b，环境态输出必须显式写「本机安装态」。
只读写临时字符串，不触碰工作区。
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
PUSH = os.path.join(REPO, 'protocol', 'bin', 'push.sh')
GLOBAL_PUSH = os.path.join(os.path.expanduser('~'), '.codebuddy', 'push.sh')
LANDING = os.path.join(REPO, 'protocol', 'bin', 'landing_gate.py')

PASS, FAIL, SKIPPED = [], [], []


def check(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('  ✓ ' if cond else '  ✗ ') + name + ('' if cond else '  ← ' + str(detail)))


def skip(name, detail):
    SKIPPED.append(name)
    print(('  ↷ SKIP ' + name + '  ← ' + str(detail)))


def audit(push_text, landing_text):
    """返回仓内自洽违规列表；空列表 = 全部真实 fetch 均限时且固定 HTTP/1.1。"""
    bad = []
    for i, ln in enumerate(push_text.splitlines(), 1):
        s = ln.strip()
        if s.startswith('#') or not re.search(r'\bfetch\s+(--quiet|-q)\b', s):
            continue
        if 'timeout ' not in s:
            bad.append(f'push.sh:{i} fetch 未套 timeout')
        if 'http.version=HTTP/1.1' not in s:
            bad.append(f'push.sh:{i} fetch 未固定 HTTP/1.1')
    for i, ln in enumerate(landing_text.splitlines(), 1):
        s = ln.strip()
        if s.startswith('#') or not re.search(r'\bfetch\s+-q\b', s):
            continue
        if 'timeout ' not in s:
            bad.append(f'landing_gate.py:{i} fetch 未套 timeout')
        if 'http.version=HTTP/1.1' not in s:
            bad.append(f'landing_gate.py:{i} fetch 未固定 HTTP/1.1')
    return bad


def sha256_file(path):
    import hashlib
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    p = open(PUSH, encoding='utf-8').read()
    l = open(LANDING, encoding='utf-8').read()
    g = open(GLOBAL_PUSH, encoding='utf-8').read() if os.path.isfile(GLOBAL_PUSH) else None

    check('F1a 仓内自洽：真源三件全部 fetch 限时且固定 HTTP/1.1',
          audit(p, l) == [], audit(p, l))
    # F1b：环境态既不算仓缺陷（红），也不冒充仓已对齐（绿），显式标 SKIP
    if g is None:
        skip('F1b 本机安装态：~/.codebuddy/push.sh 未安装',
             '本机安装态=未安装；对齐命令：bash install.sh --sync-push')
    elif sha256_file(GLOBAL_PUSH) == sha256_file(PUSH):
        check('F1b 本机安装态：已对齐（仓内与家目录 sha256 一致）', True,
              'sha256=' + sha256_file(PUSH))
    else:
        skip('F1b 本机安装态：旧版安装态（仓内 sha ≠ 家目录 sha，非仓缺陷）',
             '仓内 sha=' + sha256_file(PUSH)[:12] + ' 家目录 sha=' + sha256_file(GLOBAL_PUSH)[:12]
             + '；修复命令：bash install.sh --sync-push')

    check('F2 推闸去掉 timeout 必红',
          any('未套 timeout' in x for x in audit(p.replace('timeout 20 git -c http.version=HTTP/1.1 fetch', 'git -c http.version=HTTP/1.1 fetch'), l)))
    check('F3 推闸去掉 HTTP/1.1 必红',
          any('未固定 HTTP/1.1' in x for x in audit(p.replace('timeout 20 git -c http.version=HTTP/1.1 fetch', 'timeout 20 git fetch'), l)))
    warn_fn = p.split('push_gate_sync_warn() {', 1)[1].split('push_gate_sync_warn', 2)[0] if 'push_gate_sync_warn() {' in p else ''
    warn_ok = ('push_gate_sync_warn()' in p and 'install.sh --sync-push' in warn_fn
               and 'PUSH_GATE_VERSION=' in p and 'verdict FAIL' not in warn_fn)
    check('F4 升级后再分发告警在位且非阻断（只告警不 verdict FAIL）', warn_ok)
    check('F5 落点闸去掉 timeout 必红',
          any('landing_gate.py' in x and '未套 timeout' in x for x in
              audit(p, l.replace("timeout 20 git -c http.version=HTTP/1.1 fetch -q", "git -c http.version=HTTP/1.1 fetch -q"))))
    print(f'结果：{len(PASS)} 通过 / {len(FAIL)} 失败 / {len(SKIPPED)} SKIP（本机安装态）')
    return 1 if FAIL else 0


if __name__ == '__main__':
    raise SystemExit(main())
