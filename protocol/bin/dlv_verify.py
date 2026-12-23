#!/usr/bin/env python3
# 交付单事实核验器（P-038 配套 / v1.55 工具件）
# 只核可复算的断言：commit/blob 存在性、commit 是否含本单、字节数、sha256、cat-file 预言。
# 不做语义判断，不能替代审单；作用是把"最容易漏、最容易被编"的部分先筛掉。
# 用法: dlv_verify.py <单文件> [仓目录](默认当前工作目录)
# rc: 0 全绿 / 1 有 BAD / 2 只有 NO-ANCHOR
import sys, re, json, hashlib, subprocess, pathlib

OK, BAD, NOA = "[ANCHOR-OK]  ", "[ANCHOR-BAD] ", "[NO-ANCHOR]  "


def git(repo, *args):
    return subprocess.run(["git", "-C", repo] + list(args),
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


def main():
    if len(sys.argv) < 2:
        print("用法: dlv_verify.py <单文件> [仓目录]")
        return 2
    p = pathlib.Path(sys.argv[1])
    if not p.is_file():
        print("BLOCK 文件不存在：%s" % p)
        return 1
    repo = sys.argv[2] if len(sys.argv) > 2 else "."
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
    okn = 0

    # 1) commit 锚：存在性 + 是否真的含本单（520 044 错位就是这一条抓的）
    com = fm.get("commit", "")
    if re.fullmatch(r"[0-9a-f]{7,40}", com or ""):
        r = git(repo, "cat-file", "-e", com + "^{commit}")
        if r.returncode != 0:
            print(BAD + "commit %s 在仓里不存在" % com); bad += 1
        else:
            files = git(repo, "show", "--name-only", "--format=", com).stdout
            hit = any(pathlib.Path(x).name in (dlv_id + ".md",) for x in files.splitlines())
            if hit:
                miss = _refs_miss(repo, com)
                if miss:
                    print("[ANCHOR-WARN] 落点错位：commit %s 只在 %s，不在核验分支 —— 产物未合到 main，不算未交但也不算已交" % (com[:12], miss))
                    noa += 1
                else:
                    print(OK + "commit %s 存在，且该提交内含 %s.md" % (com[:12], dlv_id)); okn += 1
            else:
                # 交付单不可能包含自己所在的提交（自指悖论），合法写法有两种：
                #   甲 指向「证据提交」（本单文件的直接父）；乙 指向本单所在提交本身。
                real = git(repo, "log", "--all", "--format=%H", "--", "*/%s.md" % dlv_id).stdout.split()
                if real:
                    top = real[0]
                    par = git(repo, "log", "-1", "--format=%H", top + "^").stdout.strip()
                    if com.startswith(par[:7]) or par.startswith(com) or com.startswith(top):
                        print(OK + "commit %s 是证据提交的直接父（自指悖论下的合法锚）" % com[:12]); okn += 1
                    elif git(repo, "merge-base", "--is-ancestor", com, top).returncode == 0:
                        print(NOA + "commit %s 只是本单提交的更远祖先（弱锚）：%s" % (com[:12], top[:12])); noa += 1
                    else:
                        print(BAD + "commit %s 与本单提交 %s 无祖先关系（真错锚）" % (com[:12], top[:12])); bad += 1
                else:
                    print(NOA + "commit %s 存在，但仓里找不到 %s.md，无法判断锚点" % (com[:12], dlv_id)); noa += 1
    elif com:
        print(NOA + "commit 字段无法解析：%s" % com[:20]); noa += 1

    # 2) git 对象锚（只认 blob / c-object；sha256 是内容哈希，不是对象，不能按对象核）
    for h in set(re.findall(r"\b(?:blob|c-object|git-object|对象)\s*[=:：]?\s*([0-9a-f]{7,40})\b", body, re.I)):
        r = git(repo, "cat-file", "-e", h)
        if r.returncode == 0:
            print(OK + "git 对象 %s 存在" % h[:12]); okn += 1
        else:
            print(BAD + "声明的 git 对象 %s 不存在（编造锚）" % h[:12]); bad += 1

    # 2b) sha256 文件哈希：同行必须能定位到文件才核，否则记 NO-ANCHOR（不判编造）
    hash_re = re.compile(r"(?:sha256|sha)\s*[=:：]?\s*([0-9a-f]{12,64})", re.I)
    file_re = re.compile(r"[`\"]?([A-Za-z0-9_./-]+\.(?:md|sh|py|json|zip|kt|java|log|patch))[`\"]?")
    for ln in body.splitlines():
        hm = hash_re.search(ln)
        if not hm:
            continue
        fm2 = file_re.search(ln)
        if not fm2:
            print(NOA + "告了 sha 但同段无文件名，无法复算：%s" % ln.strip()[:55]); noa += 1
            continue
        cand = [pathlib.Path(repo) / fm2.group(1), pathlib.Path("/tmp") / pathlib.Path(fm2.group(1)).name]
        f2 = next((c for c in cand if c.is_file()), None)
        if not f2:
            print(NOA + "sha 指向的文件取不到，无法复算：%s" % fm2.group(1)); noa += 1
            continue
        real = hashlib.sha256(f2.read_bytes()).hexdigest()
        if real.startswith(hm.group(1)[:12]):
            print(OK + "%s sha256 与声明一致" % fm2.group(1)); okn += 1
        else:
            print(BAD + "%s sha256 声明 %s 实际 %s" % (fm2.group(1), hm.group(1)[:12], real[:12])); bad += 1

    # 3) 字节数断言：`N B` / `N 字节`，若同段能定位文件名则复算
    for ln in body.splitlines():
        if not re.search(r"\d+\s*(?:B|字节)", ln):
            continue
        claim = int(re.search(r"(\d+)\s*(?:B|字节)", ln).group(1))
        fmatch = re.search(r"[`\"]?([A-Za-z0-9_./-]+\.(?:md|sh|py|json|zip|kt|java))[`\"]?", ln)
        if not fmatch:
            print(NOA + "字节断言 %d 未指明文件，无法复算：%s" % (claim, ln.strip()[:50])); noa += 1
            continue
        f = pathlib.Path(repo) / fmatch.group(1)
        if not f.exists():
            print(NOA + "字节断言指向的文件不在本仓，无法复算：%s" % fmatch.group(1)); noa += 1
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

    print("\n合计：OK=%d BAD=%d NO-ANCHOR=%d" % (okn, bad, noa))
    if bad:
        print("判定：BLOCK（存在事实不符或编造锚，须打回）")
        return 1
    if noa:
        print("判定：PARTIAL（有断言无锚，按 D-27 计瑕疵，可采信但记一笔）")
        return 2
    print("判定：PASS（可复算项全部一致；语义正确性仍需人审）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
