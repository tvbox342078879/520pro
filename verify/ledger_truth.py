#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ledger_truth.py — 账实对账工具（INSTR-520-026 第3件）

账面（ PLAN-520.json + PROGRESS.json ）逐项去仓里核实物，出差额表。
不信任"账本自己写自己"：evidence=file:line 且该行与项无关 → UNVERIFIED；
文件/命令/判据缺失 → NO_PROOF；cmd: 真跑 rc=0 才算核上。

核验规则（三条，缺一不算核上）：
  1. evidence 以 cmd: 开头 → subprocess 真跑，rc=0 才算 PASS
  2. evidence 为 file:路径:行号 → 文件存在 + 行号存在 + 该行非空且含语义关键词，
     否则 UNVERIFIED
  3. 文件不存在 / cmd 不可执行 / 判据为空 → NO_PROOF

退出码：全核上 0；有 UNVERIFIED/NO_PROOF 5；读不到账本 3。

用法:
  python3 verify/ledger_truth.py                 # 差额表 + 退出码
  python3 verify/ledger_truth.py --selftest      # P1-2 占位反例必须 UNVERIFIED
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN = os.path.join(ROOT, 'plan', 'PLAN-520.json')
PROG = os.path.join(ROOT, 'docs', '交付', 'PROGRESS.json')


def load():
    if not (os.path.isfile(PLAN) and os.path.isfile(PROG)):
        return None, '账本文件缺失'
    try:
        plan = json.load(open(PLAN, encoding='utf-8'))
        prog = json.load(open(PROG, encoding='utf-8'))
    except Exception as ex:
        return None, '账本解析失败: %s' % ex
    return (plan, prog), ''


def semantic_hit(line, title):
    """file: 行号内容相关性：非空 + 命中标题关键词之一（宽松），否则不算核上。"""
    s = line.strip()
    if not s or s.startswith('#') and len(s) < 4:
        return False
    # 取标题里的实词（长度≥2），任一出现在该行即认为语义相关
    words = [w for w in re.findall(r'[\u4e00-\u9fffA-Za-z0-9_.-]{2,}', title or '')]
    return any(w in s for w in words) if words else len(s) >= 4


def judge(item, root=ROOT):
    """返回 (status, detail)。status ∈ PASS/UNVERIFIED/NO_PROOF。"""
    ev = (item.get('evidence') or '').strip()
    if not ev:
        return 'NO_PROOF', '判据为空'
    title = item.get('title', '')
    if ev.startswith('cmd:'):
        cmd = ev[4:].strip()
        # PLAN 里有的 cmd 判据写成 `cmd:python3 x.py -> rc=0`，
        # `-> rc=0` 是期望值描述不是命令，必须剥离，否则 shell 当成重定向造垃圾文件。
        cmd = re.sub(r'\s*->\s*rc=\d+\s*$', '', cmd).strip()
        if not cmd:
            return 'NO_PROOF', 'cmd 判据空'
        try:
            r = subprocess.run(cmd, shell=True, cwd=root, capture_output=True,
                               text=True, timeout=120)
        except subprocess.TimeoutExpired:
            return 'NO_PROOF', 'cmd 超时(>120s)'
        except Exception as ex:
            return 'NO_PROOF', 'cmd 异常: %s' % ex
        if r.returncode == 0:
            return 'PASS', 'cmd rc=0 ✓'
        return 'UNVERIFIED', 'cmd rc=%d ✗' % r.returncode
    m = re.match(r'^file:(.+?):(\d+)$', ev)
    if m:
        rel, ln = m.group(1), int(m.group(2))
        fp = rel if os.path.isabs(rel) else os.path.join(root, rel)
        if not os.path.isfile(fp):
            return 'NO_PROOF', 'file 不存在: %s' % rel
        lines = open(fp, encoding='utf-8', errors='replace').read().splitlines()
        if ln < 1 or ln > len(lines):
            return 'NO_PROOF', 'file 行号越界: %s:%d' % (rel, ln)
        line = lines[ln - 1].strip()
        if not semantic_hit(line, title):
            return 'UNVERIFIED', 'file:%s:%d 行内容与项无关: %s' % (rel, ln, line[:40])
        return 'PASS', 'file:%s:%d ✓ %s' % (rel, ln, line[:40])
    return 'NO_PROOF', '判据格式不认: %s' % ev[:40]


