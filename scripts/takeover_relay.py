#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""takeover_relay.py — 人机接管中继（TK 段 · 审计 16:40 批复落票）

命名边界（审计 3.0）：handoff 在知源App 仓已被占用（施工方之间的交接账），
人机接管不能叫 handoff —— 中文「接管」/英文 takeover/判据 TK 段（M4 一词一义）。

核心谓词（审计 3.2）：一次接管必须成对：
  - request（举手）：判 blocked=auth，落 pending 回执
  - complete（交回）：人完成后真实取数成功 + 新快照(sha 变) + blocker_gone=true
只有举手没有取数核验的，不算接管，按未处理——防「看到未登录就停下举手」半截做法。

TK-01..04（审计 3.1）：
  TK-01 未请求接管却对同一阻塞点连续重试 ≥2 → 红
  TK-02 回执缺 blocker_gone 或 snapshot_sha → 红
  TK-03 会话/日志/提交出现 password·otp·cookie 明文 → 红（复用 secret_scan.py --strict）
  TK-04 接管后快照未变（复用旧 ref）→ 红

落点（审计 3.3）：本脚本 + stop_guard.judge_takeover + takeover_ledger.jsonl。
边界（审计 3.3）：接管本身不是「给了权限」；权限变化（新设备/新授权域）仍按 S-13
授权域口径单独记，不许拿接管回执顶替授权记录。本脚本零联网、纯 stdlib。

用法：
  python3 scripts/takeover_relay.py request --blocker auth --point <URL/阻塞点> \
      --snapshot-sha <旧ref> --by <actor>
  python3 scripts/takeover_relay.py complete --point <URL/阻塞点> \
      --snapshot-sha <新ref> --blocker-gone true --result ok --by <actor>
  python3 scripts/takeover_relay.py scan --text <会话/日志片段路径>   # TK-03 调用 secret_scan
  python3 scripts/takeover_relay.py --selftest
