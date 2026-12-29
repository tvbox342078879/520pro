#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# impl: B-20 S4   ← 闸C 版本三值：VERSION / ENV_ID(version+head) / BOOT_MANIFEST(version) 声明=实际
"""gate_version_triple.py — 闸C（总册 8.4 / P0-0d 拆两档）版本三值对齐判据。

两档（P0-0d 修"闸自废"，R-13 补 release 判据）：
  档1（仓内必判，缺一即 CANNOT）：VERSION / ENV_ID.json(version+head+release) / MANIFEST.json(version)
       + ENV_ID.head 必须等于**当前 HEAD**（093 D6 统一 head 语义；head 不再当 tag 指针）。
       + release 判据（R-13）：release=true → HEAD==tag^{} 且 VERSION 不带 -dev；
         release=false → VERSION 带 -dev 且 tag^{} 是 HEAD 祖先（发版后有未升版提交）。
         反判据：d17c0f9 状态（VERSION=0.8.91、HEAD 越过 tag^{}、无 -dev）必须 FAIL。
  093 D6 变更：此前 head 被要求等于 tag^{}，与 stamp_env_head（head=HEAD）互相打架，
  实测 rc=1 与 PASS 并存。现统一：head=当前 HEAD，发版点由 release_tag 单独表达。
  档2（跨仓单项 UNKNOWN，不整闸短路）：BOOT_MANIFEST.json(version/commit) 在 zhiyuan-app/boot/，
       缺失只记 unknowns 单项，不阻断档1 verdict。

P0-0d 修自废根因：旧版 BOOT 不可读 → 整闸 CANNOT → head/tag 永远没被核；且只核 head
"可 git 解析"，从不核 head 是否等于 tag^{}，故 ENV_ID.head 写旧值也绿。本版两者皆堵。
R-13 补"反面"：旧版只证明"标版本的地方互指"，证明不了"代码越过发版点"；本版用 release
字段把发版点与开发态分开判，堵住 tag 之后空提交仍 PASS 的缺口。

环境变量（隔离测试用）：
  GVT_VERSION / GVT_ENVID / GVT_MANIFEST / GVT_BOOT / GVT_REPO / GVT_TAG
退出码：0=绿(PASS) 1=红(BLOCK) 2=无法判定(CANNOT)
"""
import json
import os
import subprocess
import sys

ROOT = os.environ.get('GVT_REPO') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOT_DEFAULT = '/workspace/zhiyuan-app/boot/BOOT_MANIFEST.json'


def _p(key, default):
    return os.environ.get(key) or os.path.join(ROOT, default)


def _txt(p):
    try:
        return open(p, encoding='utf-8').read().strip().splitlines()[0]
    except (OSError, IndexError):
        return ''


