#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""装机后三件规则一致性校验 正反 fixture（T2 / v1.71 · rc=6 BOOT_STALE）

正例：正常 --generic-only → rc=0，输出「BOOT_CHECK 三件规则装机一致」
反例①：拷错源（core-8 位置被塞进施工纪律）→ rc=6，输出「内容不符」
反例②：漏拷（core-8 那条 cp_bak 被删）→ rc=6，输出「装机缺件」
正例②：--dry-run 不落盘 → 不触发校验、rc=0

变体脚本必须落在仓根（install.sh 的 ROOT 取自 $0 所在目录），跑完即删。
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
INSTALL = os.path.join(ROOT, 'install.sh')
INSTALL_SRC = open(INSTALL, encoding='utf-8').read()
# fixture 旁路：install.sh 末尾的「bash verify.sh --target $ROOT」是仓级全量自检，
# 与本校验块无关且耗时数分钟（沙箱里还会因 list-user-spaces 无授权而慢），
# 在变体脚本里换成 true，只保留 deploy_generic_user 的装机后校验。
SELFCHECK = 'if bash "$ROOT/verify.sh" --target "$ROOT" >"$_vlog" 2>&1; then'
assert SELFCHECK in INSTALL_SRC, 'verify.sh 自检段未命中'
BASE_SRC = INSTALL_SRC.replace(SELFCHECK, 'if true; then', 1)
# T1-0 挂点②（联网验真 pull_rules）同样与本校验块无关：网络抖动会让它 exit 7 并
# 传导成 BOOT_CHECK 假红，进而触发 precommit_baseline 基线外新增自锁提交。
# 该挂点由 verify/criteria/t10.json（T10-1~5）专验，本 fixture 只旁路变体脚本、不动真 install.sh。
T10_GUARD = '  if [ "$DRY" = 0 ] && [ -f "$ROOT/protocol/bin/pull_rules.sh" ]; then'
assert T10_GUARD in INSTALL_SRC, 'T1-0 规则新鲜度挂点未命中'
BASE_SRC = BASE_SRC.replace(T10_GUARD, '  if false; then', 1)

LINE1 = '  cp_bak "$ROOT/通用层/rules/core-8.md" "$USER_DIR/rules/core-8.md"\n'

ok = 0
total = 0


def run_install(home, script=INSTALL, extra=()):
    env = os.environ.copy()
    env['HOME'] = home
    p = subprocess.run(['bash', script, '--generic-only'] + list(extra),
                       capture_output=True, text=True, env=env, cwd=ROOT, timeout=180)
    return p.returncode, p.stdout + p.stderr


def variant(name, src):
    path = os.path.join(ROOT, name)
    open(path, 'w', encoding='utf-8').write(src)
    os.chmod(path, 0o755)
    return path


def case(name, rc, out, want_rc, must=(), must_not=()):
    global ok, total
    total += 1
    good = rc == want_rc and all(m in out for m in must) and not any(m in out for m in must_not)
    print(f'[{"ok" if good else "fail"}] {name}: rc={rc} want={want_rc}')
    if not good:
        tail = '\n'.join(out.strip().splitlines()[-6:])
        print('    tail:', tail.replace('\n', ' | ')[:400])
    ok += good


dirty = subprocess.run(['git', 'status', '--short'], cwd=ROOT, capture_output=True, text=True).stdout
variants = []

try:
    # 1 正例
    vb = variant('.t_boot_var_base.sh', BASE_SRC)
    variants.append(vb)
    h1 = tempfile.mkdtemp()
    rc, out = run_install(h1, script=vb)
    case('正例 正常装机', rc, out, 0, must=('BOOT_CHECK 三件规则装机一致',))
    # 装机产物核对
    total += 1
    okdir = os.path.isdir(os.path.join(h1, '.codebuddy', 'rules'))
    print(f'[{"ok" if okdir else "fail"}] 装机目录存在: {okdir}')
    ok += okdir

    # 2 反例：拷错源（core-8 的目标位置塞进施工纪律的内容）
    bad = BASE_SRC.replace(
        LINE1,
        '  cp_bak "$ROOT/通用层/rules/施工纪律.md" "$USER_DIR/rules/core-8.md"\n', 1)
    assert bad != BASE_SRC
    v = variant('.t_boot_var_bad.sh', bad)
    variants.append(v)
    h2 = tempfile.mkdtemp()
    rc, out = run_install(h2, script=v)
    case('反例 拷错源 → 内容不符', rc, out, 6,
         must=('内容不符', 'BOOT_STALE', 'rc=6'))

    # 3 反例：漏拷（删掉 core-8 那条 cp_bak）
    miss = BASE_SRC.replace(LINE1, '', 1)
    assert miss != BASE_SRC
    v2 = variant('.t_boot_var_miss.sh', miss)
    variants.append(v2)
    h3 = tempfile.mkdtemp()
    rc, out = run_install(h3, script=v2)
    case('反例 漏拷 → 装机缺件', rc, out, 6,
         must=('装机缺件', 'BOOT_STALE'))

    # 4 正例：dry-run 不落盘、不触发校验
    h4 = tempfile.mkdtemp()
    rc, out = run_install(h4, script=vb, extra=('--dry-run',))
    case('正例 dry-run 跳过校验', rc, out, 0,
         must_not=('BOOT_STALE', 'rc=6'))

finally:
    for v in variants:
        try:
            os.remove(v)
        except OSError:
            pass
    for h in (h1 if 'h1' in dir() else None,):
        pass

# 收尾：确认仓内没有被 fixture 弄脏（除允许的既有改动外）
after = subprocess.run(['git', 'status', '--short'], cwd=ROOT, capture_output=True, text=True).stdout
new_files = [ln for ln in after.splitlines() if ln.strip() and ln not in dirty.splitlines()]
if new_files:
    print('  ⚠ 测试留下改动：', new_files[:6])
    for ln in new_files:
        f = ln[3:].strip()
        p = os.path.join(ROOT, f)
        if ln.startswith('??') and os.path.isfile(p) and '.t_boot_var' not in f:
            os.remove(p)

print(f'\n{ok}/{total} passed')
sys.exit(0 if ok == total else 1)
