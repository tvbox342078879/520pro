#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""INSTR-520-20261230-SYNCREFGUARD 修订版 G-1/G-1b/G-2~G-6 守卫回归。

G-1  共享常量同源：mk_pointer.py 与 sync_ref.py 共同引用 protocol/bin/pointer_mark.py，
     且另有不看 RULES.ref.json 的硬判据（<6000B + 摘要截断，全文见私有仓）。
G-6  常量同源护栏：mk_pointer.HEADER 与 POINTER_HEADER 逐字相等，改 HEADER 一字即翻红。
G-5  真 bug 反例 A：pointer_* 故意写过期值（5037 / 9aa9849b…）、正文无「本页为指针页」
     → 裸 --write 必须被拒、rc≠0、四字段零变动；旧代码上红、新代码上绿。
G-1b/G-4  拒绝且四字段前后逐字相等（真断言，非空壳）。
G-2  全文仓（>6000B，正文刻意含指针字样）裸 --write 行为不变 rc=0。
G-3  --from-git 在指针页仓与全文仓均正常 rc=0。

全部用 subprocess 起独立进程跑真脚本（判定真源 §5①）；同源断言用 importlib 读真模块。
用法：
  python3 verify/tests/test_sync_ref_pointer_guard.py
  SYNC_REF_SCRIPT=/tmp/old_sync_ref.py python3 verify/tests/test_sync_ref_pointer_guard.py
    ↑ G-5 双向自证：指向改造前 sync_ref.py 时反例 A 必须红
