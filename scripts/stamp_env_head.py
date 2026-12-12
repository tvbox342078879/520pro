#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ENV_ID.head 自动写入正门（P0-0d）：把 head 写成当前 git HEAD，禁手工写死。

用法：
  python3 scripts/stamp_env_head.py            # 写 ENV_ID.json.head = git rev-parse HEAD
  python3 scripts/stamp_env_head.py --check    # 只校验 head == HEAD 或 HEAD^（093 D6 口径），不改文件
  python3 scripts/stamp_env_head.py --repo R   # 指定仓

为什么存在：P0-0d 前 ENV_ID.head 靠手工写，长期停在 275049d 而 HEAD 已 d94d18e，
闸C 又只核"可 git 解析"不核 head==tag^{}，故错位无人报红。本脚本由收工流程调用，
写入后配合打 tag 520/v<VERSION> 指向同一 HEAD → VERSION/ENV_ID+head/tag^{} 三者互指。

退出码：0=成功/一致 1=check 不一致 2=无法判定
"""
import argparse
import json
import os
import subprocess
import sys

DEFAULT_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def git_head(repo):
    r = subprocess.run(['git', '-C', repo, 'rev-parse', 'HEAD'], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default=DEFAULT_REPO)
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()

    head = git_head(a.repo)
    if len(head) != 40:
        print(json.dumps({'ok': False, 'error': 'git HEAD 不可读', 'head': head}, ensure_ascii=False))
        return 2
    p = os.path.join(a.repo, 'ENV_ID.json')
    try:
        d = json.load(open(p, encoding='utf-8'))
    except Exception as e:
        print(json.dumps({'ok': False, 'error': 'ENV_ID.json 不可读: %s' % e}, ensure_ascii=False))
        return 2

    old = d.get('head')
    if a.check:
        # 093 D6：与 gate_version_triple 同口径——head 允许落后一拍（HEAD^）。
        # stamp 只能在提交前跑，记的是本提交的父；提交后 head==HEAD^ 属时序必然，不算过期。
        par = subprocess.run(['git', '-C', a.repo, 'rev-parse', 'HEAD^'],
                             capture_output=True, text=True).stdout.strip()
        ok = (old == head) or (len(par) == 40 and old == par)
        print(json.dumps({'ok': ok, 'head': head, 'HEAD^': par[:12], 'ENV_ID.head': old,
                          'rule': 'head==HEAD 或 HEAD^（093 D6 统一口径）'}, ensure_ascii=False))
        return 0 if ok else 1

    d['head'] = head
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
        f.write('\n')
    os.replace(tmp, p)
    print(json.dumps({'ok': True, 'from': old, 'to': head, 'file': 'ENV_ID.json'}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
