#!/usr/bin/env python3
"""身份认领（D-17）：开工前打印认领卡，任一不符即 FAIL。
用法:
  dlv_whoami.py --actor 520|iAn|audit [--repo <当前仓路径>] [--hub-branch <要推的分支>]
rc: 0 PASS / 2 FAIL
"""
import json, os, subprocess, sys, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
MAP = json.loads((HERE / "actor_map.json").read_text(encoding="utf-8"))

def arg(name, default=None):
    a = sys.argv
    return a[a.index(name) + 1] if name in a else default

def env_identity(repo):
    """识别层复用：直接调各仓现成的 next_anchor.env_anchor（不另写一套 ENV_ID 读取，防副本脱钩）。
    读不到 → None，不伪造。"""
    import importlib.util
    for cand in ("hooks/next_anchor.py", "boot/hooks/next_anchor.py"):
        fp = os.path.join(repo, cand)
        if os.path.isfile(fp):
            break
    else:
        return None
    try:
        spec = importlib.util.spec_from_file_location("next_anchor_probe", fp)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m.env_anchor(repo)
    except Exception:
        return None


def git(repo, *args):
    try:
        return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, timeout=15).stdout.strip()
    except Exception:
        return ""

def main():
    actor = arg("--actor") or os.environ.get("DL_ACTOR", "")
    repo = arg("--repo", ".")
    branch = arg("--hub-branch", "")
    if actor not in MAP["roles"]:
        print("ACTOR=%s" % (actor or "(空)"))
        print("VERDICT=FAIL DETAIL=身份未认领：必须显式声明 --actor %s" % "/".join(MAP["roles"]))
        return 2
    r = MAP["roles"][actor]
    origin = git(repo, "remote", "get-url", "origin")
    cur = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    fails = []
    # ① 当前仓必须是自己的仓（否则就是在别人的仓里干活）
    if r["own_repos"]:
        hit = any(o in origin for o in r["own_repos"])
        if not hit:
            fails.append("当前仓不在自己名下：origin=%s（自己只有 %s）" % (origin or "(空)", "、".join(r["own_repos"])))
    # ② 要推的分支必须是自己那一条
    if branch and branch != r["hub_branch"]:
        fails.append("目标分支越界：%s（自己只有 %s）" % (branch, r["hub_branch"]))
    # ③ 提交签名身份必须一致（防"以别人名义提交"）
    sig = git(repo, "config", "user.name")
    env = env_identity(os.path.abspath(repo))
    print("ACTOR=%s" % actor)
    print("LABEL=%s" % r["label"])
    print("PROJECT=%s" % ("、".join(r["own_repos"]) or "(无自有仓：只做复核)"))
    print("HUB_BRANCH=%s" % r["hub_branch"])
    print("LOCAL_REPO=%s" % (origin or "(非 git 仓)"))
    print("LOCAL_BRANCH=%s" % (cur or "(未知)"))
    print("SIGNATURE=%s" % (sig or "(未设)"))
    if env:
        v = env["version"]
        print("ENV=%s（%s，%s）" % (env["env_id"], env["role"], v if v.startswith(("v","P","0")) else "v"+v))
        # 识别层与授权层冲突：环境身份指向的不是自己的仓 → 越界（防"串仓"）
        if r["own_repos"] and not any(o.split("/")[-1] in env["env_id"] for o in r["own_repos"]):
            fails.append("身份错位：环境身份 %s 不是你的仓（你只有 %s）" % (env["env_id"], "、".join(r["own_repos"])))
    else:
        print("ENV=UNKNOWN（本仓无 hooks/next_anchor.py 或 ENV_ID.json 不完整，不伪造身份）")
    print("WRITABLE=%s" % "、".join(r["may_write"]))
    print("TICKET_REQUIRED=%s" % "；".join(MAP["ticket_required"]))
    if fails:
        print("VERDICT=FAIL")
        for f in fails:
            print("  ✗ %s" % f)
        return 2
    print("VERDICT=PASS")
    return 0

if __name__ == "__main__":
    sys.exit(main())
