#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""_gitenv.py —— 剥离 GIT_ 环境变量，防 `git -C` 被 GIT_DIR 劫持（CI-027）

为什么要有这个模块
------------------
`git -C <dir>` 只改工作目录，**不改 git 目录**。若调用者环境里带着
`GIT_DIR=.git`（pre-commit 钩子环境天然如此），则：

    GIT_DIR=/real/.git git -C /tmp/W rev-parse --git-dir
    -> /real/.git         # 不是 /tmp/W/.git

于是测试里看起来安全的 `tempfile.TemporaryDirectory()` + `git -C <tmp> add -A`
实际全部落在真实仓上 —— 2026-12-29 事故 `a5a62af..87ec7b9`（27 笔同秒提交、
其中 `75c3c0f`/`82d89dc` 两次全仓删除）的机制根因。

唯一真源
--------
本模块是 GIT_ 清理的**唯一实现**，测试与生产脚本一律 import 它，
不得在各自文件里再写一份变体（否则又是一份可漂移的副本）。
口径与 `audit/gate_liveness.py::_fresh_env()` 一致。

用法
----
    from _gitenv import clean_env
    subprocess.run([...], env=clean_env())              # 全清
    subprocess.run([...], env=clean_env({"HOME": h}))   # 清后叠自定义

注：清 GIT_ 对非 git 子进程无副作用（只是少几个环境变量），
故可在通用的 sh()/run() 里整体套用，不必逐命令判断。
"""
import os

GIT_VARS = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_COMMON_DIR",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
)


def scrub_os_env():
    """从**本进程** os.environ 里抹掉 GIT_ 系，返回被抹掉的键。

    适用场景：测试要 `importlib` 加载被测生产模块（next_anchor / dlv_check 等），
    被测模块内部自己的 git 调用会继承 os.environ —— 只给测试自己的 run() 传
    clean_env() 管不到它。入口处 scrub 一次，被加载模块也就干净了。
    """
    removed = [k for k in GIT_VARS if k in os.environ]
    for k in removed:
        os.environ.pop(k, None)
    return removed


def clean_env(base=None, **overrides):
    """返回一份剔除 GIT_ 系变量的环境副本，再叠加 overrides。"""
    env = dict(os.environ if base is None else base)
    for k in GIT_VARS:
        env.pop(k, None)
    if overrides:
        env.update({k: str(v) for k, v in overrides.items()})
    return env
