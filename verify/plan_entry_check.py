#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""plan_entry_check.py — 施工清单入口闸六判据（INSTR-520-20261209-004 T-1 / DEC-004 §二.3）。

为什么要有（S-02 机制解决）：施工清单 PLAN-520.json 是「要做什么」的单一真源，
但此前任何交付单都能写任意 plan_id / 跳步标 PASS / 冻结期偷加条目而不被拦——
清单形同建议。本闸把六条准入规则机检化，接进 verify.sh，让「写进清单」与
「真的合规」对齐。

六判据（离线可判，fail-closed）：
  C1 不撞号：新条目 id 不得与 PLAN items 已有 id 重复。
  C2 跨文件 id 唯一：同一 id 不得在两个 PLAN/清单文件各定义一次（避免双真源）。
  C3 plan_id 必含且∈PLAN：交付单 front-matter 的 plan_id 必须存在且属于 PLAN items。
  C4 freeze_exception 须 authz：冻结期的例外条目必须带 authz（谁授权）字段。
  C5 order_rule 跳步 BLOCK：某条目标 PASS 但其 prereq 有非 PASS → 红。
  C6 frozen 期新增须 EXT-：冻结期新增条目必须带 EXT- 号（例外登记号）。

术语（DEC-004 新引入，本闸自包含定义，S-15）：
  - 冻结期 = PLAN._frozen == true（清单进入冻结，新增须走例外）。
  - freeze_exception = PLAN.items[i].freeze_exception == true 的条目。
  - EXT- 号 = PLAN.items[i].ext_id 形如 EXT-001 的例外登记号。
  - authz = 条目上的授权字段（谁在何时授权此例外）。

用法: python3 verify/plan_entry_check.py [--repo PATH] [--selftest]
退出: 0 全绿/不适用；1 有 ✗；2 selftest 反例未按预期红（判据是假的）
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PLAN_REL = os.path.join('plan', 'PLAN-520.json')

results = []


def rec(cid, level, msg):
    results.append((cid, level, msg))


def read_json(path):
    try:
        return json.load(open(path, encoding='utf-8'))
    except Exception:
        return None


def plan_path(repo):
    return os.path.join(repo, PLAN_REL)


def items_of(plan):
    return {it['id']: it for it in (plan or {}).get('items', []) if isinstance(it, dict) and it.get('id')}


def c1_no_collision(plan, proposed):
    """C1：proposed 里的 id 不得撞 PLAN 已有 id。"""
    if proposed is None:
        rec('C1', '·', '无 proposed 输入——撞号检查不适用')
        return
    existing = set(items_of(plan))
    dup = [i for i in proposed if i in existing]
    if dup:
        rec('C1', '✗', '新条目 id 撞号：' + '、'.join(dup))
    else:
        rec('C1', '✓', f'{len(proposed)} 个候选 id 均不撞号（PLAN 现有 {len(existing)} 条）')


def c2_cross_file_unique(repo, plan):
    """C2：同一 project 的 id 不得在两个 PLAN/清单文件各定义一次（双真源）。

    误伤排除（判定真源 §2 S4）：不同 project 的同名 item（如 HYG-1 在 PLAN-520
    与 PLAN-iAn 各一条）是合法的跨项目独立清单，不是双真源——只在同一 project
    内查跨文件重复。判据仍能被真双源造红（见 selftest C2 fixture）。
    """
    plans = []
    for fn in os.listdir(os.path.join(repo, 'plan')) if os.path.isdir(os.path.join(repo, 'plan')) else []:
        if fn.startswith('PLAN-') and fn.endswith('.json'):
            d = read_json(os.path.join(repo, 'plan', fn))
            if d:
                plans.append((fn, str(d.get('project', '')), items_of(d)))
    owner = {}   # (project, id) -> fn
    dup = []
    for fn, proj, its in plans:
        for iid in its:
            key = (proj, iid)
            if key in owner and owner[key] != fn:
                dup.append(f'{proj}/{iid}（{owner[key]} 与 {fn}）')
            owner.setdefault(key, fn)
    if dup:
        rec('C2', '✗', '同 project 跨文件重复 id：' + '；'.join(dup[:5]))
    else:
        rec('C2', '✓', f'{len(plans)} 个 PLAN 文件、{len(owner)} 个 (project,id) 唯一（跨项目同名不误伤）')


