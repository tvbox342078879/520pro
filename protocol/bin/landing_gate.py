#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""landing_gate —— 交单四件事的机检（CI-003）
① 单在 inbox/<proj>/ 存在（走提交环节，不是只在会话里报）
② commit 字段的 sha 在指定仓里 cat-file -e 可达（本地没推 = NO）
③ git branch -r --contains <commit> 命中 --against（默认 origin/main）
④ instr_sha 可达（在 hub 仓）
⑤ commit 被至少一个 ref 引用（for-each-ref --contains 非空）
   —— 防「悬空提交」：对象在库里、但没有任何分支/远端/标签指向它，
      push 无从下手，事后查不出它到底推没推（2026-12-11 520 实例）

用法：
  python3 audit/landing_gate.py --proj iAn --dlv INSTR...   # --dlv 缺省取 inbox 最新 DLV
  python3 audit/landing_gate.py --proj 520 --landing-repo /home/user/520pro \
        --check-repo /home/user/520pro --check-repo /home/user/work/hub-main
  python3 audit/landing_gate.py --dlv-file <本地单.md>   # 写单前置：读本地单，INBOX 记 LOCAL
  python3 audit/landing_gate.py --selftest

rc: 0 全过 / 2 有不过（逐条报哪条、实际值） / 3 用法或环境错
"""
import argparse, json, os, re, subprocess, sys, tempfile, shutil

HUB_DEFAULT = "/home/user/work/hub-main"
# 2026-12-12：路径不再硬编码，统一走 protocol/repo_resolve 三层解析（env / repo_map.local.json / repo_map）
#   原因见 repo_resolve.py 头：硬编码审计侧镜像 → 施工方那台全空靶，红是量错地方。
_HUB_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PROTO = os.path.join(_HUB_ROOT, "protocol")
if _PROTO not in sys.path:
    sys.path.insert(0, _PROTO)
from _gitenv import clean_env  # CI-027：清 GIT_ 防 git -C 被 GIT_DIR 劫持（selftest 造真提交）
try:
    import repo_resolve as _rr
    _PROJS = _rr.projects()
    _RESOLVED = {p: (_rr.resolve(p)[0] or "") for p in _PROJS}
except Exception:
    _RESOLVED = {}
CHECK_DEFAULT = {
    "iAn": [p for p in (_RESOLVED.get("iAn"),) if p] + [HUB_DEFAULT],
    "520": [p for p in (_RESOLVED.get("520"),) if p] + [HUB_DEFAULT],
    "AppV2": [p for p in (_RESOLVED.get("AppV2"),) if p] + [HUB_DEFAULT],
}
LANDING_DEFAULT = dict(_RESOLVED) or {"iAn": "", "520": "", "AppV2": ""}


def sh(cmd, cwd=None):
    p = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True,
                       env=clean_env())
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


def ref_contains(sha, repos):
    """返回「指向该提交的 ref 名」——本地分支/远端跟踪/标签都会算。
    HEAD 是符号引用，不在 refs/ 下，因此 detached 提交不构成 ref。"""
    for r in repos:
        if not os.path.isdir(r):
            continue
        out, rc = sh(f"git for-each-ref --contains {sha} --format='%(refname)'", r)
        if rc != 0:
            continue
        names = [x.strip() for x in out.splitlines() if x.strip()]
        if names:
            return names, r
    return [], None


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


def check(proj, dlv, hub, landing_repo, check_repos, against, quiet=False, dlv_file=None):
    inbox_ref = f'origin/inbox/{proj}'
    res = []
    if dlv_file:
        # --dlv-file：写单前置专用。读本地单，INBOX 记 LOCAL，不验远端入库。
        # 不传此参数时下面 else 分支原逻辑一字未改。
        if not os.path.isfile(dlv_file):
            return 2, [("INBOX", "FAIL", f"本地单不存在：{dlv_file}（--dlv-file）")]
        txt = open(dlv_file, encoding='utf-8').read()
        res.append(("INBOX", "PASS(LOCAL)", f"{dlv_file} 本地单（未验远端入库，写单前置专用）"))
    else:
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
    # 与 dlv_verify.py 头部同一句话（DLVANCHOR A5-2）：commit = 提交标识（允许工作期提交）；
    # landing_ref = 产物真实落点；锚点判定一律按文件路径，不按字段互推。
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
        if ok:
            # REF 核「落点」而非 commit 字段：落点才是必须推出去的东西；
            # commit 字段允许写工作期提交，只要 landing_ref/progress_ref 给了真落点
            names, _w = ref_contains(land_sha, [landing_repo] if os.path.isdir(landing_repo) else check_repos)
            res.append(("REF", "PASS" if names else "FAIL",
                        (f"落点 {land_sha} 被 {len(names)} 个 ref 引用（{', '.join(names[:2])}{'…' if len(names) > 2 else ''}）" if names
                         else f"落点 {land_sha} 无任何 ref 指向（悬空提交：对象在库里但没有名字，push 无处下手）")))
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
    # 悬空提交：对象存在、但删除分支后无任何 ref 指向（detached 的 HEAD 不算 ref）
    sh('git checkout -q -B tmpghost 2>/dev/null; git -c user.name=t -c user.email=t@t commit -q --allow-empty -m ghost', biz)
    ghost_sha, _ = sh('git rev-parse HEAD', biz)
    sh('git checkout -q --detach; git update-ref -d refs/heads/tmpghost', biz)
    gh_names, _ = ref_contains(ghost_sha, [biz])
    assert not gh_names, f"fixture 未造成悬空：{gh_names}"
    # hub 仓：造一个 inbox 引用（instr_sha 必须在 hub 里可达）
    sh('mkdir -p inbox/T', hub)
    hub_sha, _ = sh('git rev-parse HEAD', hub)
    open(os.path.join(hub, 'inbox/T/DLV-ok.md'), 'w').write(
        f'---\ncommit: {main_sha}\ninstr_sha: {hub_sha}\n---\n')
    open(os.path.join(hub, 'inbox/T/DLV-instr.md'), 'w').write(
        f'---\ncommit: {main_sha}\ninstr_sha: deadbeef00000000000000000000000000000000\n---\n')
    open(os.path.join(hub, 'inbox/T/DLV-feat.md'), 'w').write(
        f'---\ncommit: {feat_sha}\ninstr_sha: {main_sha}\n---\n')
    open(os.path.join(hub, 'inbox/T/DLV-orphan.md'), 'w').write(
        f'---\ncommit: {ghost_sha}\ninstr_sha: {hub_sha}\n---\n')
    open(os.path.join(hub, 'inbox/T/DLV-ghost.md'), 'w').write(
        f'---\ncommit: deadbeef00000000000000000000000000000000\ninstr_sha: {main_sha}\n---\n')
    open(os.path.join(hub, 'inbox/T/DLV-nodlv.md'), 'w').write('not a delivery')
    sh('git add -A && git -c user.name=t -c user.email=t@t commit -q -m inbox && git update-ref refs/remotes/origin/inbox/T HEAD', hub)
    # 写单前置用的本地单（还没入库）：INBOX 记 LOCAL，其余三项照查
    local_dlv = os.path.join(tmp, 'DLV-local.md')
    open(local_dlv, 'w', encoding='utf-8').write(f'---\ncommit: {main_sha}\ninstr_sha: {hub_sha}\n---\n')

    cases = [
        ("全过", "DLV-ok.md", 0),
        ("只在feat", "DLV-feat.md", 2),
        ("instr不可达", "DLV-instr.md", 2),
        ("sha不存在", "DLV-ghost.md", 2),
        ("悬空提交", "DLV-orphan.md", 2),
        ("单没入库", "DLV-none.md", 2),
        ("本地单LOCAL", "@local", 0),
    ]
    ok = 0
    for name, d, want in cases:
        if d == "@local":
            rc, det = check("T", None, hub, biz, [biz, hub], "origin/main", dlv_file=local_dlv)
        else:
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
    ap.add_argument("--dlv-file", default=None)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.proj:
        print("--proj 必填"); return 3
    _fo, _frc = sh('timeout 20 git -c http.version=HTTP/1.1 fetch -q origin "+refs/heads/*:refs/remotes/origin/*" --prune', a.hub)
    if _frc != 0:
        print(f"[LANDING-GATE] WARN 远端 fetch rc={_frc}（20s 限时，通道半通不卡死），降级用本地 refs 判定")
    repos = a.check_repo or CHECK_DEFAULT.get(a.proj, [a.hub])
    land = a.landing_repo or LANDING_DEFAULT.get(a.proj, a.hub)
    rc, res = check(a.proj, a.dlv, a.hub, land, repos, a.against, dlv_file=a.dlv_file)
    for k, st, msg in res:
        print(f"[LANDING-GATE] {k:<8} {st:<5} {msg}")
    print(f"[LANDING-GATE] 汇总：{'PASS' if rc == 0 else 'BLOCK'} rc={rc}  proj={a.proj} against={a.against}")
    if rc != 0:
        try:
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "protocol", "bin"))
            import door_hint
            door_hint.print_hint("D-SUBMIT")
        except Exception:
            pass
    return rc


if __name__ == "__main__":
    sys.exit(main())