def build_table(plan, prog):
    """PROGRESS.items 为准；每项合并 PLAN 的 title/evidence（PLAN evidence 已换 cmd:）。"""
    plan_by_id = {it.get('id'): it for it in (plan.get('items') or [])}
    rows = []
    for iid, pit in (prog.get('items') or {}).items():
        p = plan_by_id.get(iid, {})
        merged = dict(p)
        merged.update({k: v for k, v in pit.items() if v not in (None, '', [])})
        # evidence 以 PLAN 为准：026 第1件已把 PLAN 六项换成 cmd: 真判据，
        # 而 PROGRESS 的 file:具体行号 是"账本自己写自己"的旧自证（多数行与项无关）。
        # 仍保留 PROGRESS 的 file: 证据供 before/after 对照（见报告改前表）。
        ev_plan = (p.get('evidence') or '').strip()
        ev_prog = (pit.get('evidence') or '').strip()
        merged['evidence'] = ev_plan if ev_plan else (ev_prog if ev_prog != 'file:line' else '')
        st, detail = judge(merged)
        rows.append((iid, pit.get('status', '?'), detail, st))
    return rows


def selftest():
    """P1-2 这种占位项（file:line / 无关行 / 空）必须判 UNVERIFIED 或 NO_PROOF。"""
    cases = [
        ({'id': 'P1-2', 'title': 'prove 五步（缺 S5 即无效）', 'evidence': 'file:line'}, 'NO_PROOF'),
        ({'id': 'P1-2', 'title': 'prove 五步', 'evidence': 'file:verify/ledger_truth.py:1'}, 'UNVERIFIED'),
        ({'id': 'P1-2', 'title': 'prove 五步', 'evidence': ''}, 'NO_PROOF'),
        ({'id': 'P1-2', 'title': 'prove 五步', 'evidence': 'cmd:python3 -c "import sys;sys.exit(0)"'}, 'PASS'),
        ({'id': 'P1-2', 'title': 'prove 五步', 'evidence': 'cmd:python3 -c "import sys;sys.exit(7)"'}, 'UNVERIFIED'),
    ]
    ok = 0
    for item, want in cases:
        got, detail = judge(item)
        flag = '✓' if got == want else '✗'
        print('  %s evidence=%r → %s（期望 %s）%s' % (flag, item['evidence'], got, want, detail))
        ok += got == want
    print('\nselftest: %d/%d %s' % (ok, len(cases),
          '（先红成立：占位项 3/3 未核上）' if ok == len(cases) else '（判据失效）'))
    return 0 if ok == len(cases) else 1


def main():
    data, err = load()
    if data is None:
        print('NO_PROOF %s（退出码 3）' % err)
        return 3
    plan, prog = data
    rows = build_table(plan, prog)
    print('| 项ID | 账面 | 实物核验 | 差额 |')
    print('|---|---|---|---|')
    for iid, book, detail, st in rows:
        diff = '-' if st == 'PASS' else ('UNVERIFIED' if st == 'UNVERIFIED' else 'NO_PROOF')
        print('| %s | %s | %s | %s |' % (iid, book, detail, diff))
    unver = [r for r in rows if r[3] == 'UNVERIFIED']
    nopro = [r for r in rows if r[3] == 'NO_PROOF']
    print('\n合计 %d 项：核上 %d / UNVERIFIED %d / NO_PROOF %d' %
          (len(rows), len(rows) - len(unver) - len(nopro), len(unver), len(nopro)))
    return 5 if (unver or nopro) else 0


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        sys.exit(selftest())
    sys.exit(main())