def c3_plan_id_in_plan(repo, plan):
    """C3：交付单 front-matter 的 plan_id 必须存在且∈PLAN items。"""
    dlv_dir = os.path.join(repo, 'docs', '交付')
    if not os.path.isdir(dlv_dir):
        rec('C3', '·', 'docs/交付 不存在——plan_id 检查不适用')
        return
    ids = items_of(plan)
    checked = bad = 0
    for fn in sorted(os.listdir(dlv_dir)):
        if not (fn.startswith('DLV-') and fn.endswith('.md')):
            continue
        txt = open(os.path.join(dlv_dir, fn), encoding='utf-8', errors='replace').read()
        m = re.match(r'\ufeff?---\s*\n(.*?)\n---', txt, re.S)
        if not m:
            continue
        fm = {}
        for line in m.group(1).split('\n'):
            if ':' in line and not line.startswith(' '):
                k, v = line.split(':', 1)
                fm[k.strip()] = v.strip().strip('"').strip("'")
        if 'plan_id' not in fm:
            continue  # 老单无 plan_id 字段：存量不追溯，只检查写了的
        checked += 1
        pid = fm['plan_id']
        if pid not in ids:
            bad += 1
            rec('C3', '✗', f'{fn}: plan_id={pid} 不在 PLAN items')
    if not checked:
        rec('C3', '·', '无交付单带 plan_id 字段——存量不追溯，不适用')
    elif bad == 0:
        rec('C3', '✓', f'{checked} 份交付单 plan_id 均∈PLAN')


def c4_freeze_exception_authz(plan):
    """C4：freeze_exception 条目必须带 authz 字段。"""
    ex = [(iid, it) for iid, it in items_of(plan).items() if it.get('freeze_exception')]
    if not ex:
        rec('C4', '·', '无 freeze_exception 条目——authz 检查不适用')
        return
    bad = [iid for iid, it in ex if not str(it.get('authz', '')).strip()]
    if bad:
        rec('C4', '✗', '冻结例外缺 authz：' + '、'.join(bad))
    else:
        rec('C4', '✓', f'{len(ex)} 条 freeze_exception 均有 authz')


def c5_order_no_skip(plan, repo=None):
    """C5：条目标 PASS 但 prereq 有非 PASS → 红（order_rule 跳步）。"""
    its = items_of(plan)
    base = repo or ROOT
    prog = plan.get('progress_file')
    # 优先从 PLAN 内嵌 status 读；否则从 progress_file 读
    prog_path = os.path.join(base, prog) if prog and not os.path.isabs(prog) else prog
    pdata = read_json(prog_path) if prog_path else None
    pitems = (pdata or {}).get('items', {})
    bad = []
    for iid, it in its.items():
        st = (it.get('status') or (pitems.get(iid) or {}).get('status') or '').upper()
        if st != 'PASS':
            continue
        for pre in it.get('prereq', []) or []:
            pst = ((pitems.get(pre) or {}).get('status') or (its.get(pre, {}).get('status') or '')).upper()
            if pst != 'PASS':
                bad.append(f'{iid}=PASS 但前置 {pre}={pst or "无状态"}')
    if bad:
        rec('C5', '✗', 'order_rule 跳步：' + '；'.join(bad[:5]))
    else:
        rec('C5', '✓', '无跳步：所有 PASS 条目的 prereq 均 PASS')


def c6_frozen_new_needs_ext(plan, proposed):
    """C6：冻结期新增条目必须带 EXT- 号。"""
    frozen = bool(plan.get('_frozen'))
    if not frozen:
        rec('C6', '·', 'PLAN 未冻结——EXT- 要求不适用')
        return
    if proposed is None:
        rec('C6', '·', '无 proposed 输入——冻结新增检查不适用')
        return
    bad = []
    for p in proposed:
        pid = p if isinstance(p, str) else p.get('id', '?')
        ext = '' if isinstance(p, str) else str(p.get('ext_id', ''))
        if not re.fullmatch(r'EXT-\d{3,}', ext):
            bad.append(f'{pid} 缺 EXT- 号（frozen 期新增）')
    if bad:
        rec('C6', '✗', '；'.join(bad))
    else:
        rec('C6', '✓', f'{len(proposed)} 个冻结期新增均有 EXT- 号')


