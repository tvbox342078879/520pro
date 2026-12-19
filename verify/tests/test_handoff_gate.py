#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P1-1~P1-4（NOTICE-125-P1-RETURN §4）复验：⑨/⑨b 指纹门控的四条路径 + 结果行三格。

审计复验方式（该单 §4）：
  ① 本机 test_handoff → 结果行必须含 SKIP 格（不许吞成只剩 ✓/✗）
  ② handoff host 改成不存在值 → ⑨/⑨b 转 SKIP（不红不绿）
  ③ 清空 handoff env/host → ⑨/⑨b 转 UNKNOWN，rc=1
  ④ 手写数字改错 + 同机指纹 → ⑨ 转红（开门控不等于拆闸）
  另 P1-3：同机指纹但 snap 超 24h → SKIP 降级 FAIL。

用子进程跑 test_handoff.py，HANDOFF_PATH 指向临时样本；本机 host/env 读 machine_context()。
"""
import datetime
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
TH = os.path.join(HERE, 'test_handoff.py')
G = os.path.join(REPO, 'verify', 'gen_handoff_triplet.py')
spec = importlib.util.spec_from_file_location('gen_triplet', G)
gt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gt)

fails = []
# NOTICE-125-PASS §2.1：② 跨机场景不得依赖真源快照年龄——否则审计机快照超 24h
# 时，② 构造的 snap 也被 ②b 超时规则接管，判成「降级 FAIL」而自红（定时炸弹）。
# 修法：env/host 仍取真机（供同机判定），snap 固定用「当前时间」构造新鲜值，
# 与真源 .git/verify_summary.json 的 ts/mtime 解耦。②b 另显式造 48h 前 snap。
FRESH_SNAP = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
CTX = gt.machine_context()  # 本机真指纹（env/host 用；snap 被 FRESH_SNAP 覆盖）
CTX = dict(CTX, snap=FRESH_SNAP)


def ck(name, cond, detail=''):
    ok = bool(cond)
    print(('  ✓ ' if ok else '  ✗ ') + name + ('' if ok else '  ← ' + str(detail)))
    if not ok:
        fails.append(name)


def make_handoff(fp_line, truth, snap_path):
    """造一份最小 handoff 样本：只保留 test_handoff 需要的段与三元组。"""
    tri = ('fails=%d/unknowns=%d/verdict=%s env=%s snap=%s host=%s'
           % (truth['fails'], truth['unknowns'], truth['verdict'],
              fp_line.get('env', CTX['env']), fp_line.get('snap', CTX['snap']),
              fp_line.get('host', CTX['host'])))
    body = (
        '# 交接摘要\n\n'
        '> 开工先读本文件；施工令入口 docs/入单/。\n\n'
        '## 1. 当前主线\n\n'
        '**现状**（快照 %s；身份 env_id=%s，据 ENV_ID.json）：VERSION=%s\n'
        '全量机检 **%s**（真值由 gen_handoff_triplet.py 生成）。\n\n'
        '**下一步**：x\n\n**卡点**：x\n\n'
        '## 2. 版本与位置\n\n- 版本：%s\n- 先跑 verify.sh\n\n'
        '## 3. 习惯快照指针\n\n| 习惯 | 真源 |\n|---|---|\n| x | x |\n\n'
        '## 4. 待办账目\n\n'
        '| 级别 | 事项 | owner | next | due |\n|---|---|---|---|---|\n'
        '| P0 | x | 我 | x | 2026-12-31 |\n'
    ) % (datetime.date.today().isoformat(), CTX['env'],
         open(os.path.join(REPO, 'VERSION'), encoding='utf-8').read().strip().splitlines()[0],
         tri,
         open(os.path.join(REPO, 'VERSION'), encoding='utf-8').read().strip().splitlines()[0])
    return body


def run(handoff_path, snap_path):
    env = dict(os.environ)
    env['HANDOFF_PATH'] = handoff_path
    env['VERIFY_SNAPSHOT_PATH'] = snap_path  # 隔离：不碰真源 .git/verify_summary.json
    p = subprocess.run([sys.executable, TH], env=env, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


with tempfile.TemporaryDirectory() as td:
    hp = os.path.join(td, 'handoff.md')
    sp = os.path.join(td, 'verify_summary.json')
    truth = {'fails': 2, 'unknowns': 2, 'verdict': 'FAIL', 'fail_items_len': 2,
             'ts': CTX['snap']}
    json.dump(truth, open(sp, 'w', encoding='utf-8'), ensure_ascii=False)

    # ① 同机 + 指纹一致 + 数字对上 → 全绿，结果行含 SKIP 格（0 SKIP）
    open(hp, 'w', encoding='utf-8').write(make_handoff({}, truth, sp))
    rc, out = run(hp, sp)
    ck('① 同机一致→绿且结果行含 SKIP 格', rc == 0 and '/ 0 SKIP' in out,
       'rc=%s 红项=%s' % (rc, [l for l in out.splitlines() if '✗' in l]))

    # ② host 改成不存在 → SKIP（不红不绿，rc=0，结果行 SKIP=2）
    open(hp, 'w', encoding='utf-8').write(make_handoff({'host': 'no-such-host-xyz'}, truth, sp))
    rc, out = run(hp, sp)
    red_lines = [l for l in out.splitlines() if l.startswith('  ✗ ')]
    ck('② 跨机 host→SKIP(rc=0,2 SKIP)',
       rc == 0 and '/ 2 SKIP' in out and '跨机快照' in out and not red_lines,
       'rc=%s 红项=%s' % (rc, red_lines))

    # ②b snap 超 24h + 跨机 → SKIP 降级 FAIL
    old = (datetime.datetime.now(datetime.timezone.utc)
           - datetime.timedelta(hours=48)).isoformat(timespec='seconds')
    open(hp, 'w', encoding='utf-8').write(
        make_handoff({'host': 'no-such-host-xyz', 'snap': old}, truth, sp))
    rc, out = run(hp, sp)
    ck('②b snap超24h→SKIP降级FAIL', rc == 1 and '降级 FAIL' in out and '已过期' in out,
       'rc=%s match=%s' % (rc, '降级 FAIL' in out))

    # ③ 清空 env/host → UNKNOWN，rc=1
    open(hp, 'w', encoding='utf-8').write(make_handoff({'env': '', 'host': ''}, truth, sp))
    rc, out = run(hp, sp)
    ck('③ 无指纹→UNKNOWN(rc=1)', rc == 1 and 'UNKNOWN' in out and '无 env/host 指纹' in out,
       'rc=%s tail=%s' % (rc, out.strip().splitlines()[-2:]))

    # ④ 同机 + 手写数字改错 → ⑨ 转红（门控非拆闸）
    wrong = dict(truth); wrong['fails'] = 0; wrong['unknowns'] = 0; wrong['verdict'] = 'PASS'
    open(hp, 'w', encoding='utf-8').write(make_handoff({}, wrong, sp))
    rc, out = run(hp, sp)
    ck('④ 同机改数字→红(rc=1)', rc == 1 and '机检实数不符' in out,
       'rc=%s match=%s' % (rc, '机检实数不符' in out))

print('结果：%s' % ('全部通过' if not fails else '%d 项失败：%s' % (len(fails), ','.join(fails))))
sys.exit(0 if not fails else 1)