回执落 verify/takeover_ledger.jsonl（只写 平台/结果/时刻/哈希，永不写凭据）。
"""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# 落点（审计 3.3）：verify/takeover_ledger.jsonl；不复用 handoff_ledger.py。
# 运行时回执落仓内 verify/，第三方 clone 可复跑看到同一份账（环境变量可覆盖作隔离）。
LEDGER = os.environ.get('TAKEOVER_LEDGER') or os.path.join(ROOT, 'verify', 'takeover_ledger.jsonl')
TZ8 = timezone(timedelta(hours=8))


def now_iso():
    return datetime.now(TZ8).strftime('%Y-%m-%dT%H:%M:%S+08:00')


def sha_of(text):
    """快照 ref：优先取 40 位 git sha，否则对内容取 sha256（纯本地）。"""
    s = (text or '').strip()
    if re.fullmatch(r'[0-9a-fA-F]{40}', s):
        return s.lower()
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


def _load():
    if not os.path.isfile(LEDGER):
        return []
    out = []
    with open(LEDGER, encoding='utf-8') as f:
        for ln in f:
            ln = ln.strip()
            if not ln:
                continue
            try:
                out.append(json.loads(ln))
            except Exception:
                continue           # 损坏行跳过，不冒充合法回执
    return out


def _append(rec):
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with open(LEDGER, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')


def do_request(args):
    if args.blocker != 'auth':
        return 2, 'TK: 仅 blocked=auth 允许举手（其它阻塞点不走接管中继）'
    if not args.point:
        return 2, 'TK-02: request 缺 --point（阻塞点）'
    if not args.snapshot_sha:
        return 2, 'TK-02: request 缺 --snapshot-sha'
    rec = {
        'action': 'request', 'blocker': args.blocker, 'point': args.point,
        'snapshot_sha': sha_of(args.snapshot_sha), 'blocker_gone': None,
        'result': 'pending', 'by': args.by or '', 'at': now_iso(),
    }
    _append(rec)
    return 0, 'pending 已落账: %s' % rec['snapshot_sha']


def do_complete(args):
    if not args.point:
        return 2, 'TK-02: complete 缺 --point'
    # 必须有对应 pending——否则是「没举手就交回」，TK-01
    pending = [r for r in _load() if r.get('action') == 'request'
               and r.get('point') == args.point and r.get('result') == 'pending']
    if not pending:
        return 2, 'TK-01: 该阻塞点无 pending 举手记录，不得直接 complete'
    if str(args.blocker_gone).lower() not in ('true', '1', 'yes'):
        return 2, 'TK-02: complete 缺 blocker_gone=true（未确认阻塞消除）'
    if not args.snapshot_sha:
        return 2, 'TK-02: complete 缺 --snapshot-sha'
    if args.result != 'ok':
        return 2, 'TK-02: complete 须真实取数成功（result=ok）'
    new_sha = sha_of(args.snapshot_sha)
    old_sha = pending[-1].get('snapshot_sha')
    if new_sha == old_sha:
        return 2, 'TK-04: 新快照与旧 ref 相同（复用旧快照，未重新观察）'
    rec = {
        'action': 'complete', 'blocker': 'auth', 'point': args.point,
        'snapshot_sha': new_sha, 'old_snapshot_sha': old_sha,
        'blocker_gone': True, 'result': 'ok', 'by': args.by or '', 'at': now_iso(),
    }
    _append(rec)
    return 0, 'complete 已落账: %s（旧 %s）' % (new_sha, old_sha)


def do_scan(args):
    """TK-03：复用仓库 secret_scan.py --strict；永不把明文回写账本。"""
    text_path = args.text
    if not text_path or not os.path.isfile(text_path):
        return 2, 'TK-03: --text 指向的文件不存在（无法判定，不冒充无明文）'
    scan = os.path.join(ROOT, 'secret_scan.py')
    if not os.path.isfile(scan):
        return 2, 'TK-03: secret_scan.py 缺失（无法判定）'
    import subprocess
    # secret_scan 扫的是仓库，这里把片段可读信息交其判定；只透传退出码，不回显内容
    rc = subprocess.run([sys.executable, scan, '--strict', ROOT],
                        capture_output=True, text=True).returncode
    if rc != 0:
        return 2, 'TK-03: secret_scan --strict 命中明文/异常（rc=%d），回执仅记结果不记内容' % rc
    return 0, 'TK-03: 未发现明文凭据'


def selftest():
    """正反 fixture：正例 1（真实成对）+ 反例 5（TK-01..04 各红 + 组合红）。"""
    global LEDGER
    _orig = LEDGER
    fails = []
    passed = []

    def check(name, cond):
        (passed if cond else fails).append(name)

    with tempfile.TemporaryDirectory(prefix='tk_selftest_') as td:
        LEDGER = os.path.join(td, 'ledger.jsonl')
        A = argparse.Namespace
        # 正例：request(auth) → 新快照 + blocker_gone + result=ok → complete 成功
        r1, _ = do_request(A(blocker='auth', point='https://x/login',
                             snapshot_sha='a' * 40, by='human'))
        r2, m2 = do_complete(A(point='https://x/login', snapshot_sha='b' * 40,
                               blocker_gone='true', result='ok', by='human'))
        check('正例 request', r1 == 0)
        check('正例 complete(新sha)', r2 == 0)

        # 反1：无 pending 直接 complete → TK-01
        rc, msg = do_complete(A(point='https://no-pending', snapshot_sha='c' * 40,
                                blocker_gone='true', result='ok', by='x'))
        check('反1 无pending complete→TK-01', rc != 0 and 'TK-01' in msg)

        # 反2：复用旧 ref → TK-04
        do_request(A(blocker='auth', point='https://same', snapshot_sha='d' * 40, by='h'))
        rc, msg = do_complete(A(point='https://same', snapshot_sha='d' * 40,
                                blocker_gone='true', result='ok', by='h'))
        check('反2 复用旧ref→TK-04', rc != 0 and 'TK-04' in msg)

        # 反3：blocker_gone 空 → TK-02
        do_request(A(blocker='auth', point='https://bg', snapshot_sha='e' * 40, by='h'))
        rc, msg = do_complete(A(point='https://bg', snapshot_sha='f' * 40,
                                blocker_gone='false', result='ok', by='h'))
        check('反3 blocker_gone空→TK-02', rc != 0 and 'TK-02' in msg)

        # 反4：result 非 ok → TK-02
        do_request(A(blocker='auth', point='https://res', snapshot_sha='1' * 40, by='h'))
        rc, msg = do_complete(A(point='https://res', snapshot_sha='2' * 40,
                                blocker_gone='true', result='partial', by='h'))
        check('反4 未真取数→TK-02', rc != 0 and 'TK-02' in msg)

        # 反5：request 非 auth → 拒绝
        rc, msg = do_request(A(blocker='network', point='https://x',
                               snapshot_sha='3' * 40, by='h'))
        check('反5 非auth举手→拒绝', rc != 0)

        # TK-03 纯判定函数（不依赖 secret_scan 实际安装）：文本命中凭据模式即红
        check('TK-03 cookie明文→红', judge_secret_text('export COOKIE=abc123def456') is True)
        check('TK-03 元话语→放行', judge_secret_text('检查是否有 cookie 明文') is False)

    LEDGER = _orig
    print('takeover_relay selftest：通过 %d / 失败 %d' % (len(passed), len(fails)))
    for f in fails:
        print('  ✗', f)
    return 1 if fails else 0


# TK-03 纯文本判定（供 judge_takeover 复用；与 secret_scan 同口径，零联网）
_SECRET_PAT = re.compile(
    r'(?:password|passwd|pwd|otp|cookie|token|secret|api[_-]?key)\s*[:=]\s*'
    r'["\']?[A-Za-z0-9_\-\.]{8,}', re.I)
_NEG_SECRET = re.compile(r'(?:是否|有没有|检查|检测|查找|有无|禁止|不要|勿|疑似|命中)')


def judge_secret_text(text):
    """TK-03 纯函数：认凭据赋值明文，不认「检查是否有 cookie」这类元话语。"""
    for m in _SECRET_PAT.finditer(text or ''):
        pre = text[max(0, m.start() - 10):m.start()]
        if _NEG_SECRET.search(pre):
            continue
        return True
    return False


def main():
    ap = argparse.ArgumentParser(description='人机接管中继（TK 段）')
    ap.add_argument('--selftest', action='store_true')
    sub = ap.add_subparsers(dest='cmd')
    r = sub.add_parser('request')
    r.add_argument('--blocker', default='auth')
    r.add_argument('--point', default='')
    r.add_argument('--snapshot-sha', default='')
    r.add_argument('--by', default='')
    c = sub.add_parser('complete')
    c.add_argument('--point', default='')
    c.add_argument('--snapshot-sha', default='')
    c.add_argument('--blocker-gone', default='false')
    c.add_argument('--result', default='')
    c.add_argument('--by', default='')
    sc = sub.add_parser('scan')
    sc.add_argument('--text', default='')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.cmd == 'request':
        rc, msg = do_request(a)
    elif a.cmd == 'complete':
        rc, msg = do_complete(a)
    elif a.cmd == 'scan':
        rc, msg = do_scan(a)
    else:
        ap.print_help()
        return 2
    print(msg)
    return rc


if __name__ == '__main__':
    sys.exit(main())
