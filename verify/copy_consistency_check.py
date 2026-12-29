#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""副本一致性检查（T9 原型 + INSTR-112 回传口路由节）。

规则一（副本一致性，原逻辑）：仓内同一条文的多个副本条数/末号/V-xxx 集合必须一致。
规则二（回传口路由，INSTR-112）：actor_map.json 的 roles.<role>.hub_branch 必须与
  "该 role 的回传口分支 outbox/<role> 是否已建"对齐——分支已建而配置指向别的方向 → 判红；
  分支未建 → [跳过] 不计红（不误伤 iAn）；audit 角色不参与（投令方向本就非 outbox）。

用法：
    python3 verify/copy_consistency_check.py [<仓根>] [--hub <hub仓路径>]
    # --hub 显式指定判定仓；缺省依次探测 <parent>/delivery-hub、<parent>/delivery-hub-mirror、
    #   /workspace/delivery-hub；均找不到则本项打印"无法判定"、不计红（C3 不误伤）。

退出码：0 一致；1 有漂移或回传口错向；2 找不到任何真源副本
"""
import json
import os
import re
import subprocess
import sys

TARGETS = {
    "core-8.md": r"^\s*(\d+)\.\s+\*\*(B-\d+)",
    "施工纪律.md": r"^\s*(\d+)\.\s+\*\*(S-\d+)",
}
VRE = re.compile(r"V-[A-Z0-9-]+")


def scan(path, pat):
    ids, vs = [], []
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = re.match(pat, line)
            if m:
                ids.append(m.group(2))
            vs += VRE.findall(line)
    return ids, sorted(set(vs))


def _git_out(repo, *args):
    try:
        p = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, timeout=15)
        return p.returncode, p.stdout.strip()
    except Exception:
        return 1, ""


def find_hub(root, explicit=None):
    """定位 hub 仓：显式 --hub > HUB_REPO 环境变量 > 常见候选。返回绝对路径或 None。"""
    cands = []
    if explicit:
        cands.append(explicit)
    env = os.environ.get("HUB_REPO")
    if env:
        cands.append(env)
    parent = os.path.dirname(root)
    cands += [
        os.path.join(parent, "delivery-hub"),
        os.path.join(parent, "delivery-hub-mirror"),
        "/workspace/delivery-hub",
    ]
    seen = set()
    for c in cands:
        if not c or c in seen:
            continue
        seen.add(c)
        if os.path.isdir(os.path.join(c, ".git")):
            return os.path.abspath(c)
    return None


def hub_has_outbox(hub, role):
    """hub 仓是否建了 outbox/<role>（本地分支或 origin remote 分支）。"""
    for ref in ("refs/heads/outbox/%s" % role, "refs/remotes/origin/outbox/%s" % role):
        rc, _ = _git_out(hub, "show-ref", "--verify", "--quiet", ref)
        if rc == 0:
            return True
    return False


def check_hub_routes(root, hub):
    """【回传口路由】节：返回红项数。见 INSTR-112 §2。"""
    print("\n【回传口路由】")
    amap = os.path.join(root, "protocol", "bin", "actor_map.json")
    if not os.path.isfile(amap):
        print("  [跳过] 无 protocol/bin/actor_map.json，本项无法判定")
        return 0
    try:
        with open(amap, encoding="utf-8") as f:
            roles = json.load(f).get("roles", {})
    except Exception as e:
        print("  [跳过] actor_map.json 解析失败：%s" % e)
        return 0
    if not hub:
        print("  [无法判定] 未找到 hub 仓（可 --hub 指定）：回传口分支存在性未知，不计红")
        return 0
    print("  判定仓(hub) = %s" % hub)
    red = 0
    for role, cfg in roles.items():
        if role == "audit":
            print("  [跳过] role=audit（hub_branch 为投令方向，非回传口，本项不参与）")
            continue
        expected = "outbox/%s" % role
        if not hub_has_outbox(hub, role):
            print("  [跳过] 未建 %s，不计红" % expected)
            continue
        actual = cfg.get("hub_branch", "")
        if actual == expected:
            print("  ✓ %s 存在 → roles.%s hub_branch=%s" % (expected, role, actual))
        else:
            red += 1
            print("  ✗ role=%s 回传口错向：%s 已建，但 hub_branch 当前 %s，应为 %s" % (
                role, expected, actual or "(空)", expected))
    return red


def main(root_arg=None):
    # 兼容两种调用：CLI（sys.argv，可带 --hub）与被 terminology_check.py import 后 main(repo)。
    # 签名丢失 positional 参数曾导致 terminology_check TypeError → 一批连锁红（112 自查修复）。
    argv = sys.argv[1:]
    hub_arg = None
    if "--hub" in argv:
        i = argv.index("--hub")
        hub_arg = argv[i + 1] if i + 1 < len(argv) else None
    positional = [a for a in argv if not a.startswith("--") and a != hub_arg]
    root = os.path.abspath(root_arg if root_arg is not None else (positional[0] if positional else "."))
    found_any = False
    red = 0
    for fname, pat in TARGETS.items():
        copies = []
        for dp, dn, fs in os.walk(root):
            if "/.git" in dp:
                continue
            if fname in fs:
                copies.append(os.path.join(dp, fname))
        copies.sort()
        if not copies:
            print(f"[跳过] 仓内无 {fname}")
            continue
        found_any = True
        print(f"\n【{fname}】找到 {len(copies)} 份")
        data = {}
        for c in copies:
            ids, vs = scan(c, pat)
            data[c] = (ids, vs)
            rel = os.path.relpath(c, root)
            print(f"  {rel:<48} 条数={len(ids):<3} 末条={ids[-1] if ids else '-':<6} V数={len(vs)}")
        base = max(data, key=lambda k: len(data[k][0]))
        bids, bvs = data[base]
        print(f"  基准 = {os.path.relpath(base, root)}（条数最多）")
        for c, (ids, vs) in data.items():
            if c == base:
                continue
            rel = os.path.relpath(c, root)
            miss = [i for i in bids if i not in ids]
            extra = [i for i in ids if i not in bids]
            vmiss = [v for v in bvs if v not in vs]
            if miss or extra or vmiss:
                red += 1
                print(f"  ✗ DRIFT {rel}")
                if miss:
                    print(f"      缺条：{', '.join(miss)}")
                if extra:
                    print(f"      多出：{', '.join(extra)}")
                if vmiss:
                    print(f"      缺判据号：{', '.join(vmiss)}")
            else:
                print(f"  ✓ {rel} 与基准一致")

    red += check_hub_routes(root, find_hub(root, hub_arg))

    print()
    if not found_any:
        print("判 UNKNOWN：仓内找不到待比对的真源副本。")
        return 2
    if red:
        print(f"判红：{red} 项漂移/错向。按 M1/M5，副本必须对齐真源，回传口配置须对齐已建分支。")
        return 1
    print("判绿：所有副本一致，回传口路由对齐。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
