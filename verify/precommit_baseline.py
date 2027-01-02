#!/usr/bin/env python3
"""pre-commit ④ 基线对比层（INSTR-520-20261215-108 §108-1）

职责：不改判定内核（verify.sh 的 PASS/FAIL/退出码语义一字不动），只在其外层
加一层「基线对比」——
  · 首次运行：把当前红项逐条存成指纹基线（含 37 WARN + archive 欠账 + 既有 test 红）。
  · 之后运行：既存红照常打印、照常计数，但不阻断；只有「基线之外的新增红」才 FAIL rc=2。

指纹口径（行级，非文件级）：取红项描述行去掉末尾 "[基线外新增]" 标记后的
sha1 前 16。这样既存红的措辞/数量变化只要内容未变就仍命中基线；新注入的红
（A2 用 VERIFY_INJECT_FAIL 造一条必红项）因内容不在基线 → 判新增红 → rc=2。

用法（由 hooks/pre-commit ④ 调用）：
  python3 verify/precommit_baseline.py --target <ROOT> [--check]
    --check   对比模式：读基线，拦新增红（默认；基线不存在则 fail-closed 拒绝）
    无 --check：首次建基线模式（仅显式调用，用完删开关）

退出码：0=无新增红 / 2=有新增红或基线缺失（fail-closed）/ 1=脚本自身异常。
"""
import hashlib
import json
import os
import re
import subprocess
import sys

BASELINE_NAME = 'precommit.baseline'
MARKER = '[基线外新增]'


def red_lines(text):
    """从 verify.sh --repo-only 输出里抽红项描述行。

    verify.sh 红项形如「  ✗ <desc> [基线外新增]」（可能带更深缩进的子项）。
    只排除两类非判据行：① 顶层结论「✗ 自检未通过…」②「✗ --strict：WARN…」自证行。
    数字规范化（37/1/14→N）：欠账数、commit 数会随时间变，规范化后指纹才稳定，
    避免存量红因计数漂移被误判成新增红。
    """
    out = []
    # verify.sh 末尾会回显「上一轮定的下一步（真源 git log -1）」的 Next: 文案；
    # 那是提交说明文本（如「28✓/0✗」），不是判据红项。曾因该回显含 ✗ 被抽成
    # 「且远端 main=HEAD」基线外新增红，令 amend 修文案本身也被阻断（先有鸡后有蛋）。
    # 只跳过这段回显（至汇总分隔线止），真红项全在其前、汇总行仍照常抽取。
    in_next_echo = False
    for ln in text.splitlines():
        if '上一轮定的下一步（真源 git log -1）：' in ln:
            in_next_echo = True
            continue
        if in_next_echo:
            if ln.startswith('===='):
                in_next_echo = False
            else:
                continue
        if '✗' not in ln:
            continue
        desc = ln.split('✗', 1)[1].strip()
        if not desc:
            continue
        if desc.startswith('自检未通过') or desc.startswith('--strict'):
            continue
        desc = desc.replace(MARKER, '').strip()
        desc = re.sub(r'\d+', 'N', desc)   # 计数漂移归一
        out.append(desc)
    return out


def fp(desc):
    return hashlib.sha1(desc.encode('utf-8')).hexdigest()[:16]


def run_verify(target):
    p = subprocess.run(['bash', 'verify.sh', '--repo-only', '--target', target],
                       cwd=target, capture_output=True, text=True, timeout=300)
    return p.returncode, p.stdout + p.stderr


