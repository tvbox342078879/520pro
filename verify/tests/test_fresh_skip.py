#!/usr/bin/env python3
"""install.sh 的 FRESH_SKIP_VERIFY 旁路 —— 正反 fixture

验三件事：
  ① 不置位时行为不变：走到 `bash verify.sh` 分支（默认语义不许改）；
  ② 置 FRESH_SKIP_VERIFY=1 时跳过仓级自检，并打出非降级说明；
  ③ capability 模式优先级更高，不受 FRESH_SKIP_VERIFY 影响。

做法：从 install.sh 里原样抽出「装机自检」那段 if/elif/else 骨架，把 verify.sh
调用替换成 echo 探针后执行 —— 测的是真实分支结构，不跑全量自检。

跑法：python3 verify/tests/test_fresh_skip.py
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INSTALL = ROOT / "install.sh"

PASS = FAIL = 0
FAILS = []


def ok(n):
    global PASS
    PASS += 1


def bad(n, m):
    global FAIL
    FAIL += 1
    FAILS.append(f"{n}: {m}")


def extract_block(src):
    """抽出 if [ "$DRY" = 0 ]; then ... 这段并从 'if [ "$SCOPE"' 起保留骨架。"""
    i = src.find('if [ "$SCOPE" = "capability" ]; then')
    if i < 0:
        raise SystemExit("FATAL: install.sh 里找不到 capability 分支")
    # 从该 if 起，到与之配对的 fi（按行扫 fi/if 配平，粗算到 verify 段结束）
    tail = src[i:]
    lines = tail.split("\n")
    out, depth = [], 0
    for ln in lines:
        s = ln.strip()
        if re.match(r'^if\b', s):
            depth += 1
        out.append(ln)
        if s == "fi" or s.startswith("fi;") or s.startswith("fi "):
            depth -= 1
            if depth == 0:
                break
    return "\n".join(out)


def build_probe(src, tmpdir):
    block = extract_block(src)
    # verify.sh 调用换成探针
    block = block.replace(
        'if bash "$ROOT/verify.sh" --target "$ROOT" >"$_vlog" 2>&1; then',
        'echo "PROBE_VERIFY_CALLED"; if true; then')
    script = (
        '#!/usr/bin/env bash\n'
        'set -u\n'
        'DRY=0\n'
        'SCOPE="${SCOPE:-generic}"\n'
        'ROOT="%s"\n'
        '_vlog="/tmp/_probe.log"\n'
        '%s\n' % (tmpdir, block)
    )
    p = os.path.join(tmpdir, "probe.sh")
    with open(p, "w", encoding="utf-8") as f:
        f.write(script)
    return p


def run_probe(path, extra_env=None, scope="generic"):
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "SCOPE": scope,
           "HOME": os.environ.get("HOME", "/tmp")}
    if extra_env:
        env.update(extra_env)
    r = subprocess.run(["bash", path], capture_output=True, text=True, env=env)
    return r.returncode, (r.stdout + r.stderr)


def main():
    if not INSTALL.exists():
        print(f"FATAL: 找不到 {INSTALL}")
        return 2
    src = INSTALL.read_text(encoding="utf-8")

    # ── 静态：开关存在且默认值语义正确 ──────────────────────────
    if '${FRESH_SKIP_VERIFY:-0}' in src:
        ok("S1 使用 ${FRESH_SKIP_VERIFY:-0}（默认 0，不改默认语义）")
    else:
        bad("S1", "开关缺失或默认值写法不是 :-0")

    tmp = tempfile.mkdtemp()
    probe = build_probe(src, tmp)

    # ── ① 不置位 → 应调 verify.sh ─────────────────────────────
    rc, out = run_probe(probe)
    if "PROBE_VERIFY_CALLED" in out:
        ok("F1 不置位 → 照常走 verify.sh")
    else:
        bad("F1", f"不置位却没走 verify.sh；输出={out[:200]}")

    # ── ② 置位 → 跳过且说明非降级 ─────────────────────────────
    rc, out = run_probe(probe, {"FRESH_SKIP_VERIFY": "1"})
    if "PROBE_VERIFY_CALLED" not in out and "FRESH_SKIP_VERIFY=1" in out:
        ok("F2 置位 → 跳过 verify.sh 并说明按设计非降级")
    else:
        bad("F2", f"置位后未正确跳过；输出={out[:200]}")

    # ── ③ 置位但 capability 模式 → capability 优先 ────────────
    rc, out = run_probe(probe, {"FRESH_SKIP_VERIFY": "1"}, scope="capability")
    if "capability" in out and "PROBE_VERIFY_CALLED" not in out:
        ok("F3 capability 优先，不被 FRESH_SKIP_VERIFY 抢分支")
    else:
        bad("F3", f"能力模式分支被抢；输出={out[:200]}")

    # ── ④ 反例：置 "0" 不等于置位 → 仍应跑 verify ─────────────
    rc, out = run_probe(probe, {"FRESH_SKIP_VERIFY": "0"})
    if "PROBE_VERIFY_CALLED" in out:
        ok("F4 FRESH_SKIP_VERIFY=0 不等于置位，仍走全量自检")
    else:
        bad("F4", "置 0 被当成置位，默认语义被破坏")

    print(f"test_fresh_skip: {PASS} passed, {FAIL} failed")
    for f in FAILS:
        print("  ✗ " + f)
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
