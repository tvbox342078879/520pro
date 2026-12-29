#!/usr/bin/env python3
# 令道 intake 闸：扫 docs/入单/INSTR-*.md 的 ts，对照 docs/交付/ 是否有对应回执。
# 根因背景：B-520-002（拉令停 064）——令到了 docs/入单 但 N 小时没动，
# 现有 judge_all 只量"仓和远端同步"，不量"令到了没有动"，故静默躺平不报红。
# 输出一行：INTAKE verdict=PASS|BLOCK|UNKNOWN stale=<n> max_age_h=<n> detail=...
# rc：0 PASS（无超期令）/ 2 BLOCK（有令超期未响应）/ 3 UNKNOWN（目录不可读或 ts 无法解析）
import os
import re
import sys
import argparse
from datetime import datetime, timezone, timedelta

CST = timezone(timedelta(hours=8))


def parse_ts(text):
    m = re.search(r'^ts:\s*(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2})?(?:[+-]\d{2}:?\d{2}|Z)?)',
                  text, re.M)
    if not m:
        m = re.search(r'^ts:\s*(\d{4}-\d{2}-\d{2})\s*$', text, re.M)
    if not m:
        return None
    s = m.group(1).replace(' ', 'T')
    if re.search(r'[+-]\d{2}:?\d{2}$', s):
        s = re.sub(r'([+-]\d{2})(\d{2})$', r'\1:\2', s)
    if s.endswith('Z'):
        s = s[:-1] + '+00:00'
    try:
        d = datetime.fromisoformat(s)
        return d if d.tzinfo else d.replace(tzinfo=CST)
    except ValueError:
        return None


def instr_id(path, text):
    m = re.search(r'^instr_id:\s*(\S+)', text, re.M)
    return m.group(1) if m else os.path.splitext(os.path.basename(path))[0]


def deliver_ids(delivery_dir):
    ids = set()
    if not os.path.isdir(delivery_dir):
        return ids, False
    for fn in os.listdir(delivery_dir):
        if not fn.endswith('.md'):
            continue
        try:
            t = open(os.path.join(delivery_dir, fn), encoding='utf-8', errors='replace').read()
        except OSError:
            continue
        for m in re.finditer(r'\b(INSTR-[0-9A-Za-z-]+|B-520-\d+|RCA-520-[\d-]+)', t):
            ids.add(m.group(1))
    return ids, True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', required=True)
    ap.add_argument('--inbox', default=None, help='覆盖入单目录（正反例用）')
    ap.add_argument('--delivery', default=None, help='覆盖交付目录（正反例用）')
    ap.add_argument('--hours', type=float, default=24.0, help='超过该小时数未响应即 BLOCK')
    ap.add_argument('--now', default=None, help='覆盖当前时间 ISO（正反例用）')
    a = ap.parse_args()

    inbox = a.inbox or os.path.join(a.repo, 'docs', '入单')
    delivery = a.delivery or os.path.join(a.repo, 'docs', '交付')
    if not os.path.isdir(inbox):
        print(f'INTAKE verdict=UNKNOWN detail=inbox_missing={inbox}')
        return 3
    now = datetime.fromisoformat(a.now).replace(tzinfo=CST) if a.now else datetime.now(CST)
    delivered, dok = deliver_ids(delivery)
    if not dok:
        print('INTAKE verdict=UNKNOWN detail=delivery_missing')
        return 3

    stale, unknown, detail = [], [], []
    for fn in sorted(os.listdir(inbox)):
        if not re.match(r'^INSTR-.*\.md$', fn):
            continue
        path = os.path.join(inbox, fn)
        try:
            text = open(path, encoding='utf-8', errors='replace').read()
        except OSError:
            unknown.append(fn)
            continue
        ts = parse_ts(text)
        if ts is None:
            unknown.append(fn)
            continue
        iid = instr_id(path, text)
        age_h = (now - ts).total_seconds() / 3600.0
        answered = bool(iid in delivered or fn[:-3] in delivered)
        if answered:
            detail.append(f'{iid}:answered')
        elif age_h > a.hours:
            stale.append(f'{iid}:{age_h:.1f}h')
            detail.append(f'{iid}:STALE:{age_h:.1f}h')
        else:
            detail.append(f'{iid}:pending:{age_h:.1f}h')

    # BLOCK 优先于 UNKNOWN（B-02 三态不折叠，取更严的一档）：
    # 只要有一条令超期未响应就必须拦住开工；同一批里 ts 解析不了的令作为 unknown= 附注
    # 一并报出，但不许拿它们把整批判成 UNKNOWN 而放行超期令（2026-12-12 实测：
    # docs/入单 有 4 条旧格式令 ts 不可解析，导致新造的超期令被掩盖、入口闸不拦）。
    if stale:
        _u = (' unknown=' + ','.join(unknown)) if unknown else ''
        print(f'INTAKE verdict=BLOCK stale={len(stale)} max_age_h={a.hours} detail='
              + '|'.join(detail) + _u)
        return 2
    if unknown:
        print('INTAKE verdict=UNKNOWN detail=ts_unparsable=' + ','.join(unknown))
        return 3
    print(f'INTAKE verdict=PASS stale=0 max_age_h={a.hours} detail=' + ('|'.join(detail) if detail else 'no_instr'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
