#!/usr/bin/env python3
"""ledger_laws.py — 台账五律机检（旧生态 M-R75/82/86/93 → 520 判据化 + L5 结论态）

为什么要单列：这四条在旧生态是 DOC/SCAN 级"教训"，迁进 520 后若只写进 docs，
等于写了没人读——`docs/加载机制与可靠性.md` 已实测 **docs 不参与加载**。所以这里
只挑**能机检**的形态做成判据；检不了的（如"靠显式收口才能变绿"）留给人工复核与
`docs/通病台账.md`，不假装覆盖（B-02 三态不折叠）。

判据：
  L1 状态终态化（M-R75）：台账状态字段停在中间态（待查/未知/空）的比例是否过半。
     中间态 = 无人负责的悬空；过半即"这批账没人管"，不是风格问题。
  L2 指纹可对账（M-R82）：**已检查过**的条目是否留下稳定指纹。留了指纹，下次采集
     不到才能判"消失"；没有指纹，"采集器坏了"与"东西真没了"无法区分。
     阈值 90% 是**防恶化线**，不是达标线——当前实际值照实报出。
  L3 已结区幂等（M-R86）：已结/已归档区按业务主键不得重复。重复不是多一行，是
     账目数字本身失真。
  L4 退出码不驻全局（M-R93）：只覆盖两种可精确判定的形态——模块级可变退出码全局、
     `sys.exit(x or 0)`。其余形态（`except SystemExit: pass`）无法与"测试用例故意
     吞码"区分，**本判据不声称覆盖**，列人工复核清单。
  L5 结论态合法性（2026-12-09 · 账本五态）：ledger.json 的 state 五态受控
     confirmed|refuted|dead|limited|tbd；中文别名一律红；limited/tbd 必带 due≤7天
     且 tried≥2；tbd 恒红；dead 须有 404/410 证据。tbd 不计入通过分母。
     `--selftest` 跑五反例 fixture（先红后绿 S-14）。

用法: python3 verify/ledger_laws.py [--repo PATH] [--selftest]
退出: 0 全绿/仅有无法判定；1 有 ✗
"""
import json
import os
import re
import sys
from datetime import date

MID_STATES = {'待查', '未知', '未定', 'pending', 'unknown', '?', '', None}
TARGETS = '能力层/tvbox/skills/probe-hub/scripts/monitor_targets.json'
SPACE_STATE = '通用层/skills/space-hub/scripts/space_hub_state.json'
FINGERPRINT_WARN_RATE = 0.90     # 防恶化线，非达标线
MID_STATE_MAX_RATE = 0.50

# 结论账本五态（ledger.json）——与 MID_STATES 分家，受控枚举
CONCLUSION_STATES = {'confirmed', 'refuted', 'dead', 'limited', 'tbd'}
TIMEBOXED = {'limited', 'tbd'}          # 限期中间态：必带 due，到期升红
STATE_MAX_DUE = 7                       # 与 ledger.json thresholds.due_max_days 同值（双真源防漂）
ENV_MIN_TRIES = 2                       # 与 ledger.json thresholds.env_min_tries 同值
LEDGER = 'ledger.json'
ALIAS_RED = {'待取证', '受限待测', 'true_pos', 'unknown-env'}  # 非五态字面，中文别名一律红
EVIDENCE_404_410 = ('404', '410', 'evidence_404', 'evidence_410')

results = []


def rec(tag, mark, msg):
    results.append((tag, mark, msg))
    print(f'  {mark} [{tag}] {msg}')


def load(repo, rel):
    p = os.path.join(repo, rel)
    if not os.path.isfile(p):
        return None
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return False          # 存在但解析失败：三态里的"无法判定"


