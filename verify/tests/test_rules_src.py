#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rules_audit 选源留痕 正反 fixture（T1-A / v1.71）

正例：RULES_SRC 指向仓内正文 → RESOLVED(tag=env:RULES_SRC)，无 SHADOWED，rc=0
反例：
  ① 外部副本被选中 → SHADOWED 必须打出来（这是本次事故的解药）
  ② RULES_SRC 指向不存在的路径 → REJECT ABSENT
  ③ 候选文件过小 → REJECT TOO_SMALL
  ④ 候选是指针页 → REJECT POINTER_PAGE_REJECT
  ⑤ 全落空 → RULES_SRC_EMPTY
  ⑥ quiet 模式下台账缺条 → 条号仍必须打印（原实现被 if not quiet 吞掉）
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC_AUDIT = os.path.join(ROOT, 'protocol', 'bin', 'rules_audit.py')

FILLER = ('本段为 fixture 填充内容，用于把正文撑过 MIN_BODY_BYTES 门槛。' * 90)
BODY = f"""# 交付纪律 v1（fixture）

rules_version: v1.71

## D-01 收单

{ FILLER }

## D-02 交付

{ FILLER }

## D-03 落地

{ FILLER }
"""

POINTER = """# 交付纪律（指针页）

正文不在这里。

本机只保留指针，判据全文见真源仓库 protocol/DELIVERY-RULES.md。

""" + FILLER + """

D-01 D-02 D-03
"""

ok = 0
total = 0


def make_repo(with_body=True, with_pointer=False, body=BODY, registry_ids=('D-01', 'D-02', 'D-03')):
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, 'protocol', 'bin'))
    os.makedirs(os.path.join(tmp, '_home'))
    shutil.copy(SRC_AUDIT, os.path.join(tmp, 'protocol', 'bin', 'rules_audit.py'))
    if with_body:
        content = POINTER if with_pointer else body
        open(os.path.join(tmp, 'protocol', 'DELIVERY-RULES.md'), 'w', encoding='utf-8').write(content)
    reg = {'schema': 'rules-registry/v1',
           'rules': {rid: {'state': 'active', 'detect': '-'} for rid in registry_ids}}
    open(os.path.join(tmp, 'protocol', 'RULES-REGISTRY.json'), 'w', encoding='utf-8').write(
        json.dumps(reg, ensure_ascii=False, indent=2))
    return tmp


def run(repo, rules_src=None, use_env=True):
    env = os.environ.copy()
    env['HOME'] = os.path.join(repo, '_home')          # 隔离 ~/work/rules-priv 候选
    env.pop('RULES_SRC', None)
    if rules_src is not None:
        env['RULES_SRC'] = rules_src
    p = subprocess.run([sys.executable, os.path.join(repo, 'protocol', 'bin', 'rules_audit.py'), '--consistency'],
                       capture_output=True, text=True, env=env, cwd=repo)
    return p.returncode, p.stdout + p.stderr


def case(name, rc, out, want_rc, must=(), must_not=()):
    global ok, total
    total += 1
    good = rc == want_rc and all(m in out for m in must) and not any(m in out for m in must_not)
    print(f'[{"ok" if good else "fail"}] {name}: rc={rc} want={want_rc}')
    if not good:
        print('    out:', out.strip().replace('\n', ' | ')[:400])
    ok += good


# 1 正例：指向仓内正文
r = make_repo()
rc, out = run(r, rules_src=os.path.join(r, 'protocol', 'DELIVERY-RULES.md'))
case('正例 RULES_SRC=仓内正文', rc, out, 0,
     must=('RULES_SRC_RESOLVED tag=env:RULES_SRC',), must_not=('RULES_SRC_SHADOWED',))

# 2 正例：无 RULES_SRC 时回落到仓内（HOME 已隔离，private 必 ABSENT）
rc, out = run(r, rules_src=None)
case('正例 回落仓内 tag=repo', rc, out, 0,
     must=('RULES_SRC_RESOLVED tag=repo', 'REJECT tag=private reason=ABSENT'), must_not=('SHADOWED',))

# 3 反例：外部副本被选中 → SHADOWED 必须打
ext = tempfile.mkdtemp()
extf = os.path.join(ext, 'DELIVERY-RULES.md')
open(extf, 'w', encoding='utf-8').write(BODY)
rc, out = run(r, rules_src=extf)
case('反例 外部副本 → SHADOWED', rc, out, 0,
     must=('RULES_SRC_RESOLVED tag=env:RULES_SRC', 'RULES_SRC_SHADOWED'), )

# 4 反例：RULES_SRC 不存在 → ABSENT
rc, out = run(r, rules_src=os.path.join(ext, 'nope.md'))
case('反例 RULES_SRC 不存在 → ABSENT', rc, out, 0,
     must=('REJECT tag=env:RULES_SRC reason=ABSENT', 'RULES_SRC_RESOLVED tag=repo'))

# 5 反例：过小 → TOO_SMALL
small = os.path.join(ext, 'small.md')
open(small, 'w', encoding='utf-8').write('rules_version: v1.71\nD-01\n')
rc, out = run(r, rules_src=small)
case('反例 过小 → TOO_SMALL', rc, out, 0,
     must=('reason=TOO_SMALL', 'RULES_SRC_RESOLVED tag=repo'))

# 6 反例：指针页 → POINTER_PAGE_REJECT
ptr = os.path.join(ext, 'ptr.md')
open(ptr, 'w', encoding='utf-8').write(POINTER)
rc, out = run(r, rules_src=ptr)
case('反例 指针页 → POINTER_PAGE_REJECT', rc, out, 0,
     must=('reason=POINTER_PAGE_REJECT', 'RULES_SRC_RESOLVED tag=repo'))

# 7 反例：全落空 → RULES_SRC_EMPTY
r2 = make_repo(with_body=False)
# 仓内正文改成指针页，让全部候选都不合格
open(os.path.join(r2, 'protocol', 'DELIVERY-RULES.md'), 'w', encoding='utf-8').write(POINTER)
rc, out = run(r2, rules_src=small)
case('反例 全落空 → RULES_SRC_EMPTY', rc, out, 0,
     must=('RULES_SRC_EMPTY',))

# 8 反例：quiet 模式下台账缺条，条号仍须打印
r3 = make_repo(registry_ids=('D-01', 'D-02'))   # 台账少 D-03
rc, out = run(r3, rules_src=os.path.join(r3, 'protocol', 'DELIVERY-RULES.md'))
case('反例 quiet 下仍点名缺条', rc, out, 5,
     must=('REGISTRY_MISMATCH', '正文有、台账无：D-03'))

print(f'\n{ok}/{total} passed')
sys.exit(0 if ok == total else 1)
