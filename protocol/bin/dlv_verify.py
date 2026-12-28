#!/usr/bin/env python3
# 交付单事实核验器（P-038 配套 / v1.55 工具件）
# 只核可复算的断言：commit/blob 存在性、commit 是否含本单、字节数、sha256、cat-file 预言。
# 不做语义判断，不能替代审单；作用是把"最容易漏、最容易被编"的部分先筛掉。
# 用法: dlv_verify.py <单文件> [仓目录](默认当前工作目录)
# rc: 0 全绿 / 1 有 BAD / 2 只有 NO-ANCHOR 或 WEAK-ANCHOR
#
# 2026-12-29 INSTR-520-20261229-DLVANCHOR（锚点判据双轨制修复 A/C/D 组）：
#   dlv_id 是受 DLV_ID_RE 约束的语义代号（禁连字符），允许与单文件名不同；
#   锚点反查一律按核验入口传入的单文件实际路径 os.path.relpath(p, repo)，
#   不再用 dlv_id 拼 ".md" 反查提交。WEAK-ANCHOR 独立成码，与 NO-ANCHOR 分开计数；
#   无法定位文件的中性情形走 SKIP-NOFILE，不计入 noa。
#   A5 语义（与 landing_gate.py:119-143 同一句话）：commit = 提交标识（允许工作期提交）；
#   landing_ref = 产物真实落点；锚点判定一律按文件路径，不按字段互推。
import sys, os, re, json, hashlib, subprocess, pathlib

OK, BAD, NOA, WEAK, SKIP = "[ANCHOR-OK]  ", "[ANCHOR-BAD] ", "[NO-ANCHOR]  ", "[WEAK-ANCHOR]", "[SKIP-NOFILE]"


def git(repo, *args):
    # core.quotepath=false：中文路径必须原样输出，否则 git show --name-only 会把
    # docs/交付/... 转义成字节串，导致 rel 命中失败（2026-12-29 DLVANCHOR 实测）
    return subprocess.run(["git", "-C", repo, "-c", "core.quotepath=false"] + list(args),
                          capture_output=True, text=True)


def _refs_for(repo):
    """该仓的核验分支集合：按路径反查项目名，取登记条目 refs；未登记返回 []。
    路径解析统一走 repo_resolve（支持软链与本机 local 覆盖）。"""
    try:
        import repo_resolve
    except Exception:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
        try:
            import repo_resolve
        except Exception:
            return []
    try:
        proj = repo_resolve.proj_of_path(repo)
        if not proj:
            return []
        return repo_resolve.meta_of(proj).get("refs", [])
    except Exception:
        return []


def _refs_miss(repo, com):
    """commit 存在但不在核验分支上 → 返回它实际所在的分支（落点错位），否则 None。"""
    want = _refs_for(repo)
    if not want:
        return None
    got = git(repo, "branch", "-r", "--contains", com).stdout
    if not got.strip():
        return None
    hit = [w for w in want if any(b.strip().endswith(w) for b in got.splitlines())]
    if hit:
        return None
    return ", ".join(x.strip() for x in got.splitlines() if x.strip())


def _same_sha(a, b):
    """7~40 位 sha 互前缀视为同一提交（支持短 sha 与全 sha 互比）。"""
    return bool(a and b and len(a) >= 7 and len(b) >= 7
                and (a.startswith(b[:7]) or b.startswith(a[:7])))