def l1_status_terminated(repo):
    """M-R75：状态字段必须落在终态枚举，禁长期中间态。"""
    d = load(repo, TARGETS)
    if d is None:
        rec('L1', '·', f'{TARGETS} 不存在——状态终态化无法判定（新机未采集时正常）')
        return
    if d is False:
        rec('L1', '·', f'{TARGETS} 解析失败——无法判定（不得当作通过）')
        return
    rows = d.get('targets') or []
    if not rows:
        rec('L1', '·', '监测册为空——无样本，无法判定')
        return
    bad = []
    for field in ('存活状态', '活跃度'):
        vals = [r.get(field) for r in rows if isinstance(r, dict)]
        if not vals:
            continue
        mid = sum(1 for v in vals if v in MID_STATES)
        rate = mid / len(vals)
        if rate > MID_STATE_MAX_RATE:
            bad.append(f'{field} 中间态 {mid}/{len(vals)}（{rate:.1%} > {MID_STATE_MAX_RATE:.0%}）')
        else:
            print(f'       · {field} 中间态 {mid}/{len(vals)}（{rate:.1%}，未过半）')
    if bad:
        rec('L1', '✗', '状态长期悬空（中间态过半 = 这批账无人负责）：' + '；'.join(bad))
    else:
        rec('L1', '✓', f'状态字段中间态未过半（{len(rows)} 条样本，阈值 {MID_STATE_MAX_RATE:.0%}）')


def l2_fingerprint(repo):
    """M-R82：检查过的条目必须留指纹，否则跨次对账失效。"""
    d = load(repo, TARGETS)
    if d is None or d is False:
        rec('L2', '·', f'{TARGETS} 缺失或不可解析——指纹对账无法判定')
        return
    rows = [r for r in (d.get('targets') or []) if isinstance(r, dict)]
    checked = [r for r in rows if r.get('上次检查')]
    if not checked:
        rec('L2', '·', '尚无已检查条目——指纹对账无法判定')
        return
    nofp = [r for r in checked if not r.get('内容指纹')]
    rate = len(nofp) / len(checked)
    if rate > FINGERPRINT_WARN_RATE:
        rec('L2', '✗', f'已检查条目无指纹 {len(nofp)}/{len(checked)}（{rate:.1%} > 防恶化线 '
                       f'{FINGERPRINT_WARN_RATE:.0%}）——"消失"与"采集器坏了"无法区分')
    else:
        rec('L2', '✓', f'已检查条目无指纹 {len(nofp)}/{len(checked)}（{rate:.1%}，未超防恶化线 '
                       f'{FINGERPRINT_WARN_RATE:.0%}；该项是防恶化线不是达标线，欠账另见通病台账）')


def l3_settled_idempotent(repo):
    """M-R86：已结区按业务主键不得重复。"""
    d = load(repo, SPACE_STATE)
    if d is None or d is False:
        rec('L3', '·', f'{SPACE_STATE} 缺失或不可解析——已结区幂等无法判定')
        return
    log = d.get('archive_log') or []
    if not log:
        rec('L3', '·', '已结区为空——无样本，无法判定')
        return
    seen, dup = {}, []
    for e in log:
        k = (e or {}).get('node_id')
        if not k:
            dup.append('<空键>')
            continue
        if k in seen:
            dup.append(k)
        seen[k] = True
    if dup:
        rec('L3', '✗', f'已结区重复 {len(dup)} 条（账目数字失真）：{", ".join(map(str, dup[:5]))}')
    else:
        rec('L3', '✓', f'已结区 {len(log)} 条按 node_id 唯一，无重复')


GLOBAL_RC_RE = re.compile(r'^([A-Za-z_][A-Za-z0-9_]*)\s*=', re.M)
EXIT_OR_ZERO_RE = re.compile(r'sys\.exit\([^()\n]*\bor\s+0\s*\)')
SKIP_DIRS = ('.git', 'node_modules', '__pycache__', 'tests')


def _is_rc_global(name):
    """变量名是否"退出码全局"。按 `_` 分词精确判，不做子串匹配。

    首版写成 `_[A-Z0-9_]*RC[A-Z0-9_]*=`，把 `_SEARCH_BOX_TPL` 里的 SEA(RC)H 也算进去
    （误报 7 处，含 space_hub.py）。子串匹配是典型的"代理指标测错东西"（病15：判据识别范围 ≠ 对象范围），
    故改为分词后要求 RC 独立成段，或整名为 EXIT/EXIT_CODE。
    另外排除 `*_RE`（正则常量，如本文件的 GLOBAL_RC_RE）——否则检查器自指（病1）。
    """
    if name.endswith('_RE'):
        return False
    parts = [p for p in name.strip('_').split('_') if p]
    return 'RC' in parts or name.upper() in ('EXIT', 'EXIT_CODE', 'EXITCODE')


