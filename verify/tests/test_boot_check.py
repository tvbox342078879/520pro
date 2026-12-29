#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""install.sh 装机后校验（BOOT_STALE / rc=6）正反 fixture（D-26 附八 · v1.71）

为什么要有这个测试：`cp_bak` 的失败是**安静**的。权限不对、磁盘满、目标被别的东西占着，
都能让"仓里已经是 v1.71、用户级还是 v1.68"，而 `rules_gate.sh` 在仓里照样全绿。
平台真正读的是用户级那份，仓里绿没有意义——这是最安静的坏法。

本测试证明三件事：
  ① 正常装机 → 打 `BOOT_CHECK 三件规则装机一致`，不报 BOOT_STALE
  ② 拷错了源（内容不符）→ `BOOT_STALE 内容不符`，**退出码 6**
  ③ 漏拷一件（缺件）→ `BOOT_STALE 装机缺件`，**退出码 6**

跑真实 install.sh（`--generic-only`，只装通用层，不碰 TVBox），HOME 隔离到临时目录。
注意：install.sh 会写仓内 `verify/delivery_debt.json`、`verify/病号映射表.json`，
本测试跑前备份、跑后还原，不留痕。

用法：python3 verify/tests/test_boot_check.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INSTALL = os.path.join(REPO, 'install.sh')
SIDE_EFFECTS = ['verify/delivery_debt.json', 'verify/病号映射表.json']
PASS, FAIL = [], []


def check(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('  ✓ ' if cond else '  ✗ ') + name + ('' if cond else '  ← ' + str(detail)[:300]))


def run_install(script, home, timeout=90):
    """跑装机，只要抓到第一条 BOOT_* 就收工（后面 verify.sh 很慢，与本判据无关）。"""
    env = dict(os.environ)
    env['HOME'] = home
    env.pop('RULES_SRC', None)
    p = subprocess.Popen(['bash', script, '--generic-only'],
                         cwd=REPO, env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True)
    try:
        out = p.communicate(timeout=timeout)[0] or ''
    except subprocess.TimeoutExpired:
        p.kill()
        out = (p.communicate()[0] or '')
    return p.returncode, out


def make_variant(name, old, new):
    """在仓根造一份改过的 install.sh（ROOT 仍是仓根，才能装真的通用层）。"""
    src = open(INSTALL, encoding='utf-8').read()
    assert old in src, 'variator 找不到要替换的行：%s' % old[:60]
    dst = os.path.join(REPO, name)
    open(dst, 'w', encoding='utf-8').write(src.replace(old, new, 1))
    os.chmod(dst, 0o755)
    return dst


def main():
    backups = {}
    for rel in SIDE_EFFECTS:
        p = os.path.join(REPO, rel)
        if os.path.exists(p):
            backups[rel] = open(p, 'rb').read()
    tmp = tempfile.mkdtemp()
    variants = []
    try:
        # ① 正例：正常装机
        h1 = os.path.join(tmp, 'h1'); os.makedirs(h1)
        rc, out = run_install(INSTALL, h1, timeout=90)
        check('正例 正常装机 → 打 BOOT_CHECK 且无 BOOT_STALE',
              'BOOT_CHECK 三件规则装机一致' in out and 'BOOT_STALE' not in out,
              out[-300:])
        dst = os.path.join(h1, '.codebuddy', 'rules')
        check('正例 用户级三件规则都落盘', all(os.path.exists(os.path.join(dst, f))
                                        for f in ('core-8.md', '施工纪律.md', '判定真源.md')), dst)

        # ② 反例：拷错源（core-8 位置放施工纪律）→ 内容不符 rc=6
        v1 = make_variant('.tmp_install_bad_content.sh',
                          'cp_bak "$ROOT/通用层/rules/core-8.md" "$USER_DIR/rules/core-8.md"',
                          'cp_bak "$ROOT/通用层/rules/施工纪律.md" "$USER_DIR/rules/core-8.md"')
        variants.append(v1)
        h2 = os.path.join(tmp, 'h2'); os.makedirs(h2)
        rc, out = run_install(v1, h2, timeout=60)
        check('反例 拷错源 → BOOT_STALE 内容不符 且 rc=6',
              rc == 6 and 'BOOT_STALE 内容不符' in out, 'rc=%s %s' % (rc, out[-300:]))

        # ③ 反例：漏拷一件 → 缺件 rc=6
        v2 = make_variant('.tmp_install_miss.sh',
                          'cp_bak "$ROOT/通用层/rules/判定真源.md" "$USER_DIR/rules/判定真源.md"',
                          ': 故意不拷（模拟 cp_bak 静默失败）')
        variants.append(v2)
        h3 = os.path.join(tmp, 'h3'); os.makedirs(h3)
        rc, out = run_install(v2, h3, timeout=60)
        check('反例 漏拷一件 → BOOT_STALE 装机缺件 且 rc=6',
              rc == 6 and 'BOOT_STALE 装机缺件' in out, 'rc=%s %s' % (rc, out[-300:]))
    finally:
        for v in variants:
            try: os.remove(v)
            except OSError: pass
        for rel, data in backups.items():
            open(os.path.join(REPO, rel), 'wb').write(data)
        shutil.rmtree(tmp, ignore_errors=True)

    print('\n结果：正反 %d/%d 通过' % (len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print('失败：' + '; '.join(FAIL))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
