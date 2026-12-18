#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""INSTR-125 C4 + NOTICE-125-RETURN P1：handoff 三元组由机检真值**生成**，且带环境指纹。

背景：handoff §1 的 `fails=X/unknowns=Y/verdict=Z` 靠手写 → 过期就让交接摘要撒谎
（125 §0/§C4）。verify.sh --summary-json 已把机检真值落到 .git/verify_summary.json，
test_handoff ⑨/⑨b 负责比对。本脚本补上「生成后贴入」这一环：读同一份机检真值，
输出唯一规范三元组行，复制进 handoff 即用，数字不再靠人算。

125 返工 P1（NOTICE-125-RETURN §3）：三元组换机即撒谎——审计机与本机的红项集合
零交集。修法：三元组后附 env=<ENV_ID>/snap=<快照ts>/host=<机器标识> 三个环境指纹，
并声明「本值为本机真值，跨机不可比（CI-023），换机须重跑 verify.sh --summary-json」。
指纹**由生成器自动附加**，不让人手补（否则又会手写撒谎）。三态（B-02）：任一指纹
取不到写 unknown，不编造。

口径与 test_handoff ⑨ / verify.sh:_verdict_of 同源：
  verdict = FAIL(fails>0) / COND-PASS(unknowns>0) / PASS(全绿)
三态（B-02）：快照缺失或损坏 → 报 UNKNOWN 且不编造数字，退出码 1。

用法：
  python3 verify/gen_handoff_triplet.py                    # 读 .git/verify_summary.json
  python3 verify/gen_handoff_triplet.py --from path.json    # 指定真值文件（测试/复核）
"""
import argparse
import datetime
import json
import os
import socket
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_SNAP = os.path.join(REPO, '.git', 'verify_summary.json')
ENV_ID = os.path.join(REPO, 'ENV_ID.json')


def verdict_of(fails, unknowns):
    """与 verify.sh:_verdict_of 三段分级单一口径。"""
    if fails > 0:
        return 'FAIL'
    if unknowns > 0:
        return 'COND-PASS'
    return 'PASS'


def machine_context(snap_path=DEFAULT_SNAP):
    """P1：从本机取三个环境指纹；取不到写 unknown（B-02 不编造）。"""
    env = 'unknown'
    try:
        env = str(json.load(open(ENV_ID, encoding='utf-8')).get('env_id') or 'unknown')
    except Exception:
        pass
    snap = 'unknown'
    try:
        raw = json.load(open(snap_path, encoding='utf-8'))
        snap = str(raw.get('ts') or '')
        if not snap:
            dt = datetime.datetime.fromtimestamp(os.path.getmtime(snap_path)).astimezone()
            snap = dt.isoformat(timespec='seconds')
    except Exception:
        pass
    host = 'unknown'
    try:
        host = socket.gethostname() or 'unknown'
    except Exception:
        pass
    return {'env': env, 'snap': snap, 'host': host}


def render(truth, context=None):
    """从机检真值 dict 生成规范三元组 + 环境指纹 + 自洽校验。返回 (line, err)。

    context=None 时只输出纯三元组（向后兼容既有 ①–⑤ 用例）；
    传入 machine_context() 或显式 dict 时附加 env/snap/host 三字段。
    """
    try:
        f = int(truth['fails'])
        u = int(truth['unknowns'])
        v = str(truth['verdict'])
    except (KeyError, TypeError, ValueError) as e:
        return None, '字段缺失/损坏：%s' % e
    expect = verdict_of(f, u)
    if v != expect:
        return None, 'verdict 不自洽：写 %s / 应 %s（fails=%d/unknowns=%d）' % (v, expect, f, u)
    line = 'fails=%d/unknowns=%d/verdict=%s' % (f, u, v)
    if context:
        env = str(context.get('env') or 'unknown')
        snap = str(context.get('snap') or 'unknown')
        host = str(context.get('host') or 'unknown')
        line += ' env=%s snap=%s host=%s' % (env, snap, host)
    return line, None


def load(path):
    """读机检真值快照；缺失/损坏返回 (None, err)，交调用方按 UNKNOWN 处理。"""
    if not os.path.isfile(path):
        return None, '机检真值快照不存在：%s（先跑 verify.sh --summary-json）' % path
    try:
        return json.load(open(path, encoding='utf-8')), None
    except Exception as e:
        return None, '快照损坏：%s' % e


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='src', default=DEFAULT_SNAP,
                    help='指定真值文件（测试/复核）；指纹仍取本机 ENV_ID/快照/hostname')
    ap.add_argument('--no-fingerprint', action='store_true',
                    help='只输出纯三元组（兼容旧调用）；默认带 env/snap/host')
    args = ap.parse_args(argv)
    truth, err = load(args.src)
    if err:
        print('UNKNOWN：' + err, file=sys.stderr)
        return 1
    ctx = None if args.no_fingerprint else machine_context(args.src)
    line, err = render(truth, ctx)
    if err:
        print('UNKNOWN：' + err, file=sys.stderr)
        return 1
    print(line)
    return 0


if __name__ == '__main__':
    sys.exit(main())