def _json(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return None


def _git(*args):
    r = subprocess.run(['git', '-C', ROOT, *args], capture_output=True, text=True)
    return r.returncode, r.stdout.strip(), r.stderr.strip()


def check():
    vp = _p('GVT_VERSION', 'VERSION')
    ep = _p('GVT_ENVID', 'ENV_ID.json')
    mp = _p('GVT_MANIFEST', 'MANIFEST.json')
    bp = os.environ.get('GVT_BOOT') or BOOT_DEFAULT

    fails, unknowns, pins = [], [], {}
    ver = _txt(vp)
    ev, mj = _json(ep), _json(mp)

    # ── 档1：仓内三值，缺一即整闸 CANNOT（无法判定，不冒充通过）──
    if not ver:
        unknowns.append('VERSION 不可读')
    if not ev:
        unknowns.append('ENV_ID.json 不可读')
    if not mj:
        unknowns.append('MANIFEST.json 不可读')
    if unknowns:
        return 'CANNOT', [], unknowns, pins

    evv, eh = ev.get('version'), ev.get('head')
    mmv = mj.get('version')
    pins.update({'VERSION': ver, 'ENV_ID.version': evv, 'ENV_ID.head': eh, 'MANIFEST.version': mmv})

    if not (ver == evv == mmv):
        fails.append('仓内版本三值不等：VERSION=%s ENV_ID=%s MANIFEST=%s' % (ver, evv, mmv))

    # head 必须可 git 解析
    if not eh:
        fails.append('ENV_ID.head 缺失')
    else:
        rc, _, _ = _git('cat-file', '-e', '%s^{commit}' % eh)
        if rc != 0:
            fails.append('ENV_ID.head %s 不可 git 解析' % eh[:12])

    # ★ 自废根因封堵：head 必须等于基线 tag^{}，三者互指同一提交。
    #   R-13：基线 tag 由 ENV_ID.release_tag 显式给出（dev 版本拼 520/v<VERSION> 会落空，
    #   故不能再用 VERSION 拼 tag 名）；GVT_TAG 仍可覆盖供隔离测试。
    tag = os.environ.get('GVT_TAG') or ev.get('release_tag') or ('520/v%s' % ver)
    pins['tag'] = tag
    rc, tag_sha, _ = _git('rev-parse', '%s^{}' % tag)
    if rc != 0 or not tag_sha:
        fails.append('tag %s^{} 不可解析（版本 tag 未打或名字错）' % tag)
    else:
        pins['tag^{}'] = tag_sha

    # ── 093 D6：head 语义统一为「当前 HEAD」 ──
    # 旧口径要求 ENV_ID.head == tag^{}，而 scripts/stamp_env_head.py 写的是 head=HEAD，
    # 两个闸各自定义 head → 实测 rc=1 与 PASS 并存。现在只认一种：head == 当前 HEAD；
    # 发版点指认交给 release_tag（单列，不再借用 head）。
    rc_h, head_sha, _ = _git('rev-parse', 'HEAD')
    rc_p, parent_sha, _ = _git('rev-parse', 'HEAD^')
    pins['HEAD'] = (head_sha or '')[:12]
    if not eh:
        fails.append('ENV_ID.head 缺失（跑 scripts/stamp_env_head.py）')
    elif rc_h != 0 or not head_sha:
        fails.append('HEAD 不可解析（无法判定 head 是否过期）')
    elif eh != head_sha and not (rc_p == 0 and eh == parent_sha):
        # 接受 HEAD^ 的原因（时序必然，同 delivery_probe 父锚口径）：stamp 只能在提交前跑，
        # 它记下的是本提交的父；提交后 head 落后恰好一拍属正常，不会掩盖"停了几十版没更新"。
        fails.append('ENV_ID.head(%s) != 当前 HEAD(%s) 也不等于 HEAD^：head 过期，跑 scripts/stamp_env_head.py'
                     % (eh[:12], head_sha[:12]))

    # ── R-13 release 判据：把"发版点"与"发版后的提交"分开判 ──
    #  release=true  : HEAD 必须正好落在 tag^{}（发版当刻，版本是正式号）
    #  release=false : VERSION 带 -dev 且 tag^{} 必须是 HEAD 的祖先（基于发版点往后开发）
    #  两者都不满足 → FAIL。d17c0f9 旧状态（0.8.91 正式号 + HEAD 越过 tag）在 true 分支挂。
    release = ev.get('release')
    pins['release'] = release
    if release is None:
        fails.append('ENV_ID.release 缺失（R-13：必须显式写 true|false，不能沿用旧默认）')
    elif release is True:
        if '-dev' in ver:
            fails.append('release=true 但 VERSION=%s 带 -dev（正式发版不得用开发号）' % ver)
        if rc_h != 0 or not head_sha or head_sha != tag_sha:
            fails.append('release=true 但 HEAD(%s) != tag^{}(%s)：tag 之后有未升版提交（R-13 反判据）'
                         % ((head_sha or '')[:12], (tag_sha or '')[:12]))
    elif release is False:
        if '-dev' not in ver:
            fails.append('release=false 但 VERSION=%s 无 -dev 后缀（开发态必须带 -dev）' % ver)
        if tag_sha:
            rc_anc, _, _ = _git('merge-base', '--is-ancestor', tag_sha, 'HEAD')
            if rc_anc != 0:
                fails.append('release=false 但 tag^{}(%s) 不是 HEAD 祖先（基线不在开发史上）' % tag_sha[:12])
    else:
        fails.append('ENV_ID.release 非布尔值：%r' % release)

    # ── 档2：BOOT_MANIFEST 跨仓，缺失只记单项 UNKNOWN，不整闸短路 ──
    bootd = _json(bp)
    if not bootd:
        unknowns.append('BOOT_MANIFEST.json 不可读（档2 跨仓单项，不阻断档1）')
    else:
        bv, bc = bootd.get('version'), bootd.get('commit')
        pins['BOOT.version'] = bv
        pins['BOOT.commit'] = bc
        # 档2 跨仓（zhiyuan-app/boot/），本轮只接入不施工该仓 → 版本/commit 分叉记单项 UNKNOWN，
        # 不进 fails、不阻断档1（与"BOOT 缺失不整闸短路"同一口径，P0-0d）。
        if bv != ver:
            unknowns.append('BOOT.version(%s) 与 VERSION(%s) 不等（档2 跨仓未同步，不阻断档1）' % (bv, ver))
        if bc and eh and not bc.startswith(eh[:7]) and not eh.startswith(bc[:7]):
            unknowns.append('ENV_ID.head(%s) 与 BOOT.commit(%s) 分叉（档2 跨仓，不阻断档1）'
                            % (eh[:12], bc[:12]))

    verdict = 'BLOCK' if fails else 'PASS'
    return verdict, fails, unknowns, pins


if __name__ == '__main__':
    try:
        verdict, fails, unknowns, pins = check()
        print(json.dumps({'gate': 'C-version-triple', 'verdict': verdict,
                          'fails': fails, 'unknowns': unknowns, 'pins': pins}, ensure_ascii=False))
        sys.exit(0 if verdict == 'PASS' else (1 if verdict == 'BLOCK' else 2))
    except Exception as e:
        print(json.dumps({'gate': 'C-version-triple', 'verdict': 'CANNOT',
                          'error': str(e)}, ensure_ascii=False))
        sys.exit(2)
