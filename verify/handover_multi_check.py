#!/usr/bin/env python3
# D-41.4 附（FT-520-20261230-HANDOVER-MULTI）判据：HANDOVER 交接时间滚动追加
# 独立子进程跑真实 protocol/bin/dlv_check.py，不 import 被判函数。
# 用法：python3 verify/handover_multi_check.py [--neg]
# rc：0=全部通过（--neg 下为全部变异成功变红）；1=有失败
import re
import sys
import pathlib
import tempfile
import subprocess

REPO = pathlib.Path(__file__).resolve().parents[1]
CHECK = REPO / "protocol" / "bin" / "dlv_check.py"
sys.path.insert(0, str(REPO / "protocol" / "bin"))
from _gitenv import clean_env, scrub_os_env  # noqa: E402  CI-027：清 GIT_ 防 git -C 被 GIT_DIR 劫持
scrub_os_env()  # 入口先抹 os.environ，被测 dlv_check.py 子进程才继承干净环境
HO_RE = r"交接时间[：:\s]*\**\s*(20\d{2}-\d{2}-\d{2})"

DLV_TPL = """---
type: DLV
project: "520"
dlv_id: DLV-520-{day}-HM1
phase: DELIVERY
instr_id: INSTR-X
responds_to: INSTR-X
actor: 520
repo: 520
commit: {sha}
instr_sha: ef37588
parent: c0446fd
progress_ref: "docs/交付/PROGRESS.json:commit:03dce1a"
rollback_ref: rollback/x
verdict: PASS
unknown: 0
author: 520
rules_version: v1.70
ts: {day_iso}T09:00+0800
---

## 【一 取证】

$ echo ok
ok    rc=0

## 【二 判据】

$ echo ok
ok    rc=0

## 【三 改动】

无。

## 【四 未做与UNKNOWN】

无。

## 【五 回滚】

rollback/x。

## 【六 待拍板】

无。卡点：无。

## 【七 入池经验】

入池条目：0
"""

# HM-2 交付日取 12-29（票 §五文字写 12-27；正序 12-27/12-29 下 re.search 只取首条 12-27
# 仍会 PASS，反例不成立；取 12-29 才使 findall PASS / search BLOCK 两向成立）。
CASES = [
    ("HM-1", "多记录解析：3 条交接时间全部取出且当天命中", "20261229",
     ["2026-12-27", "2026-12-28", "2026-12-29"], "PASS", ""),
    ("HM-2", "跨日命中：交付日 12-29，记录含 12-27 与 12-29", "20261229",
     ["2026-12-27", "2026-12-29"], "PASS", ""),
    ("HM-3", "全不命中仍红：仅 12-29，交付日 12-20", "20261220",
     ["2026-12-29"], "BLOCK HANDOVER_NOT_UPDATED", ""),
    ("HM-4", "STALE 按最新：含 12-01 与 12-21，交付日 12-29 → 8 天", "20261229",
     ["2026-12-01", "2026-12-21"], "BLOCK STALE_HANDOVER", "已 8 天未更（按最新交接时间 2026-12-21"),
]


def sh(*args, cwd=None):
    return subprocess.run(list(args), cwd=cwd, capture_output=True, text=True, timeout=60,
                          env=clean_env())


