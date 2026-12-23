#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
repo_resolve.py —— 项目仓路径解析（三层），修「机检指审计侧镜像 → 施工方那台全空靶」的结构性假红
================================================================================
背景（2026-12-12 施工方取证单 B 条实证）：
    protocol/repo_map.json 里 520=/home/user/520pro、iAn=/home/user/work/zy4、
    AppV2=/home/user/work/v2probe —— 全是审计侧镜像的绝对路径。
    施工方那台机三个都不可达 → gate_liveness / path_escape_guard / landing_gate 全打空靶，
    报出来的红不是"没做对"，是"量错了地方"。CI-003、CI-004 两个判据同时受影响。
    另：AppV2 在本仓有两个 clone（v2probe=409427a 旧 / v2n 已到 ad426a7），
    repo_map 指旧的那个，于是审计侧自己也在读 12-11 的版本。

解析优先级（高 → 低），每层都记来源，便于"空靶"先显形：
    1. 环境变量  ZHIYUAN_REPO_<PROJ>   （大写，非字母数字转下划线）
    2. 仓根 repo_map.local.json        （每台机自己写，.gitignore，不进仓）
    3. protocol/repo_map.json 的 path  （审计侧默认镜像，兜底）

用法：
  python3 protocol/repo_resolve.py --check          # 逐项目打印 路径/来源/可达
  python3 protocol/repo_resolve.py --get 520        # 只输出该项目的解析路径
  python3 protocol/repo_resolve.py --write-local    # 把当前可达路径写进 repo_map.local.json

rc：0 全部可达 / 2 有项目不可达（空靶）/ 3 读不到 repo_map.json
"""
import argparse
import json
import os
import sys

PROTO_DIR = os.path.dirname(os.path.abspath(__file__))
HUB_ROOT = os.path.dirname(PROTO_DIR)
MAP_FILE = os.path.join(PROTO_DIR, "repo_map.json")
LOCAL_FILE = os.path.join(HUB_ROOT, "repo_map.local.json")


def _env_key(proj):
    return "ZHIYUAN_REPO_" + "".join(c if c.isalnum() else "_" for c in proj).upper()


def load_map():
    try:
        with open(MAP_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def load_local():
    try:
        with open(LOCAL_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def resolve(proj, repo_map=None, local=None):
    """返回 (path, source, exists)。source ∈ env / local / map / none"""
    repo_map = repo_map if repo_map is not None else load_map()
    local = local if local is not None else load_local()
    if repo_map is None:
        return None, "map", False

    k = _env_key(proj)
    if os.environ.get(k):
        p = os.environ[k]
        return p, "env:%s" % k, os.path.isdir(p)

    ent = local.get(proj)
    if isinstance(ent, str) and ent:
        return ent, "local", os.path.isdir(ent)
    if isinstance(ent, dict) and ent.get("path"):
        p = ent["path"]
        return p, "local", os.path.isdir(p)

    m = repo_map.get(proj)
    if isinstance(m, dict) and m.get("path"):
        p = m["path"]
        return p, "map", os.path.isdir(p)
    if isinstance(m, str) and m:
        return m, "map", os.path.isdir(m)
    return None, "none", False


def projects(repo_map=None):
    repo_map = repo_map if repo_map is not None else load_map()
    if not repo_map:
        return []
    return [k for k in repo_map if not k.startswith("_")]


def path_of(proj):
    """统一入口：项目仓本地路径（env → repo_map.local.json → repo_map.json 三层）。未登记返回 ''。"""
    m = load_map()
    if m is None:
        return ""
    p, src, ok = resolve(proj, m)
    return p or ""


def path_map(only_reachable=False):
    """{proj: path}，与 path_of 同源同优先级。供需要"遍历所有仓"的调用方用。"""
    m = load_map() or {}
    loc = load_local()
    out = {}
    for proj in projects(m):
        p, src, ok = resolve(proj, m, loc)
        if only_reachable and not ok:
            continue
        if p:
            out[proj] = p
    return out


def proj_of_path(path):
    """反查：给本地路径（允许软链），返回登记项目名；未登记返回 ''。"""
    if not path:
        return ""
    try:
        target = os.path.realpath(str(path))
    except Exception:
        return ""
    for proj, p in path_map().items():
        try:
            if os.path.realpath(p) == target:
                return proj
        except Exception:
            continue
    return ""


def meta_of(proj):
    """原始登记条目（refs 等附加字段）。路径请用 path_of。"""
    m = load_map() or {}
    v = m.get(proj)
    return v if isinstance(v, dict) else {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--get")
    ap.add_argument("--write-local", action="store_true")
    a = ap.parse_args()

    m = load_map()
    if m is None:
        print("读不到 %s" % MAP_FILE)
        return 3

    if a.get:
        p, src, ok = resolve(a.get, m)
        print(p or "")
        return 0 if ok else 2

    if a.write_local:
        loc = load_local()
        n = 0
        for proj in projects(m):
            p, src, ok = resolve(proj, m, loc)
            if ok and src != "local":
                loc[proj] = {"path": p, "note": "本机实测可达，%s 解析（2026-12-12 repo_resolve 生成）" % src}
                n += 1
        with open(LOCAL_FILE, "w", encoding="utf-8") as f:
            json.dump(loc, f, ensure_ascii=False, indent=1)
        print("已写 %s：%d 个项目" % (LOCAL_FILE, n))
        return 0

    # 默认 = --check
    worst = 0
    print("REPO-RESOLVE  %-8s %-6s %-34s %s" % ("proj", "可达", "source", "path"))
    for proj in projects(m):
        p, src, ok = resolve(proj, m)
        print("  %-10s %-6s %-34s %s" % (proj, "✓" if ok else "✗空靶", src, p or "(未解析)"))
        if not ok:
            worst = 2
    print("REPO-RESOLVE %s" % ("全部可达" if worst == 0 else "存在空靶——先修解析再判据，否则红是量错了地方"))
    return worst


if __name__ == "__main__":
    sys.exit(main())
