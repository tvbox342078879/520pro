#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_ref.py 正反 fixture（D-26 附八④ · v1.71）

为什么要有这个测试：`RULES.ref.json` 的 `full_*` 有两个相反的错法——
① 正文改了没重算，`pull_rules` 拿过期指纹把"拉对了"判成"拉错了"；
② 有人拿旧指纹当权威，把正文改回旧值（把缓存当真值，方向反了）。
所以必须证明：**比对基准是正文实算值，不是 ref 记录值**，且 `--write` 能把两者拉平。

每例都在临时目录里造一个最小 hub（`protocol/DELIVERY-RULES.md` + `protocol/RULES.ref.json`），
不碰本仓库。用法：python3 verify/tests/test_sync_ref.py
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SYNC = os.path.join(REPO, 'protocol', 'bin', 'sync_ref.py')
PASS, FAIL = [], []


def check(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('  ✓ ' if cond else '  ✗ ') + name + ('' if cond else '  ← ' + str(detail)))


def make_hub(base, body=b"rules_version: v1.71\nD-26 test body\n", ref=None):
    d = os.path.join(base, 'h')
    os.makedirs(os.path.join(d, 'protocol'), exist_ok=True)
    open(os.path.join(d, 'protocol', 'DELIVERY-RULES.md'), 'wb').write(body)
    if ref is not None:
        json.dump(ref, open(os.path.join(d, 'protocol', 'RULES.ref.json'), 'w', encoding='utf-8'))
    return d


def honest_ref(body):
    return {
        "schema": "rules-ref/v1",
        "semver": "v1.71",
        "full_sha256": hashlib.sha256(body).hexdigest(),
        "full_sha1": hashlib.sha1(body).hexdigest(),
        "full_bytes": len(body),
    }


def run(hub, *args):
    r = subprocess.run([sys.executable, SYNC, '--hub', hub] + list(args),
                       capture_output=True, text=True)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def main():
    tmp = tempfile.mkdtemp()
    try:
        # 正例-1：ref 与正文一致 → rc=0
        body = b"rules_version: v1.71\nbody A\n"
        h = make_hub(os.path.join(tmp, 'a'), body, honest_ref(body))
        rc, out = run(h, '--check')
        check('正例-1 ref 与正文一致 → rc=0 PASS', rc == 0 and 'SYNC_REF PASS' in out, '%s %s' % (rc, out))

        # 反例-1：ref 的 sha256 过期（正文改过没重算）→ rc=3 REF_DRIFT
        stale = honest_ref(body)
        stale['full_sha256'] = '0' * 64
        h = make_hub(os.path.join(tmp, 'b'), body, stale)
        rc, out = run(h, '--check')
        check('反例-1 ref sha256 过期 → rc=3 且报 REF_DRIFT',
              rc == 3 and 'REF_DRIFT' in out and 'full_sha256' in out, '%s %s' % (rc, out))

        # 反例-2：ref 缺字段（老版本 ref 没记 full_bytes）→ rc=3
        miss = honest_ref(body)
        del miss['full_bytes']
        h = make_hub(os.path.join(tmp, 'c'), body, miss)
        rc, out = run(h, '--check')
        check('反例-2 ref 缺 full_bytes → rc=3 且点名该字段',
              rc == 3 and 'full_bytes' in out, '%s %s' % (rc, out))

        # 正例-2：--write 把过期 ref 拉平，随后 --check rc=0（自愈闭环）
        h = make_hub(os.path.join(tmp, 'd'), body, stale)
        rc_w, out_w = run(h, )
        rc_c, out_c = run(h, '--check')
        check('正例-2 --write 后 --check 归零（自愈闭环）',
              rc_w == 0 and rc_c == 0 and 'SYNC_REF WRITE' in out_w,
              '%s/%s %s %s' % (rc_w, rc_c, out_w, out_c))

        # 正例-3：--write 真的把值写成正文实算值，不是抄旧值
        d = json.load(open(os.path.join(h, 'protocol', 'RULES.ref.json'), encoding='utf-8'))
        check('正例-3 --write 写入的是正文实算 sha256（非旧值）',
              d['full_sha256'] == hashlib.sha256(body).hexdigest(), d.get('full_sha256'))

        # 反例-3：正文缺失 → rc=2 NO_RULES
        h2 = os.path.join(tmp, 'e')
        os.makedirs(os.path.join(h2, 'protocol'), exist_ok=True)
        json.dump(honest_ref(body), open(os.path.join(h2, 'protocol', 'RULES.ref.json'), 'w'))
        rc, out = run(h2, '--check')
        check('反例-3 缺正文 → rc=2 NO_RULES', rc == 2 and 'NO_RULES' in out, '%s %s' % (rc, out))

        # 反例-4：ref 缺失 → rc=2 NO_REF
        h3 = os.path.join(tmp, 'f')
        os.makedirs(os.path.join(h3, 'protocol'), exist_ok=True)
        open(os.path.join(h3, 'protocol', 'DELIVERY-RULES.md'), 'wb').write(body)
        rc, out = run(h3, '--check')
        check('反例-4 缺 ref → rc=2 NO_REF', rc == 2 and 'NO_REF' in out, '%s %s' % (rc, out))

        # 正例-4：--json 机读，drift 为空 / 非空
        h = make_hub(os.path.join(tmp, 'g'), body, honest_ref(body))
        rc, out = run(h, '--check', '--json')
        ok_json = json.loads(out[out.index('{'):]) if '{' in out else {}
        check('正例-4 --json 一致时 ok=true 且 drift 空',
              rc == 0 and ok_json.get('ok') is True and not ok_json.get('drift'), out)

        h = make_hub(os.path.join(tmp, 'i'), body, stale)
        rc, out = run(h, '--check', '--json')
        bad_json = json.loads(out[out.index('{'):]) if '{' in out else {}
        check('正例-5 --json 不一致时 ok=false 且 drift 点名 sha256',
              rc == 3 and bad_json.get('ok') is False and 'full_sha256' in (bad_json.get('drift') or {}),
              out)

        # 反例-5：正文改一个字，ref 未跟 → 必须红（证明基准是正文而非 ref 缓存）
        body2 = b"rules_version: v1.71\nbody A!\n"
        h = make_hub(os.path.join(tmp, 'j'), body2, honest_ref(body))
        rc, out = run(h, '--check')
        check('反例-5 正文多一字节 → rc=3（基准是正文实算）', rc == 3 and 'REF_DRIFT' in out,
              '%s %s' % (rc, out))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print('\n结果：正反 %d/%d 通过' % (len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print('失败：' + '; '.join(FAIL))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
