#!/usr/bin/env python3
"""RULES.ref.json 与真值的对账器（hub 侧部署版 · 能力版本 v1.72 · 规则正文 semver 仍 v1.71 · CI-025）

与 520pro `protocol/bin/sync_ref.py` 同源。差异只在两处增强，其余逐行一致：
  ① **指针页护栏**（CI-025）：hub 的 protocol/DELIVERY-RULES.md 是 6833 B 指针页，
     不是 144218 B 全文。旧版直接 measure 本地文件 → full_* 被写成指针页指纹，
     `full_*` 与 `pointer_*` 合流（正是 RULES.ref.json note 里「不得混填」的那条）。
     现改为：目标仓正文若判为指针页，`--write` 拒绝（rc=4）、`--check` 报
     POINTER_PAGE_GUARD 而非 REF_DRIFT（避免假漂移）。
  ② **--from-git**：数据源改成真源仓的那份 blob，而非本地文件。hub 靠它把缓存
     刷到真源当前值。取内容用 `git show <rev>:<path>` 后对**字节**算 sha256/sha1，
     不得用 `git rev-parse <rev>:<path>` 的 git blob sha1（那是另一个口径）。

分工（附八④）：
  - `pull_rules` 证**拉取完整性**：下发的字节到没到；
  - 本脚本证 **ref 是否当前真值**：`RULES.ref.json` 的 `full_*` 是否等于真源重算值。

用法：
    sync_ref.py --check
    sync_ref.py --write
    sync_ref.py --hub <dir>                          # 对指定仓跑（默认本仓）
    sync_ref.py --from-git <仓目录>@<rev> --write     # 从真源取全文再写（hub 用这条）
    sync_ref.py --json

退出码：0 一致 / 2 缺文件 / 3 REF_DRIFT（真副本不一致）/ 4 POINTER_PAGE_GUARD（本仓是指针页）
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pointer_mark import (POINTER_MARK, POINTER_BODY, POINTER_TRUNC_MARK,
                          POINTER_SIZE_LIMIT)  # 与 mk_pointer.py 同源共享常量（G-1/G-6）

DEFAULT_REPO = os.path.dirname(os.path.dirname(HERE))

RULES_REL = os.path.join('protocol', 'DELIVERY-RULES.md')
REF_REL = os.path.join('protocol', 'RULES.ref.json')
SEMVER_RE = re.compile(r'^rules_version:\s*(v[0-9][0-9A-Za-z.\-]*)', re.M)

# 指针页判据（INSTR-520-20261230-SYNCREFGUARD 修订版 G-1/G-5）：
#   ① 与 mk_pointer.py HEADER 同源的共享常量（POINTER_MARK / POINTER_BODY）
#   ② 不依赖 ref 的硬判据：正文 < 6000B 且含 POINTER_TRUNC_MARK
#   ③④ 原 ref.pointer_* 判据，仅作兜底、不作唯一依据（指针页重建后旧值会失效）
# 四道独立取证，任一命中即认作指针页；避免 pointer_* 未同步时裸 --write 伪写 full_*。
POINTER_CONTENT_HINTS = (POINTER_MARK, POINTER_BODY)

FIELDS = ('semver', 'full_sha256', 'full_sha1', 'full_bytes', 'rules_blob')


def measure_bytes(data):
    """从字节算指纹。rules_blob 与 full_sha1 同源——都取**内容** sha1，
    不是 git blob sha1（与 VERSION.json 的 rules_blob 口径一致，勿混）。"""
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


def measure(rules_path):
    with open(rules_path, 'rb') as f:
        return measure_bytes(f.read())


def measure_from_git(repo, rev, rel=None):
    """取 <rev>:<rel> 的**内容字节**再算指纹。禁止用 rev-parse 的 blob sha1。"""
    rel = rel or RULES_REL.replace(os.sep, '/')
    try:
        out = subprocess.run(
            ['git', '-C', repo, 'show', f'{rev}:{rel}'],
            capture_output=True, check=True,
        ).stdout
    except subprocess.CalledProcessError as e:
        raise SystemExit(f'FROM_GIT_FAIL {repo}@{rev}:{rel}: '
                         f'{e.stderr.decode("utf-8", "replace").strip()[:200]}')
    return measure_bytes(out)


def load_ref(ref_path):
    with open(ref_path, encoding='utf-8') as f:
        return json.load(f)


def is_pointer_page(rules_path, ref, actual):
    """四道判据任一命中即认作指针页。①②不看 ref，③④仅作兜底（不作唯一依据）。"""
    try:
        data = open(rules_path, 'rb').read()
    except OSError:
        return False
    text = data.decode('utf-8', 'replace')
    # ① 共享常量同源：POINTER_MARK / POINTER_BODY 与 mk_pointer.py HEADER 同一来源
    #    带体积上限，避免全文仓正文提到「指针页」被误伤（G-2）。
    if len(data) < POINTER_SIZE_LIMIT and any(h in text for h in POINTER_CONTENT_HINTS):
        return True
    # ② 不依赖 ref 的硬判据：<6000B 且含生成器长 note 截断标记
    if len(data) < POINTER_SIZE_LIMIT and POINTER_TRUNC_MARK in text:
        return True
    if ref.get('pointer_sha256') and actual['full_sha256'] == ref['pointer_sha256']:
        return True
    if ref.get('pointer_bytes') and actual['full_bytes'] == ref['pointer_bytes']:
        return True
    return False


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


def parse_from_git(spec):
    if '@' not in spec:
        raise SystemExit('FROM_GIT_SPEC_INVALID: 需要 <仓目录>@<rev>')
    repo, rev = spec.rsplit('@', 1)
    if not os.path.isdir(repo):
        raise SystemExit(f'FROM_GIT_REPO_MISSING: {repo}')
    return repo, rev


def main():
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument('--check', action='store_true', help='比对（默认动作）')
    ap.add_argument('--write', action='store_true', help='把实测值写回 RULES.ref.json')
    ap.add_argument('--hub', default=None, help='目标仓目录，默认本仓')
    ap.add_argument('--from-git', default=None,
                    help='从真源取全文：<仓目录>@<rev>，取内容字节算指纹（hub 用）')
    ap.add_argument('--json', action='store_true', help='JSON 输出')
    a = ap.parse_args()

    repo = a.hub or DEFAULT_REPO
    rules_path = os.path.join(repo, RULES_REL)
    ref_path = os.path.join(repo, REF_REL)

    if not os.path.isfile(ref_path):
        print(f'REF_MISSING {ref_path}', file=sys.stderr)
        return 2

    ref = load_ref(ref_path)
    source = 'local'

    if a.from_git:
        src_repo, src_rev = parse_from_git(a.from_git)
        actual = measure_from_git(src_repo, src_rev)
        source = f'git:{src_repo}@{src_rev}'
    else:
        if not os.path.isfile(rules_path):
            print(f'RULES_MISSING {rules_path}', file=sys.stderr)
            return 2
        actual = measure(rules_path)
        # ① 指针页护栏：本仓正文不是全文，任何 full_* 结论都不成立
        if is_pointer_page(rules_path, ref, actual):
            msg = (f'POINTER_PAGE_GUARD {rules_path} '
                   f'bytes={actual["full_bytes"]} sha256={actual["full_sha256"][:12]} '
                   f'——指针页仓不得用 --write 写 full_*，请用 --from-git <真源仓>@<rev>；'
                   f'本仓正文不是全文，full_* 只从真源全文算')
            print(json.dumps({'ok': False, 'guard': 'POINTER_PAGE_GUARD',
                              'repo': repo, 'bytes': actual['full_bytes']},
                             ensure_ascii=False) if a.json else msg,
                  file=sys.stdout if a.json else sys.stderr)
            return 4

    if a.write:
        write_back(ref_path, ref, actual)
        print(f'REF_WRITTEN semver={actual["semver"]} sha256={actual["full_sha256"][:12]} '
              f'bytes={actual["full_bytes"]} source={source}')
        return 0

    drift = compare(ref, actual)
    if a.json:
        print(json.dumps({
            'ok': not drift,
            'repo': repo,
            'source': source,
            'ref': {k: ref.get(k) for k in FIELDS},
            'actual': actual,
            'drift': [{'field': k, 'ref': r, 'actual': v} for k, r, v in drift],
        }, ensure_ascii=False, indent=2))
        return 3 if drift else 0

    if not drift:
        print(f'REF_OK semver={actual["semver"]} sha256={actual["full_sha256"][:12]} '
              f'bytes={actual["full_bytes"]} source={source}')
        return 0

    for k, rv, av in drift:
        rs, avs = str(rv), str(av)
        if len(rs) > 16:
            rs = rs[:12] + '…'
        if len(avs) > 16:
            avs = avs[:12] + '…'
        print(f'REF_DRIFT field={k} ref={rs} actual={avs}')
    print(f'REF_DRIFT 共 {len(drift)} 处；对齐用 --write（本仓有全文）或 --from-git ... --write（本仓是指针页）')
    return 3


if __name__ == '__main__':
    sys.exit(main())
