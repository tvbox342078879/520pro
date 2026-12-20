#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CI-006 / NOTICE-520-20261220-127-C1-RETURN B 路复验：新生成的单自动带 repo。

B 路判据（审计 §5.2/§6）：我侧无独立模板，repo 由生成器注入——
  ② python3 verify/gen_handoff_triplet.py            → 单头自带 repo:
  ③ python3 verify/repo_field_check.py <新生成的单>  → PASS rc=0
  ④ git show --name-only <整改提交> | grep gen_handoff → 真改了生成器
  ⑤ grep -c '4 模板' handoff == 0                       → 假账撤净

本测试覆盖 ②③ + 「来源可信」（映射改则 repo 变，非硬编码）+ 125 三元组模式回归。
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
G = os.path.join(REPO, 'verify', 'gen_handoff_triplet.py')
CHECK = os.path.join(REPO, 'verify', 'repo_field_check.py')
spec = importlib.util.spec_from_file_location('gen_triplet', G)
gt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gt)

fails = []


def ck(name, cond, detail=''):
    ok = bool(cond)
    print(('  ✓ ' if ok else '  ✗ ') + name + ('' if ok else '  ← ' + str(detail)))
    if not ok:
        fails.append(name)


def run_gen(*args, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    return subprocess.run([sys.executable, G] + list(args),
                          capture_output=True, text=True, env=e)


# ① 无参数默认出单：单头带 repo: 与 commit:，值正确、非 unknown。
r = run_gen()
ck('① 默认出单 rc=0', r.returncode == 0, 'rc=%s err=%s' % (r.returncode, r.stderr))
fm_repo = re.search(r'^repo:\s*(\S+)', r.stdout, re.M)
fm_commit = re.search(r'^commit:\s*(\S+)', r.stdout, re.M)
ck('① 单头带 repo 且为五键值', bool(fm_repo) and fm_repo.group(1) in ['520', 'hub', 'iAn', 'AppV2', 'ai520'],
   'repo=%s' % (fm_repo.group(1) if fm_repo else None))
ck('① commit 为当前 HEAD 全 sha', bool(fm_commit) and fm_commit.group(1) == gt.head_sha(),
   'commit=%s head=%s' % (fm_commit.group(1) if fm_commit else None, gt.head_sha()))

# ② 来源可信：repo 由 ENV_ID→repo_map 映射得出，非硬编码——
#    临时改 ENV_ID.repo 指向 hub，infer_repo 应返回 hub；还原后回 520。
with tempfile.TemporaryDirectory() as td:
    fake_env = os.path.join(td, 'ENV_ID.json')
    json.dump({'repo': 'tvbox342078879/delivery-hub', 'env_id': 'x'}, open(fake_env, 'w'))
    real = gt.ENV_ID
    gt.ENV_ID = fake_env
    try:
        ck('② 映射改→repo 随变（非硬编码 520）', gt.infer_repo() == 'hub', 'infer=%s' % gt.infer_repo())
    finally:
        gt.ENV_ID = real
    ck('② 还原→repo=520', gt.infer_repo() == '520', 'infer=%s' % gt.infer_repo())

# ③ 新生成的单过 repo_field_check → PASS rc=0（审计复验③）。
with tempfile.TemporaryDirectory() as td:
    out = os.path.join(td, 'NEW-DOC.md')
    r2 = run_gen('--type', 'DLV', '--out', out)
    ck('③ 出单到文件 rc=0', r2.returncode == 0, 'rc=%s err=%s' % (r2.returncode, r2.stderr))
    ck('③ 文件含 repo 行', os.path.isfile(out) and 'repo: 520' in open(out, encoding='utf-8').read())
    # 仓库自解析：sha 就在 520pro HEAD，声明 520 应对得上。
    env = dict(os.environ)
    env['ZHIYUAN_REPO_520'] = REPO
    chk = subprocess.run([sys.executable, CHECK, out], capture_output=True, text=True, env=env)
    ck('③ repo_field_check 新单 PASS rc=0', chk.returncode == 0,
       'rc=%s out=%s' % (chk.returncode, (chk.stdout + chk.stderr).strip()))

# ④ 125 三元组模式回归：--triplet-only 仍输出纯三元组，不被出单骨架污染。
r3 = run_gen('--triplet-only')
ck('④ 三元组模式仍为纯三元组', r3.returncode == 0 and re.match(
    r'^fails=\d+/unknowns=\d+/verdict=(PASS|COND-PASS|FAIL)', r3.stdout.strip()),
    'out=%r' % r3.stdout.strip())

# ⑤ 三态：映射不到写 unknown，不编造（B-02）。
with tempfile.TemporaryDirectory() as td:
    fake_env = os.path.join(td, 'ENV_ID.json')
    json.dump({'repo': 'zzz-unknown-org/none', 'env_id': 'x'}, open(fake_env, 'w'))
    real = gt.ENV_ID
    gt.ENV_ID = fake_env
    try:
        ck('⑤ 映射不到→unknown 不编造', gt.infer_repo() == 'unknown', 'infer=%s' % gt.infer_repo())
    finally:
        gt.ENV_ID = real

print('结果：%s' % ('全部通过' if not fails else '%d 项失败：%s' % (len(fails), ','.join(fails))))
sys.exit(0 if not fails else 1)
