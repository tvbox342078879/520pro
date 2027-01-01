#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""回传口一致性检查（INSTR-520-20270101-HANDOVER-AUDIT HB-3 / HB-5）。

判据：主仓 origin/main 的 `docs/交付/DLV-*.md` 与 hub 回传口
`outbox/<proj>/` 的同名交付单必须逐字节一致（sha256 相等）。
范围与机制史（INSTR-520-20270101-HBAUDIT-EVID E-1 写实口径）：
  · 2026-12-17 建口（outbox/520 首笔 f352593「新开 520→审计 回传口」，当日即有回执回传）；
  · 12-17~12-24 走回执制（RCPT/RPT），12-28 起走交付单全文制（DLV）；
  · `--since` 缺省 20261228 = 全文制起点（不是建口日期）；
  · 界内主仓单（>= since）：必须回传且逐字相同，缺一/差一即 BLOCKED；
  · 界外分两档明账，均不参与 rc：
      1) 回执制时期（12-17~12-24）只在主仓的 DLV：逐份列名；
      2) 建口前（12-16 及更早）的历史单：只报份数，不回溯。

用法：
    python3 verify/outbox_delivery_check.py [--repo <520pro>] [--hub <hub仓>]
        [--main-ref origin/main] [--outbox-ref origin/outbox/520] [--proj 520]
    python3 verify/outbox_delivery_check.py --selftest

退出码：0=一致（PASS）/ 1=有缺件或内容不同（BLOCKED）/ 2=无法判定（UNKNOWN）
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

DATE_RE = re.compile(r'^DLV-(\d+)-(\d{8})')

SINCE_DEFAULT = '20261228'       # 交付单全文制起点（12-17 建口，12-17~12-24 为回执制）
RECEIPT_START = '20261217'       # 回传口建立日
RECEIPT_END = '20261224'         # 回执制末日（次日 12-28 起全文制）


def _git(repo, *args, binary=False):
    p = subprocess.run(['git', '-C', repo, '-c', 'core.quotepath=false'] + list(args),
                       capture_output=True)
    if binary:
        return p.returncode, p.stdout
    return p.returncode, p.stdout.decode('utf-8', 'replace').strip()


def ls_files(repo, ref, path):
    rc, out = _git(repo, 'ls-tree', '-r', '--name-only', ref, '--', path)
    if rc != 0:
        return None
    return [x for x in out.splitlines() if x]


def show_blob(repo, ref, path):
    rc, data = _git(repo, 'show', '%s:%s' % (ref, path), binary=True)
    if rc != 0:
        return None
    return data


def sha256(data):
    import hashlib
    return hashlib.sha256(data).hexdigest()


def collect(main_repo, hub, main_ref, outbox_ref, proj, since='20261228'):
    """采集两侧 DLV 集合与内容。返回 None 表示不可判定（附原因）。"""
    main_paths = ls_files(main_repo, main_ref, 'docs/交付')
    if main_paths is None:
        return None, '无法读取主仓 %s 的 docs/交付（ref 不存在或对象不可读）' % main_ref
    out_paths = ls_files(hub, outbox_ref, 'outbox/%s' % proj)
    if out_paths is None:
        return None, '无法读取回传口 %s 的 outbox/%s（分支不存在或对象不可读）' % (outbox_ref, proj)

    main_dlv = {}
    for p in main_paths:
        base = p.split('/')[-1]
        m = DATE_RE.match(base)
        if m and base.startswith('DLV-%s-' % proj):
            main_dlv[base] = p
    out_dlv = {}
    for p in out_paths:
        base = p.split('/')[-1]
        m = DATE_RE.match(base)
        if m and base.startswith('DLV-%s-' % proj):
            out_dlv[base] = p
    cutoff = since

    scoped, historical = {}, []
    for base, p in main_dlv.items():
        d = DATE_RE.match(base).group(2)
        if d >= cutoff:
            scoped[base] = p
        else:
            historical.append(base)

    same, diff, only_main = [], [], []
    for base in sorted(set(scoped) | set(out_dlv)):
        if base in scoped and base in out_dlv:
            a = show_blob(main_repo, main_ref, scoped[base])
            b = show_blob(hub, outbox_ref, out_dlv[base])
            if a is None or b is None:
                return None, '取不到 %s 内容（主仓或回传口对象缺失）' % base
            if a == b:
                same.append({'file': base, 'main_sha256': sha256(a), 'out_sha256': sha256(b)})
            else:
                diff.append({'file': base, 'main_sha256': sha256(a), 'out_sha256': sha256(b),
                             'main_bytes': len(a), 'out_bytes': len(b)})
        elif base in scoped:
            only_main.append(base)
        else:
            diff.append({'file': base, 'main_sha256': '-', 'out_sha256': '-',
                         'main_bytes': 0, 'out_bytes': 0, 'note': '只在回传口有'})

    # 界外明账分档：12-17~12-24 回执制时期只在主仓的逐份列名；更早建口前只计份数。
    receipt_only = sorted(f for f in historical
                          if RECEIPT_START <= DATE_RE.match(f).group(2) <= RECEIPT_END
                          and f not in out_dlv)
    pre_open = sorted(f for f in historical if f not in receipt_only)
    return {
        'cutoff': cutoff, 'scoped_total': len(scoped), 'same': same,
        'diff': diff, 'only_main': sorted(only_main),
        'historical': sorted(historical),
        'receipt_only': receipt_only, 'pre_open': pre_open,
    }, None


