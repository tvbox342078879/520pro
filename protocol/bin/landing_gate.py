#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""landing_gate —— 交单四件事的机检（CI-003）
① 单在 inbox/<proj>/ 存在（走提交环节，不是只在会话里报）
② commit 字段的 sha 在指定仓里 cat-file -e 可达（本地没推 = NO）
③ git branch -r --contains <commit> 命中 --against（默认 origin/main）
④ instr_sha 可达（在 hub 仓）

用法：
  python3 audit/landing_gate.py --proj iAn --dlv INSTR...   # --dlv 缺省取 inbox 最新 DLV
  python3 audit/landing_gate.py --proj 520 --landing-repo /home/user/520pro \
        --check-repo /home/user/520pro --check-repo /home/user/work/hub-main
  python3 audit/landing_gate.py --selftest

rc: 0 全过 / 2 有不过（逐条报哪条、实际值） / 3 用法或环境错
"""
import argparse, json, os, re, subprocess, sys, tempfile, shutil

HUB_DEFAULT = "/home/user/work/hub-main"
CHECK_DEFAULT = {
    "iAn": ["/home/user/work/zy4", "/home/user/work/hub-main"],
    "520": ["/home/user/520pro", "/home/user/work/hub-main"],
    "AppV2": ["/home/user/work/v2n", "/home/user/work/hub-main"],
}
LANDING_DEFAULT = {
    "iAn": "/home/user/work/zy4",
    "520": "/home/user/520pro",
    "AppV2": "/home/user/work/v2n",
}


def sh(cmd, cwd=None):
    p = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
    return p.stdout.strip(), p.returncode


def parse_head(txt):
    d = {}
    for line in txt.splitlines():
        m = re.match(r'^(commit|instr_sha|dlv_id|verdict|actor|ts|landing_ref|progress_ref):\s*(.*)$', line.strip())
        if m and m.group(1) not in d:
            d[m.group(1)] = m.group(2).strip()
    return d


def reachable(sha, repos):
    for r in repos:
        if not os.path.isdir(r):
            continue
        _, rc = sh(f'git cat-file -e {sha}^{{commit}}', r)
        if rc == 0:
            return True, r
    return False, None


def newest_dlv(hub, inbox_ref, proj):
    # 按"最近改动"取，不按文件名字典序（902 这类异常编号会顶掉真最新）
    out, rc = sh(f'git -c core.quotepath=false log --format=%H --name-only {inbox_ref} -- inbox/{proj}', hub)
    if rc != 0:
        return None
    for line in out.splitlines():
        n = line.strip().split('/')[-1]
        if n.startswith('DLV') and n.endswith('.md'):
            return n
    return None


def check_local(proj, dlv, repo, against="origin/main"):
    """本仓令道模式：只读 HEAD:docs/入单，不 fetch、不依赖外部 hub。

    推送前 DLV 的 commit 允许为 PENDING（单与本笔提交同包时无法自引用 sha），
    但一旦写了 sha 就必须在仓内可达；instr_sha 同理。没有任何 DLV 的 bootstrap
    仓只记 SKIP，不伪造 PASS，也不阻断首次推送。
    """
    ref = "HEAD"
    base = "docs/入单"
    if not dlv:
        out, rc = sh(f'git -c core.quotepath=false log --format=%H --name-only {ref} -- {base}', repo)
        if rc != 0:
            return 2, [("INBOX", "FAIL", "无法读取本仓 HEAD")]
        for line in out.splitlines():
            n = line.strip().split('/')[-1]
            if n.startswith('DLV') and n.endswith('.md'):
                dlv = n
                break
    if not dlv:
        return 0, [("INBOX", "SKIP", "本仓尚无 DLV（bootstrap 首次推送），不伪造 PASS")]
    path = f'{base}/{dlv}'
    txt, rc = sh(f'git -c core.quotepath=false show {ref}:{path}', repo)
    if rc != 0:
        return 2, [("INBOX", "FAIL", f"{path} 不在 HEAD")]
    res = [("INBOX", "PASS", f"{path} 在 HEAD")]
    h = parse_head(txt)
    commit = h.get('commit', '')
    instr = h.get('instr_sha', '')
    if not commit or commit.upper() == 'PENDING':
        res.append(('REACH', 'SKIP', 'commit=PENDING（随本笔提交，推送前无法自引用）'))
    else:
        ok, _ = reachable(commit, [repo])
        res.append(('REACH', 'PASS' if ok else 'FAIL', f'commit={commit} ' + ('可达' if ok else '不可达')))
        if ok:
            out, _ = sh(f'git branch -r --contains {commit}', repo)
            names = [x.strip().replace('origin/', '') for x in out.splitlines()
                     if x.strip() and '->' not in x]
            good = against.replace('origin/', '') in names
            res.append(('LANDING', 'PASS' if good else 'FAIL',
                        f'contains {commit} → {against}' if good else f'不在 {against}，实际 {names or "无"}'))
    if not instr or instr.upper() == 'PENDING':
        res.append(('INSTR', 'SKIP', 'instr_sha=PENDING（用户直接令，未提供 git 指纹）'))
    else:
        ok, _ = reachable(instr, [repo])
        res.append(('INSTR', 'PASS' if ok else 'FAIL', f'instr_sha={instr} ' + ('可达' if ok else '不可达')))
    return (2 if any(x[1] == 'FAIL' for x in res) else 0), res


def check(proj, dlv, hub, landing_repo, check_repos, against, quiet=False):
    inbox_ref = f'origin/inbox/{proj}'
    res = []
    if not dlv:
        dlv = newest_dlv(hub, inbox_ref, proj)
        if not dlv:
            return 2, [("INBOX", "FAIL", "inbox/{0} 里没有任何 DLV 单（会话说完了但没入库）".format(proj))]
    path = f'inbox/{proj}/{dlv}'
    txt, rc = sh(f'git -c core.quotepath=false show {inbox_ref}:{path}', hub)
    if rc != 0:
        res.append(("INBOX", "FAIL", f"{path} 在 {inbox_ref} 不存在（单没入库）"))
        return 2, res
    res.append(("INBOX", "PASS", f"{path} 在 {inbox_ref}"))
    h = parse_head(txt)
    commit = h.get("commit", "")
    instr = h.get("instr_sha", "")
    # 落点对象优先 landing_ref，其次 progress_ref 里的 sha，最后 commit（三者口径不同，别混）
    land_sha = h.get("landing_ref", "")
    if not land_sha:
        m = re.search(r'([0-9a-f]{7,40})', h.get("progress_ref", ""))
        land_sha = m.group(1) if m else ""
    if not land_sha:
        land_sha = commit
    if not commit or commit.upper() == "PENDING":
        res.append(("REACH", "FAIL", "commit 字段缺失或为 PENDING"))
    else:
        ok, where = reachable(commit, check_repos)
        res.append(("REACH", "PASS" if ok else "FAIL",
                    f"commit={commit} " + (f"可达（{where}）" if ok else "在 " + " / ".join(check_repos) + " 里 cat-file -e 取不到（本地没推）")))
        if ok and os.path.isdir(landing_repo):
            out, rc2 = sh(f'git branch -r --contains {land_sha}', landing_repo)
            hit = [l.strip() for l in out.splitlines() if l.strip() and ('->' not in l)]
            hitnames = [x.replace('origin/', '') for x in hit]
            good = any(x == against.replace('origin/', '') for x in hitnames)
            res.append(("LANDING", "PASS" if good else "FAIL",
                        f"contains {land_sha} → " + (f"{against} 命中" if good else f"不在 {against}，实际在：{hitnames or '（无远端分支）'}")))
        elif ok:
            res.append(("LANDING", "FAIL", f"落点仓 {landing_repo} 不可用，无法核 contains"))
    if not instr or instr.upper() == "PENDING":
        res.append(("INSTR", "FAIL", "instr_sha 缺失或为 PENDING"))
    else:
        ok, _ = reachable(instr, [hub])
        res.append(("INSTR", "PASS" if ok else "FAIL", f"instr_sha={instr} " + ("可达" if ok else "在 hub 里取不到")))
    bad = [r for r in res if r[1] == "FAIL"]
    return (2 if bad else 0), res


def selftest():
    tmp = tempfile.mkdtemp(prefix="lg_selftest_")
    hub = os.path.join(tmp, "hub")
    biz = os.path.join(tmp, "biz")
    env = "GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t"
    sh(f'mkdir -p {hub} {biz}')
    sh('git init -q && git -c user.name=t -c user.email=t@t commit -q --allow-empty -m init', hub)
    sh('git init -q && git -c user.name=t -c user.email=t@t commit -q --allow-empty -m init', biz)
    # 业务仓：main 上的 sha + 只在 feat 的 sha
    sh('git checkout -q -b feat/x && git -c user.name=t -c user.email=t@t commit -q --allow-empty -m featonly', biz)
    feat_sha, _ = sh('git rev-parse HEAD', biz)
    sh('git checkout -q main 2>/dev/null || git checkout -q master; git -c user.name=t -c user.email=t@t merge -q --no-ff ' + feat_sha + ' -m merged 2>/dev/null || true', biz)
    # 直接给 main 一个独立 sha
    sh('git checkout -q -b main2 2>/dev/null; git -c user.name=t -c user.email=t@t commit -q --allow-empty -m onmain', biz)
    main_sha, _ = sh('git rev-parse HEAD', biz)
    sh('git update-ref refs/remotes/origin/main ' + main_sha, biz)
    # feat 分支：把 feat_sha 放回 feat/x
    sh('git update-ref refs/heads/feat/x ' + feat_sha, biz)
    sh('git update-ref refs/remotes/origin/feat/x ' + feat_sha, biz)
    # hub 仓：造一个 inbox 引用（instr_sha 必须在 hub 里可达）
    sh('mkdir -p inbox/T', hub)
    hub_sha, _ = sh('git rev-parse HEAD', hub)
    open(os.path.join(hub, 'inbox/T/DLV-ok.md'), 'w').write(
        f'---\ncommit: {main_sha}\ninstr_sha: {hub_sha}\n---\n')
    open(os.path.join(hub, 'inbox/T/DLV-instr.md'), 'w').write(
        f'---\ncommit: {main_sha}\ninstr_sha: deadbeef00000000000000000000000000000000\n---\n')
    open(os.path.join(hub, 'inbox/T/DLV-feat.md'), 'w').write(
        f'---\ncommit: {feat_sha}\ninstr_sha: {main_sha}\n---\n')
    open(os.path.join(hub, 'inbox/T/DLV-ghost.md'), 'w').write(
        f'---\ncommit: deadbeef00000000000000000000000000000000\ninstr_sha: {main_sha}\n---\n')
    open(os.path.join(hub, 'inbox/T/DLV-nodlv.md'), 'w').write('not a delivery')
    sh('git add -A && git -c user.name=t -c user.email=t@t commit -q -m inbox && git update-ref refs/remotes/origin/inbox/T HEAD', hub)

    cases = [
        ("全过", "DLV-ok.md", 0),
        ("只在feat", "DLV-feat.md", 2),
        ("instr不可达", "DLV-instr.md", 2),
        ("sha不存在", "DLV-ghost.md", 2),
        ("单没入库", "DLV-none.md", 2),
    ]
    ok = 0
    for name, d, want in cases:
        rc, det = check("T", d, hub, biz, [biz, hub], "origin/main")
        st = "ok" if rc == want else "fail"
        if st == "fail":
            for x in det: print("    ", x)
        ok += rc == want
        print(f'[SELFTEST] {name:<10} want rc={want} got rc={rc} {st}')
    open(os.path.join(hub, 'inbox/T/T'), 'w').write('')
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'[SELFTEST] {ok} ok / {len(cases)-ok} fail')
    return 0 if ok == len(cases) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--proj")
    ap.add_argument("--dlv", default=None)
    ap.add_argument("--hub", default=HUB_DEFAULT)
    ap.add_argument("--landing-repo", default=None)
    ap.add_argument("--check-repo", action="append", default=None)
    ap.add_argument("--against", default="origin/main")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--local", action="store_true", help="本仓 docs/入单 模式；不 fetch、不读外部 hub")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.proj:
        print("--proj 必填"); return 3
    if a.local:
        repo = a.landing_repo or os.getcwd()
        rc, res = check_local(a.proj, a.dlv, repo, a.against)
        for k, st, msg in res:
            print(f"[LANDING-GATE] {k:<8} {st:<5} {msg}")
        print(f"[LANDING-GATE] 汇总：{'PASS' if rc == 0 else 'BLOCK'} rc={rc}  mode=local")
        return rc
    sh('git fetch -q origin "+refs/heads/*:refs/remotes/origin/*" --prune', a.hub)
    repos = a.check_repo or CHECK_DEFAULT.get(a.proj, [a.hub])
    land = a.landing_repo or LANDING_DEFAULT.get(a.proj, a.hub)
    rc, res = check(a.proj, a.dlv, a.hub, land, repos, a.against)
    for k, st, msg in res:
        print(f"[LANDING-GATE] {k:<8} {st:<5} {msg}")
    print(f"[LANDING-GATE] 汇总：{'PASS' if rc == 0 else 'BLOCK'} rc={rc}  proj={a.proj} against={a.against}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
