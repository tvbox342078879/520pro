#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""INSTR-125 C4 + NOTICE-125-RETURN P1：handoff 三元组由机检真值**生成**，且带环境指纹。

背景：handoff §1 的 `fails=X/unknowns=Y/verdict=Z` 靠手写 → 过期就让交接摘要撒谎
（125 §0/§C4）。verify.sh --summary-json 已把机检真值落到 .git/verify_summary.json，
test_handoff ⑨/⑨b 负责比对。本脚本补上「生成后贴入」这一环：读同一份机检真值，
输出唯一规范三元组行，复制进 handoff 即用，数字不再靠人算。

125 返工 P1（NOTICE-125-RETURN §3）：三元组换机即撒谎——审计机与本机的红项集合
零交集。修法：三元组后附 env=<ENV_ID>/snap=<快照ts>/host=<机器标识> 三个环境指纹，
并声明「本值为本机真值，跨机不可比（CI-023），换机须重跑 verify.sh --summary-json」。
指纹**由生成器自动附加**，不让人手补（否则又会手写撒谎）。三态（B-02）：任一指纹
取不到写 unknown，不编造。

口径与 test_handoff ⑨ / verify.sh:_verdict_of 同源：
  verdict = FAIL(fails>0) / COND-PASS(unknowns>0) / PASS(全绿)
三态（B-02）：快照缺失或损坏 → 报 UNKNOWN 且不编造数字，退出码 1。

用法：
  python3 verify/gen_handoff_triplet.py                    # 默认：读真值→产出带 repo: 单头的交付单骨架
  python3 verify/gen_handoff_triplet.py --triplet-only     # 只输出纯三元组行（handoff §1 贴用，向后兼容）
  python3 verify/gen_handoff_triplet.py --from path.json   # 指定真值文件（测试/复核）
  python3 verify/gen_handoff_triplet.py --type DLV --out x.md --repo 520   # 出 DLV/RPT 骨架到文件

CI-006 / NOTICE-520-20261220-127-C1-RETURN B 路整改（2026-12-20）：
  我侧无独立交付单模板文件，repo 由**本生成器**在出单时自动注入——front-matter
  中 commit: 旁固定输出 repo: 行，值从 ENV_ID.json.repo 经 protocol/repo_map.json
  五键映射得出（映射不到写 unknown，B-02 不编造）。杜绝「只改手上这一张」：
  新生成的任何单自带 repo:，不靠人记。
