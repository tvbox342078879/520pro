#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_fetch_timeout.py — 推闸与落点闸网络终验限时判据（防 12-27 卡死复发）。

病15 防御：判据识别范围 = 对象范围。2026-12-27 卡顿根因是 GitHub git-upload-pack
间歇性不回包（23 次采样 8 次卡死），而 push.sh:79/:121 与 landing_gate.py:242
的 fetch 未套 timeout，导致推送已 rc=0 却卡在终验、子进程变孤儿。
本测试对真源三件做正反 fixture 变异，确认限时覆盖每一条真实 fetch 调用：
  F1 合法真源 → 绿；F2 去掉 timeout → 红；F3 去掉 HTTP/1.1 → 红；
  F4 全局推闸与仓内不一致 → 红；F5 landing_gate 去 timeout → 红。
只读写临时字符串，不触碰工作区。
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
PUSH = os.path.join(REPO, 'protocol', 'bin', 'push.sh')
GLOBAL_PUSH = os.path.join(os.path.expanduser('~'), '.codebuddy', 'push.sh')
LANDING = os.path.join(REPO, 'protocol', 'bin', 'landing_gate.py')

PASS, FAIL = [], []


def check(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('  ✓ ' if cond else '  ✗ ') + name + ('' if cond else '  ← ' + str(detail)))


def audit(push_text, landing_text, global_text):
    """返回违规说明列表；空列表 = 全部真实 fetch 均限时且两份推闸一致。"""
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
    if push_text != global_text:
        bad.append('全局 ~/.codebuddy/push.sh 与仓内 protocol/bin/push.sh 字节不一致')
    return bad


def main():
    p = open(PUSH, encoding='utf-8').read()
    l = open(LANDING, encoding='utf-8').read()
    g = open(GLOBAL_PUSH, encoding='utf-8').read() if os.path.isfile(GLOBAL_PUSH) else ''

    check('F1 真源三件全部 fetch 限时且两份推闸一致', audit(p, l, g) == [], audit(p, l, g))
    check('F2 推闸去掉 timeout 必红',
          any('未套 timeout' in x for x in audit(p.replace('timeout 20 git -c http.version=HTTP/1.1 fetch', 'git -c http.version=HTTP/1.1 fetch'), l, g)))
    check('F3 推闸去掉 HTTP/1.1 必红',
          any('未固定 HTTP/1.1' in x for x in audit(p.replace('timeout 20 git -c http.version=HTTP/1.1 fetch', 'timeout 20 git fetch'), l, g)))
    check('F4 全局推闸漂移必红', any('字节不一致' in x for x in audit(p, l, g + '\n# drift')))
    check('F5 落点闸去掉 timeout 必红',
          any('landing_gate.py' in x and '未套 timeout' in x for x in
              audit(p, l.replace("timeout 20 git -c http.version=HTTP/1.1 fetch -q", "git -c http.version=HTTP/1.1 fetch -q"), g)))
    print(f'结果：{len(PASS)} 通过 / {len(FAIL)} 失败')
    return 1 if FAIL else 0


if __name__ == '__main__':
    raise SystemExit(main())