def _code_only(src):
    """剥离注释与字符串字面量后再匹配，**保留行结构**。

    两个坑都是实测踩出来的：
      ① 不剥离 → 判据文本里举的反例（docstring 中的 `sys.exit(x or 0)`）被自己抓住（病1 自指）。
      ② 剥离时用 `' '.join(...)` 拼成一行 → 行首锚点 `^` 失效，模块级赋值 `_RC = 0`
         因不在"行首"而漏判（C4 变异因此没翻红，判据形同虚设）。
    故按 token 的 start row 归行，再逐行拼接。
    """
    import io
    import tokenize
    rows = {}
    try:
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type in (tokenize.COMMENT, tokenize.STRING):
                continue
            rows.setdefault(tok.start[0], []).append(tok.string)
    except Exception:
        return src                      # 无法 tokenize（语法错）→ 退回原文，不隐藏
    return '\n'.join(' '.join(rows[k]) for k in sorted(rows))


def l4_exit_code(repo):
    """M-R93：退出码判定唯一、有证据、不住在全局。"""
    hits = []
    for dp, dns, fns in os.walk(repo):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            if not fn.endswith('.py'):
                continue
            p = os.path.join(dp, fn)
            rel = os.path.relpath(p, repo).replace('\\', '/')
            try:
                t = _code_only(open(p, encoding='utf-8', errors='ignore').read())
            except Exception:
                continue
            for m in GLOBAL_RC_RE.finditer(t):
                if _is_rc_global(m.group(1)):
                    hits.append(f'{rel}: 模块级退出码全局 `{m.group(1)}`')
            for m in EXIT_OR_ZERO_RE.finditer(t):
                hits.append(f'{rel}: `{m.group(0)}`（None 会被当成 0=成功）')
    if hits:
        rec('L4', '✗', f'退出码判定不可靠 {len(hits)} 处：{hits[0]}'
                       + (f'（另 {len(hits)-1} 处）' if len(hits) > 1 else ''))
    else:
        rec('L4', '✓', '无模块级退出码全局、无 sys.exit(x or 0)（形态①②靠人工复核，本判据不声称全覆盖）')


def _judge_conclusion(e, today):
    """单条结论态判定：返回 (是否红, 理由)。纯函数，供 L5 与 fixture 共用。"""
    st = e.get('state')
    eid = e.get('id', '?')
    # 阈值双真源防漂：thresholds 与常量同值，不同即红
    if st not in CONCLUSION_STATES:
        return True, f'{eid}: state={st!r} 非五态字面（含中文别名/待取证/受限待测→红）'
    if st in ALIAS_RED:
        return True, f'{eid}: 命中非受控别名 {st!r}'
    if st in TIMEBOXED:
        due = e.get('due')
        if not due:
            return True, f'{eid}: {st} 缺 due（受限必带 due）'
        try:
            dd = date.fromisoformat(due)
        except Exception:
            return True, f'{eid}: due={due!r} 非 ISO 日期'
        if (dd - today).days > STATE_MAX_DUE:
            return True, f'{eid}: due={due} 超过 STATE_MAX_DUE={STATE_MAX_DUE} 天'
        if dd < today:
            return True, f'{eid}: due={due} 过期未收口'
        tried = e.get('tried') or []
        if len(tried) < ENV_MIN_TRIES:
            return True, f'{eid}: tried={len(tried)} < env_min_tries={ENV_MIN_TRIES}（受限没换过手段）'
    if st == 'tbd':
        return True, f'{eid}: tbd 恒红（可取证未取证，不计入通过分母）'
    if st == 'dead':
        ev = e.get('evidence') or e.get('evidence_ref') or ''
        if not any(x in str(ev) for x in EVIDENCE_404_410):
            return True, f'{eid}: dead 无 404/410 证据字段'
    return False, ''


