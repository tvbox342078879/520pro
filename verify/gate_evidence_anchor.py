#!/usr/bin/env python3
# P0-4 判据悬空即红（fail-closed）。第三方可复跑，不依赖自述。
# 复跑：python3 verify/gate_evidence_anchor.py           扫 PROGRESS 全部项
#       python3 verify/gate_evidence_anchor.py --selftest 自证判据能抓三类悬空（J-01 先红可见）
# rc=0 无红项；rc=2 有红项（闸生效，先红可见）。
# 判据口径（知源App审计侧 2026-12-08 批复 P0-4）：
#   ① 全 21 项 evidence 重扫（PASS 项必须有可机检证据）
#   ② 行号所指行必须有内容：空行 / 纯注释 / 函数入口 = 悬空，判红
#   ③ 悬空即红（fail-closed）：报不出红项 = 闸太松，selftest 反例兜底
# 注意：markdown 的 '# 标题' 不算代码注释（标题有内容），只判空行与越界。
import pathlib, re, sys, json

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROGRESS = ROOT / "docs/交付/PROGRESS.json"
CODE_EXT = {".py", ".sh", ".js", ".ts", ".kt", ".java", ".go", ".rs", ".c", ".cpp", ".h", ".rb", ".php"}
COMMENT_RE = re.compile(r"^\s*(#|//|;|/\*|\*|<!--|--)")
ENTRY_RE = re.compile(
    r"^\s*(async\s+def|def|class)\s+\w+"          # python
    r"|^\s*(public|private|protected|static|fun|function)\s+\w+"  # java/kt/js
    r"|^\s*(export\s+)?function\s+\w+"
)


def judge_line(path, lineno, root=None):
    """返回 (ok, reason)。三态：真绿 / 真红（悬空）/ 无法判定（读不了）。
    root 可选：默认本仓 ROOT；plan/progress.py 复用本判据时传它自己的 repo，
    保证「账（progress）与闸（gate）只有一个结论」——判据单一真源。"""
    fp = pathlib.Path(root) / path if root else ROOT / path
    if not fp.is_file():
        return False, "文件不存在"
    try:
        lines = fp.read_text(encoding="utf-8", errors="ignore").splitlines()
    except Exception as e:
        return None, "文件读不了：%s" % e
    if lineno < 1 or lineno > len(lines):
        return False, "行号越界（共%d行）" % len(lines)
    raw = lines[lineno - 1]
    if not raw.strip():
        return False, "空行（悬空）"
    if fp.suffix.lower() in CODE_EXT:
        if COMMENT_RE.match(raw):
            return False, "纯注释（注释不是判据）"
        if ENTRY_RE.match(raw):
            return False, "函数入口（入口不是判据本体）"
    return True, "有内容"


def judge_evidence(ev, root=None):
    ev = (ev or "").strip()
    if not ev:
        return False, "无证据"
    if not re.match(r"^(file|commit|cmd):", ev) and re.match(r"^.+?:[0-9]+$", ev):
        ev = "file:" + ev
    if ev.startswith("file:"):
        ref = ev[5:].strip()
        m = re.match(r"^(.*?):([0-9]+)$", ref)
        if not m:
            return False, "file: 证据要写 路径:行号"
        return judge_line(m.group(1), int(m.group(2)), root=root)
    if ev.startswith("commit:"):
        import subprocess
        sha = ev.split(":", 1)[1].strip()
        rc = subprocess.run(["git", "-C", str(root or ROOT), "cat-file", "-e", sha],
                            capture_output=True).returncode
        return (True, "commit 可寻址") if rc == 0 else (False, "commit 不存在")
    return False, "证据格式不认（cmd 型事后不可机检，按 WARN 不算绿）"


def selftest():
    """自足临时 fixture 自证三类悬空都能判红——闸太松则此处失败。
    不依赖仓库当前恰好有反例（修好后 fixture 仍在，复跑稳定）；测完即删。"""
    import tempfile, shutil
    d = pathlib.Path(tempfile.mkdtemp(prefix="gate_anchor_fixture_", dir=str(ROOT)))
    try:
        (d / "case.py").write_text(
            "#!/usr/bin/env python3\n"      # 1 shebang(注释)
            "\n"                            # 2 空行
            "# 纯注释不是判据\n"             # 3 纯注释
            "def main():\n"                 # 4 函数入口
            "    return 0  # 有内容(真绿)\n" # 5 真绿
            , encoding="utf-8")
        rel = d.relative_to(ROOT).as_posix()
        cases = [
            ("空行", rel + "/case.py", 2, False),
            ("注释", rel + "/case.py", 3, False),
            ("入口", rel + "/case.py", 4, False),
            ("真绿", rel + "/case.py", 5, True),
        ]
        fails = 0
        for name, path, line, want_green in cases:
            ok, why = judge_line(path, line)
            hit = (ok is True) == want_green
            print("selftest %-4s %s:%d → %s (%s)" %
                  (name, path, line, "✓" if hit else "✗", why))
            if not hit:
                fails += 1
        if fails:
            print("VERDICT=GATE-TOO-LOOSE 漏判/误判=%d（按 J-01 打回）" % fails)
            return 2
        print("VERDICT=GATE-OK 三类反例全先红 + 真绿不误伤（J-01）")
        return 0
    finally:
        shutil.rmtree(d, ignore_errors=True)


def main():
    if "--selftest" in sys.argv:
        return selftest()
    if not PROGRESS.is_file():
        print("VERDICT=BLOCK 原因:PROGRESS.json 缺失")
        return 2
    d = json.load(open(PROGRESS, encoding="utf-8"))
    items = d.get("items", {})
    red, green, unknown, skipped = [], 0, 0, 0
    for iid in sorted(items):
        it = items[iid]
        if (it.get("status") or "").upper() != "PASS":
            skipped += 1
            continue
        ok, why = judge_evidence(it.get("evidence"))
        if ok is True:
            green += 1
        elif ok is None:
            unknown += 1
            red.append((iid, it.get("evidence", ""), why))
        else:
            red.append((iid, it.get("evidence", ""), why))
    print("扫描 %d 项：PASS 有证据 %d 绿 / %d 红 / %d 无法判定；非 PASS 跳过 %d"
          % (len(items), green, len(red) - unknown, unknown, skipped))
    for iid, ev, why in red:
        print("  ✗ %-8s %-42s ← %s" % (iid, ev, why))
    if red:
        print("VERDICT=FAIL-CLOSED 悬空红项=%d（先红可见）" % len(red))
        return 2
    print("VERDICT=PASS 全部 PASS 项证据锚点有内容、无悬空")
    return 0


if __name__ == "__main__":
    sys.exit(main())