"""
import argparse
import datetime
import json
import os
import re
import socket
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_SNAP = os.path.join(REPO, '.git', 'verify_summary.json')
ENV_ID = os.path.join(REPO, 'ENV_ID.json')

# P1-1（NOTICE-125-P1-RETURN §2）：三元组 + 三个环境指纹的**唯一正则**。
# test_handoff ⑨/⑨b 指纹门控从这里 import，禁止另写一套（否则两套正则漂移=新坑）。
# 指纹段全部可选：无指纹的旧 handoff 也能解析出前三组，由门控判 UNKNOWN。
# 指纹字符集收紧：env/host 只取 hostname 合法字符，snap 只取 ISO8601 字符。
# 用 \S+ 会把 handoff 原文里紧跟的 markdown 加粗符 `**（真值由...` 吞进指纹（实测 bug），
# 导致跨机比对永远不成立、SKIP 判定失效。
TRIPLET_FP_RE = re.compile(
    r'fails=(\d+)\s*/\s*unknowns=(\d+)\s*/\s*verdict=(PASS|COND-PASS|FAIL)'
    r'(?:\s+env=([A-Za-z0-9._-]+))?'
    r'(?:\s+snap=([0-9T:+\-.]+))?'
    r'(?:\s+host=([A-Za-z0-9._-]+))?'
)


def snap_age_hours(snap):
    """P1-3：snap 距本机当前时间的小时数；无法解析返回 None（不编造时效）。"""
    if not snap or snap == 'unknown':
        return None
    try:
        t = datetime.datetime.fromisoformat(snap)
        if t.tzinfo is None:
            t = t.astimezone()
        return (datetime.datetime.now(t.tzinfo) - t).total_seconds() / 3600.0
    except Exception:
        return None


def verdict_of(fails, unknowns):
    """与 verify.sh:_verdict_of 三段分级单一口径。"""
    if fails > 0:
        return 'FAIL'
    if unknowns > 0:
        return 'COND-PASS'
    return 'PASS'


def machine_context(snap_path=None):
    """P1：从本机取三个环境指纹；取不到写 unknown（B-02 不编造）。

    snap_path=None 时读环境变量 VERIFY_SNAPSHOT_PATH（测试隔离用），否则读真源 .git/verify_summary.json。
    """
    if snap_path is None:
        snap_path = os.environ.get('VERIFY_SNAPSHOT_PATH') or DEFAULT_SNAP
    env = 'unknown'
    try:
        env = str(json.load(open(ENV_ID, encoding='utf-8')).get('env_id') or 'unknown')
    except Exception:
        pass
    snap = 'unknown'
    try:
        raw = json.load(open(snap_path, encoding='utf-8'))
        snap = str(raw.get('ts') or '')
        if not snap:
            dt = datetime.datetime.fromtimestamp(os.path.getmtime(snap_path)).astimezone()
            snap = dt.isoformat(timespec='seconds')
    except Exception:
        pass
    host = 'unknown'
    try:
        host = socket.gethostname() or 'unknown'
    except Exception:
        pass
    return {'env': env, 'snap': snap, 'host': host}


def render(truth, context=None):
    """从机检真值 dict 生成规范三元组 + 环境指纹 + 自洽校验。返回 (line, err)。

    context=None 时只输出纯三元组（向后兼容既有 ①–⑤ 用例）；
    传入 machine_context() 或显式 dict 时附加 env/snap/host 三字段。
    """
    try:
        f = int(truth['fails'])
        u = int(truth['unknowns'])
        v = str(truth['verdict'])
    except (KeyError, TypeError, ValueError) as e:
        return None, '字段缺失/损坏：%s' % e
    expect = verdict_of(f, u)
    if v != expect:
        return None, 'verdict 不自洽：写 %s / 应 %s（fails=%d/unknowns=%d）' % (v, expect, f, u)
    line = 'fails=%d/unknowns=%d/verdict=%s' % (f, u, v)
    if context:
        env = str(context.get('env') or 'unknown')
        snap = str(context.get('snap') or 'unknown')
        host = str(context.get('host') or 'unknown')
        line += ' env=%s snap=%s host=%s' % (env, snap, host)
    return line, None


# ---- CI-006 B 路：出单骨架自动注入 repo（NOTICE-127-C1-RETURN §5.2）----
REPO_MAP = os.path.join(REPO, 'protocol', 'repo_map.json')


def infer_repo():
    """ENV_ID.json.repo → repo_map 五键映射，取键名不取全称；映射不到写 unknown（B-02）。

    ENV_ID.repo='tvbox342078879/520pro' 命中 repo_map['520'].name='520pro' → 键 '520'。
    """
    try:
        env_repo = str(json.load(open(ENV_ID, encoding='utf-8')).get('repo') or '')
    except Exception:
        return 'unknown'
    try:
        m = json.load(open(REPO_MAP, encoding='utf-8'))
        keys = m.get('keys') or []
    except Exception:
        return 'unknown'
    for k in keys:
        name = str((m.get(k) or {}).get('name') or '')
        if name and (name in env_repo or env_repo in name):
            return k
    return 'unknown'


def head_sha():
    """当前 HEAD 全 sha（出单 commit 值）；取不到写 unknown（B-02）。"""
    r = subprocess.run(['git', '-C', REPO, 'rev-parse', 'HEAD'],
                       capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else 'unknown'


def render_doc(kind='HANDOFF', repo=None, sha=None, truth=None, context=None, ts=None):
    """产出交付单骨架文本：front-matter 中 commit: 旁固定带 repo: 行（CI-006 B 路）。

    repo 默认 infer_repo() 自动注入；sha 默认 head_sha()；均非手写。
    truth/context 给出时把机检三元组嵌进正文，一张单同时带 repo 与三元组。
    """
    repo = repo or infer_repo()
    sha = sha or head_sha()
    ts = ts or datetime.datetime.now(datetime.timezone.utc).astimezone().isoformat(timespec='minutes')
    lines = [
        '---',
        'type: %s' % kind,
        'project: "520"',
        'repo: %s' % repo,
        'commit: %s' % sha,
        'actor: 520',
        'ts: %s' % ts,
        '---',
        '',
        '# %s（CI-006：repo 由 gen_handoff_triplet.py 自动注入，非手写）' % kind,
        '',
        '> 本单由 `verify/gen_handoff_triplet.py` 生成：repo 取 ENV_ID.json.repo 经 '
        'protocol/repo_map.json 五键映射，commit 取当前 HEAD。',
        '',
    ]
    if truth is not None:
        tri, err = render(truth, context)
        if tri:
            lines += ['机检三元组：%s' % tri, '']
    return '\n'.join(lines) + '\n'


def load(path):
    """读机检真值快照；缺失/损坏返回 (None, err)，交调用方按 UNKNOWN 处理。"""
    if not os.path.isfile(path):
        return None, '机检真值快照不存在：%s（先跑 verify.sh --summary-json）' % path
    try:
        return json.load(open(path, encoding='utf-8')), None
    except Exception as e:
        return None, '快照损坏：%s' % e


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--from', dest='src', default=DEFAULT_SNAP,
                    help='指定真值文件（测试/复核）；指纹仍取本机 ENV_ID/快照/hostname')
    ap.add_argument('--no-fingerprint', action='store_true',
                    help='三元组不带 env/snap/host（兼容旧调用）')
    ap.add_argument('--triplet-only', action='store_true',
                    help='只输出纯三元组行（125 旧口径，handoff §1 贴用）')
    ap.add_argument('--type', dest='kind', default='HANDOFF',
                    help='出单骨架 type（HANDOFF/DLV/RPT/HANDOFF），默认 HANDOFF')
    ap.add_argument('--out', dest='out', help='骨架写到文件（默认打到 stdout）')
    ap.add_argument('--repo', dest='repo', help='覆盖 repo 键；缺省由 infer_repo() 从 ENV_ID 映射')
    args = ap.parse_args(argv)

    # 出单骨架模式（无参数默认）：repo 自动注入，不依赖机检快照是否就绪。
    # 显式 --from / --triplet-only 保留 125 读真值语义（快照缺失 rc=1，测试③依赖）。
    explicit_from = args.src != DEFAULT_SNAP
    if not args.triplet_only and not explicit_from:
        doc = render_doc(args.kind, args.repo)
        if args.out:
            try:
                with open(args.out, 'w', encoding='utf-8') as f:
                    f.write(doc)
            except OSError as e:
                print('UNKNOWN：写文件失败：%s' % e, file=sys.stderr)
                return 1
            print('DOC_WRITTEN %s repo=%s commit=%s' % (args.out, infer_repo(), head_sha()))
        else:
            sys.stdout.write(doc)
        return 0

    # 三元组模式（125 旧口径）：读机检真值 → 纯三元组，来源可信。
    truth, err = load(args.src)
    if err:
        print('UNKNOWN：' + err, file=sys.stderr)
        return 1
    ctx = None if args.no_fingerprint else machine_context(args.src)
    line, err = render(truth, ctx)
    if err:
        print('UNKNOWN：' + err, file=sys.stderr)
        return 1
    print(line)
    return 0


if __name__ == '__main__':
    sys.exit(main())