def l5_conclusion_states(repo):
    """L5（2026-12-09）：结论账本 state 五态合法性。

    红条件：非五态字面/中文别名；TIMEBOXED(limited/tbd) 缺 due、due 超上限、
    due 过期、tried<2；tbd 恒红；dead 无 404/410 证据。
    tbd 恒红但不计入「通过/成功」分母（L5 单独标红，不进 L1 中间态占比）。
    """
    d = load(repo, LEDGER)
    if d is None:
        rec('L5', '·', f'{LEDGER} 不存在——结论态合法性无法判定（首交未落时正常）')
        return
    if d is False:
        rec('L5', '·', f'{LEDGER} 解析失败——无法判定')
        return
    th = d.get('thresholds') or {}
    if th.get('due_max_days') != STATE_MAX_DUE:
        rec('L5', '✗', f'双真源防漂：ledger.thresholds.due_max_days={th.get("due_max_days")} '
                       f'≠ STATE_MAX_DUE={STATE_MAX_DUE}')
        return
    if th.get('env_min_tries') != ENV_MIN_TRIES:
        rec('L5', '✗', f'双真源防漂：ledger.thresholds.env_min_tries={th.get("env_min_tries")} '
                       f'≠ ENV_MIN_TRIES={ENV_MIN_TRIES}')
        return
    entries = d.get('entries') or []
    today = date.today()
    bad = []
    for e in entries:
        if not isinstance(e, dict):
            bad.append('<非对象条目>')
            continue
        is_bad, why = _judge_conclusion(e, today)
        if is_bad:
            bad.append(why)
    if bad:
        rec('L5', '✗', f'结论态非法 {len(bad)} 条：' + '；'.join(bad[:5]))
    else:
        rec('L5', '✓', f'结论态合法：{len(entries)} 条（五态受控、TIMEBOXED 带 due、tbd/dead 各自有据）')


def selftest_conclusion():
    """五反例 fixture：必须先红，红不了说明判据是假的（S-14 先红后绿）。"""
    import datetime
    fixtures = [
        ('① limited 无 due', {'id': 'F1', 'state': 'limited'}, True),
        ('② state=待取证（中文别名）', {'id': 'F2', 'state': '待取证'}, True),
        ('③ tbd tried=["直连"]（tries<2）', {'id': 'F3', 'state': 'tbd', 'due': '2026-12-15', 'tried': ['直连']}, True),
        ('④ dead 无 404/410 证据', {'id': 'F4', 'state': 'dead'}, True),
        ('⑤ limited due=2026-12-01（过期）', {'id': 'F5', 'state': 'limited', 'due': '2026-12-01',
                                            'tried': ['直连', '代理A']}, True),
        ('⑥ confirmed 合法（对照绿）', {'id': 'F6', 'state': 'confirmed'}, False),
    ]
    today = datetime.date(2026, 12, 9)
    ok = 0
    print('【L5 五反例 fixture】期望前五红、末一绿（先红后绿 S-14）')
    for name, e, want_red in fixtures:
        red, why = _judge_conclusion(e, today)
        good = (red == want_red)
        ok += 1 if good else 0
        print(f'  {"✓" if good else "✗"} {name}: {"红" if red else "绿"}'
              + (f' — {why}' if red else ''))
    print(f'\nfixture: {ok}/{len(fixtures)} 符合预期' + ('（先红成立）' if ok == len(fixtures) else '（判据失效）'))
    return 0 if ok == len(fixtures) else 1


def main():
    argv = sys.argv[1:]
    repo = '.'
    if '--repo' in argv:
        i = argv.index('--repo')
        repo = argv[i + 1] if i + 1 < len(argv) else '.'
    repo = os.path.abspath(repo)
    if '--selftest' in argv:
        sys.exit(selftest_conclusion())
    print(f'【台账五律】repo={repo}')
    l1_status_terminated(repo)
    l2_fingerprint(repo)
    l3_settled_idempotent(repo)
    l4_exit_code(repo)
    l5_conclusion_states(repo)
    ok = sum(1 for _, m, _ in results if m == '✓')
    bad = sum(1 for _, m, _ in results if m == '✗')
    skip = sum(1 for _, m, _ in results if m == '·')
    print(f'\n结果：{ok} ✓ ｜ {bad} ✗ ｜ {skip} ·（无法判定）')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