def main():
    if len(sys.argv) < 2:
        print("用法: dlv_verify.py <单文件> [仓目录]")
        return 2
    p = pathlib.Path(sys.argv[1])
    if not p.is_file():
        print("BLOCK 文件不存在：%s" % p)
        return 1
    repo = sys.argv[2] if len(sys.argv) > 2 else "."
    # A1/A2：唯一路径真源 = 第 1 入参 p 相对 repo root 的实际路径；dlv_id 不参与反查
    rel = os.path.relpath(str(p), str(repo)).replace(os.sep, "/")
    raw = p.read_text(encoding="utf-8")

    fm = {}
    m = re.match(r"(?s)^---\s*\n(.*?)\n---", raw)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                fm[k.strip()] = v.strip()

    dlv_id = fm.get("dlv_id", p.stem)
    body = raw[m.end():] if m else raw
    bad = 0
    noa = 0
    weak = 0
    skip = 0
    okn = 0

    # 1) 锚点（A5-1）：输入 = 本单文件实际路径 rel + landing_ref（若有）；
    #    commit 仅作提交标识与可达性参考，不再承担「本单提交」语义（与 landing_gate 口径一致）。
    com = fm.get("commit", "")
    land = fm.get("landing_ref", "").strip()
    anchor = land if re.fullmatch(r"[0-9a-f]{7,40}", land) else com
    if re.fullmatch(r"[0-9a-f]{7,40}", com or ""):
        if git(repo, "cat-file", "-e", com + "^{commit}").returncode != 0:
            print(BAD + "commit %s 在仓里不存在" % com); bad += 1
    if re.fullmatch(r"[0-9a-f]{7,40}", anchor or ""):
        r = git(repo, "cat-file", "-e", anchor + "^{commit}")
        if r.returncode != 0:
            print(BAD + "锚点 %s 在仓里不存在" % anchor); bad += 1
        else:
            files = [x.strip().replace(os.sep, "/")
                     for x in git(repo, "show", "--name-only", "--format=", anchor).stdout.splitlines()]
            # A2：核的是该单文件本身是否出现在 git show --name-only <anchor> 中
            hit = rel in files
            if hit:
                miss = _refs_miss(repo, anchor)
                if miss:
                    print("[ANCHOR-WARN] 落点错位：锚点 %s 只在 %s，不在核验分支 —— 产物未合到 main，不算未交但也不算已交" % (anchor[:12], miss))
                    noa += 1
                else:
                    print(OK + "锚点 %s 存在，且该提交内含 %s" % (anchor[:12], rel)); okn += 1
            else:
                # 交付单不可能包含自己所在的提交（自指悖论），合法写法有两种：
                #   甲 指向「证据提交」（本单文件的直接父）；乙 指向本单所在提交本身。
                # A1：real 按单文件实际路径反查，消除 dlv_id 与文件名双轨制误报
                real = git(repo, "log", "--all", "--format=%H", "--", rel).stdout.split()
                if real:
                    top = real[0]
                    par = git(repo, "log", "-1", "--format=%H", top + "^").stdout.strip()
                    # 合法锚甲：存在任一含本单的提交，其直接父即 anchor。
                    # 后续勘误提交改写了同一文件，不应把历史合法锚退化成弱锚。
                    legal_parent = any(
                        _same_sha(anchor, git(repo, "log", "-1", "--format=%H", t + "^").stdout.strip())
                        for t in real)
                    # 既认「直接父」（甲），也认「本单所在提交本身」（乙）
                    if _same_sha(anchor, top) or _same_sha(anchor, par) or legal_parent:
                        print(OK + "锚点 %s 是证据提交的直接父（自指悖论下的合法锚）" % anchor[:12]); okn += 1
                    elif git(repo, "merge-base", "--is-ancestor", anchor, top).returncode == 0:
                        # C3：WEAK-ANCHOR = 查到了但指向更远祖先、锚不精确；与 NO-ANCHOR（查不到）分开计数
                        print(WEAK + "锚点 %s 只是本单提交的更远祖先（弱锚）：%s" % (anchor[:12], top[:12])); weak += 1
                    else:
                        print(BAD + "锚点 %s 与本单提交 %s 无祖先关系（真错锚）" % (anchor[:12], top[:12])); bad += 1
                else:
                    print(NOA + "锚点 %s 存在，但仓里找不到 %s，无法判断锚点" % (anchor[:12], rel)); noa += 1
    elif anchor:
        print(NOA + "锚点字段无法解析：%s" % anchor[:20]); noa += 1

    # 2) git 对象锚（只认 blob / c-object；sha256 是内容哈希，不是对象，不能按对象核）
    for h in set(re.findall(r"\b(?:blob|c-object|git-object|对象)\s*[=:：]?\s*([0-9a-f]{7,40})\b", body, re.I)):
        r = git(repo, "cat-file", "-e", h)
        if r.returncode == 0:
            print(OK + "git 对象 %s 存在" % h[:12]); okn += 1
        else:
            print(BAD + "声明的 git 对象 %s 不存在（编造锚）" % h[:12]); bad += 1

    # 2b) sha256 文件哈希：同行必须能定位到文件才核，否则记 SKIP-NOFILE（中性，不计入 noa）
    hash_re = re.compile(r"(?:sha256|sha)\s*[=:：]?\s*([0-9a-f]{12,64})", re.I)
    file_re = re.compile(r"[`\"]?([A-Za-z0-9_./-]+\.(?:md|sh|py|json|zip|kt|java|log|patch))[`\"]?")
    for ln in body.splitlines():
        hm = hash_re.search(ln)
        if not hm:
            continue
        fm2 = file_re.search(ln)
        if not fm2:
            print(SKIP + "告了 sha 但同段无文件名，跳过复算：%s" % ln.strip()[:55]); skip += 1
            continue
        cand = [pathlib.Path(repo) / fm2.group(1), pathlib.Path("/tmp") / pathlib.Path(fm2.group(1)).name]
        f2 = next((c for c in cand if c.is_file()), None)
        if not f2:
            print(SKIP + "sha 指向的文件取不到，跳过复算：%s" % fm2.group(1)); skip += 1
            continue
        real = hashlib.sha256(f2.read_bytes()).hexdigest()
        if real.startswith(hm.group(1)[:12]):
            print(OK + "%s sha256 与声明一致" % fm2.group(1)); okn += 1
        else:
            print(BAD + "%s sha256 声明 %s 实际 %s" % (fm2.group(1), hm.group(1)[:12], real[:12])); bad += 1

    # 3) 字节数断言（D1/D3）：只认「数字前非 '=' 且数字后紧跟『字节』」，
    #    不把 A=0 B=0、入池条目：0、6 条、sha256=... 误吃成字节断言；
    #    无法定位文件时走 SKIP-NOFILE，不计入 noa（D2）。
    byte_re = re.compile(r"(?<![=\d])(\d+)\s*字节")
    for ln in body.splitlines():
        bm = byte_re.search(ln)
        if not bm:
            continue
        claim = int(bm.group(1))
        fmatch = re.search(r"[`\"]?([A-Za-z0-9_./-]+\.(?:md|sh|py|json|zip|kt|java))[`\"]?", ln)
        if not fmatch:
            print(SKIP + "字节断言 %d 未指明文件，跳过复算：%s" % (claim, ln.strip()[:50])); skip += 1
            continue
        f = pathlib.Path(repo) / fmatch.group(1)
        if not f.exists():
            print(SKIP + "字节断言指向的文件不在本仓，跳过复算：%s" % fmatch.group(1)); skip += 1
            continue
        real = f.stat().st_size
        if real == claim:
            print(OK + "%s 字节 %d 与实物一致" % (fmatch.group(1), real)); okn += 1
        else:
            print(BAD + "%s 声明 %d 字节，实物 %d 字节（差 %+d）"
                  % (fmatch.group(1), claim, real, real - claim)); bad += 1

    # 4) 明文预言：`git cat-file -e <rev>:<path>` 可直接复跑
    for rev, path in set(re.findall(r"git cat-file -e\s+([^\s:]+):(\S+)", body)):
        # 跳过示例占位符（单里常写 `git cat-file -e <rev>:<path>`、`fe8eddf:$p` 作格式说明）
        if any(ch in path for ch in "$<>*") or path in ('<path>', '$p', 'PATH'):
            continue
        r = git(repo, "cat-file", "-e", "%s:%s" % (rev, path))
        if r.returncode == 0:
            print(OK + "预言 %s:%s 成立" % (rev, path)); okn += 1
        else:
            print(BAD + "预言 %s:%s 不成立（该路径在此 rev 不存在）" % (rev, path)); bad += 1

    print("\n合计：OK=%d BAD=%d NO-ANCHOR=%d WEAK-ANCHOR=%d SKIP-NOFILE=%d" % (okn, bad, noa, weak, skip))
    if bad:
        print("判定：BLOCK（存在事实不符或编造锚，须打回）")
        return 1
    if noa or weak:
        print("判定：PARTIAL（有断言无锚，按 D-27 计瑕疵，可采信但记一笔）")
        return 2
    print("判定：PASS（可复算项全部一致；语义正确性仍需人审）")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
