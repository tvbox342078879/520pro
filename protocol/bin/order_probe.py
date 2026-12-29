#!/usr/bin/env python3
# CI-001 复发预防闸：令道自检。拉令后强制对真远端 head 取证，禁止只读本地 stale 引用。
# 根因背景：B-520-002（拉令停在 064）——只读 refs/remotes/origin/* 缓存、没 ls-remote 真远端。
# 挂点：dlv.sh enter 的 [4] 双向对账之后（任何机器装 protocol 即自动跑，不靠人记得）。
# 输出：ORDER_PROBE remote_head=<sha> local_ref=<sha> ahead=<n> behind=<n> verdict=PASS|BLOCK|UNKNOWN
# rc：0 PASS（真远端=本地缓存）/ 2 BLOCK（有差集，必须先 ff 再开工）/ 3 UNKNOWN（读不到真远端）
import subprocess
import sys
import argparse


def run(cmd, cwd):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def probe(repo, remote, branch):
    ref = "refs/heads/%s" % branch
    cmd_ls = ["git", "ls-remote", remote, ref]
    rc1, out1, err1 = run(cmd_ls, repo)
    if rc1 != 0 or not out1.strip():
        print("ORDER_PROBE cmd='%s' rc=%d out='%s' err='%s'" % (" ".join(cmd_ls), rc1, out1[:80], err1[:80]))
        print("ORDER_PROBE verdict=UNKNOWN 读不到真远端 head（网络/权限），按 B-02 不判通过")
        return 3, None
    remote_head = out1.split()[0]
    cmd_ref = ["git", "rev-parse", "refs/remotes/%s/%s" % (remote, branch)]
    rc2, out2, err2 = run(cmd_ref, repo)
    if rc2 != 0:
        print("ORDER_PROBE cmd='%s' rc=%d —— 本地无该跟踪引用，先 fetch" % (" ".join(cmd_ref), rc2))
        print("ORDER_PROBE verdict=UNKNOWN")
        return 3, None
    local_ref = out2.strip()
    cmd_cnt = ["git", "rev-list", "--left-right", "--count", "%s...%s" % (local_ref, remote_head)]
    rc3, out3, _ = run(cmd_cnt, repo)
    if rc3 != 0:
        print("ORDER_PROBE cmd='%s' rc=%d —— 对象不齐（远端 commit 未 fetch 到本地）" % (" ".join(cmd_cnt), rc3))
        print("ORDER_PROBE verdict=UNKNOWN 先 fetch 该分支再跑")
        return 3, None
    ahead, behind = out3.split()[:2]
    print("ORDER_PROBE cmd='%s' -> %s" % (" ".join(cmd_ls), remote_head))
    print("ORDER_PROBE cmd='%s' -> %s" % (" ".join(cmd_ref), local_ref))
    print("ORDER_PROBE cmd='%s' -> ahead=%s behind=%s" % (" ".join(cmd_cnt), ahead, behind))
    if ahead != "0" or behind != "0":
        print("ORDER_PROBE verdict=BLOCK 本地与真远端不一致（领先%s/落后%s）——按 B-03 先 ff/merge 再开工" % (ahead, behind))
        return 2, remote_head
    print("ORDER_PROBE verdict=PASS 真远端=本地缓存，令读取可信")
    return 0, remote_head


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--remote", default="origin")
    ap.add_argument("--branch", default="inbox/520")
    a = ap.parse_args()
    rc, _ = probe(a.repo, a.remote, a.branch)
    raise SystemExit(rc)


if __name__ == "__main__":
    main()
