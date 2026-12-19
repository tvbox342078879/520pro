#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""工程F-4 检查：交接摘要三项齐全 + 版本不过期

判据（B-07 的执行面）：
  ① 文件存在；
  ② 三个必载段齐全（当前主线 / 版本与位置 / 习惯快照指针）——缺一项就等于"只知道在哪、不知道在干啥"；
  ③ 写的版本号 == VERSION（**过期即红**：交接摘要写着旧版本，接手的人会按旧口径干活）；
  ④ 在 git 仓内时，"当前主线自检口径"那句还在（提醒接手的人先跑 verify）；
  ⑤ 账目三齐（B-14，v0.8.22 工程J）：待办账目段每条必须有 owner/next/due，
     且段内不得出现"待跟进/后续优化/有空再说"这类无主无期措辞——
     为什么查这个：交接最贵的成本不是"不知道版本"，是"看到一条没人认领的待办"。

只查"是否过期/是否缺项"，不查文字质量——那机器判不了（三态不标注就是骗自己）。
用法：python3 verify/tests/test_handoff.py
"""
import datetime
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# P1-1：复用生成器的唯一正则 + machine_context + snap_age_hours，禁止另写一套。
sys.path.insert(0, os.path.join(REPO, 'verify'))
from gen_handoff_triplet import TRIPLET_FP_RE, machine_context, snap_age_hours  # noqa: E402

# HANDOFF_PATH 仅用于 selftest 造假样本（正反例），默认仍走真源
H = os.environ.get('HANDOFF_PATH') or os.path.join(REPO, 'docs', 'handoff_latest.md')
# 入单目录也可指向临时样本，供缺目录/缺入口两类反例使用；默认只认本仓真源。
INBOX = os.environ.get('INBOX_PATH') or os.path.join(REPO, 'docs', '入单')
FAIL, PASS, SKIP, UNKNOWN = [], [], [], []

# ⑦ 允许出现的仓身份只认 ENV_ID.json 的 env_id；其它仓身份串位即红（INSTR-083 §6.1）
FOREIGN_IDS = ('netdisk-app-dev', 'zhiyuan-app-main', 'appv2-main', 'netdisk-app')


def _env_id():
    try:
        return str(json.load(open(os.path.join(REPO, 'ENV_ID.json'),
                                  encoding='utf-8')).get('env_id') or '')
    except Exception:
        return ''


def check(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('  ✓ ' if cond else '  ✗ ') + name + ('' if cond else '  ← ' + detail))


def check_skip(name, detail=''):
    """P1-2：跨机快照不计红也不计绿，单列 SKIP，结果行必须出现。"""
    SKIP.append(name)
    print('  · SKIP ' + name + ('  ← ' + detail if detail else ''))


def check_unknown(name, detail=''):
    """P1-1：无指纹字段/快照缺失→UNKNOWN，算 unknowns，不算绿也不算红。"""
    UNKNOWN.append(name)
    print('  · UNKNOWN ' + name + ('  ← ' + detail if detail else ''))


LEDGER_HEAD = '## 4. 待办账目'
BAN_WORDS = ('待跟进', '后续优化', '有空再说', '以后再说')

# B-07 的"接手动作"要落在三通道上：只写在 core-8 里，手机端（不读项目薄壳）就看不到；
# 只写在手机指令里，桌面/云端会话又不会读它。三处缺一，就有一种会话形态拿不到这个动作。
CHANNELS = (
    ('通用层/rules/core-8.md', 'core-8 真源'),
    ('能力层/tvbox/CODEBUDDY.md', '项目薄壳'),
    ('手机指令.md', '手机硬轨'),
)


def check_handoff_pointers():
    """三通道都必须写出"接手先读 handoff_latest.md"这个**动作**。

    ⚠️ 这是**存在性判据**：它只能证明"条款写在那儿"，不能证明"agent 真读了"。
    后者机器判不了（B-02：别拿无因果关系的代理指标冒充真判据），故此处只报"在位"。
    但它仍有价值：防止后续改动把这句话删掉而没人发现——这已发生过（B-05 口径、硬轨漏条）。

    判据自证第 5 例（2026-11-13）：首版只 grep 文件名 `handoff_latest.md`，结果手机指令
    第 69 行那句「交接账目在桌面 docs/handoff_latest.md 维护」（讲 B-14 为何不入硬轨的**理由**）
    把变异蹭成了假绿——删掉真正的动作条款，判据照样 ✓。改为要求「读」与文件名**同行且相邻**，
    把"提到文件"和"要求去读文件"区分开。
    """
    action = re.compile(r'(?:读|先读|第一动作)[^\n]{0,60}handoff_latest\.md'
                        r'|handoff_latest\.md[^\n]{0,60}(?:读|先读)')
    for rel, label in CHANNELS:
        p = os.path.join(REPO, rel)
        if not os.path.exists(p):
            check(f'接手条款·{label} 文件存在', False, rel)
            continue
        t = open(p, encoding='utf-8').read()
        check(f'接手条款·{label} 有"读摘要"动作句', bool(action.search(t)),
              '只提到文件名不算：该通道的会话不会因此先读交接摘要')


# impl: B-14 S5   ← 待办账目 owner/next/due 三列非空 + 懒词
def check_ledger(body):
    """B-14 账目三齐：owner / next / due。空表也算三齐（0 条待办是合法状态）。"""
    if LEDGER_HEAD not in body:
        check('账目三齐：存在「待办账目」段', False,
              '缺段=未完事项无处登记（B-14）；段标题须为「## 4. 待办账目」')
        return
    check('账目三齐：存在「待办账目」段', True)
    seg = body.split(LEDGER_HEAD, 1)[1].split('\n## ', 1)[0]
    rows = [l.strip() for l in seg.splitlines() if l.strip().startswith('|')]
    if not rows:
        check('账目三齐：账目表存在', False, '段内没有表格')
        return
    header = [c.strip().lower() for c in rows[0].strip('|').split('|')]
    need = ('owner', 'next', 'due')
    miss = [k for k in need if not any(k in h for h in header)]
    check('账目三齐：表头含 owner / next / due', not miss, f'缺列 {miss}')
    data = [r for r in rows[1:] if not re.match(r'^\|[\s:\-|]+\|$', r)]
    bad = []
    for r in data:
        cols = [c.strip() for c in r.strip('|').split('|')]
        if len(cols) < 4 or any(not c for c in cols[-3:]):
            bad.append(r)
    check(f'账目三齐：{len(data)} 条待办三字段非空', not bad, f'缺字段：{bad[:2]}')

    # 分级（2026-11-14）：主次不分是实际发生过的病——5 条待办并排，分不出哪条是主线，
    # 于是每轮问"下一步做什么"时只能从池子里随手抓一条干，抓的就是 P2 杂务。
    # 判据只查"P0 有没有超过 1 条"，查不了"你选的那条对不对"——后者是人的事。
    lvl_i = next((i for i, h in enumerate(header) if '级别' in h), None)
    check('账目分级：表头含「级别」列', lvl_i is not None,
          '缺级别列=分不清主次（P0 主线 / P1 阻断 / P2 杂务）')
    if lvl_i is not None:
        p0 = []
        for r in data:
            cols = [c.strip() for c in r.strip('|').split('|')]
            if len(cols) > lvl_i and cols[lvl_i] == 'P0':
                p0.append(cols[1] if len(cols) > 1 else r)
        check('账目分级：P0 至多 1 条（主次不分即红）', len(p0) <= 1,
              f'当前 {len(p0)} 条 P0：{p0[:3]}')
    banned = [w for w in BAN_WORDS if w in seg]
    check('账目三齐：段内无「待跟进」类无主无期措辞', not banned, f'出现 {banned}')


def main():
    if not os.path.exists(H):
        check('docs/handoff_latest.md 存在', False, H)
        print('结果：0 ✓ / 1 ✗ / 0 SKIP')
        return 1
    body = open(H, encoding='utf-8').read()
    check('文件存在', True)
    for key in ('当前主线', '版本与位置', '习惯快照指针'):
        check(f'必载段「{key}」', key in body)

    # P0-0d 结构性假绿修复：旧版只核 §2「版本与位置」一处版本号，
    # §1「当前主线」写整段过期流水账（13 处 v0.8.89）照样 16✓/0✗。
    # 现核：§1 段内版本号必须 == VERSION（写旧即红）+ 三句（现状/下一步/卡点）齐全。
    seg = body.split('## 1. 当前主线', 1)[1].split('\n## ', 1)[0] if '## 1. 当前主线' in body else ''
    sver = re.search(r'VERSION=([0-9]+\.[0-9]+\.[0-9]+(?:-dev)?)', seg)
    sgot = sver.group(1) if sver else ''
    sfile_ver = ''
    try:
        sfile_ver = open(os.path.join(REPO, 'VERSION'), encoding='utf-8').read().strip().splitlines()[0]
    except Exception:
        pass
    check(f'当前主线版本与 VERSION 一致（{sgot} vs {sfile_ver}）',
          bool(sgot) and bool(sfile_ver) and sgot == sfile_ver,
          '当前主线写旧版本：接手的人按过期口径干活（P0-0d 反判据）')
    three = [w for w in ('现状', '下一步', '卡点') if ('**%s**' % w) in seg]
    check('当前主线三句齐全（现状/下一步/卡点）', len(three) == 3,
          '缺 %s：主线收不成三句（P0-0d）' % [w for w in ('现状','下一步','卡点') if w not in three])

    ver = ''
    try:
        ver = open(os.path.join(REPO, 'VERSION'), encoding='utf-8').read().strip().splitlines()[0]
    except Exception:
        pass
    m = re.search(r'版本[:：]\s*`?(\d+\.\d+\.\d+(?:-dev)?)', body)
    got = m.group(1) if m else ''
    check(f'版本号与 VERSION 一致（{got} vs {ver}）', bool(ver) and got == ver,
          '交接摘要过期：接手的人会按旧版本口径干活')

    # 分发元数据也是版本「一处」：MANIFEST 顶层 version 长期停在 0.8.31 没人发现，
    # 正因为没有任何闸看它。查的是「同一个版本号被写进两处却不同步」这类病。
    mver = ''
    try:
        mver = str(json.load(open(os.path.join(REPO, 'MANIFEST.json'),
                                  encoding='utf-8')).get('version') or '')
    except Exception:
        mver = ''
    check(f'MANIFEST.version 与 VERSION 一致（{mver} vs {ver}）', bool(mver) and mver == ver,
          '分发元数据过期：装的人会看到旧版本号')

    # ⑦（INSTR-083 §6.1）：§1 首屏身份必须是本仓 ENV_ID.json 的 env_id；他仓身份串位即红
    eid = _env_id()
    seg1 = seg
    check(f'⑦ handoff §1 身份一致（本仓={eid}）', bool(eid) and eid in seg1,
          '§1 未出现本仓 env_id；接手会按他仓身份干活')
    foreign_found = [f for f in FOREIGN_IDS if f in seg1]
    check('⑦ handoff §1 无他仓身份串位', not foreign_found,
          f'§1 出现他仓身份 {foreign_found}')

    # ⑧（INSTR-083 §6.1）：现状段的「快照 YYYY-MM-DD」标记距今天 >7 天即红。
    # 只认专用标记，不扫下一步的任务期限日期——否则把现状改旧、下一步留新照样假绿（反例实测）。
    snap = re.search(r'快照\s*(\d{4}-\d{2}-\d{2})', seg1)
    fresh = False
    if snap:
        try:
            fresh = 0 <= (datetime.date.today() - datetime.date.fromisoformat(snap.group(1))).days <= 7
        except ValueError:
            pass
    check('⑧ handoff 现状快照日期在 7 天内', fresh,
          f'快照标记={snap.group(1) if snap else "缺失"}：开局地图过期或缺失')

    # ⑨（INSTR-083 §6.1）：fails 数须机检写入、verdict 自洽；手写 PASS=红。
    # P1-1（NOTICE-125-P1-RETURN §2）：⑨/⑨b 先看指纹再决定比不比——同机硬比 /
    # 跨机 SKIP / 无指纹 UNKNOWN / snap 超 24h 的 SKIP 降级 FAIL。判定表见下。
    tri = TRIPLET_FP_RE.search(seg1)
    if tri:
        f_n, u_n, v = int(tri.group(1)), int(tri.group(2)), tri.group(3)
        h_env, h_snap, h_host = tri.group(4), tri.group(5), tri.group(6)
        expect = 'FAIL' if f_n > 0 else ('COND-PASS' if u_n > 0 else 'PASS')
        check(f'⑨ handoff verdict 自洽（写 {v} / 应 {expect}）', v == expect,
              f'fails={f_n}/unknowns={u_n} 时 verdict 应为 {expect}，手写假绿=红')

        # VERIFY_SNAPSHOT_PATH 仅测试隔离用；生产读真源 .git/verify_summary.json。
        snap_path = os.environ.get('VERIFY_SNAPSHOT_PATH') or os.path.join(REPO, '.git', 'verify_summary.json')
        ctx = machine_context(snap_path)
        # 判定表：无指纹→UNKNOWN；任一指纹不一致→SKIP；一致+snap超24h→FAIL；一致+未超→硬比。
        # 注意 UNKNOWN 优先于 SKIP：连指纹都没有，谈不跨机也谈不了一致。
        missing_fp = [k for k, val in (('env', h_env), ('host', h_host)) if not val]
        if missing_fp:
            check_unknown('⑨/⑨b handoff 无 env/host 指纹字段',
                          f'缺 {missing_fp}：无法判定是否同机，须在本机重跑 verify --summary-json 后重新生成 handoff')
        elif h_env != ctx['env'] or h_host != ctx['host']:
            # 跨机：先看 snap 时效（P1-3 防「永远 SKIP」）
            age = snap_age_hours(h_snap)
            detail = (f'handoff host={h_host} / 本机 host={ctx["host"]}'
                      f'（snap={h_snap}，距本机 {age:.1f}h）' if age is not None else
                      f'handoff host={h_host} / 本机 host={ctx["host"]}（snap 时效无法判定）')
            if age is not None and age > 24:
                check('⑨ 交接文档已过期，接手方未在本机重跑（R-14 / CI-023）', False,
                      f'SKIP 降级 FAIL：snap 距本机 {age:.1f}h > 24h。' + detail)
                check('⑨b 同上（snap 超 24h 降级）', False, detail)
            else:
                check_skip('⑨ 跨机快照——需在本机重跑 verify.sh --summary-json 后重新生成', detail)
                check_skip('⑨b 跨机快照——同上', detail)
        elif not os.path.exists(snap_path):
            check_unknown('⑨ 机检真值快照缺失（.git/verify_summary.json）',
                          '指纹一致但无真值快照——无法判定，先跑 verify --summary-json')
        else:
            # 同机（env+host 一致）且指纹齐全 → 走硬比（红就是红，放水即假绿）
            try:
                truth = json.load(open(snap_path, encoding='utf-8'))
                same = (f_n == truth['fails'] and u_n == truth['unknowns'] and v == truth['verdict'])
                check(f'⑨ handoff 三元组==机检实数（{f_n}/{u_n}/{v} vs '
                      f'{truth["fails"]}/{truth["unknowns"]}/{truth["verdict"]}）', same,
                      'handoff 手写数与 verify --summary-json 机检实数不符（R-14）')
                # ⑨b（INSTR-084 §D）：handoff fails=N 须 == summary-json 的 len(fail_items)。
                if 'fail_items_len' in truth:
                    check(f'⑨b handoff fails={f_n} == len(fail_items)={truth["fail_items_len"]}',
                          f_n == truth['fail_items_len'],
                          'fails 数与实际红项条数脱钩：R-14 禁手写 0✗')
                else:
                    check_unknown('⑨b 快照缺 fail_items_len 字段',
                                  '先重跑 verify --summary-json；缺字段不冒充通过也不置红')
            except Exception as ex:
                check('⑨ 机检真值快照可读', False, f'snapshot 损坏：{type(ex).__name__}')
    else:
        check('⑨ handoff §1 有 fails/unknowns/verdict 三元组', False,
              '缺机检三元组：R-14 禁手写 0✗')

    # ⑩ 施工令入口必须随本仓检出；外部 delivery-hub 不得再成为开工前置依赖。
    # 反例：删掉 docs/入单/、删掉 handoff 指针、把 hub fetch 写回开工动作，三项都必须翻红。
    check('⑩ 本仓 docs/入单/ 目录存在', os.path.isdir(INBOX),
          '缺本仓入单目录=换机后无法自包含读取施工令')
    entry = os.path.join(INBOX, 'README.md')
    check('⑩ 本仓入单入口文件存在', os.path.isfile(entry), 'docs/入单/README.md 缺失')
    opening = body.split('## 1. 当前主线', 1)[0]
    check('⑩ handoff 指向本仓 docs/入单/', 'docs/入单/' in opening,
          '开工首屏未指向本仓令道，下一台机器会重演外部 hub 依赖')
    action_lines = [line for line in opening.splitlines()
                    if not any(word in line for word in ('不再', '不得', '禁止', '不是'))]
    forbidden = re.findall(r'(?:fetch|show)[^\n]*(?:delivery-hub|inbox/520)',
                           '\n'.join(action_lines))
    check('⑩ handoff 开工首屏无外部 hub 拉令动作', not forbidden,
          f'发现外部 hub 开工动作：{forbidden[:2]}')

    check('含"先跑自检"的提醒', 'verify.sh' in body)
    check_handoff_pointers()
    check_ledger(body)
    # P1-2：结果行固定三格（✓/✗/SKIP），SKIP 不许吞；UNKNOWN 单列但不进三格。
    print('结果：%d ✓ / %d ✗ / %d SKIP' % (len(PASS), len(FAIL), len(SKIP)))
    if UNKNOWN:
        print('  （另 %d UNKNOWN：无指纹/快照缺失，不算绿也不算红）' % len(UNKNOWN))
    # rc 语义：任一 FAIL→1；无 FAIL 有 UNKNOWN→1（不确定不是通过）；无 FAIL 有 SKIP→0；全绿→0。
    if FAIL or UNKNOWN:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
