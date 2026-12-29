#!/usr/bin/env python3
"""sync_ref.py 正反 fixture（T1 / D-26 附八④）

正例：ref 与正文一致 → rc=0
反例：任一字段漂移 → rc=3 且点名到字段
另验：--write 能对齐、不漏字段、--json 可解析、缺件 rc=2
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SYNC = os.path.join(ROOT, 'protocol', 'bin', 'sync_ref.py')

BODY = """# 交付纪律 v1（唯一真源）

rules_version: v1.71
rules_version_note: fixture 用，不是真源。
"""

ok = 0
total = 0


def make_repo(tmp, body=BODY, ref_override=None, drop=None):
    os.makedirs(os.path.join(tmp, 'protocol'), exist_ok=True)
    rp = os.path.join(tmp, 'protocol', 'DELIVERY-RULES.md')
    with open(rp, 'w', encoding='utf-8') as f:
        f.write(body)
    data = body.encode('utf-8')
    sha256 = hashlib.sha256(data).hexdigest()
    sha1 = hashlib.sha1(data).hexdigest()
    ref = {
        'schema': 'rules-ref/v1',
        'semver': 'v1.71',
        'full_sha256': sha256,
        'full_sha1': sha1,
        'full_bytes': len(data),
        'rules_blob': sha1,
        'source_repo': 'tvbox342078879/520pro',
        'parts': {'author': {'sha256': 'deadbeef', 'bytes': 1}},
        'note': 'fixture note 必须被 --write 保留',
        'pointer_sha256': 'cafebabe',
        'updated_at': '2026-01-01T00:00:00+0800',
    }
    if ref_override:
        ref.update(ref_override)
    if drop == 'ref':
        return rp
    with open(os.path.join(tmp, 'protocol', 'RULES.ref.json'), 'w', encoding='utf-8') as f:
        json.dump(ref, f, ensure_ascii=False, indent=2)
    return rp


def run(args):
    p = subprocess.run([sys.executable, SYNC] + args, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def case(name, args, want_rc, want_in=None, extra=None):
    global ok, total
    total += 1
    rc, out = run(args)
    good = rc == want_rc and (want_in is None or want_in in out)
    if good and extra:
        good = extra(out)
    print(f'[{"ok" if good else "fail"}] {name}: rc={rc} want={want_rc}')
    if not good:
        print('    out:', out.strip().replace('\n', ' | ')[:300])
    ok += good


# 1 正例
t = tempfile.mkdtemp()
make_repo(t)
case('正例 一致', ['--hub', t], 0, 'REF_OK')

# 2 sha256 漂移
make_repo(t, ref_override={'full_sha256': '0' * 64})
case('反例 sha256 漂移', ['--hub', t], 3, 'field=full_sha256')

# 3 sha1 漂移
make_repo(t, ref_override={'full_sha1': '0' * 40})
case('反例 sha1 漂移', ['--hub', t], 3, 'field=full_sha1')

# 4 bytes 漂移
make_repo(t, ref_override={'full_bytes': 999})
case('反例 bytes 漂移', ['--hub', t], 3, 'field=full_bytes')

# 5 semver 漂移
make_repo(t, ref_override={'semver': 'v1.70'})
case('反例 semver 漂移', ['--hub', t], 3, 'field=semver')

# 6 缺正文
t6 = tempfile.mkdtemp()
make_repo(t6)
os.remove(os.path.join(t6, 'protocol', 'DELIVERY-RULES.md'))
case('反例 缺正文', ['--hub', t6], 2, 'RULES_MISSING')

# 7 缺 ref
t7 = tempfile.mkdtemp()
make_repo(t7)
os.remove(os.path.join(t7, 'protocol', 'RULES.ref.json'))
case('反例 缺 ref', ['--hub', t7], 2, 'REF_MISSING')

# 8 --write 对齐 + 9 保留其他字段
t8 = tempfile.mkdtemp()
make_repo(t8, ref_override={'full_sha256': '0' * 64, 'semver': 'v1.70'})
rc_w, out_w = run(['--hub', t8, '--write'])
case('正例 --write 成功', ['--hub', t8, '--check'], 0, 'REF_OK')
ref8 = json.load(open(os.path.join(t8, 'protocol', 'RULES.ref.json'), encoding='utf-8'))
case('判据 --write 保留 parts/note/pointer',
     ['--hub', t8], 0, 'REF_OK',
     extra=lambda _: ref8.get('parts', {}).get('author', {}).get('sha256') == 'deadbeef'
     and ref8.get('note') == 'fixture note 必须被 --write 保留'
     and ref8.get('pointer_sha256') == 'cafebabe')

# 10 --json 可解析
t10 = tempfile.mkdtemp()
make_repo(t10, ref_override={'full_bytes': 1})
total += 1
rc, out = run(['--hub', t10, '--json'])
try:
    j = json.loads(out)
    good = rc == 3 and j['ok'] is False and len(j['drift']) == 1 and j['drift'][0]['field'] == 'full_bytes'
except Exception as e:
    good = False
    j = {'err': str(e)}
print(f'[{"ok" if good else "fail"}] 反例 --json 结构: rc={rc}')
if not good:
    print('    out:', out[:300])
ok += good

print(f'\n{ok}/{total} passed')
shutil.rmtree(t, ignore_errors=True)
sys.exit(0 if ok == total else 1)
