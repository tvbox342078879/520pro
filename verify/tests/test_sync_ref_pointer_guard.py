#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""INSTR-520-20261230-SYNCREFGUARD G-4：sync_ref.py 指针页仓裸 --write 护栏回归。

反例（G-1）：指针页仓（正文含「正文不在这里」或「指针页」且 <6000B，且 ref.pointer_*
尚未同步）跑裸 --write 必须 rc≠0、拒绝并提示 --from-git，四字段 full_* 逐字不变。
正例（G-2）：全文仓（>6000B，即使正文提及「指针页」字样）裸 --write 行为不变 rc=0。
正例（G-3）：--from-git <真源仓>@<rev> --write 在指针页仓正常 rc=0，full_* 取自真源。

全部用 subprocess 起独立进程跑真脚本，不 import 函数直调（判定真源 §5①）。
用法：python3 verify/tests/test_sync_ref_pointer_guard.py
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(REPO, 'protocol', 'bin', 'sync_ref.py')
FIELDS = ('semver', 'full_sha256', 'full_sha1', 'full_bytes', 'rules_blob')
FAILS = []


def check(name, cond, detail=''):
    print(('  ✓ ' if cond else '  ✗ ') + name + ('' if cond else '  ← ' + detail))
    if not cond:
        FAILS.append(name)


def make_repo(root, rules_text, pointer_unknown=False):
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
        'pointer_sha256': '9aa9849b1b7b' if pointer_unknown else hashlib.sha256(data).hexdigest(),
        'pointer_bytes': 5037 if pointer_unknown else len(data),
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
    return subprocess.run([sys.executable, SCRIPT, *args],
                          capture_output=True, text=True)


def main():
    with tempfile.TemporaryDirectory(prefix='sync_ref_guard_') as td:
        # G-1 反例：模拟审计侧踩坑现场——hub 指针页 + pointer_* 尚未同步
        ptr = os.path.join(td, 'pointer_repo')
        ptr_ref = make_repo(
            ptr,
            'rules_version: v1.72\n# 指针页\n正文不在这里。规则摘要截断，全文见真源仓；'
            '本页仅是指针页（5023B / b8fb01bf）。\n',
            pointer_unknown=True,
        )
        before = read_fields(ptr_ref)
        r = run('--write', '--hub', ptr)
        after = read_fields(ptr_ref)
        check('G-1 指针页仓裸 --write 拒绝（rc≠0）', r.returncode != 0,
              f'rc={r.returncode} stdout={r.stdout.strip()[:120]}')
        check('G-1 提示含「指针页仓不得用 --write 写 full_*」与 --from-git',
              '指针页仓不得用 --write 写 full_*' in (r.stdout + r.stderr)
              and '--from-git' in (r.stdout + r.stderr),
              (r.stdout + r.stderr).strip()[:200])
        check('G-1 四字段 full_* 逐字相等（零变动）', before == after,
              f'before={before} after={after}')
        check('G-1 不输出 REF_WRITTEN', 'REF_WRITTEN' not in r.stdout)

        # G-2 正例：全文仓（>6000B，正文刻意含指针字样，验证体积上限不误伤）
        full = os.path.join(td, 'full_repo')
        full_text = ('rules_version: v1.72\n# 全文真源\n'
                     + '本段说明指针页与正文不在这里的口径差异。\n' * 120)
        # 全文仓的 pointer_* 记的是另侧指针页指纹，不等于全文实算值
        full_ref = make_repo(full, full_text, pointer_unknown=True)
        subprocess.run(['git', '-C', full, 'init', '-q'], check=True)
        subprocess.run(['git', '-C', full, 'add', '-A'], check=True)
        subprocess.run(['git', '-C', full, '-c', 'user.name=t', '-c', 'user.email=t@t',
                        'commit', '-qm', 'init'], check=True, capture_output=True)
        r2 = run('--write', '--hub', full)
        after2 = read_fields(full_ref)
        check('G-2 全文仓裸 --write rc=0 且输出 REF_WRITTEN',
              r2.returncode == 0 and 'REF_WRITTEN' in r2.stdout,
              f'rc={r2.returncode} {r2.stdout.strip()[:160]} {r2.stderr.strip()[:160]}')
        check('G-2 全文仓 full_sha256 刷为内容实算',
              after2['full_sha256'] == hashlib.sha256(full_text.encode('utf-8')).hexdigest()
              and after2['full_bytes'] == len(full_text.encode('utf-8')),
              str(after2))

        # G-3 正例：--from-git 在指针页仓仍正常写 full_*
        r3 = run('--from-git', f'{full}@HEAD', '--write', '--hub', ptr)
        after3 = read_fields(ptr_ref)
        check('G-3 指针页仓 --from-git --write rc=0',
              r3.returncode == 0 and 'REF_WRITTEN' in r3.stdout,
              f'rc={r3.returncode} {r3.stdout.strip()[:160]} {r3.stderr.strip()[:160]}')
        check('G-3 full_* 取自真源全文而非本地指针页',
              after3['full_sha256'] == hashlib.sha256(full_text.encode('utf-8')).hexdigest()
              and after3['full_bytes'] == len(full_text.encode('utf-8')),
              str(after3))

    print('结果：%d ✓ / %d ✗' % (10 - len(FAILS), len(FAILS)))
    return 1 if FAILS else 0


if __name__ == '__main__':
    sys.exit(main())