def evaluate(main_repo, hub, main_ref, outbox_ref, proj, since='20261228'):
    res, err = collect(main_repo, hub, main_ref, outbox_ref, proj, since)
    if res is None:
        return 2, {'error': err}
    bad = len(res['diff']) + len(res['only_main'])
    return (0 if bad == 0 else 1), res


def report(rc, res):
    if rc == 2:
        print('OUTBOX_CHECK UNKNOWN %s' % res.get('error', ''))
        return
    print('OUTBOX_CHECK 范围: 回传口最早日期 %s 起（主仓界内 %d 份）' % (res['cutoff'], res['scoped_total']))
    for row in res['same']:
        print('SAME  %s  %s' % (row['main_sha256'][:12], row['file']))
    for row in res['diff']:
        tag = row.get('note', 'DIFF')
        print('DIFF  %s  main=%s(%dB) out=%s(%dB)  [%s]' % (
            row['file'], row['main_sha256'][:12], row['main_bytes'],
            row['out_sha256'][:12], row['out_bytes'], tag))
    for f in res['only_main']:
        print('ONLY_MAIN  %s' % f)
    receipt_only = res.get('receipt_only', [])
    pre_open = res.get('pre_open', [])
    print('回执制时期（12-17~12-24）只在主仓的 %d 份（列名，不参与 rc）：' % len(receipt_only))
    for f in receipt_only:
        print('  RECEIPT_ERA_ONLY  %s' % f)
    print('统计: SAME=%d DIFF=%d ONLY_MAIN=%d 回执制时期只在主仓=%d（列名不参与rc） 建口前历史单=%d（不计红）' % (
        len(res['same']), len(res['diff']), len(res['only_main']),
        len(receipt_only), len(pre_open)))
    if rc == 0:
        print('OUTBOX_CHECK PASS 一致 0 条异常')
    else:
        print('OUTBOX_CHECK BLOCKED 不一致 %d 条（DIFF=%d + ONLY_MAIN=%d）' % (
            len(res['diff']) + len(res['only_main']), len(res['diff']), len(res['only_main'])))


# ---------- selftest ----------

def _run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError('cmd failed: %s\n%s' % (cmd, p.stderr))
    return p.stdout


def _init_repo(path):
    os.makedirs(path, exist_ok=True)
    _run('git init -q && git config user.email t@t && git config user.name t', path)


def _commit(path, msg='c'):
    _run('git add -A && git commit -q -m "%s"' % msg, path)


