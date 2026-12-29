#!/usr/bin/env python3
"""push.sh 推送失败分类 —— 正反 fixture（T-PUSHTIMEOUT）

验三件事：
  ① rc=124 的尝试超时被 transient() 认作瞬时错误（可重试），不是 NET-2 永久失败；
  ② 真·认证失败仍归 AUTH-1，不能被 transient() 吞成"可重试"；
  ③ "静默成功"分支只允许 rc==0 进入 —— rc≠0 时不得把错误洗成 "remote mismatch"。

跑法：python3 verify/tests/test_push_transient.py
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUSH = ROOT / "protocol" / "bin" / "push.sh"

PASS = FAIL = 0
FAILS = []


def ok(name):
    global PASS
    PASS += 1


def bad(name, msg):
    global FAIL
    FAIL += 1
    FAILS.append(f"{name}: {msg}")


def load_funcs():
    """从 push.sh 抽出三个单行分类函数，拼成可 source 的小脚本。"""
    src = PUSH.read_text(encoding="utf-8")
    out = []
    for fn in ("adhoc", "autherr", "transient"):
        m = re.search(rf"^{fn}\(\) \{{.*\}}$", src, re.M)
        if not m:
            raise SystemExit(f"FATAL: push.sh 里找不到 {fn}() 定义")
        out.append(m.group(0))
    fd, path = tempfile.mkstemp(suffix=".sh")
    with open(fd, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    return path


def call(script, fn, text):
    r = subprocess.run(
        ["bash", "-c", f'source "{script}"; {fn} "$1"', "_", text],
        capture_output=True, text=True,
    )
    return r.returncode == 0


def main():
    if not PUSH.exists():
        print(f"FATAL: 找不到 {PUSH}")
        return 2
    script = load_funcs()
    src = PUSH.read_text(encoding="utf-8")

    # ── 正例：超时属于瞬时，应重试 ─────────────────────────────
    case = "exit attempt timeout (124)" if "Exit 124(attempt timeout)" not in src else "Exit 124(attempt timeout)"
    if call(script, "transient", case):
        ok("T1 超时文案 → transient")
    else:
        bad("T1", f"'{case}' 未被 transient 认作瞬时")

    # 纯 rc 兜底：即使文案被上游改动，含 124 也要认
    if call(script, "transient", "some noise 124 noise"):
        ok("T2 含 124 → transient")
    else:
        bad("T2", "文案含 124 仍判非瞬时，rc 兜底失效")

    # 原有瞬时类不能回归
    if call(script, "transient", "fatal: unable to access 'https://x/': The requested URL returned error: 429"):
        ok("T3 429 → transient")
    else:
        bad("T3", "429 不再被认作瞬时（回归）")

    # ── 反例：认证失败不得被当瞬时无限重试 ──────────────────────
    auth = "fatal: Authentication failed for 'https://github.com/x/y.git/'"
    if call(script, "autherr", auth) and not call(script, "transient", auth):
        ok("T4 认证失败 → autherr 且非 transient")
    else:
        bad("T4", "认证失败分类错误（要么没进 autherr，要么被 transient 吞了）")

    # ── 反例：静默不匹配是失败态，不能当瞬时 ────────────────────
    if not call(script, "transient", "remote mismatch after silent push"):
        ok("T5 remote mismatch 非 transient")
    else:
        bad("T5", "remote mismatch 被判瞬时，会白重试")

    # ── 静态：静默成功分支必须带 rc==0 守卫 ────────────────────
    if re.search(r'if \[ "\$rc" -eq 0 \] && \[ -z "\$\(echo "\$err"', src):
        ok("T6 静默成功分支有 rc==0 守卫")
    else:
        bad("T6", "静默成功分支缺 rc==0 守卫 —— rc=124 会被洗成 remote mismatch（原缺陷）")

    # ── 静态：$err 重复拼接的笔误已清 ─────────────────────────
    if "${err}Exit code" not in src:
        ok("T7 无 $err 重复拼接")
    else:
        bad("T7", '仍存在 err="$err ${err}Exit code..." 重复拼接')

    Path(script).unlink(missing_ok=True)

    print(f"test_push_transient: {PASS} passed, {FAIL} failed")
    for f in FAILS:
        print("  ✗ " + f)
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
