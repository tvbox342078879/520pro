#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dlvanchor_check.py — INSTR-520-20261229-DLVANCHOR §3 九条判据机检（AI520-DLVANCHOR-1~9）。

清单真源：verify/criteria/dlvanchor.json（审计侧建，本脚本只读不改）。
正跑：python3 verify/dlvanchor_check.py         → 9 条全过 rc=0
反例：python3 verify/dlvanchor_check.py --neg   → 逐条注入 §3 反例，须 9/9 变红 rc=0
所有变异在临时目录 / 隔离 HOME 进行，不触碰工作区与真实 HOME。
"""
import os
import re
import sys
import shutil
import subprocess
import tempfile
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
VERIFY_SRC = REPO / "protocol" / "bin" / "dlv_verify.py"
LANDING_SRC = REPO / "protocol" / "bin" / "landing_gate.py"
PUSH_SRC = REPO / "protocol" / "bin" / "push.sh"
INSTALL = REPO / "install.sh"
FETCH_TEST = REPO / "verify" / "tests" / "test_fetch_timeout.py"
FT_TICKET = REPO / "docs" / "入单" / "FT-520-20261229-DLVANCHOR-SEMANTICS.md"
DLV_DIR = REPO / "docs" / "交付"
FTDV = DLV_DIR / "DLV-520-20261228-FTDV-REWORK.md"
BIDIR = DLV_DIR / "DLV-520-20261229-BIDIR-RULE.md"
LEDGER = DLV_DIR / "DLV-520-20261229-LEDGER-DEBT.md"
PRE_ERRATA_REV = "29299bc"   # INSTR-520-20261229-DLVANCHOR 投递提交，三份单勘误前的基线
SEMANTIC_LINE = "commit = 提交标识（允许工作期提交）；"

IDS = [f"AI520-DLVANCHOR-{i}" for i in range(1, 10)]
DESC = {
    IDS[0]: "锚点反查按单文件实际路径（os.path.relpath(p, repo)），源码不得再用 dlv_id 拼 .md 反查",
    IDS[1]: "FTDV-REWORK 与 BIDIR-RULE 判 ANCHOR-OK（父=证据提交），LEDGER-DEBT 勘误前判 WEAK-ANCHOR",
    IDS[2]: "WEAK-ANCHOR 为独立码，与 NO-ANCHOR 分开计数与打印",
    IDS[3]: "字节断言不误吃 A=0 B=0、入池条目：0、6 条 等非字节文本",
    IDS[4]: "无法定位到文件的中性情形不计入 noa",
    IDS[5]: "protocol/bin/push.sh 变更后可触发再分发：检测仓内 sha ≠ 家目录 sha 时告警并给修复命令，但不阻断推送",
    IDS[6]: "LEDGER 单头 commit=86f80a8 / parent=912d0d8 / landing_ref=86f80a8",
    IDS[7]: "dlv_verify 不再把 commit 当「本单提交」核；语义注释与 landing_gate.py:119-143 一致，并出 FT 票",
    IDS[8]: "F1 在非安装态机器输出 SKIP 并写明「本机安装态」，不输出 ✗",
}


def sh(cmd, env=None, cwd=None):
    e = os.environ.copy()
    if env:
        e.update(env)
    return subprocess.run(cmd, capture_output=True, text=True, env=e, cwd=cwd)


def read_src():
    return VERIFY_SRC.read_text(encoding="utf-8")


def run_verify(dlv_path, src=None, tmp=None):
    if src is None:
        script = str(VERIFY_SRC)
    else:
        script = str(pathlib.Path(tmp) / "dlv_verify.py")
        pathlib.Path(script).write_text(src, encoding="utf-8")
    r = sh([sys.executable, script, str(dlv_path), str(REPO)])
    return r.returncode, r.stdout + r.stderr


def fm_of(path):
    raw = pathlib.Path(path).read_text(encoding="utf-8")
    m = re.match(r"(?s)^---\s*\n(.*?)\n---", raw)
    if not m:
        return {}, raw
    return dict((k.strip(), v.strip()) for k, v in
                (ln.split(":", 1) for ln in m.group(1).splitlines() if ":" in ln)), raw[m.end():]


def make_tmp_dlv(tmp, name, lines):
    p = pathlib.Path(tmp) / name
    p.write_text("---\ntype: DLV\nproject: \"520\"\n---\n" + "\n".join(lines) + "\n", encoding="utf-8")
    return p


def old_dual_track(src):
    return (src.replace('rel = os.path.relpath(str(p), str(repo)).replace(os.sep, "/")',
                        'rel = re.search(r"(?m)^dlv_id:\\s*(\\S+)", pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")).group(1) + ".md"')
               .replace('git(repo, "log", "--all", "--format=%H", "--", rel)',
                        'git(repo, "log", "--all", "--format=%H", "--", "*/%s.md" % rel[:-3])'))


def shared_clone(tmp):
    """共享对象库的临时 clone，用于勘误前版本与 A5 行为验证。"""
    d = pathlib.Path(tmp) / "repo"
    if not d.exists():
        sh(["git", "clone", "--shared", "--quiet", str(REPO), str(d)])
    return d


def a1(ctx):
    s = ctx["src"] if ctx["src"] is not None else read_src()
    no_join = ('dlv_id + ".md"' not in s and '"*/%s.md" % dlv_id' not in s)
    uses_rel = ('os.path.relpath(str(p), str(repo))' in s
                and 'git(repo, "log", "--all", "--format=%H", "--", rel)' in s
                and 'hit = rel in files' in s)
    return (no_join and uses_rel, f"无 dlv_id 拼名={no_join}；实际路径反查={uses_rel}")


def a2(ctx):
    outs, ok = [], True
    for p, want in ((FTDV, "[ANCHOR-OK]"), (BIDIR, "[ANCHOR-OK]")):
        rc, out = run_verify(p, src=ctx["src"], tmp=ctx["tmp"])
        good = out.startswith(want) and "是证据提交的直接父" in out
        ok = ok and good
        outs.append(f"{p.name}: {out.splitlines()[0] if out.splitlines() else 'NO-OUTPUT'}")
    # LEDGER 勘误前版本（HEAD 的 commit=13fead8）应判 WEAK-ANCHOR
    if ctx["src"] is None:
        clone = shared_clone(ctx["tmp"])
        pre = sh(["git", "-C", str(REPO), "show",
                  f"{PRE_ERRATA_REV}:docs/交付/DLV-520-20261229-LEDGER-DEBT.md"]).stdout
        pre_p = clone / "docs" / "交付" / "DLV-520-20261229-LEDGER-DEBT.md"
        pre_p.write_text(pre, encoding="utf-8")
        script = str(VERIFY_SRC) if ctx["src"] is None else str(pathlib.Path(ctx["tmp"]) / "dlv_verify.py")
        r = sh([sys.executable, script, str(pre_p), str(clone)])
        out = r.stdout + r.stderr
        good = out.startswith("[WEAK-ANCHOR]")
        ok = ok and good
        outs.append(f"LEDGER 勘误前: {out.splitlines()[0] if out.splitlines() else 'NO-OUTPUT'}")
        # 勘误后（当前工作区）应转 ANCHOR-OK
        post_rc, post_out = run_verify(LEDGER)
        outs.append(f"LEDGER 勘误后: {post_out.splitlines()[0] if post_out.splitlines() else 'NO-OUTPUT'} rc={post_rc}")
    return ok, " | ".join(outs)


def a3(ctx):
    s = ctx["src"] if ctx["src"] is not None else read_src()
    separate = ("[WEAK-ANCHOR]" in s and "weak = 0" in s
                and "WEAK-ANCHOR=%d" in s and "if noa or weak:" in s)
    # 勘误前 LEDGER（HEAD 版 commit=13fead8）应独立判 WEAK-ANCHOR=1 / NO-ANCHOR=0 / rc=2
    clone = shared_clone(ctx["tmp"])
    pre = sh(["git", "-C", str(REPO), "show",
              f"{PRE_ERRATA_REV}:docs/交付/DLV-520-20261229-LEDGER-DEBT.md"]).stdout
    pre_p = clone / "docs" / "交付" / "DLV-520-20261229-LEDGER-DEBT.md"
    pre_p.write_text(pre, encoding="utf-8")
    script = str(VERIFY_SRC) if ctx["src"] is None else str(pathlib.Path(ctx["tmp"]) / "dlv_verify.py")
    if ctx["src"] is not None:
        pathlib.Path(script).write_text(ctx["src"], encoding="utf-8")
    r = sh([sys.executable, script, str(pre_p), str(clone)])
    out = r.stdout + r.stderr
    rc = r.returncode
    part = ("WEAK-ANCHOR=1" in out and "NO-ANCHOR=0" in out and rc == 2)
    # 真错锚（与产物提交无祖先关系）须 rc=1；退出码语义不变
    bad_p = clone / "docs" / "交付" / "DLV-520-20261229-LEDGER-DEBT.md"
    bad_p.write_text(pre.replace("commit: 13fead8", "commit: 11cfce2", 1)
                     .replace("landing_ref: 13fead8", "landing_ref: 11cfce2", 1), encoding="utf-8")
    r_bad = sh([sys.executable, script, str(bad_p), str(clone)])
    rc_bad = r_bad.returncode
    # 还原共享 clone 中的临时文件，供后续断言使用
    pre_p.write_text(pre, encoding="utf-8")
    return (separate and part and rc_bad == 1,
            f"独立码与计数={separate}；LEDGER 勘误前={out.strip().splitlines()[-2] if out.strip() else ''} rc={rc}；真错锚 rc={rc_bad}")


def a4(ctx):
    s = ctx["src"] if ctx["src"] is not None else read_src()
    regex_ok = ('byte_re = re.compile(r"(?<![=\\d])(\\d+)\\s*字节")' in s
                and "r\"\\d+\\s*(?:B|字节)\"" not in s)
    td = ctx["tmp"]
    noise = make_tmp_dlv(td, "a4_noise.md", ["A=0 B=0", "入池条目：0", "6 条",
                                             "sha256=abcdef0123456789abcdef0123456789"])
    pos = make_tmp_dlv(td, "a4_pos.md", ["本单 1234 字节"])
    _, out_noise = run_verify(noise, src=ctx["src"], tmp=td)
    _, out_pos = run_verify(pos, src=ctx["src"], tmp=td)
    clean = ("NO-ANCHOR=0" in out_noise and "字节断言" not in out_noise)
    recognized = ("SKIP-NOFILE=1" in out_pos and "字节断言 1234" in out_pos)
    return (regex_ok and clean and recognized,
            f"正则收紧={regex_ok}；噪声 NO-ANCHOR=0={clean}；1234 字节识别={recognized}")


def a5(ctx):
    td = ctx["tmp"]
    p = make_tmp_dlv(td, "a5_nofile.md",
                     ["sha256=abcdef0123456789abcdef0123456789 无文件名同行",
                      "9999 字节 无文件名同行"])
    rc, out = run_verify(p, src=ctx["src"], tmp=td)
    good = ("SKIP-NOFILE=2" in out and "NO-ANCHOR=0" in out and rc == 0)
    return good, f"{out.strip().splitlines()[-2] if out.strip() else ''} rc={rc}"


def a6(ctx):
    """E1：隔离 HOME 旧版 → 执行 push.sh 的 push_gate_sync_warn → 告警+修复命令+rc=0 → --sync-push 对齐。"""
    td = ctx["tmp"]
    home = pathlib.Path(td) / "home6"
    home.mkdir(parents=True, exist_ok=True)
    (home / ".codebuddy").mkdir(parents=True, exist_ok=True)
    env = {"HOME": str(home)}
    old = PUSH_SRC.read_text(encoding="utf-8") + "\n# old 12-12\n"
    (home / ".codebuddy" / "push.sh").write_text(old, encoding="utf-8")
    fn_file = pathlib.Path(td) / "warn_fn.sh"
    fn_txt = PUSH_SRC.read_text(encoding="utf-8")
    m = re.search(r"(?ms)^push_gate_sync_warn\(\) \{.*?^\}", fn_txt)
    if not m:
        return False, "push.sh 缺 push_gate_sync_warn 函数"
    fn_file.write_text('say() { echo "$*"; }\n' + m.group(0) + "\npush_gate_sync_warn\n", encoding="utf-8")
    # 真实执行 push.sh 里的函数（不推送）
    warn = sh(["bash", str(fn_file)], env=env, cwd=str(REPO))
    has_warn = (warn.returncode == 0 and "本机安装态" in warn.stderr + warn.stdout
                and "install.sh --sync-push" in warn.stderr + warn.stdout)
    inst = INSTALL
    if ctx["neg"]:
        inst = pathlib.Path(td) / "install_no_sync.sh"
        inst.write_text(INSTALL.read_text(encoding="utf-8").replace("--sync-push)", "--sync-push-disabled)"),
                        encoding="utf-8")
    sync = sh(["bash", str(inst), "--sync-push"], env=env)
    s_sha = sh(["sha256sum", str(PUSH_SRC)]).stdout.split()[0]
    d_sha = sh(["sha256sum", str(home / ".codebuddy" / "push.sh")]).stdout.split()[0]
    aligned = sync.returncode == 0 and s_sha == d_sha
    return (has_warn and aligned,
            f"告警+修复命令且不阻断={has_warn}；分发后两侧一致={aligned} sha={s_sha[:12]}/{d_sha[:12]}")


def a7(ctx):
    ledger = ctx.get("ledger", LEDGER)
    fm, body = fm_of(ledger)
    got = (fm.get("commit") == "86f80a8" and fm.get("parent") == "912d0d8"
           and fm.get("landing_ref") == "86f80a8")
    head_raw = sh(["git", "-C", str(REPO), "show", "HEAD:docs/交付/DLV-520-20261229-LEDGER-DEBT.md"]).stdout
    m = re.search(r"(?m)^# ", head_raw)
    head_body = head_raw[m.start():] if m else head_raw
    body_ok = body[body.find("# "):] == head_body
    errata = "勘误记录" in body[:body.find("# ")]
    return (got and body_ok and errata,
            f"commit={fm.get('commit')} parent={fm.get('parent')} landing_ref={fm.get('landing_ref')}；正文未动={body_ok}；勘误记录={errata}")


def a8(ctx):
    s = ctx["src"] if ctx["src"] is not None else read_src()
    lg = LANDING_SRC.read_text(encoding="utf-8")
    semantic = (SEMANTIC_LINE in s and SEMANTIC_LINE in lg
                and 'land = fm.get("landing_ref"' in s and 'anchor = land if' in s
                and "commit 仅作提交标识与可达性参考" in s)
    ft = FT_TICKET.is_file() and "旧条文" in FT_TICKET.read_text(encoding="utf-8") and "新条文" in FT_TICKET.read_text(encoding="utf-8")
    # 行为：commit 为更远祖先、landing_ref 为精准落点时，按 landing_ref 判 ANCHOR-OK
    ok_behavior = False
    detail = ""
    if semantic:
        clone = shared_clone(ctx["tmp"])
        p = clone / "docs" / "交付" / "DLV-520-20261229-LEDGER-DEBT.md"
        orig = LEDGER.read_text(encoding="utf-8")
        p.write_text(orig.replace("commit: 86f80a8", "commit: 13fead8", 1), encoding="utf-8")
        script = str(VERIFY_SRC) if ctx["src"] is None else str(pathlib.Path(ctx["tmp"]) / "dlv_verify.py")
        if ctx["src"] is not None:
            pathlib.Path(script).write_text(ctx["src"], encoding="utf-8")
        r = sh([sys.executable, script, str(p), str(clone)])
        out = r.stdout + r.stderr
        ok_behavior = out.startswith("[ANCHOR-OK]")
        detail = out.splitlines()[0] if out.splitlines() else "NO-OUTPUT"
    return (semantic and ft and ok_behavior,
            f"两闸语义一致={semantic}；FT 票={ft}；landing_ref 优先行为={ok_behavior} {detail}")


def a9(ctx):
    """E2/E3：新版 HOME → F1b 绿；旧版/未安装 HOME → SKIP+本机安装态、无 ✗。"""
    td = ctx["tmp"]
    ft = FETCH_TEST
    if ctx["neg"]:
        ft = pathlib.Path(td) / "test_fetch_timeout_bad.py"
        t = FETCH_TEST.read_text(encoding="utf-8")
        t = t.replace("skip('F1b 本机安装态：旧版安装态（仓内 sha ≠ 家目录 sha，非仓缺陷）',",
                      "check('F1b 本机安装态：旧版安装态', False,")
        ft.write_text(t, encoding="utf-8")
    h_new = pathlib.Path(td) / "home9_new"
    h_old = pathlib.Path(td) / "home9_old"
    h_none = pathlib.Path(td) / "home9_none"
    for h in (h_new, h_old, h_none):
        (h / ".codebuddy").mkdir(parents=True, exist_ok=True)
    src = PUSH_SRC.read_bytes()
    (h_new / ".codebuddy" / "push.sh").write_bytes(src)
    (h_old / ".codebuddy" / "push.sh").write_bytes(src + b"\n# old 12-12\n")
    r_new = sh([sys.executable, str(ft)], env={"HOME": str(h_new)})
    r_old = sh([sys.executable, str(ft)], env={"HOME": str(h_old)})
    r_none = sh([sys.executable, str(ft)], env={"HOME": str(h_none)})
    new_ok = r_new.returncode == 0 and "✓ F1b 本机安装态：已对齐" in r_new.stdout and "✗ " not in r_new.stdout
    old_ok = (r_old.returncode == 0 and "SKIP F1b" in r_old.stdout
              and "本机安装态" in r_old.stdout and "✗ " not in r_old.stdout)
    none_ok = (r_none.returncode == 0 and "SKIP F1b" in r_none.stdout
               and "本机安装态" in r_none.stdout and "✗ " not in r_none.stdout)
    return (new_ok and old_ok and none_ok,
            f"新版绿={new_ok}；旧版SKIP={old_ok}；未安装SKIP={none_ok}")


FUNCS = {IDS[0]: a1, IDS[1]: a2, IDS[2]: a3, IDS[3]: a4,
         IDS[4]: a5, IDS[5]: a6, IDS[6]: a7, IDS[7]: a8, IDS[8]: a9}


def neg_case(i):
    src = read_src()
    if i in (1, 2):
        return old_dual_track(src), False
    if i == 3:
        return (src.replace("[WEAK-ANCHOR]", "[NO-ANCHOR]")
                   .replace("print(WEAK +", "print(NOA +")
                   .replace("weak += 1", "noa += 1")
                   .replace("WEAK-ANCHOR=%d", "WEAK-ANCHOR=%d (merged)")), False
    if i == 4:
        return (src.replace('byte_re = re.compile(r"(?<![=\\d])(\\d+)\\s*字节")',
                            'byte_re = re.compile(r"\\d+\\s*(?:B|字节)")')
                   .replace('print(SKIP + "字节断言', 'print(NOA + "字节断言')
                   .replace('claim, ln.strip()[:50])); skip += 1', 'claim, ln.strip()[:50])); noa += 1')
                   .replace('print(SKIP + "字节断言指向', 'print(NOA + "字节断言指向')
                   .replace('fmatch.group(1)); skip += 1', 'fmatch.group(1)); noa += 1')), False
    if i == 5:
        return src.replace("print(SKIP +", "print(NOA +").replace("skip += 1", "noa += 1"), False
    if i == 6:
        return None, True
    if i == 7:
        return None, "ledger"
    if i == 8:
        return src.replace('anchor = land if re.fullmatch(r"[0-9a-f]{7,40}", land) else com',
                           'anchor = com'), False
    if i == 9:
        return None, "fetch"
    return None, False


def main():
    neg = "--neg" in sys.argv
    overall = True
    with tempfile.TemporaryDirectory(prefix="dlvanchor_") as td:
        for i, aid in enumerate(IDS, 1):
            ctx = {"src": None, "tmp": td, "neg": False}
            if neg:
                src, flag = neg_case(i)
                ctx["src"] = src
                if flag is True:
                    ctx["neg"] = True
                elif flag == "ledger":
                    bad = pathlib.Path(td) / "ledger_bad.md"
                    bad.write_text(LEDGER.read_text(encoding="utf-8").replace(
                        "commit: 86f80a8", "commit: 13fead8", 1), encoding="utf-8")
                    ctx["ledger"] = bad
                elif flag == "fetch":
                    ctx["neg"] = "fetch"
            ok, detail = FUNCS[aid](ctx)
            if neg:
                overall = overall and (not ok)
                print(f"反例 {aid} → {'红' if not ok else '未红(判据失效)'}  | {DESC[aid]} | {detail}")
            else:
                overall = overall and ok
                print(f"{'PASS' if ok else 'FAIL'} {aid} | {DESC[aid]} | {detail}")
    print(f"结果：{'9/9 变红' if neg else '9/9 PASS'}" if overall else
          f"结果：{'未全部变红' if neg else '存在 FAIL'}")
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