def selftest():
    tmp = tempfile.mkdtemp(prefix='outbox_selftest_')
    cases = []

    def check(cid, got_rc, exp_rc, res, exp_file=None):
        ok = got_rc == exp_rc
        if ok and exp_file is not None:
            names = [r['file'] for r in res.get('diff', [])] + res.get('only_main', [])
            ok = exp_file in names
        cases.append((cid, ok, 'rc=%s exp=%s' % (got_rc, exp_rc)))
        return ok

    try:
        main = os.path.join(tmp, 'main')
        hub = os.path.join(tmp, 'hub')
        _init_repo(main)
        os.makedirs(os.path.join(main, 'docs/交付'))
        os.makedirs(os.path.join(main, 'outbox/520'), exist_ok=True)
        a_txt = 'A v1\n'
        b_txt = 'B v1\n'
        open(os.path.join(main, 'docs/交付/DLV-520-20261228-A.md'), 'w').write(a_txt)
        open(os.path.join(main, 'docs/交付/DLV-520-20261229-B.md'), 'w').write(b_txt)
        open(os.path.join(main, 'docs/交付/DLV-520-20261101-OLD.md'), 'w').write('old\n')
        open(os.path.join(main, 'docs/交付/DLV-520-20261220-R.md'), 'w').write('receipt era\n')
        _commit(main, 'init main')
        _run('git branch -M main', main)

        _init_repo(hub)
        os.makedirs(os.path.join(hub, 'outbox/520'))
        open(os.path.join(hub, 'outbox/520/DLV-520-20261228-A.md'), 'w').write(a_txt)
        open(os.path.join(hub, 'outbox/520/DLV-520-20261229-B.md'), 'w').write(b_txt)
        _commit(hub, 'init outbox')
        _run('git branch -M outbox/520 && git update-ref refs/remotes/origin/outbox/520 HEAD', hub)

        # F1 正例：一致 → rc=0，界外历史单不计红
        rc, res = evaluate(main, hub, 'main', 'origin/outbox/520', '520')
        check('F1 正例一致', rc, 0, res)
        cases.append(('F1 建口前历史单计数', res.get('pre_open') == ['DLV-520-20261101-OLD.md'], str(res.get('pre_open'))))
        cases.append(('F1b 回执制时期单列名', res.get('receipt_only') == ['DLV-520-20261220-R.md'], str(res.get('receipt_only'))))
        import io
        import contextlib
        _buf = io.StringIO()
        with contextlib.redirect_stdout(_buf):
            report(rc, res)
        _rep = _buf.getvalue()
        cases.append(('F1c 报告单列区块', '回执制时期（12-17~12-24）只在主仓的 1 份（列名，不参与 rc）' in _rep
                      and 'RECEIPT_ERA_ONLY  DLV-520-20261220-R.md' in _rep,
                      'report 含区块与列名'))

        # F2 反例：回传口旧版 → rc=1 且指名该文件
        open(os.path.join(hub, 'outbox/520/DLV-520-20261229-B.md'), 'w').write('B v0 old\n')
        _commit(hub, 'old version')
        _run('git update-ref refs/remotes/origin/outbox/520 HEAD', hub)
        rc, res = evaluate(main, hub, 'main', 'origin/outbox/520', '520')
        check('F2 反例旧版', rc, 1, res, 'DLV-520-20261229-B.md')

        # F3 反例：回传口缺件 → rc=1 列 ONLY_MAIN
        os.remove(os.path.join(hub, 'outbox/520/DLV-520-20261228-A.md'))
        _commit(hub, 'drop A')
        _run('git update-ref refs/remotes/origin/outbox/520 HEAD', hub)
        rc, res = evaluate(main, hub, 'main', 'origin/outbox/520', '520')
        check('F3 反例缺件', rc, 1, res, 'DLV-520-20261228-A.md')

        # F4 反例：回传口多出主仓没有的单 → rc=1
        open(os.path.join(hub, 'outbox/520/DLV-520-20261230-C.md'), 'w').write('C\n')
        _commit(hub, 'add C')
        _run('git update-ref refs/remotes/origin/outbox/520 HEAD', hub)
        rc, res = evaluate(main, hub, 'main', 'origin/outbox/520', '520')
        check('F4 反例多件', rc, 1, res, 'DLV-520-20261230-C.md')

        # F5 无法判定：回传口 ref 不存在 → rc=2
        rc, res = evaluate(main, hub, 'main', 'origin/outbox/nope', '520')
        check('F5 分支不存在', rc, 2, res)

        # F6 无法判定：主仓 ref 不存在 → rc=2
        rc, res = evaluate(main, hub, 'nosuchref', 'origin/outbox/520', '520')
        check('F6 主仓 ref 不存在', rc, 2, res)

        ok = sum(1 for _, k, _ in cases if k)
        for cid, k, info in cases:
            print('  %s %s (%s)' % ('ok' if k else 'FAIL', cid, info))
        print('OUTBOX_CHECK_SELFTEST %s (%d/%d)' % ('PASS' if ok == len(cases) else 'FAIL', ok, len(cases)))
        return 0 if ok == len(cases) else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    argv = sys.argv[1:]
    if '--selftest' in argv:
        return selftest()
    repo, hub = '.', '/workspace/delivery-hub'
    main_ref, outbox_ref, proj, since = 'origin/main', 'origin/outbox/520', '520', SINCE_DEFAULT
    for flag, name in (('--repo', 'repo'), ('--hub', 'hub'), ('--main-ref', 'main_ref'),
                       ('--outbox-ref', 'outbox_ref'), ('--proj', 'proj'), ('--since', 'since')):
        if flag in argv:
            v = argv[argv.index(flag) + 1] if argv.index(flag) + 1 < len(argv) else None
            if name == 'repo':
                repo = v or '.'
            elif name == 'hub':
                hub = v or hub
            else:
                globals()  # noqa
                if name == 'main_ref':
                    main_ref = v
                elif name == 'outbox_ref':
                    outbox_ref = v
                elif name == 'since':
                    since = v
                else:
                    proj = v
    repo, hub = os.path.abspath(repo), os.path.abspath(hub)
    if not os.path.isdir(os.path.join(hub, '.git')):
        print('OUTBOX_CHECK UNKNOWN 回传口仓不可读：%s' % hub)
        return 2
    rc, res = evaluate(repo, hub, main_ref, outbox_ref, proj, since)
    report(rc, res)
    return rc


if __name__ == '__main__':
    sys.exit(main())
