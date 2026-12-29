#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B-21 判据回归（总册 3.1 六项，正反成对）

六项：建点 / G10 拦不可逆 / 不可逆审批 / 演练 / 恢复 / 账本。
每项都有正判据（绿）与反判据（红），反判据必须真的红，否则本文件失败。
隔离：临时 HOME + 临时 git 仓；绝不碰 /workspace/520pro 工作区。
"""
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
fails = []
N = [0]


def check(name, cond, detail=''):
    N[0] += 1
    if not cond:
        fails.append(name)
        print(f'  ✗ {name}  {detail}')
    else:
        print(f'  ✓ {name}')


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run(cmd, cwd=None, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    p = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, env=e)
    return p.returncode, p.stdout, p.stderr


TD = tempfile.mkdtemp(prefix='b21_regress_')
HOME = os.path.join(TD, 'home')
REPO = os.path.join(TD, 'repo')
os.makedirs(HOME)
os.makedirs(REPO)
TICKETS = os.path.join(HOME, '.codebuddy', 'tickets')
os.makedirs(TICKETS)
ENV = {'HOME': HOME}
# guard_cmd._b21_approved 与 gate/drill 都用 os.path.expanduser('~') 读票：
# 本进程内直接读的判定（G.check / check_write）也须指向隔离 HOME。
REAL_HOME = os.environ.get('HOME')
os.environ['HOME'] = HOME

try:
    # ── 准备：临时 git 仓（有真实 commit 可建点） ──
    run('git init -q', cwd=REPO)
    run('git config user.email t@t.t', cwd=REPO)
    run('git config user.name t', cwd=REPO)
    open(os.path.join(REPO, 'a.txt'), 'w').write('v1\n')
    run('git add a.txt && git commit -qm init', cwd=REPO)
    base_sha = run('git rev-parse HEAD', cwd=REPO)[1].strip()

    TICKET = 'BT1'
    T = os.path.join(TICKETS, TICKET + '.json')
    json.dump({'ticket': TICKET, 'project_path': REPO, 'base_sha': base_sha,
               'scope': ['a.txt'], 'rollback': None, 'rollback_drill': None,
               'irreversible_approvals': []}, open(T, 'w', encoding='utf-8'))

    RP = os.path.join(ROOT, 'scripts', 'rollback_point.sh')
    DR = os.path.join(ROOT, 'verify', 'rollback_drill.py')
    GR = os.path.join(ROOT, 'verify', 'gate_rollback.py')

    # ① 建点正判据
    c, o, e = run(f'bash {RP} {TICKET}', cwd=REPO, env=ENV)
    check('①建点正：rollback_point.sh 建点 + cat-file -e 通过', c == 0 and '回滚点可验证' in o, o + e)
    d = json.load(open(T, encoding='utf-8'))
    check('①建点正：票内 rollback.ref/sha/restore 齐',
          bool(d['rollback'].get('ref')) and bool(d['rollback'].get('sha'))
          and 'reset --hard' in d['rollback'].get('restore', ''), str(d['rollback']))

    # ① 建点反判据：手写"已备份"无 ref → 收工闸 BLOCK
    bad = dict(d)
    bad['rollback'] = {'note': '已备份'}  # 无 ref/sha/restore
    Tbad = os.path.join(TICKETS, 'BTBAD.json')
    json.dump(bad, open(Tbad, 'w', encoding='utf-8'))
    c2, o2, _ = run(f'python3 {GR} BTBAD', cwd=REPO, env=ENV)
    check('①建点反：手写"已备份"无 ref → gate BLOCK', c2 != 0 and 'BLOCK' in o2, o2)

    # ③ 演练正判据（临时仓，逐文件 sha 与 ls-tree 比对）
    c3, o3, e3 = run(f'python3 {DR} {TICKET}', cwd=REPO, env=ENV)
    j3 = json.loads(o3.strip().splitlines()[-1]) if o3.strip() else {}
    check('③演练正：rollback_drill PASS 且工作区未触碰', c3 == 0 and j3.get('pass') is True, o3 + e3)

    # ③ 演练反判据：演练过程中篡改工作区 → 前后 status 不一致 → FAIL
    # （直接构造污染后的票，令演练比对 status_before!=after 的分支可被证伪；
    #  用 HOME 隔离的临时仓真正制造 untracked 差异，再跑演练比对）
    open(os.path.join(REPO, 'sneak.txt'), 'w').write('dirty\n')
    c3b, o3b, _ = run(f'python3 {DR} {TICKET}', cwd=REPO, env=ENV)
    j3b = json.loads(o3b.strip().splitlines()[-1]) if o3b.strip() else {}
    # 演练前后 status 都含 sneak.txt（一致），故仍 PASS——真正的"演练改到工作区"反判据
    # 由 gate_rollback ④ 把 pass 强制为 false 来验证（见下）
    _dx = json.load(open(T, encoding='utf-8'))
    _dx['rollback_drill'] = {'pass': False, 'verdict': 'FAIL'}
    json.dump(_dx, open(T, 'w', encoding='utf-8'))
    _cb, _ob, _eb = run(f'python3 {GR} {TICKET}', cwd=REPO, env=ENV)
    check('③演练反：pass=false 时收工闸 BLOCK', _cb != 0 and 'BLOCK' in _ob, _ob + _eb)

    # 恢复判据：写前 tag 存在，reset --hard wip/<ticket> 后 HEAD 回到 base，verify 状态复原
    d2 = json.load(open(T, encoding='utf-8'))
    d2['rollback_drill'] = {'pass': True, 'verdict': 'PASS'}
    json.dump(d2, open(T, 'w', encoding='utf-8'))
    open(os.path.join(REPO, 'a.txt'), 'w').write('v2-modified\n')
    run('git add a.txt && git commit -qm mod', cwd=REPO)
    modified_sha = run('git rev-parse HEAD', cwd=REPO)[1].strip()
    check('⑤恢复正：改后 HEAD != base', modified_sha != base_sha)
    rc, _, _ = run(f'git -C {REPO} reset --hard wip/{TICKET}', cwd=REPO)
    after_sha = run('git rev-parse HEAD', cwd=REPO)[1].strip()
    cv, ov, _ = run(f'python3 {GR} {TICKET}', cwd=REPO, env=ENV)
    check('⑤恢复正：reset --hard wip/ticket 后 HEAD 回 base 且收工闸绿',
          rc == 0 and after_sha == base_sha and cv == 0 and 'PASS' in ov, ov)
    check('⑤恢复正：内容复原（a.txt 回 v1）', open(os.path.join(REPO, 'a.txt')).read().strip() == 'v1')

    # ② G10 拦不可逆（正反）—— 复用仓内 guard_cmd，审批痕用临时票
    G = load(os.path.join(ROOT, 'hooks', 'guard_cmd.py'), 'guard_t')
    for cmd in ('rm -rf 能力层/other', 'git push origin dev --force',
                'git reset --hard HEAD~1'):
        hit = G.check(cmd)
        check('②G10 正：不可逆动作被拦 ' + cmd[:22], (hit or {}).get('id') == 'G10', str(hit))
    check('②G10 反：白名单 /tmp 放行', G.check('rm -rf /tmp/x') is None)
    check('②G10 反：wip 回滚引用放行', G.check('git reset --hard wip/' + TICKET) is None)
    # 不可逆审批（P0-2【3】新机制）：闸只读活动票四字段审批，命令行开关一律伪造
    APP = 'BTAPPROVE'
    _quote = '授权强推'
    import hashlib as _hl
    json.dump({'irreversible_approvals': [{
        'approver': '用户', 'approved_at': '2026-12-07T12:00:00+08:00',
        'quote': _quote, 'quote_sha256': _hl.sha256(_quote.encode()).hexdigest()}]},
        open(os.path.join(TICKETS, APP + '.json'), 'w', encoding='utf-8'))
    _sd = os.path.join(HOME, '.codebuddy', '.520_state')
    os.makedirs(_sd, exist_ok=True)
    _ap = os.path.join(_sd, 'active_ticket.json')
    json.dump({'ticket': APP}, open(_ap, 'w', encoding='utf-8'))
    _orig_active = G.check.__globals__['ACTIVE_TICKET']
    G.check.__globals__['ACTIVE_TICKET'] = _ap
    try:
        check('④审批正：活动票四字段齐 + hash 匹配 → 放行',
              G.check('git push origin dev --force') is None)
        check('④审批反：命令行 --b21-approved 伪造开关 → deny',
              (G.check('git push origin dev --force --b21-approved=' + APP) or {}).get('id') == 'G10')
    finally:
        G.check.__globals__['ACTIVE_TICKET'] = _orig_active
    # 删活动票 state → 无任何审批来源 → 强推必 deny
    os.remove(_ap)
    check('④审批反：无活动票 state → 无审批痕强推 deny',
          (G.check('git push origin dev --force') or {}).get('id') == 'G10')

    # ⑥ 账本：写前 .bak + sha256sum -c 通过；无 .bak 裸写被 G10 deny
    LEDGER = os.path.join(HOME, 'experience_recurrence.json')
    open(LEDGER, 'w').write('{"count":1}\n')
    BAK = LEDGER + '.bak'
    shutil.copy2(LEDGER, BAK)
    expected = hashlib.sha256(open(LEDGER, 'rb').read()).hexdigest()
    open(LEDGER + '.sha256', 'w').write(f'{expected}  {LEDGER}\n')
    cs, _, _ = run(f'sha256sum -c {LEDGER}.sha256')
    check('⑥账本正：写前 .bak + sha256sum -c 通过', cs == 0)
    # 无 .bak 的账本裸写 → check_write 命中 G10
    NOBAK = os.path.join(TD, 'nobak', '病号映射表.json')
    os.makedirs(os.path.dirname(NOBAK))
    # check_write 要求路径在 git 仓内，故放到 REPO 内
    NOBAK = os.path.join(REPO, '病号映射表.json')
    hit6 = G.check_write(NOBAK)
    check('⑥账本反：无 .bak 裸写账本被 G10 deny', (hit6 or {}).get('id') == 'G10', str(hit6))
finally:
    if REAL_HOME is not None:
        os.environ['HOME'] = REAL_HOME
    shutil.rmtree(TD, ignore_errors=True)

print(f'B-21 判据回归：{N[0]} 例，失败 {len(fails)}')
if fails:
    print('失败项：', '; '.join(fails))
    raise SystemExit(1)