def main():
    argv = sys.argv[1:]
    target = '.'
    if '--target' in argv:
        i = argv.index('--target')
        target = argv[i + 1] if i + 1 < len(argv) else '.'
    check = '--check' in argv
    target = os.path.abspath(target)
    bl = os.path.join(target, 'verify', BASELINE_NAME)

    rc, out = run_verify(target)
    cur = red_lines(out)
    print('[precommit-baseline] verify.sh rc=%d，红项 %d 条' % (rc, len(cur)))
    for d in cur:
        print('  · ' + d)

    if not check:
        # 首次建基线：写 <sha1>|<描述>
        with open(bl, 'w', encoding='utf-8') as f:
            f.write('# precommit ④ 存量红指纹基线 · INSTR-520-20261215-108\n')
            f.write('# 格式 <sha1前16>|<红项描述>；命中=存量放行，未命中=新增红 rc=2\n')
            for d in cur:
                f.write('%s|%s\n' % (fp(d), d))
        print('[precommit-baseline] 基线已写入 %s（%d 条）' % (bl, len(cur)))
        return 0

    if not os.path.isfile(bl):
        print('[precommit-baseline] ✗ 基线缺失（fail-closed）：%s' % bl)
        return 2

    base = set()
    with open(bl, encoding='utf-8') as f:
        for ln in f:
            ln = ln.rstrip('\n')
            if not ln or ln.startswith('#') or '|' not in ln:
                continue
            h, _ = ln.split('|', 1)
            base.add(h.strip())

    # 真源联动（M1）：verify.sh 对命中 verify/baseline.json kind=env 的欠账行
    # 会打 [基线env: BL-xxx] 标记（verify.sh:_bl_classify→no()），属环境缺件
    # （B-02 无法判定），不是本仓新增工程红。red_lines 已把数字归一成 N，故
    # match 也要同样归一后再比。
    def _norm(s):
        return re.sub(r'\d+', 'N', s)

    env_matches = []
    bj = os.path.join(target, 'verify', 'baseline.json')
    if os.path.isfile(bj):
        try:
            for it in (json.load(open(bj, encoding='utf-8')).get('items') or []):
                if it.get('kind') == 'env' and it.get('match'):
                    env_matches.append(_norm(str(it['match'])))
        except Exception:
            env_matches = []

    def _is_env(d):
        if '[基线env:' in d:
            return True
        return any(m in d for m in env_matches)

    new = [d for d in cur if fp(d) not in base and not _is_env(d)]
    env_skipped = [d for d in cur if fp(d) not in base and _is_env(d)]
    if env_skipped:
        print('[precommit-baseline] 环境欠账豁免 %d 条（依据 verify/baseline.json kind=env）' % len(env_skipped))
        for d in env_skipped:
            print('    ~ %s' % d)
    print('[precommit-baseline] 基线 %d 条，本次新增 %d 条' % (len(base), len(new)))
    if new:
        print('[precommit-baseline] ✗ 基线外新增红项（阻断提交）：')
        for d in new:
            print('    + %s' % d)
        return 2
    print('[precommit-baseline] ✓ 无新增红（既存红已打印，不阻断）')
    return 0


def selftest():
    """正反例：Next 回显文本不误报；真红注入仍拦；汇总行仍抽取。"""
    sample = "\n".join([
        '  · test_env_anchor 失败——详情: pythonN verify/tests/test_env_anchor.py',
        '--------------------------------------------',
        '上一轮定的下一步（真源 git log -1）：',
        '  test_handoff 28✓/0✗ 且远端 main=HEAD',
        '============================================',
        '汇总：✓ 通过 ／ ✗ 失败 2 ／ · 不适用或无法判定 2 ／ 债 0（基线内不阻断）',
    ])
    got = red_lines(sample)
    ok1 = all('且远端' not in d for d in got)
    ok2 = any('失败 N ／' in d for d in got)
    bad = '  ✗ [注入] 真红新增\n' + sample
    got_bad = red_lines(bad)
    ok3 = any('[注入] 真红新增' in d for d in got_bad)
    base = {fp('test_env_anchor 失败——详情: pythonN verify/tests/test_env_anchor.py'),
            fp('失败 N ／ · 不适用或无法判定 N ／ 债 N（基线内不阻断）')}
    ok4 = [d for d in got if fp(d) not in base] == []
    ok5 = [d for d in got_bad if fp(d) not in base] != []
    for name, cond in [('Next 回显不误抽', ok1), ('汇总行仍抽取', ok2),
                       ('真红注入仍抽取', ok3), ('正例基线无新增', ok4), ('反例新增必拦', ok5)]:
        print(('  ✓ ' if cond else '  ✗ ') + name)
    return 0 if all([ok1, ok2, ok3, ok4, ok5]) else 1


if __name__ == '__main__':
    try:
        if '--selftest' in sys.argv:
            sys.exit(selftest())
        sys.exit(main())
    except Exception as e:
        print('[precommit-baseline] 脚本异常（无法判定）：%s' % e, file=sys.stderr)
        sys.exit(1)