"""
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BIN = os.path.join(REPO, 'protocol', 'bin')
SCRIPT = os.environ.get('SYNC_REF_SCRIPT') or os.path.join(BIN, 'sync_ref.py')
MK_POINTER = os.path.join(BIN, 'mk_pointer.py')
FIELDS = ('semver', 'full_sha256', 'full_sha1', 'full_bytes', 'rules_blob')
FAILS = []
TOTAL = 0


def check(name, cond, detail=''):
    global TOTAL
    TOTAL += 1
    print(('  ✓ ' if cond else '  ✗ ') + name + ('' if cond else '  ← ' + detail))
    if not cond:
        FAILS.append(name)


def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def make_repo(root, rules_text, stale_pointer=True):
    os.makedirs(os.path.join(root, 'protocol'), exist_ok=True)
    with open(os.path.join(root, 'protocol', 'DELIVERY-RULES.md'), 'w', encoding='utf-8') as f:
        f.write(rules_text)
    data = rules_text.encode('utf-8')
    ref = {
        'schema': 'rules-ref/v1',
        'semver': 'v1.72',
        'full_sha256': 'f0097df278e543339cafb780231026016f3bcb50617d9fdadbd8407c25088238',
        'full_sha1': '2fd82e883cb17d96c6c249c2cf311d83f55ce10a',
        'full_bytes': 147136,
        'rules_blob': '2fd82e883cb17d96c6c249c2cf311d83f55ce10a',
        'pointer_sha256': '9aa9849b1b7b' if stale_pointer else hashlib.sha256(data).hexdigest(),
        'pointer_bytes': 5037 if stale_pointer else len(data),
    }
    ref_path = os.path.join(root, 'protocol', 'RULES.ref.json')
    with open(ref_path, 'w', encoding='utf-8') as f:
        json.dump(ref, f, ensure_ascii=False, indent=2)
        f.write('\n')
    return ref_path


def read_fields(ref_path):
    d = json.load(open(ref_path, encoding='utf-8'))
    return {k: d[k] for k in FIELDS}


def run(*args):
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True)


def main():
    marks = load_mod('pointer_mark', os.path.join(BIN, 'pointer_mark.py'))
    mk = load_mod('mk_pointer', MK_POINTER)

    # G-1 同源断言（含 G-6：改 mk_pointer.py HEADER 一个字即红）
    check('G-1 POINTER_MARK 等于 mk_pointer.HEADER 实际首行输出',
          marks.POINTER_MARK == mk.HEADER.splitlines()[0] == '# 规则正文（指针页）',
          f'POINTER_MARK={marks.POINTER_MARK!r} HEADER[0]={mk.HEADER.splitlines()[0]!r}')
    check('G-6 mk_pointer.HEADER 与共享常量 POINTER_HEADER 逐字同源',
          mk.HEADER == marks.POINTER_HEADER
          and marks.POINTER_BODY in mk.HEADER
          and marks.POINTER_TRUNC_MARK == '摘要截断，全文见私有仓',
          '改 HEADER 一字或两处各写一份字面量即翻红')
    src = open(SCRIPT, encoding='utf-8').read()
    check('G-1 sync_ref.py 从共享常量引用，无独立 POINTER_MARK 字面量',
          'from pointer_mark import' in src
          and "POINTER_MARK = '" not in src
          and "POINTER_MARK = \"" not in src)

    with tempfile.TemporaryDirectory(prefix='sync_ref_guard_') as td:
        # G-1 正证：真生成器产物（含长 note 触发「摘要截断，全文见私有仓」）
        full_src = os.path.join(td, 'full_src.md')
        long_note = ('rules_version_note: v1.72（' + '说明' * 100 + '）')
        full_text = ('rules_version: v1.72\n' + long_note + '\n'
                     + '# 规则正文\n\n## D-01 示例\n' + '判据正文。\n' * 300)
        with open(full_src, 'w', encoding='utf-8') as f:
            f.write(full_text)
        gen = subprocess.run([sys.executable, MK_POINTER, '--from', full_src, '--print'],
                             capture_output=True, text=True, check=True).stdout
        check('G-1 生成器实际输出含共享标记与不依赖 ref 的截断硬判据串',
              marks.POINTER_MARK in gen and marks.POINTER_TRUNC_MARK in gen
              and len(gen.encode('utf-8')) < marks.POINTER_SIZE_LIMIT)

        ptr_gen = os.path.join(td, 'pointer_gen')
        ptr_gen_ref = make_repo(ptr_gen, gen, stale_pointer=True)
        before = read_fields(ptr_gen_ref)
        r = run('--write', '--hub', ptr_gen)
        check('G-1 真生成器指针页（ref.pointer_* 过期）裸 --write 被拒 rc≠0',
              r.returncode != 0, f'rc={r.returncode} out={r.stdout.strip()[:120]}')
        check('G-1 真生成器指针页四字段零变动', before == read_fields(ptr_gen_ref))

        # G-5 反例 A + G-1b + G-4：复现昨夜真 bug 的现场
        #   pointer_* 过期值 5037 / 9aa9849b… + 正文刻意不含「本页为指针页」
        ptr = os.path.join(td, 'pointer_repo')
        ptr_text = ('rules_version: v1.72\n'
                    'rules_version_note: v1.72（' + '说明' * 100 + '）\n'
                    '# 指针页\n**正文不在这里。** 规则摘要截断，全文见私有仓；'
                    '本页仅是指针页（5023B / b8fb01bf）。\n')
        ptr_ref = make_repo(ptr, ptr_text, stale_pointer=True)
        before = read_fields(ptr_ref)
        r = run('--write', '--hub', ptr)
        after = read_fields(ptr_ref)
        err = r.stdout + r.stderr
        check('G-5 反例A 过期 pointer_* + 无死字符串 → 裸 --write 拒绝 rc≠0（旧代码红/新代码绿）',
              r.returncode != 0, f'rc={r.returncode} stdout={r.stdout.strip()[:120]}')
        check('G-1b 提示含 POINTER_PAGE_GUARD 与 --from-git',
              'POINTER_PAGE_GUARD' in err and '--from-git' in err, err.strip()[:200])
        check('G-4/G-1b 反例执行前后 full_sha256 逐字相等（四字段零变动）',
              before == after and before['full_sha256'] == after['full_sha256'],
              f'before={before} after={after}')
        check('G-1b 不输出 REF_WRITTEN', 'REF_WRITTEN' not in r.stdout)

        # G-2 正例：全文仓（>6000B，正文刻意含指针字样与死字符串）不误伤
        full = os.path.join(td, 'full_repo')
        full_text = ('rules_version: v1.72\n# 全文真源\n'
                     '本段说明指针页与正文不在这里的口径差异，且本页为指针页仅作措辞对比。\n' * 120)
        full_ref = make_repo(full, full_text, stale_pointer=True)
        subprocess.run(['git', '-C', full, 'init', '-q'], check=True)
        subprocess.run(['git', '-C', full, 'add', '-A'], check=True)
        subprocess.run(['git', '-C', full, '-c', 'user.name=t', '-c', 'user.email=t@t',
                        'commit', '-qm', 'init'], check=True, capture_output=True)
        r2 = run('--write', '--hub', full)
        after2 = read_fields(full_ref)
        check('G-2 全文仓裸 --write rc=0 且输出 REF_WRITTEN',
              r2.returncode == 0 and 'REF_WRITTEN' in r2.stdout,
              f'rc={r2.returncode} {r2.stdout.strip()[:160]} {r2.stderr.strip()[:160]}')
        check('G-2 全文仓 full_sha256/full_bytes 刷为内容实算',
              after2['full_sha256'] == hashlib.sha256(full_text.encode('utf-8')).hexdigest()
              and after2['full_bytes'] == len(full_text.encode('utf-8')), str(after2))

        # G-3 正例：--from-git 在指针页仓与全文仓均正常
        r3 = run('--from-git', f'{full}@HEAD', '--write', '--hub', ptr)
        after3 = read_fields(ptr_ref)
        check('G-3a 指针页仓 --from-git --write rc=0',
              r3.returncode == 0 and 'REF_WRITTEN' in r3.stdout,
              f'rc={r3.returncode} {r3.stdout.strip()[:160]} {r3.stderr.strip()[:160]}')
        check('G-3a full_* 取自真源全文而非本地指针页',
              after3['full_sha256'] == hashlib.sha256(full_text.encode('utf-8')).hexdigest()
              and after3['full_bytes'] == len(full_text.encode('utf-8')), str(after3))
        r4 = run('--from-git', f'{full}@HEAD', '--write', '--hub', full)
        check('G-3b 全文仓 --from-git --write rc=0',
              r4.returncode == 0 and 'REF_WRITTEN' in r4.stdout,
              f'rc={r4.returncode} {r4.stdout.strip()[:160]} {r4.stderr.strip()[:160]}')

    print('结果：%d ✓ / %d ✗' % (TOTAL - len(FAILS), len(FAILS)))
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
