#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CI-006 / INSTR-520-20261220-127：交付单 repo 字段自验判据（我侧口径）。

审计侧 dlv_check 强制逻辑（e3628f58）由审计落地，本脚本不替代它；本脚本用于
我侧出单前自证四验收：①repo 非空 ②值在五键内 ③repo+hub 真 sha 跨仓可解析
④仓与 sha 对得上。判据真源：protocol/repo_map.json（keys 数组）。

用法：
  python3 verify/repo_field_check.py <单文件> [--selftest]
  # 多仓解析路径来源（优先级）：ZHIYUAN_REPO_<KEY> 环境变量 → 仓根
  # repo_map.local.json（不进仓）→ 均未配则该仓跳过解析（不冒充命中）。
退出码：0 全绿 / 1 有红 / 2 用法错
红标签：CI006_NO_REPO / CI006_BAD_REPO / CI006_BAD_SHA / CI006_REPO_MISMATCH
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = os.path.join(ROOT, "protocol", "repo_map.json")
LABELS = ("CI006_NO_REPO", "CI006_BAD_REPO", "CI006_BAD_SHA", "CI006_REPO_MISMATCH")


def load_keys():
    try:
        d = json.load(open(MAP, encoding="utf-8"))
        return d["keys"]
    except Exception:
        return ["520", "hub", "iAn", "AppV2", "ai520"]  # 与审计侧真源一致


def parse_fm(text):
    m = re.match(r"\ufeff?---\s*\n(.*?)\n---", text, re.S)
    if not m:
        return {}
    d = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            d[k.strip()] = v.strip().split("#", 1)[0].strip().strip('"').strip("'")
    return d


def repo_path(key):
    """多仓解析路径：环境变量 → repo_map.local.json → 未配置返 None。"""
    env = os.environ.get("ZHIYUAN_REPO_" + key.upper())
    if env and os.path.isdir(env):
        return env
    local = os.path.join(ROOT, "repo_map.local.json")
    if os.path.isfile(local):
        try:
            d = json.load(open(local, encoding="utf-8"))
            p = d.get(key, {}).get("path") if isinstance(d.get(key), dict) else d.get(key)
            if p and os.path.isdir(p):
                return p
        except Exception:
            pass
    return None


def cat_file_in(repo, sha):
    """sha 是否在该仓对象库可解析为 commit。"""
    if not repo or not os.path.isdir(os.path.join(repo, ".git")) and not os.path.isdir(repo):
        return False
    r = subprocess.run(["git", "-C", repo, "cat-file", "-e", sha + "^{commit}"],
                       capture_output=True, text=True)
    return r.returncode == 0


def check_file(path, keys=None):
    keys = keys or load_keys()
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        return [("CI006_BAD_SHA", "文件读不到: %s" % path)]
    fm = parse_fm(text)
    reds = []
    repo = fm.get("repo", "")
    sha = fm.get("commit", "")
    # ① repo 非空
    if not repo:
        reds.append(("CI006_NO_REPO", "缺 repo 字段"))
        return reds
    # ② 值域五键
    if repo not in keys:
        reds.append(("CI006_BAD_REPO", "repo=%s 不在五键 %s 内（禁全称）" % (repo, "|".join(keys))))
        return reds
    # ③ sha 形态
    if not re.match(r"^[0-9a-fA-F]{7,40}$", sha):
        reds.append(("CI006_BAD_SHA", "commit 非 sha：%s" % sha))
        return reds
    # ④ 跨仓解析 + 仓与 sha 对得上
    #    在所有已配置仓里找 sha 落在哪些仓；声明仓必须命中，且不得只落在别仓。
    hits, configured = [], []
    for k in keys:
        p = repo_path(k)
        if p:
            configured.append(k)
            if cat_file_in(p, sha):
                hits.append(k)
    if not configured:
        return reds  # 未配任何仓路径——③ 的"解析"客观不可测，不冒充命中（B-02）
    if repo not in hits:
        if hits:
            reds.append(("CI006_REPO_MISMATCH",
                         "声明 repo=%s 但 sha 实际在 %s（错标）" % (repo, "/".join(hits))))
        else:
            reds.append(("CI006_BAD_SHA", "sha=%s 在已配置仓 %s 均未找到" % (sha, "/".join(configured))))
    return reds


def selftest():
    import tempfile
    keys = load_keys()
    # 造两个临时 git 仓：A 仓一个 commit、B 仓另一个 commit
    with tempfile.TemporaryDirectory() as d:
        repos = {}
        for name in ("a", "b"):
            rp = os.path.join(d, name)
            os.makedirs(rp)
            subprocess.run(["git", "init", "-q", rp], check=True)
            subprocess.run(["git", "-C", rp, "config", "user.email", "t@t"], check=True)
            subprocess.run(["git", "-C", rp, "config", "user.name", "t"], check=True)
            f = os.path.join(rp, "f")
            open(f, "w").write(name)
            subprocess.run(["git", "-C", rp, "add", "f"], check=True)
            subprocess.run(["git", "-C", rp, "commit", "-q", "-m", name], check=True)
            repos[name] = subprocess.run(["git", "-C", rp, "rev-parse", "HEAD"],
                                         capture_output=True, text=True).stdout.strip()
        sha_a, sha_b = repos["a"], repos["b"]
        # 把 a 仓映射到键 520、b 仓映射到键 hub（环境变量，优先级最高）
        old = {}
        for k, v in (("520", os.path.join(d, "a")), ("hub", os.path.join(d, "b"))):
            env = "ZHIYUAN_REPO_" + k.upper()
            old[env] = os.environ.get(env)
            os.environ[env] = v
        try:
            def mk(body):
                p = os.path.join(d, "s.md")
                open(p, "w", encoding="utf-8").write(body)
                return [x[0] for x in check_file(p, keys)]

            def fm(repo, sha):
                return "---\ntype: RPT\nrepo: %s\ncommit: %s\n---\n# t\n" % (repo, sha)

            g1 = mk(fm("hub", sha_b))          # 绿：repo=hub + hub 真 sha
            r1 = mk(fm("", sha_b))             # 红①：缺 repo
            r2 = mk(fm("delivery-hub", sha_b)) # 红②：全称
            r3 = mk(fm("hub", sha_a))          # 红④：声明 hub 但 sha 在 520
            r4 = mk(fm("hub", "0" * 40))       # 红③：两仓都找不到
            ok = (g1 == [] and r1 == ["CI006_NO_REPO"] and r2 == ["CI006_BAD_REPO"]
                  and r3 == ["CI006_REPO_MISMATCH"] and r4 == ["CI006_BAD_SHA"])
            print("REPO_FIELD_SELFTEST green=%s no_repo=%s bad_repo=%s mismatch=%s bad_sha=%s verdict=%s"
                  % (g1 == [], r1, r2, r3, r4, "PASS" if ok else "FAIL"))
            return 0 if ok else 2
        finally:
            for env, v in old.items():
                if v is None:
                    os.environ.pop(env, None)
                else:
                    os.environ[env] = v


def main():
    argv = sys.argv[1:]
    if "--selftest" in argv:
        raise SystemExit(selftest())
    if not argv:
        print("用法: repo_field_check.py <单文件>... | --selftest")
        raise SystemExit(2)
    worst = 0
    for p in argv:
        if not p.endswith(".md"):
            continue
        reds = check_file(p)
        tag = "PASS" if not reds else "BLOCK"
        print("REPO_FIELD %s %s" % (tag, p))
        for label, detail in reds:
            print("   ✗ %s  %s" % (label, detail))
            worst = 1
    raise SystemExit(worst)


if __name__ == "__main__":
    main()
