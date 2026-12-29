#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""install_hooks —— 把 CI-003 出厂闸装进施工仓，并改成「入库分发」形态

为什么不用 .git/hooks/：
  .git/hooks 目录不在版本库里。clone / reset / 新建 worktree 一次就没了，
  三家同时「说装了、实际空」就是这个原因（2026-12-11 实测三仓全空）。
  core.hooksPath 指向仓内 hooks/ 目录后，钩子随仓分发，clone 即生效。

用法：
  python3 protocol/bin/install_hooks.py --repo /home/user/work/zy4 --proj iAn
  python3 protocol/bin/install_hooks.py --repo /home/user/520pro --proj 520 --check

行为：
  1. 复制 protocol/hooks/pre-push → <repo>/hooks/pre-push（替换 __PROJ__）
  2. git config core.hooksPath hooks
  3. 自检：ls 钩子、config 值、钩子可执行位
  4. 提示：钩子要 commit 进仓才算「入库分发」（不 commit 依旧会随 clone 丢）

rc: 0 装好且自检过 / 2 自检不过 / 3 用法错
"""
import argparse, os, stat, subprocess, sys


def sh(cmd, cwd=None):
    r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
    return r.stdout.strip(), r.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--proj", required=True)
    ap.add_argument("--tpl", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks", "pre-push"))
    ap.add_argument("--check", action="store_true", help="只自检，不改动")
    a = ap.parse_args()

    if not os.path.isdir(os.path.join(a.repo, ".git")):
        print("✗ %s 不是 git 仓" % a.repo)
        return 3
    if not os.path.exists(a.tpl):
        print("✗ 模板不存在：%s" % a.tpl)
        return 3

    dst_dir = os.path.join(a.repo, "hooks")
    dst = os.path.join(dst_dir, "pre-push")

    if not a.check:
        os.makedirs(dst_dir, exist_ok=True)
        body = open(a.tpl, encoding="utf-8").read().replace("__PROJ__", a.proj)
        open(dst, "w", encoding="utf-8").write(body)
        os.chmod(dst, os.stat(dst).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        out, rc = sh('git config core.hooksPath hooks', a.repo)
        print("→ 已写入 %s 并设置 core.hooksPath=hooks（rc=%d）" % (dst, rc))

    # 自检
    fails = []
    if not os.path.exists(dst):
        fails.append("钩子文件不存在")
    else:
        st = os.stat(dst)
        if not (st.st_mode & stat.S_IXUSR):
            fails.append("钩子没有可执行位")
        head = open(dst, encoding="utf-8").read()
        if "__PROJ__" in head:
            fails.append("__PROJ__ 占位符未替换")
        if a.proj not in head:
            fails.append("钩子里没有项目标识 %s" % a.proj)
    hp, _ = sh('git config core.hooksPath', a.repo)
    if hp != "hooks":
        fails.append("core.hooksPath=%r（应为 hooks）" % hp)
    # 089-T2：git 路径命令统一 quotepath=false（中文路径转义会让按名匹配永不命中，病15 第11例）
    tracked, rc = sh('git -c core.quotepath=false ls-files hooks/pre-push', a.repo)
    in_repo = bool(tracked.strip())

    print("[CHECK] 钩子路径   %s" % dst)
    print("[CHECK] hooksPath  %s" % (hp or "（未设）"))
    print("[CHECK] 已入库      %s" % ("是" if in_repo else "否 —— 不 commit 进仓，clone 后仍会丢"))

    if fails:
        for f in fails:
            print("[CHECK] ✗ %s" % f)
        return 2
    if not in_repo:
        print("[CHECK] △ 文件形态正确，但未 commit —— 需要 git add hooks/pre-push && commit 才算入库分发")
    print("[CHECK] ✓ 通过（%s）" % a.proj)
    return 0


if __name__ == "__main__":
    sys.exit(main())