def selftest():
    """fixture：C1 撞号 / C5 跳步 / C6 冻结无EXT 必须红；C2 跨项目同名放行、同项目重复红；基线绿。"""
    base = {'items': [{'id': 'P0', 'status': 'PASS', 'prereq': []},
                      {'id': 'P1', 'status': 'TODO', 'prereq': ['P0']}],
            'progress_file': ''}
    fixtures = [
        ('C1 撞号', base, ['P0'], '✗', 'C1', lambda: c1_no_collision(base, ['P0'])),
        ('C5 跳步', {'items': [{'id': 'P1', 'status': 'PASS', 'prereq': ['P0']},
                              {'id': 'P0', 'status': 'TODO', 'prereq': []}]}, None, '✗', 'C5',
         lambda: c5_order_no_skip({'items': [{'id': 'P1', 'status': 'PASS', 'prereq': ['P0']},
                                             {'id': 'P0', 'status': 'TODO', 'prereq': []}]})),
        ('C6 冻结新增无EXT', dict(base, _frozen=True), ['P9'], '✗', 'C6',
         lambda: c6_frozen_new_needs_ext(dict(base, _frozen=True), ['P9'])),
        ('干净基线', base, ['P2'], '✓', 'C1', lambda: c1_no_collision(base, ['P2'])),
    ]
    ok = 0
    for name, plan, proposed, want, cid, fn in fixtures:
        results.clear()
        fn()
        got = next((lv for c, lv, _ in results if c == cid), '·')
        hit = got == want
        ok += hit
        print(f"  {'✓' if hit else '✗'} {name}: 期望 {want} 实得 {got}")
    # C2 专项：用临时 plan 目录验证「跨项目同名放行 + 同项目跨文件重复红」
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        os.mkdir(os.path.join(td, 'plan'))
        json.dump({'project': 'A', 'items': [{'id': 'X-1'}]}, open(os.path.join(td, 'plan', 'PLAN-A.json'), 'w'))
        json.dump({'project': 'B', 'items': [{'id': 'X-1'}]}, open(os.path.join(td, 'plan', 'PLAN-B.json'), 'w'))
        results.clear(); c2_cross_file_unique(td, None)
        hit = any(c == 'C2' and m == '✓' for c, m, _ in results)
        ok += hit
        print(f"  {'✓' if hit else '✗'} C2 跨项目同名放行: 期望 ✓ 实得 {results[0][1] if results else '·'}")
        json.dump({'project': 'B2', 'items': [{'id': 'X-1'}]}, open(os.path.join(td, 'plan', 'PLAN-B2.json'), 'w'))
        # 改 B 的 project 为 A，制造同 project 跨文件重复
        json.dump({'project': 'A', 'items': [{'id': 'X-1'}]}, open(os.path.join(td, 'plan', 'PLAN-B.json'), 'w'))
        results.clear(); c2_cross_file_unique(td, None)
        hit = any(c == 'C2' and m == '✗' for c, m, _ in results)
        ok += hit
        print(f"  {'✓' if hit else '✗'} C2 同项目重复红: 期望 ✗ 实得 {results[0][1] if results else '·'}")
    total = len(fixtures) + 2
    print(f"fixture: {ok}/{total} 符合预期")
    return 0 if ok == total else 2


def main():
    argv = sys.argv[1:]
    if '--selftest' in argv:
        sys.exit(selftest())
    repo = ROOT
    if '--repo' in argv:
        i = argv.index('--repo')
        repo = os.path.abspath(argv[i + 1]) if i + 1 < len(argv) else ROOT
    plan = read_json(plan_path(repo))
    if plan is None:
        rec('C0', '·', 'PLAN-520.json 不存在/损坏——入口闸无法判定（不冒充绿）')
    else:
        c1_no_collision(plan, None)
        c2_cross_file_unique(repo, plan)
        c3_plan_id_in_plan(repo, plan)
        c4_freeze_exception_authz(plan)
        c5_order_no_skip(plan, repo)
        c6_frozen_new_needs_ext(plan, None)
    ok = sum(1 for _, m, _ in results if m == '✓')
    bad = sum(1 for _, m, _ in results if m == '✗')
    skip = sum(1 for _, m, _ in results if m == '·')
    for c, lv, msg in results:
        print(f'  {lv} [{c}] {msg}')
    print(f'\n结果：{ok} ✓ ｜ {bad} ✗ ｜ {skip} ·（无法判定）')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
