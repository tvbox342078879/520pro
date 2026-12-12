#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R-13 反判据：闸C release 双分支必须把"tag 之后未升版提交"判 FAIL。

真支座：真实 git 仓（HEAD=d17c0f9 在 tag 520/v0.8.91^{}=5779dda 之后）。
隔离法：只替换 ENV_ID/VERSION/MANIFEST 的临时文件（GVT_* 环境变量），git 对象用真仓。
三分支：
  ① release=true + HEAD 越过 tag + 正式号 → 必须 BLOCK（审计员反判据：d17c0f9 状态）
  ② release=false + VERSION 带 -dev + tag^{} 是 HEAD 祖先 → 必须 PASS（当前合法开发态）
  ③ release 字段缺失 → 必须 BLOCK（不许沿用旧默认）
"""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GATE = os.path.join(ROOT, 'verify', 'gate_version_triple.py')
PASS, FAIL = [], []


def check(name, ok, detail=''):
    (PASS if ok else FAIL).append(name)
    print(('  ✓ ' if ok else '  ✗ ') + name + ('' if ok else '  ← ' + detail))


def run_gate(env_id, version, manifest_version='0.8.91', tag=None):
    d = tempfile.mkdtemp()
    ep = os.path.join(d, 'ENV_ID.json')
    vp = os.path.join(d, 'VERSION')
    mp = os.path.join(d, 'MANIFEST.json')
    json.dump(env_id, open(ep, 'w', encoding='utf-8'), ensure_ascii=False)
    open(vp, 'w', encoding='utf-8').write(version + '\n')
    json.dump({'version': manifest_version}, open(mp, 'w', encoding='utf-8'))
    env = dict(os.environ, GVT_REPO=ROOT, GVT_ENVID=ep, GVT_VERSION=vp,
               GVT_MANIFEST=mp, GVT_BOOT=os.path.join(d, 'NO_BOOT.json'))
    if tag:
        env['GVT_TAG'] = tag
    p = subprocess.run([sys.executable, GATE], capture_output=True, text=True, env=env)
    try:
        out = json.loads(p.stdout)
    except Exception:
        out = {'verdict': 'CANNOT', 'raw': p.stdout, 'err': p.stderr}
    return p.returncode, out


# 真值锚点：从真仓读基线 tag^{} 与 HEAD，确保反判据喂的是真实越过状态
tag_sha = subprocess.run(['git', '-C', ROOT, 'rev-parse', '520/v0.8.91^{}'],
                         capture_output=True, text=True).stdout.strip()
head_sha = subprocess.run(['git', '-C', ROOT, 'rev-parse', 'HEAD'],
                          capture_output=True, text=True).stdout.strip()
anc = subprocess.run(['git', '-C', ROOT, 'merge-base', '--is-ancestor', tag_sha, 'HEAD'])
is_ancestor = (anc.returncode == 0)

base = {'env_id': 'test', 'head': head_sha, 'release_tag': '520/v0.8.91'}

# ① 审计员反判据：正式号 + release=true + HEAD 越过 tag → BLOCK
e = dict(base, version='0.8.91', release=True)
rc, out = run_gate(e, '0.8.91', '0.8.91')
check('① release=true + HEAD越过tag + 正式号 → BLOCK',
      out['verdict'] == 'BLOCK' and any('HEAD' in f for f in out['fails']),
      json.dumps(out, ensure_ascii=False)[:180])

# ② 合法开发态：0.8.92-dev + release=false + tag^{} 是 HEAD 祖先 → PASS
if is_ancestor:
    e = dict(base, version='0.8.92-dev', release=False)
    rc, out = run_gate(e, '0.8.92-dev', '0.8.92-dev')
    check('② release=false + -dev + tag^{}是HEAD祖先 → PASS',
          out['verdict'] == 'PASS', json.dumps(out, ensure_ascii=False)[:180])
else:
    check('② 基线 tag^{} 是 HEAD 祖先（前置条件）', False,
          '真仓 tag %s 不是 HEAD %s 的祖先' % (tag_sha[:12], head_sha[:12]))

# ③ release 缺失 → BLOCK
e = dict(base, version='0.8.91')  # 无 release
rc, out = run_gate(e, '0.8.91', '0.8.91')
check('③ release 字段缺失 → BLOCK',
      out['verdict'] == 'BLOCK' and any('release' in f for f in out['fails']),
      json.dumps(out, ensure_ascii=False)[:180])

# ④ release=false 但无 -dev → BLOCK（防倒退到审计时的假绿）
e = dict(base, version='0.8.91', release=False)
rc, out = run_gate(e, '0.8.91', '0.8.91')
check('④ release=false + 正式号 → BLOCK',
      out['verdict'] == 'BLOCK' and any('-dev' in f for f in out['fails']),
      json.dumps(out, ensure_ascii=False)[:180])

print('\n%d passed, %d failed' % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
