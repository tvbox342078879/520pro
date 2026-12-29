#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""hook_ledger.py —— 钩子自证账本查询入口（C 步）。

回答一个问题：**钩子装了，到底拦没拦过？** 不靠模型自报，读 hook_heartbeat
落的真账。三个视图：
  --summary   每钩拦了几次 / 调用几次 / 零计数的钩子（装了但从没拦过）
  --coverage  已注册钩子 vs 有账钩子 → 找出「装了但无计数器」的缺口
  --check     数据自洽三态（CONSISTENT / UNVERIFIABLE / MISMATCH，仅 MISMATCH rc≠0）

诚实边界（B-02 三态）：账本只证「钩子自报拦过 N 次」，**不证拦得对**；
「拦得对不对」仍靠各钩判据 + verify/tests。把「拦过」说成「拦对」是折叠，
禁止。账本里没有任何记录 ≠ 没拦过，可能是没装/没接/路径错——coverage 区分。

用法：
  python3 verify/hook_ledger.py --summary
  python3 verify/hook_ledger.py --coverage
  python3 verify/hook_ledger.py --check
  python3 verify/hook_ledger.py --probe
"""
import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'hooks'))
import hook_heartbeat as hb


def _registered_scripts(root=REPO):
    """从 install.sh 的钩子复制清单提取「已装机脚本名」——复用 gate_scan 的同源事实。"""
    try:
        text = open(os.path.join(root, 'install.sh'), encoding='utf-8', errors='ignore').read()
    except OSError:
        return []
    import re
    # install.sh 里 cp "$ROOT/hooks/X.py" "$HOME/.codebuddy/hooks/X.py"
    scripts = set(re.findall(r'cp\s+"\$ROOT/hooks/([\w]+\.py)"', text))
    # hook_heartbeat.py 是账本库（被各钩 import），不是拦截钩，不参与"装了但拦没拦过"的覆盖判定
    scripts.discard('hook_heartbeat.py')
    return sorted(scripts)


def summary(state=None):
    hooks = hb.snapshot()
    rows = []
    for name in sorted(hooks):
        v = hooks[name]
        rows.append({
            'hook': name,
            'calls': int(v.get('calls', 0)),
            'blocked': int(v.get('blocked', 0)),
            'missed': int(v.get('missed', 0)),
            'sessions': len(v.get('sessions') or {}),
            'last_ts': v.get('last_ts', ''),
        })
    return {'rows': rows, 'total_blocked': sum(r['blocked'] for r in rows),
            'total_calls': sum(r['calls'] for r in rows)}


def coverage():
    reg = _registered_scripts()
    hooked = set(hb.snapshot().keys())
    with_ledger = sorted(r for r in reg if r in hooked)
    never_hit = sorted(r for r in with_ledger
                       if int((hb.snapshot().get(r) or {}).get('blocked', 0)) == 0)
    no_counter = sorted(r for r in reg if r not in hooked)
    return {'registered': reg, 'with_ledger': with_ledger,
            'never_hit': never_hit, 'no_counter': no_counter}


def check():
    """数据自洽三态校验（INSTR-060）。

    sessions 是全局计数的子集：beat() 无 sid 时只加全局、不加明细
    （hook_heartbeat.py:94-101），故「全局>汇总」合法=部分不可核，
    「汇总>全局」不可能=真不一致。三态：
      CONSISTENT   完全可核且一致
      UNVERIFIABLE 含无 sid 账（全局>汇总），显式可数但不算失败
      MISMATCH     硬错误 / 汇总>全局 —— 唯一 rc≠0 的来源
    返回 dict（不再返回裸列表）；rc 语义见 main()。
    """
    rows = []
    for name, v in sorted(hb.snapshot().items()):
        calls = int(v.get('calls', 0))
        blocked = int(v.get('blocked', 0))
        missed = int(v.get('missed', 0))
        # 硬错误优先判为 MISMATCH（不可因无 sid 降级）
        if calls < 0 or blocked < 0 or missed < 0:
            rows.append({'hook': name, 'state': 'MISMATCH',
                         'reason': '负计数 calls=%d blocked=%d missed=%d' % (calls, blocked, missed),
                         'call_gap': 0, 'blocked_gap': 0})
            continue
        if blocked > calls:
            rows.append({'hook': name, 'state': 'MISMATCH',
                         'reason': 'blocked(%d)>calls(%d)' % (blocked, calls),
                         'call_gap': 0, 'blocked_gap': 0})
            continue
        sess = v.get('sessions') or {}
        if sess:
            sb = sum(int(s.get('blocked', 0)) for s in sess.values())
            sc = sum(int(s.get('calls', 0)) for s in sess.values())
            cb, cc = blocked - sb, calls - sc   # 全局 - 汇总
            if cb < 0 or cc < 0:
                # 汇总超出全局：sessions 是全局子集，不可能 → 真不一致
                rows.append({'hook': name, 'state': 'MISMATCH',
                             'reason': 'sessions汇总超出全局(calls差%d blocked差%d)' % (cc, cb),
                             'call_gap': cc, 'blocked_gap': cb})
            elif cb > 0 or cc > 0:
                # 全局 > 汇总：无 sid 记账，部分不可核，不算失败
                rows.append({'hook': name, 'state': 'UNVERIFIABLE',
                             'reason': '无sid记账(全局>汇总) calls差=%d blocked差=%d' % (cc, cb),
                             'call_gap': cc, 'blocked_gap': cb})
            else:
                rows.append({'hook': name, 'state': 'CONSISTENT',
                             'reason': '', 'call_gap': 0, 'blocked_gap': 0})
        else:
            # 无会话明细：有全局计数则整条不可核（无 sid 账单列），全 0 则一致
            if calls > 0 or blocked > 0:
                rows.append({'hook': name, 'state': 'UNVERIFIABLE',
                             'reason': '无sid账单列(全局 calls=%d blocked=%d)' % (calls, blocked),
                             'call_gap': calls, 'blocked_gap': blocked})
            else:
                rows.append({'hook': name, 'state': 'CONSISTENT',
                             'reason': '', 'call_gap': 0, 'blocked_gap': 0})
    counts = {s: sum(1 for r in rows if r['state'] == s)
              for s in ('CONSISTENT', 'UNVERIFIABLE', 'MISMATCH')}
    mismatches = [r['hook'] for r in rows if r['state'] == 'MISMATCH']
    unverifiable = [r['hook'] for r in rows if r['state'] == 'UNVERIFIABLE']
    verdict = ('MISMATCH' if counts['MISMATCH'] else
               'UNVERIFIABLE' if counts['UNVERIFIABLE'] else 'CONSISTENT')
    return {'verdict': verdict, 'counts': counts, 'rows': rows,
            'mismatches': mismatches, 'unverifiable': unverifiable,
            'unverifiable_count': len(unverifiable)}


def probe():
    s = summary()
    c = coverage()
    k = check()
    print(json.dumps({
        'probe': True,
        'via': 'hook_heartbeat.json',
        'hit': s['total_blocked'],
        'hooks_with_ledger': len(c['with_ledger']),
        'registered': len(c['registered']),
        'no_counter': c['no_counter'],
        'check_verdict': k['verdict'],
        'mismatches': k['mismatches'],
        'unverifiable': k['unverifiable'],
        'unverifiable_count': k['unverifiable_count'],
    }, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser(description='钩子自证账本查询')
    ap.add_argument('--summary', action='store_true')
    ap.add_argument('--coverage', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--probe', action='store_true')
    a = ap.parse_args()
    if a.summary:
        print(json.dumps(summary(), ensure_ascii=False, indent=2))
    elif a.coverage:
        print(json.dumps(coverage(), ensure_ascii=False, indent=2))
    elif a.check:
        k = check()
        out = {'verdict': k['verdict'], 'counts': k['counts'],
               'mismatches': k['mismatches'],
               'unverifiable_count': k['unverifiable_count'],
               'unverifiable': k['unverifiable'], 'rows': k['rows']}
        print(json.dumps(out, ensure_ascii=False))
        # 只有真不一致(MISMATCH)才 rc≠0；全 CONSISTENT 或仅 UNVERIFIABLE 一律 rc=0
        sys.exit(1 if k['verdict'] == 'MISMATCH' else 0)
    elif a.probe:
        probe()
    else:
        ap.print_help()
    return 0


if __name__ == '__main__':
    sys.exit(main())