def make_case(td, day, dates, check_src=None):
    """造独立临时 git 仓，起真子进程跑 dlv_check.py。"""
    w = pathlib.Path(td)
    (w / "docs" / "交付").mkdir(parents=True, exist_ok=True)
    (w / "KNOWN_ISSUES.md").write_text("# 坑台账\n", encoding="utf-8")
    ho = "## ⑧ 交接时间\n\n" + "\n".join("交接时间：" + d for d in dates) + "\n"
    (w / "HANDOVER.md").write_text(ho, encoding="utf-8")
    sh("git", "init", "-q", cwd=w)
    sh("git", "-C", str(w), "config", "user.email", "hm@local")
    sh("git", "-C", str(w), "config", "user.name", "hm")
    sh("git", "-C", str(w), "add", "KNOWN_ISSUES.md", "HANDOVER.md")
    sh("git", "-C", str(w), "commit", "-q", "-m", "base")
    sha = sh("git", "-C", str(w), "rev-parse", "HEAD").stdout.strip()
    dlv = w / "docs" / "交付" / ("DLV-520-%s-HM1.md" % day)
    day_iso = "%s-%s-%s" % (day[:4], day[4:6], day[6:])
    dlv.write_text(DLV_TPL.format(day=day, day_iso=day_iso, sha=sha), encoding="utf-8")
    sh("git", "-C", str(w), "add", str(dlv))
    sh("git", "-C", str(w), "commit", "-q", "-m", "dlv")
    script = CHECK if check_src is None else check_src
    r = sh(sys.executable, str(script), str(dlv), cwd=w)
    return (r.returncode, (r.stdout or "") + (r.stderr or ""), ho)


def run_case(cid, title, day, dates, want, extra, check_src=None):
    with tempfile.TemporaryDirectory() as td:
        rc, out, ho = make_case(td, day, dates, check_src)
        hits = re.findall(HO_RE, ho)
        if cid == "HM-1":
            ok = len(hits) == 3
            detail = "findall 取出=%d/3" % len(hits)
        else:
            ok = True
            detail = ""
        if want == "PASS":
            ok = ok and rc == 0 and "PASS 交付单合格" in out
        else:
            ok = ok and rc == 1 and want in out
        if extra:
            ok = ok and extra in out
        tail = out.strip().splitlines()[-1][:95] if out.strip() else "(空输出)"
        print("  %s %-5s %s | rc=%d | 期望=%s | %s"
              % ("✓" if ok else "✗", cid, title, rc, want, detail or tail))
        return ok


def neg_check():
    """把 findall 改回 search / max 改 min，证实判据在读数据而非背答案。"""
    src = CHECK.read_text(encoding="utf-8")
    ok = True
    with tempfile.TemporaryDirectory() as td:
        # 变异脚本在 td 内跑，dlv_check 按 __file__ 同目录读 actor_map.json，故同放一份
        amap = CHECK.parent / "actor_map.json"
        if amap.is_file():
            (pathlib.Path(td) / "actor_map.json").write_text(amap.read_text(encoding="utf-8"), encoding="utf-8")
        # 变异 1：findall → search 只取首条（HM-2 必从 PASS 变 BLOCK）
        old = '_hms = re.findall(r"%s", _hotxt)' % HO_RE
        new = ('_hms = [m.group(1) for m in [re.search(r"%s", _hotxt)] if m]' % HO_RE)
        assert old in src, "findall 行未匹配，无法变异"
        p1 = pathlib.Path(td) / "dlv_check_search.py"
        p1.write_text(src.replace(old, new, 1), encoding="utf-8")
        ok = ok and run_case("HM-2", "变异 search 只取首条", "20261229", ["2026-12-27", "2026-12-29"],
                             "BLOCK HANDOVER_NOT_UPDATED", "", check_src=p1)
        # 变异 2：STALE max → min（HM-4 天数必从 8 变 28）
        assert "_latest = max(_hds)" in src, "max 行未匹配，无法变异"
        p2 = pathlib.Path(td) / "dlv_check_min.py"
        p2.write_text(src.replace("_latest = max(_hds)", "_latest = min(_hds)", 1), encoding="utf-8")
        ok = ok and run_case("HM-4", "变异 STALE max→min", "20261229", ["2026-12-01", "2026-12-21"],
                             "BLOCK STALE_HANDOVER", "已 28 天未更（按最新交接时间 2026-12-01", check_src=p2)
    return ok


def main():
    neg = "--neg" in sys.argv
    print("=== D-41.4 附 HM 判据 %s ===" % ("反例变异" if neg else "正跑"))
    ok = neg_check() if neg else all(run_case(*c) for c in CASES)
    print("结果：%s" % ("全过 OK" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
