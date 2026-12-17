#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""INSTR-125 C4：handoff 三元组由机检真值**生成**，不再手写。

背景：handoff §1 的 `fails=X/unknowns=Y/verdict=Z` 靠手写 → 过期就让交接摘要撒谎
（125 §0/§C4）。verify.sh --summary-json 已把机检真值落到 .git/verify_summary.json，
test_handoff ⑨/⑨b 负责比对。本脚本补上「生成后贴入」这一环：读同一份机检真值，
输出唯一规范三元组行，复制进 handoff 即用，数字不再靠人算。

口径与 test_handoff ⑨ / verify.sh:_verdict_of 同源：
  verdict = FAIL(fails>0) / COND-PASS(unknowns>0) / PASS(全绿)
三态（B-02）：快照缺失或损坏 → 报 UNKNOWN 且不编造数字，退出码 1。

用法：
  python3 verify/gen_handoff_triplet.py                    # 读 .git/verify_summary.json
  python3 verify/gen_handoff_triplet.py --from path.json    # 指定真值文件（测试/复核）
"""
import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_SNAP = os.path.join(REPO, '.git', 'verify_summary.json')


def verdict_of(fails, unknowns):
    """与 verify.sh:_verdict_of 三段分级单一口径。"""
    if fails > 0:
        return 'FAIL'
    if unknowns > 0:
        return 'COND-PASS'
    return 'PASS'


def render(truth):
    """从机检真值 dict 生成规范三元组 + 自洽校验。返回 (line, err)。"""
    try:
        f = int(truth['fails'])
        u = int(truth['unknowns'])
        v = str(truth['verdict'])
    except (KeyError, TypeError, ValueError) as e:
        return None, '字段缺失/损坏：%s' % e
    expect = verdict_of(f, u)
    if v != expect:
        return None, 'verdict 不自洽：写 %s / 应 %s（fails=%d/unknowns=%d）' % (v, expect, f, u)
    return 'fails=%d/unknowns=%d/verdict=%s' % (f, u, v), None


def load(path):
    """三态：文件缺失→UNKNOWN；JSON 损坏→UNKNOWN；可读→dict。"""
    if not os.path.isfile(path):
        return None, '机检真值快照不存在：%s（先跑 verify.sh --summary-json）' % path
    try:
        return json.load(open(path, encoding='utf-8')), None
    except Exception as e:
        return None, '机检真值快照损坏（%s）：%s' % (type(e).__name__, e)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='src', default=DEFAULT_SNAP,
                    help='机检真值文件，默认 .git/verify_summary.json')
    args = ap.parse_args(argv)
    truth, err = load(args.src)
    if err:
        print('UNKNOWN：' + err, file=sys.stderr)
        return 1
    line, err = render(truth)
    if err:
        print('UNKNOWN：' + err, file=sys.stderr)
        return 1
    print(line)
    return 0


if __name__ == '__main__':
    sys.exit(main())
