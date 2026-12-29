#!/usr/bin/env python3
"""sync_ref.py（hub 侧部署版）—— 指针页护栏 + --from-git 正反 fixture（CI-025）

正例：--from-git 从真源取全文，五个字段写对，pointer_*/note/parts 不动。
反例：指针页仓上 --write 必须拒绝（rc=4）且 ref 一字不改；--check 不得误报 REF_DRIFT。

跑法：python3 verify/tests/test_sync_ref_hub.py
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "protocol" / "bin" / "sync_ref.py"
sys.path.insert(0, str(ROOT / "protocol" / "bin"))
from _gitenv import clean_env, scrub_os_env  # noqa: E402  CI-027：清 GIT_ 防 git -C 被 GIT_DIR 劫持
scrub_os_env()  # 入口先抹 os.environ，被测 sync_ref.py 子进程才继承干净环境

PASS = FAIL = 0
FAILS = []


def ok(n):
    global PASS
    PASS += 1


def bad(n, m):
    global FAIL
    FAIL += 1
    FAILS.append(f"{n}: {m}")


FULL_BODY = "rules_version: v9.99\n" + ("规则正文占位。\n" * 400)
POINTER_BODY = ("rules_version: v1.70\n"
                "rules_version_note: 本页为指针页，正文见 520pro。\n"
                + ("指针页占位。\n" * 200))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sha1(b):
    return hashlib.sha1(b).hexdigest()


def build(tmp):
    """造两个仓：src = 真源全文（git），dst = 指针页缓存。"""
    src = Path(tmp) / "src"
    (src / "protocol").mkdir(parents=True)
    (src / "protocol" / "DELIVERY-RULES.md").write_text(FULL_BODY, encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=src, check=True, env=clean_env())
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t",
                    "add", "-A"], cwd=src, check=True, env=clean_env())
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t",
                    "commit", "-q", "-m", "seed"], cwd=src, check=True, env=clean_env())

    dst = Path(tmp) / "dst"
    (dst / "protocol").mkdir(parents=True)
    (dst / "protocol" / "DELIVERY-RULES.md").write_text(POINTER_BODY, encoding="utf-8")
    ref = {
        "schema": "rules-ref/v1",
        "semver": "v1.70",
        "full_sha256": "cf3d07884ccff858f83a8760c6f77a48b4cb798a439111698d990213330e01f5",
        "full_sha1": "68b3f2eba6d47843b263a56e429e1c086170f976",
        "full_bytes": 139269,
        "rules_blob": "68b3f2eba6d47843b263a56e429e1c086170f976",
        "source_repo": "x/y",
        "note": "note-must-survive",
        "parts": {"author": {"sha256": "aa", "bytes": 1}},
        "pointer_sha256": sha(POINTER_BODY.encode()),
        "pointer_bytes": len(POINTER_BODY.encode()),
    }
    (dst / "protocol" / "RULES.ref.json").write_text(
        json.dumps(ref, ensure_ascii=False, indent=2), encoding="utf-8")
    return src, dst


def run(*args, cwd=None):
    return subprocess.run([sys.executable, str(SCRIPT), *args],
                          capture_output=True, text=True, cwd=cwd or str(ROOT),
                          env=clean_env())


def read_ref(dst):
    return json.loads((Path(dst) / "protocol" / "RULES.ref.json").read_text(encoding="utf-8"))


def main():
    if not SCRIPT.exists():
        print(f"FATAL: 找不到 {SCRIPT}")
        return 2

    tmp = tempfile.mkdtemp()
    src, dst = build(tmp)
    before = (Path(dst) / "protocol" / "RULES.ref.json").read_bytes()

    # ── 反例 1：指针页仓 --write 必须拒绝，ref 一字不改 ──────────
    r = run("--hub", str(dst), "--write")
    after = (Path(dst) / "protocol" / "RULES.ref.json").read_bytes()
    if r.returncode == 4 and after == before and "POINTER_PAGE_GUARD" in (r.stderr + r.stdout):
        ok("H1 指针页 --write 拒绝 rc=4 且 ref 未动")
    else:
        bad("H1", f"rc={r.returncode} ref_changed={after != before} 输出={r.stderr[:120]}")

    # ── 反例 2：指针页仓 --check 报护栏，不误报 REF_DRIFT ───────
    r = run("--hub", str(dst), "--check")
    if r.returncode == 4 and "REF_DRIFT" not in (r.stdout + r.stderr):
        ok("H2 指针页 --check 报 GUARD 而非假漂移")
    else:
        bad("H2", f"rc={r.returncode} 输出={(r.stdout + r.stderr)[:160]}")

    # ── 正例 3：--from-git 取真源，五字段写对 ───────────────────
    r = run("--hub", str(dst), "--from-git", f"{src}@HEAD", "--write")
    d = read_ref(dst)
    fb = FULL_BODY.encode()
    exp = {"semver": "v9.99", "full_sha256": sha(fb), "full_sha1": sha1(fb),
           "rules_blob": sha1(fb), "full_bytes": len(fb)}
    wrong = {k: (d.get(k), v) for k, v in exp.items() if d.get(k) != v}
    if r.returncode == 0 and not wrong:
        ok("H3 --from-git 写入五字段正确")
    else:
        bad("H3", f"rc={r.returncode} 错项={wrong}")

    # ── 正例 4：pointer_* 不被 --from-git 改动 ─────────────────
    if d.get("pointer_sha256") == sha(POINTER_BODY.encode()) and \
       d.get("pointer_bytes") == len(POINTER_BODY.encode()):
        ok("H4 pointer_* 保持不动（未与 full_* 合流）")
    else:
        bad("H4", "pointer_* 被改写，两字段合流")

    # ── 正例 5：note / parts / source_repo 原样保留 ─────────────
    if d.get("note") == "note-must-survive" and d.get("parts") and d.get("source_repo") == "x/y":
        ok("H5 note/parts/source_repo 保留")
    else:
        bad("H5", "非 FIELDS 字段被破坏")

    # ── 正例 6：rules_blob 是内容 sha1，不是 git blob sha1 ──────
    git_blob = subprocess.run(
        ["git", "-C", str(src), "rev-parse", "HEAD:protocol/DELIVERY-RULES.md"],
        capture_output=True, text=True, env=clean_env()).stdout.strip()
    if d.get("rules_blob") == sha1(fb) and d.get("rules_blob") != git_blob:
        ok("H6 rules_blob=内容 sha1（≠ git blob sha1）")
    else:
        bad("H6", f"rules_blob={d.get('rules_blob')} 内容sha1={sha1(fb)} gitblob={git_blob}")

    # ── 正例 7：全文仓（非指针页）--write 正常，不被护栏误拦 ────
    r = run("--hub", str(src), "--check")
    # src 仓没有 RULES.ref.json → rc=2 缺文件，属预期；补一份再验
    (src / "protocol" / "RULES.ref.json").write_text(
        json.dumps({"semver": "v0.0", "full_sha256": "x", "full_sha1": "x",
                    "full_bytes": 1, "rules_blob": "x",
                    "pointer_sha256": sha(b"unrelated"), "pointer_bytes": 99999},
                   ensure_ascii=False), encoding="utf-8")
    r = run("--hub", str(src), "--write")
    d2 = json.loads((src / "protocol" / "RULES.ref.json").read_text(encoding="utf-8"))
    if r.returncode == 0 and d2.get("semver") == "v9.99" and d2.get("full_bytes") == len(fb):
        ok("H7 全文仓 --write 正常，护栏不误拦")
    else:
        bad("H7", f"rc={r.returncode} semver={d2.get('semver')} bytes={d2.get('full_bytes')}")

    print(f"test_sync_ref_hub: {PASS} passed, {FAIL} failed")
    for f in FAILS:
        print("  ✗ " + f)
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
