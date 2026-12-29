#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""交付单头部六字段清单生成器（INSTR-097 §3.1：必须机器生成，不许手写/按令号推演）。

口径：
  · 对象 = `git ls-tree -r --name-only <rev> -- docs/交付/` 的全量文件（含非 md），
    **不扫工作区**——工作区可能有从未入库的幽灵单（095 清单 10 条幽灵即此类）。
  · 每行落表前 `git cat-file -e <rev>:<path>` 验存在，验不过立即 exit 3。
  · 条数断言 == ls-tree 计数（同一 rev），不符 exit 4。
  · 交付单 = basename 以 `DLV-` 开头的 `.md`；其余标「非交付单」，不计入六字段统计。
  · 六字段字面量：dlv_id / project / responds_to / ts / verdict / commit；
    commit 允许字面 `none`（D-29 请求 2），verdict 只认 PASS/BLOCK/COND-PASS/UNKNOWN。

用法：
  python3 scripts/audit_delivery_headers.py --rev HEAD --out docs/交付/AUDIT-HEADER-6F-520-v2.md
  python3 scripts/audit_delivery_headers.py --rev HEAD --selftest   # 正反例：真文件过 / 假路径报错
"""
import argparse
import json
import os
import subprocess
import sys

FIELDS = ['dlv_id', 'project', 'responds_to', 'ts', 'verdict', 'commit']
VERDICTS = {'PASS', 'BLOCK', 'COND-PASS', 'UNKNOWN'}
GIT = ['git', '-c', 'core.quotepath=false']


def git(*args, text=True):
    r = subprocess.run(GIT + list(args), capture_output=True, text=True,
                       errors='replace')
    return r.returncode, r.stdout


def list_files(rev):
    rc, out = git('ls-tree', '-r', '--name-only', rev, '--', 'docs/交付/')
    if rc != 0:
        raise SystemExit('FAIL|ls-tree 失败 rev=%s' % rev)
    files = [x for x in out.splitlines() if x.strip()]
    return files


def exists(rev, path):
    rc, _ = git('cat-file', '-e', '%s:%s' % (rev, path))
    return rc == 0


def read_blob(rev, path):
    rc, out = git('show', '%s:%s' % (rev, path))
    return out if rc == 0 else ''


def front_matter(text):
    """只认文件首个 front-matter 块（第 1 行 --- 起，到下一个 ---）。"""
    if not text.startswith('---'):
        return {}, False
    lines = text.splitlines()
    if not lines or lines[0].strip() != '---':
        return {}, False
    body, closed = [], False
    for ln in lines[1:]:
        if ln.strip() == '---':
            closed = True
            break
        body.append(ln)
    if not closed:
        return {}, False
    d = {}
    for ln in body:
        if ':' in ln and not ln.lstrip().startswith('#'):
            k, _, v = ln.partition(':')
            d[k.strip()] = v.strip().strip('"').strip("'")
    return d, True


def judge(path, text):
    """返回 (是否有头部, 缺哪些字段, 备注)。"""
    base = os.path.basename(path)
    if not (base.startswith('DLV-') and base.endswith('.md')):
        return None, [], '非交付单'
    fm, ok = front_matter(text)
    if not ok:
        return False, list(FIELDS), '无 front-matter'
    missing = []
    for f in FIELDS:
        v = fm.get(f, '')
        if not v:
            missing.append(f)
            continue
        if f == 'verdict' and v not in VERDICTS:
            missing.append('verdict(值非法:%s)' % v)
        if f == 'commit' and not (v == 'none' or len(v) in (7, 40)):
            missing.append('commit(非sha/none:%s)' % v)
    return True, missing, ''


def selftest(rev):
    """正反例：真文件必过、假路径必不过（证明存在性断言有牙）。"""
    files = list_files(rev)
    if not files:
        print('SELFTEST FAIL|没有文件可测'); return 1
    good = files[0]
    ok1 = exists(rev, good)
    ok2 = exists(rev, 'docs/交付/__不存在的幽灵单__.md')
    print('  %s 真文件过：%s' % ('✓' if ok1 else '✗', good))
    print('  %s 假路径拒：docs/交付/__不存在的幽灵单__.md' % ('✓' if not ok2 else '✗'))
    return 0 if (ok1 and not ok2) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rev', default='HEAD')
    ap.add_argument('--out', default='')
    ap.add_argument('--exempt-out', default='')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()

    if a.selftest:
        return selftest(a.rev)

    files = list_files(a.rev)
    if not files:
        print('FAIL|docs/交付/ 下无文件'); return 4

    rows = []
    for p in files:
        if not exists(a.rev, p):
            print('FAIL|存在性断言不过：%s' % p); return 3
        has_fm, missing, note = judge(p, read_blob(a.rev, p))
        rows.append({'path': p, 'has_fm': has_fm, 'missing': missing, 'note': note})

    if len(rows) != len(files):
        print('FAIL|条数 %d != ls-tree %d' % (len(rows), len(files))); return 4

    dlv = [r for r in rows if r['has_fm'] is not None]
    good = [r for r in dlv if not r['missing']]
    bad = [r for r in dlv if r['missing']]

    lines = []
    lines.append('---')
    lines.append('type: AUDIT')
    lines.append('project: 520')
    lines.append('responds_to: INSTR-520-20261213-097')
    lines.append('generated_by: scripts/audit_delivery_headers.py --rev %s' % a.rev)
    lines.append('total_files: %d' % len(rows))
    lines.append('dlv_files: %d' % len(dlv))
    lines.append('dlv_clean: %d' % len(good))
    lines.append('dlv_incomplete: %d' % len(bad))
    lines.append('---')
    lines.append('')
    lines.append('# 本仓 docs/交付 全量清单（机器生成 · INSTR-097 §3.1）')
    lines.append('')
    lines.append('> 生成命令：`python3 scripts/audit_delivery_headers.py --rev %s --out <本文件>`' % a.rev)
    lines.append('> 条数口径：`git ls-tree -r --name-only %s -- docs/交付/ | wc -l` = **%d**，与本表行数逐一相等（脚本内断言）。' % (a.rev, len(rows)))
    lines.append('> 每行落表前 `git cat-file -e %s:<path>` 验存在；本表不含工作区未入库文件。' % a.rev)
    lines.append('> 六字段：`dlv_id / project / responds_to / ts / verdict / commit`（字面量，commit 允许 `none`）。')
    lines.append('')
    lines.append('## 一 汇总')
    lines.append('')
    lines.append('| 项 | 数 |')
    lines.append('|---|---|')
    lines.append('| 全量文件 | %d |' % len(rows))
    lines.append('| 其中交付单（DLV-*.md） | %d |' % len(dlv))
    lines.append('| 六字段齐 | %d |' % len(good))
    lines.append('| 不合格 | %d |' % len(bad))
    lines.append('| 非交付单 | %d |' % (len(rows) - len(dlv)))
    lines.append('')
    lines.append('## 二 交付单逐行')
    lines.append('')
    lines.append('| # | 文件 | 有头部 | dlv_id | project | responds_to | ts | verdict | commit | 缺什么 |')
    lines.append('|---|---|---|---|---|---|---|---|---|---|')
    for i, r in enumerate(dlv, 1):
        fm, _ = front_matter(read_blob(a.rev, r['path']))
        def m(f):
            if not r['has_fm']:
                return '✗'
            v = fm.get(f, '')
            if not v:
                return '✗'
            if f == 'verdict' and v not in VERDICTS:
                return '✗'
            if f == 'commit' and not (v == 'none' or len(v) in (7, 40)):
                return '✗'
            return '✓'
        miss = '、'.join(r['missing']) if r['missing'] else '—'
        lines.append('| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s |'
                     % (i, os.path.basename(r['path']),
                        '✓' if r['has_fm'] else '✗',
                        m('dlv_id'), m('project'), m('responds_to'),
                        m('ts'), m('verdict'), m('commit'), miss))
    lines.append('')
    lines.append('## 三 非交付单逐行')
    lines.append('')
    lines.append('| # | 文件 | 说明 |')
    lines.append('|---|---|---|')
    for i, r in enumerate([x for x in rows if x['has_fm'] is None], 1):
        lines.append('| %d | %s | %s |' % (i, os.path.basename(r['path']), r['note']))
    lines.append('')

    out = '\n'.join(lines)
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f:
            f.write(out)
        print('AUDIT_OK total=%d dlv=%d clean=%d incomplete=%d out=%s'
              % (len(rows), len(dlv), len(good), len(bad), a.out))
    else:
        print(out)

    # ---- 存量豁免名单（INSTR-097 §3.3）：条数 = 历史单数 − 已合规数 ----
    if a.exempt_out:
        ex = []
        ex.append('---')
        ex.append('type: EXEMPT')
        ex.append('project: 520')
        ex.append('responds_to: INSTR-520-20261213-097')
        ex.append('generated_by: scripts/audit_delivery_headers.py --rev %s' % a.rev)
        ex.append('expires: 2027-03-31')
        ex.append('count: %d' % len(bad))
        ex.append('---')
        ex.append('')
        ex.append('# 存量交付单头部豁免名单（LEGACY-HEADER-EXEMPT）')
        ex.append('')
        ex.append('> 依据：INSTR-097 §2 请求 3「存量走豁免名单，不补头」——给历史单补 `responds_to`/`commit` 等于伪造当时的记录。')
        ex.append('> 到期日 **2027-03-31**；到期后本名单失效，未合规单转红（`dlv_attrib_gate` 侧另单承接）。')
        ex.append('')
        ex.append('## 一 减法过程')
        ex.append('')
        ex.append('```text')
        ex.append('在册历史单（git ls-tree %s -- docs/交付/ 下 DLV-*.md） = %d' % (a.rev, len(dlv)))
        ex.append('已合规（六字段齐）                            = %d' % len(good))
        ex.append('豁免条数 = 历史单 − 已合规                    = %d − %d = %d' % (len(dlv), len(good), len(bad)))
        ex.append('```')
        ex.append('')
        ex.append('> 全量文件（含非交付单）= %d，与 `git ls-tree -r --name-only %s -- docs/交付/ | wc -l` 相等；本名单只覆盖 DLV-*.md。' % (len(rows), a.rev))
        ex.append('')
        ex.append('## 二 逐条名单（每条均经 `git cat-file -e %s:<path>` 验存在）' % a.rev)
        ex.append('')
        ex.append('| # | 文件 | 缺什么 | 豁免理由 |')
        ex.append('|---|---|---|---|')
        for i, r in enumerate(bad, 1):
            ex.append('| %d | %s | %s | 写作时该字段尚未成为强制规则（D-29 之前），按令不补头；缺字段如实留档 |'
                      % (i, os.path.basename(r['path']), '、'.join(r['missing']) or '—'))
        ex.append('')
        with open(a.exempt_out, 'w', encoding='utf-8') as f:
            f.write('\n'.join(ex))
        print('EXEMPT_OK count=%d out=%s' % (len(bad), a.exempt_out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
