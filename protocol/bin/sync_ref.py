#!/usr/bin/env python3
"""RULES.ref.json 与正文真值的对账器（v1.71 · 挂 D-26 附八④，不新增条号）

分工（附八④）：
  - `pull_rules` 证**拉取完整性**：下发的字节到没到；
  - 本脚本证 **ref 是否当前真值**：`RULES.ref.json` 的 `full_*` 是否等于正文实时重算值。

`full_*` 是「上次已知良好状态」的缓存，不是真值。两者一旦分叉，
`rules_gate.sh` 就会拿旧期望去比新正文，判出假 STALE；或者反过来，正文被人改了
而 ref 没动，STALE 却判绿。本脚本是唯一能把两者对齐的入口。

用法：
    sync_ref.py --check                # 比对，不一致 rc=3（REF_DRIFT）
    sync_ref.py --write                # 把实时值写回 RULES.ref.json
    sync_ref.py --hub <dir>            # 对指定仓跑（默认本仓 = 本文件往上两级）
    sync_ref.py --json                 # 输出 JSON 而非人话

退出码：0 一致 / 2 缺文件 / 3 REF_DRIFT（不一致）
"""
import argparse
import hashlib
import json
import os
import re
import sys
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_REPO = os.path.dirname(os.path.dirname(HERE))

RULES_REL = os.path.join('protocol', 'DELIVERY-RULES.md')
REF_REL = os.path.join('protocol', 'RULES.ref.json')
SEMVER_RE = re.compile(r'^rules_version:\s*(v[0-9][0-9A-Za-z.\-]*)', re.M)

# 参与比对的字段：ref 名 -> 实时值的取值方式
FIELDS = ('semver', 'full_sha256', 'full_sha1', 'full_bytes', 'rules_blob')


def measure(rules_path):
    """从正文实测 semver / sha256 / sha1 / bytes。rules_blob 与 full_sha1 同源——
    都取内容 sha1，不是 git blob sha1（与 VERSION.json 的 rules_blob 口径一致，勿混）。"""
    data = open(rules_path, 'rb').read()
    sha256 = hashlib.sha256(data).hexdigest()
    sha1 = hashlib.sha1(data).hexdigest()
    text = data.decode('utf-8', 'replace')
    m = SEMVER_RE.search(text)
    if not m:
        raise SystemExit('RULES_NO_SEMVER: 正文缺 rules_version: 行')
    return {
        'semver': m.group(1),
        'full_sha256': sha256,
        'full_sha1': sha1,
        'full_bytes': len(data),
        'rules_blob': sha1,
    }


def load_ref(ref_path):
    with open(ref_path, encoding='utf-8') as f:
        return json.load(f)


def compare(ref, actual):
    """返回 [(字段, ref值, 实测值)]，只含不一致项。"""
    drift = []
    for k in FIELDS:
        rv = ref.get(k)
        av = actual[k]
        if isinstance(av, int):
            try:
                rv = int(rv)
            except (TypeError, ValueError):
                pass
        if rv != av:
            drift.append((k, rv, av))
    return drift


def write_back(ref_path, ref, actual):
    """把实测值写回，只动 FIELDS 与 updated_at，其余字段（parts/pointer_*/note 等）原样保留。"""
    for k in FIELDS:
        ref[k] = actual[k]
    ref['updated_at'] = datetime.datetime.now().astimezone().strftime('%Y-%m-%dT%H:%M:%S%z')
    tmp = ref_path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(ref, f, ensure_ascii=False, indent=2)
        f.write('\n')
    os.replace(tmp, ref_path)


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument('--check', action='store_true', help='比对（默认动作）')
    ap.add_argument('--write', action='store_true', help='把实测值写回 RULES.ref.json')
    ap.add_argument('--hub', default=None, help='目标仓目录，默认本仓')
    ap.add_argument('--json', action='store_true', help='JSON 输出')
    a = ap.parse_args()

    repo = a.hub or DEFAULT_REPO
    rules_path = os.path.join(repo, RULES_REL)
    ref_path = os.path.join(repo, REF_REL)

    if not os.path.isfile(rules_path):
        print(f'RULES_MISSING {rules_path}', file=sys.stderr)
        return 2
    if not os.path.isfile(ref_path):
        print(f'REF_MISSING {ref_path}', file=sys.stderr)
        return 2

    actual = measure(rules_path)
    ref = load_ref(ref_path)

    if a.write:
        write_back(ref_path, ref, actual)
        print(f'REF_WRITTEN semver={actual["semver"]} sha256={actual["full_sha256"][:12]} '
              f'bytes={actual["full_bytes"]}')
        return 0

    drift = compare(ref, actual)
    if a.json:
        print(json.dumps({
            'ok': not drift,
            'repo': repo,
            'ref': {k: ref.get(k) for k in FIELDS},
            'actual': actual,
            'drift': [{'field': k, 'ref': r, 'actual': v} for k, r, v in drift],
        }, ensure_ascii=False, indent=2))
        return 3 if drift else 0

    if not drift:
        print(f'REF_OK semver={actual["semver"]} sha256={actual["full_sha256"][:12]} '
              f'bytes={actual["full_bytes"]}')
        return 0

    for k, rv, av in drift:
        rs = str(rv)
        avs = str(av)
        if len(rs) > 16:
            rs = rs[:12] + '…'
        if len(avs) > 16:
            avs = avs[:12] + '…'
        print(f'REF_DRIFT field={k} ref={rs} actual={avs}')
    print(f'REF_DRIFT 共 {len(drift)} 处不一致（改正文后须 --write 重签 ref）', file=sys.stderr)
    return 3


if __name__ == '__main__':
    sys.exit(main())
