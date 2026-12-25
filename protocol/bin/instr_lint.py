#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""instr_lint · 派单签发闸（一张派单缺 DDL，就等于没写到期日）。

为什么有这个脚本（2026-12-12 实测）：
  历史 26 张派单，**0 张写 DDL**。到期巡查（common_watch）于是没有对象可判，
  每轮都报「零变化」——不是三方都没事，是这些单从来没长牙。
  修法不是写进制度，是让"缺 DDL 的单进不了仓"。

必填五条（缺一即红）：
  ① 首行标题号 == 文件名（`# INSTR-<proj>-<YYYYMMDD>-<num> · 标题`）
  ② `发出：` 带日期时间
  ③ `DDL：**YYYY-MM-DD HH:MM**` —— 必须有到小时，只写日期也算缺（当天几点交说不清）
  ④ 有「验收」段（交付物与判据落点）
  ⑤ 有「口径」或「不做的事」段（边界与免责说明）
  ⑥ 已投放到施工方仓 `docs/入单/` 且内容一致（2026-12-15 加）—— 只推 hub 不算送达；
     看板的送达判据就是对方仓里的文件（board_run.py:7,185）。离线/无凭据时降级为提醒。

用法：
  python3 protocol/bin/instr_lint.py --staged     # 只查 git 暂存的新增/改动单（挂 pre-commit）
  python3 protocol/bin/instr_lint.py --all        # 查历史全量：只统计"无期"，不红（历史欠账不追溯阻断）
  python3 protocol/bin/instr_lint.py --all --strict  # 历史也红（清账用）
  python3 protocol/bin/instr_lint.py --selftest

退出码：0 全绿 / 1 有红 / 2 输入不可用
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


ANY_ABS_OK = False   # ⑦ 允许绝对路径（仅 --allow-abs 用，默认红）


def check_text(name, txt, path=None):
    """返回 (reds, warns)。name 为文件名（含 .md）。
    兼容两种单头：YAML frontmatter（instr_id/ts）+ 正文标题，或纯正文（# 标题 + 发出：）。"""
    reds, warns = [], []
    stem = name[:-3] if name.endswith(".md") else name
    fm, body = {}, txt
    m0 = re.match(r"---\n(.*?)\n---\n", txt, re.S)
    if m0:
        body = txt[m0.end():]
        for line in m0.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                v = v.strip()
                # 去 YAML 引号：project: "520" 与 project: 520 必须等价。
                # 不去引号会让项目名带引号 → 仓路径解析不到 → 判据校验静默降级为「核不了」＝假安全。
                if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
                    v = v[1:-1].strip()
                fm[k.strip()] = v
    # ① 标题号：frontmatter instr_id 或正文首个 # 标题
    head_title = ""
    for line in body.splitlines():
        if line.strip().startswith("#"):
            head_title = line.strip()
            break
    if not (fm.get("instr_id") == stem or stem in head_title):
        reds.append("① 标题号与文件名不符（instr_id 或 # 标题应含 %s）" % stem)
    # ② 发出
    if not (fm.get("ts") or re.search(r"^发出[：:]", body, re.M)):
        reds.append("② 缺「发出：/ts」")
    m = re.search(r"DDL[：:]\s*\**\s*(20\d{2}-\d{2}-\d{2})(?:[ T]?(\d{1,2}):(\d{2}))?", body)
    if not m and (fm.get("due") or fm.get("ddl")):
        v = fm.get("due") or fm.get("ddl")
        m = re.search(r"(20\d{2}-\d{2}-\d{2})(?:[ T]?(\d{1,2}):(\d{2}))?", v)
    if not m:
        reds.append("③ 缺 DDL（无到期日的单，巡查判不了它）")
    elif not (m.group(2) and m.group(3)):
        warns.append("③ DDL 只有日期没有时分（%s）——当天几点交仍说不清" % m.group(1))
    if not re.search(r"^#+.*验收", body, re.M):
        reds.append("④ 缺「验收」段")
    if not (re.search(r"^#+.*口径", body, re.M) or re.search(r"^#+.*不做", body, re.M)):
        warns.append("⑤ 缺「口径/不做的事」段")
    # ⑦ 令文不得含个人绝对路径（2026-12-15 加，用户批）
    #   起因：审计侧投给 520 的 NOTICE 里写了 9 处 /workspace，触发对方卫生扫描 37 处 WARN，
    #   对方按 B-10 停手报卡点。根子是审计侧写脏了，不是对方该去改收到的信。
    abs_paths = re.findall(r"(/workspace[^\s\)\]]*|/home/[^\s\)\]]*)", body)
    uniq = sorted(set(abs_paths))
    if uniq:
        warn_txt = "⑦ 令文含个人绝对路径 %d 处（%s…）—— 改写「容器根」「<工作区>」等中性表述" % (
            len(uniq), uniq[0])
        if ANY_ABS_OK:
            warns.append(warn_txt)
        else:
            reds.append(warn_txt)
    # ⑧ INSTR 必含「收到自证」段（2026-12-15 加，用户批）
    #   起因：iAn 第三次「找不到单」，其实是只读本地旧快照没 fetch（它看到 52deaea，
    #   而 126 在 c8fe126 之后）。补投治不了，得让每张单自带「先贴 blob sha 再开工」。
    #   老单豁免：2026-12-15 之前发出的不判。
    if name.endswith(".md") and name.startswith("INSTR-"):
        dm = re.search(r"-(20\d{2})(\d{2})(\d{2})-", name)
        is_new = True
        if dm:
            d = "%s-%s-%s" % (dm.group(1), dm.group(2), dm.group(3))
            is_new = d >= "2026-12-15"
        if is_new and not re.search(r"^#+.*收到自证|^#+.*收到确认", body, re.M):
            reds.append("⑧ 缺「收到自证」段（要求施工方开工第一条贴单的 blob sha + 与本地比对）")
        # ⑩ 判据随单交付（D-40，v1.61 加，用户批 2026-12-16）
        #   起因：ai520 077A 判据 16/16 全绿而真机闪退——判据全在仓外 JVM probe，
        #   UI 层与外部契约零覆盖，判据数量不缺、缺"覆盖"。修法是让没判据的单进不了仓。
        #   生效域：2026-12-17 起的新单必填 modules；老单豁免，不追旧账。
        if dm:
            nd = "%s-%s-%s" % (dm.group(1), dm.group(2), dm.group(3))
            if nd >= "2026-12-17":
                raw = (fm.get("modules") or "").strip().strip("[]")
                mods = [x.strip().strip("'\"") for x in re.split(r"[,，\s]+", raw) if x.strip()]
                if not mods:
                    reds.append("⑩ 缺 modules 字段（D-40：本单要碰的模块清单，逗号分隔，一个模块一个判据文件）")
                else:
                    proj = fm.get("project") or ""
                    for mo in mods:
                        r = _criteria_exists(proj, mo)
                        if r is False:
                            reds.append("⑩ 模块 %s 无判据文件（找 rule/criteria/%s.json 或 verify/criteria/%s.json，按 D-40 拒收）" % (mo, mo, mo))
                        elif r is None:
                            warns.append("⑩ 模块 %s 判据核不了（业务仓不可达），按未知处理，不许当绿" % mo)
                # ⑪ 落点写死（CI-015，v1.61 加）：repo 与 branch 必须显式写在单头
                #   起因：077A 未写落仓落分支（实落 ai520 仓 origin/ai520），080 同样没写 →
                #   施工方靠猜，猜不出即报「缺件、没开工」。猜是审计侧的活，不是施工方的活。
                if not fm.get("repo"):
                    reds.append("⑪ 缺 repo 字段（落点仓写死，例 repo: ai520 / repo: zhiyuan-app-v2-work）")
                if not fm.get("branch"):
                    reds.append("⑪ 缺 branch 字段（落点分支写死，例 branch: origin/ai520）")
                # ⑫ 外部引用必须内联（CI-015，v1.61 加）
                #   起因：080 把 contracts schema / cases v4 约束挂在 hub docs/plan，对方读不到 hub，
                #   等于把关键规格藏起来。令文不许指向对方拿不到的位置。
                refs = re.findall(r"(见\s*hub|详见\s*hub|hub\s+`?docs/|docs/plan/|inbox/AppV2/|inbox/iAn/|inbox/520/)", body)
                if refs and not re.search(r"^#+.*内联", body, re.M):
                    reds.append("⑫ 令文引用对方读不到的位置 %s——规格必须内联进单（或补「内联」段），禁指向 hub" % sorted(set(refs))[0])
                # ⑬ 交付=推仓三件（D-40.7，v1.62 加）：只提醒不红，避免模板僵化
                #   起因：V2 两轮把实现停在推码前等令，本地有、远端零字节。
                if not re.search(r"交付[=＝]推仓|推仓三件|commit\s*\+\s*push|commit\s*\+\s*push\s*\+\s*", body):
                    warns.append("⑬ 缺「交付=推仓三件」表述（D-40.7：代码提交/交付单/判据 rc 原文，不设推码令）")
                # ⑭ §5「不做」清单与本节交付项/本单批次打架（CI-017，v1.63 加）
                #   生效域与 ⑩⑪⑫⑬ 同：2026-12-17 起的新单；老单豁免不追旧账（082 是已交单，事后不判）。
                #   起因：082 batch=M3，§5 却写「不做 M3 的链路 DAG 与归属三查」，与 §3①② 直接冲突
                #   （复制 M2 同句笔误）。令文内部打架，施工方只能靠猜，猜错就是白干一轮。
                batch = (fm.get("batch") or "").strip()
                m_nobatch = re.findall(r"不\s*做[^。；\n]{0,20}?\b(M\d)\b", body)
                if batch and batch in m_nobatch:
                    reds.append("⑭ §5「不做」清单里写着「不做 %s」，而本单 batch 就是 %s——令文自相矛盾，施工方只能靠猜" % (batch, batch))
                sec3 = re.search(r"^##\s*3[^\n]*\n(.*?)(?=^##\s)", body, re.S | re.M)
                sec5 = re.search(r"^##\s*5[^\n]*\n(.*?)(?=^##\s)", body, re.S | re.M)
                if sec3 and sec5:
                    s3, s5 = sec3.group(1), sec5.group(1)
                    names = set(re.findall(r"[A-Z][A-Za-z]{3,}", s3)) | set(re.findall(r"([A-Za-z]{3,})\.kt", s3))
                    names = {n for n in names if n.lower() not in
                             ("instr","dlv","ddl","apk","png","json","kotlin","java","android","commit","push","readme")}
                    hit = sorted({n for n in names if n in s5})
                    if hit:
                        reds.append("⑭ §5「不做」段出现本单 §3 的交付项 %s——令文内部打架，施工方只能靠猜" % ",".join(hit[:5]))

    # ⑮ 项目名退役 + cutover 归属（2026-12-24 加，FT-20261224-10）
    #   起因：INSTR-AppV2-20261215-076 / -20261216-085 按 cutover（单号>=068）归 ai520，
    #   但 frontmatter 写着 project: AppV2，deliver_instr.py 照着投进 inbox/AppV2 旧目录，
    #   ai520 连续 5 天 17 小时没收到，逾期挂账却无人知情。投递脚本没错，是单头诱导它投错。
    #   生效域：与 ⑧ 同（2026-12-15 起的新单）；老单豁免不追旧账。
    if is_new and not re.search(r"^status:\s*VOID", txt, re.M):
        _proj = (fm.get("project") or "").strip()
        _mn = re.search(r"-(\d{3,4})\.md$", name)
        if _proj == "AppV2" and _mn:
            _num = int(_mn.group(1))
            _target = "ai520" if _num >= 68 else "iAn"
            _norm = (path or "").replace("\\", "/")
            _ok_loc = ("inbox/%s/" % _target) in _norm
            if _norm and not _ok_loc:
                reds.append(
                    "⑮ project 写 AppV2（已退役名）且单号 %03d，按 cutover 归 %s，"
                    "但本单放在 %s —— deliver_instr 会照 project 字段投进旧目录，"
                    "对方收不到。改 project: %s 并投 inbox/%s/"
                    % (_num, _target, _norm or "(未知路径)", _target, _target))
            elif not _norm:
                warns.append(
                    "⑮ project 写 AppV2（已退役名），单号 %03d 按 cutover 应归 %s；"
                    "无法判定落点（未传路径），按未知处理" % (_num, _target))
    return reds, warns


def _proj_repo_path(proj):
    """项目本地工作副本路径。统一走 repo_resolve 三层解析（env → repo_map.local.json → repo_map.json），
    不再直读 repo_map.json —— 直读会让本机 local 覆盖失效，出现同一问题⑥通⑩不通。"""
    try:
        import sys as _sys, os as _os
        _pd = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
        if _pd not in _sys.path:
            _sys.path.insert(0, _pd)
        import repo_resolve
        return repo_resolve.path_of(proj) or ""
    except Exception:
        return ""


def _criteria_exists(proj, mod):
    """模块判据是否存在。True 有 / False 无 / None 核不了（仓不可达，不判红）。"""
    p = _proj_repo_path(proj)
    if not p or not os.path.isdir(p):
        return None
    for rel in (("rule", "criteria", mod + ".json"),
                ("verify", "criteria", mod + ".json"),
                ("rule", mod + ".json")):
        if os.path.isfile(os.path.join(p, *rel)):
            return True
    # 判据脚本形态：verify/<mod>*_check.py（如 diag_m1_check.py 服务 mod=diag）
    if glob.glob(os.path.join(p, "verify", mod + "*_check.py")):
        return True
    return False


def files_staged():
    """本次提交的 INSTR 暂存文件。

    2026-12-19 修：先看「当前仓」（发起提交的那个工作区），看不到再看 HUB。
    原来只 `git -C HUB`——多 worktree 下 HUB 是主工作区，在 hub-br-<proj>
    镜像分支提交时读到的是主工作区的空暂存区，闸判「本次无 INSTR 改动」放行，
    等于开了个后门。反过来在 hub-main 里替镜像分支跑，又会看到错误的暂存区。
    """
    for cwd in (None, HUB):
        try:
            cmd = ["git", "diff", "--cached", "--name-only", "--diff-filter=AM"]
            if cwd:
                cmd = ["git", "-C", cwd] + cmd[1:]
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout
        except Exception:
            continue
        hit = [x.strip() for x in out.splitlines()
               if re.search(r"^inbox/[^/]+/INSTR-[^/]+\.md$", x.strip())]
        if hit:
            return hit
    return []


def iter_all():
    """全量源：本地工作区 + 三个 inbox/<proj> 分支（派单实际落在分支上）。
    只扫本地会漏掉分支里的新单——闸看不见的，等于没有闸。"""
    items, seen = [], set()
    for p in sorted(glob.glob(os.path.join(HUB, "inbox", "*", "INSTR-*.md"))):
        with open(p, encoding="utf-8", errors="ignore") as f:
            t = f.read()
        k = (os.path.basename(p), len(t))
        if k not in seen:
            seen.add(k)
            items.append((os.path.basename(p), t))
    try:
        subprocess.run(["git", "-C", HUB, "fetch", "-q", "origin",
                        "refs/heads/inbox/*:refs/remotes/origin/inbox/*"],
                       capture_output=True, timeout=60)
    except Exception:
        pass
    refs = []
    for br in ("inbox/520", "inbox/iAn", "inbox/AppV2"):
        for cand in ("origin/" + br, br):
            try:
                if subprocess.run(["git", "-C", HUB, "rev-parse", "--verify", "-q", cand],
                                  capture_output=True, timeout=15).returncode == 0:
                    refs.append(cand)
                    break
            except Exception:
                pass
    for br in refs:
        try:
            names = subprocess.run(["git", "-C", HUB, "ls-tree", "-r", "--name-only", br, "inbox/"],
                                   capture_output=True, text=True, timeout=30).stdout.splitlines()
        except Exception:
            names = []
        for n in names:
            if not re.search(r"inbox/[^/]+/INSTR-[^/]+\.md$", n):
                continue
            try:
                t = subprocess.run(["git", "-C", HUB, "show", "%s:%s" % (br, n)],
                                   capture_output=True, text=True, timeout=30).stdout
            except Exception:
                continue
            k = (os.path.basename(n), len(t))
            if k not in seen:
                seen.add(k)
                items.append((os.path.basename(n), t))
    return items


def lint(paths, base_is_abs=False, texts=None):
    bad, warn, ok = [], [], 0
    for item in (texts if texts is not None else []):
        name, txt = item
        if re.search(r'^status:\s*VOID', txt, re.M):   # 作废单不入闸：它不催、不交、不需要收到自证
            ok += 1
            continue
        reds, warns = check_text(name, txt)
        if reds:
            bad.append((name, reds + ["⚠ " + w for w in warns]))
        else:
            ok += 1
            if warns:
                warn.append((name, warns))
    if texts is not None:
        return ok, bad, warn
    for p in paths:
        full = p if base_is_abs else os.path.join(HUB, p)
        if not os.path.exists(full):
            bad.append((p, ["文件不存在（暂存了但盘上无）"]))
            continue
        with open(full, encoding="utf-8", errors="ignore") as f:
            txt = f.read()
        if re.search(r'^status:\s*VOID', txt, re.M):
            ok += 1
            continue
        reds, warns = check_text(os.path.basename(p), txt, p)
        if reds:
            bad.append((p, reds + ["⚠ " + w for w in warns]))
        else:
            ok += 1
            if warns:
                warn.append((p, warns))
    return ok, bad, warn


def selftest():
    d = tempfile.mkdtemp()
    good = os.path.join(d, "INSTR-520-20261212-900.md")
    badp = os.path.join(d, "INSTR-520-20261212-901.md")
    with open(good, "w", encoding="utf-8") as f:
        f.write("# INSTR-520-20261212-900 · 样例\n\n发出：2026-12-12 12:00｜DDL：**2026-12-13 18:00**\n\n"
                "## 4. 验收\nx\n\n## 5. 口径\ny\n")
    with open(badp, "w", encoding="utf-8") as f:
        f.write("# INSTR-520-20261212-901 · 缺期\n\n发出：2026-12-12 12:00\n\n## 4. 验收\nx\n")
    ok, bad, warn = lint([good, badp], base_is_abs=True)
    c1 = ok == 1 and len(bad) == 1 and any("DDL" in r for r in bad[0][1])
    # 反向：无 DDL 的单必须被拦
    c2 = len(bad) == 1
    print("  ✓ 合规单放行" if ok == 1 else "  ✗ 合规单被误拦")
    print("  ✓ 缺 DDL 单被拦（%s）" % (bad[0][0].split('/')[-1] if bad else "无") if c2 else "  ✗ 缺 DDL 单没被拦")
    # 反向：v1.61 起的新单缺 modules 必须被拦（D-40 判据随单交付）
    n3 = os.path.join(d, "INSTR-AppV2-20261218-902.md")
    with open(n3, "w", encoding="utf-8") as f:
        f.write("---\ntype: INSTR\nproject: AppV2\nts: 2026-12-18T10:00+08:00\nddl: 2026-12-20 20:00\n---\n\n"
                "# INSTR-AppV2-20261218-902 · 样例\n\nDDL：2026-12-20 20:00\n\n## 4 验收\nx\n\n## 6 口径\ny\n\n## 8 收到自证\nz\n")
    o3, b3, w3 = lint([n3], base_is_abs=True)
    c3 = o3 == 0 and any("⑩" in r for r in b3[0][1]) if b3 else False
    print("  ✓ 新单缺 modules 被拦（⑩）" if c3 else "  ✗ 新单缺 modules 没被拦")
    # 反向：⑪ 缺 repo/branch、⑫ 引用 hub 都要拦
    n4 = os.path.join(d, "INSTR-AppV2-20261219-904.md")
    with open(n4, "w", encoding="utf-8") as f:
        f.write("---\ntype: INSTR\nproject: AppV2\nmodules: core\nts: 2026-12-19T10:00+08:00\nddl: 2026-12-21 20:00\n---\n\n"
                "# INSTR-AppV2-20261219-904 · 样例\n\nDDL：2026-12-21 20:00\n\n规格见 hub docs/plan/x.md\n\n"
                "## 4 验收\nx\n\n## 6 口径\ny\n\n## 8 收到自证\nz\n")
    o4, b4, _ = lint([n4], base_is_abs=True)
    r4 = [r for r in (b4[0][1] if b4 else [])]
    c4 = any("⑪" in r for r in r4) and any("⑫" in r for r in r4)
    print("  ✓ 缺 repo/branch 与引用 hub 均被拦（⑪⑫）" if c4 else "  ✗ ⑪⑫ 未生效")
    # ⑮ cutover 归属（FT-20261224-10）：AppV2 名 + 单号>=068 放错目录必须拦
    _body = ("---\ntype: INSTR\nproject: AppV2\nrepo: ai520\nbranch: origin/ai520\n"
             "modules: diag\nts: 2026-12-21T10:00+08:00\nddl: 2026-12-22 20:00\n---\n\n"
             "# INSTR-AppV2-20261221-903 · 样例\n\nDDL：2026-12-22 20:00\n\n"
             "## 4 验收\nx\n\n## 6 口径\ny\n\n## 8 收到自证\nz\n")
    p_wrong = os.path.join(d, "inbox/AppV2/INSTR-AppV2-20261221-903.md")
    p_right = os.path.join(d, "inbox/ai520/INSTR-AppV2-20261221-903.md")
    for _p in (p_wrong, p_right):
        os.makedirs(os.path.dirname(_p), exist_ok=True)
        with open(_p, "w", encoding="utf-8") as f:
            f.write(_body)
    rw, _ = check_text("INSTR-AppV2-20261221-903.md", _body, p_wrong)
    rr, _ = check_text("INSTR-AppV2-20261221-903.md", _body, p_right)
    c5 = any(x.startswith("⑮") for x in rw) and not any(x.startswith("⑮") for x in rr)
    print("  ✓ AppV2 名+单号>=068 投错目录被拦、投对放行（⑮）" if c5 else "  ✗ ⑮ 未生效")
    return 0 if (c1 and c2 and c3 and c4 and c5) else 1


def delivery_check(paths):
    """⑥ 投放校验（2026-12-15 加）：单必须已在施工方仓 docs/入单/ 且内容一致。

    为什么加：看板的「送达」判据是 <施工方仓>docs/入单/INSTR-*.md（board_run.py:7,185），
    不是 hub inbox。只推 hub = 看板恒 UNDELIVERED = 施工方找不到单（2026-12-15 实证：
    24 张历史单在对方仓里，当天新出的 103/104 漏投，看板立刻报未送达 2）。

    判据落点：对象是"对方仓 docs/入单 的真实文件"，不是"我跑过投递命令"。
    网络/凭据不可用 → 只提醒不阻断（离线提交不能被卡死）。
    """
    bad, warn = [], []
    # pre-commit 会带 GIT_DIR/GIT_WORK_TREE，子进程 git 会全部指回本仓（实测把 iAn 的目标仓
    # 解析成 delivery-hub 自己）。这里清掉，让 target_repo 按对方仓真实 origin 解析。
    for k in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_PREFIX'):
        os.environ.pop(k, None)
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import deliver_instr as di
    except Exception as e:
        return [], [('deliver_instr 不可导入（%s）：投放校验跳过' % e, 'skip')]
    tok = di.hub_token()
    if not tok:
        return [], [('hub origin 无内嵌凭据：投放校验跳过（离线/无凭据不阻断）', 'skip')]
    cache = {}
    for p in paths:
        norm = p.replace('\\', '/')
        parts = norm.split('/')
        if len(parts) < 3 or parts[0] != 'inbox':
            continue
        fname = parts[-1]
        if not (fname.startswith('INSTR-') and fname.endswith('.md')):
            continue
        if '/vendor/' in norm or norm.startswith('protocol/templates/'):
            continue
        proj = parts[1]
        if proj not in cache:
            repo, _path, err = di.target_repo(proj)
            cache[proj] = (repo, err)
        repo, err = cache[proj]
        if not repo:
            bad.append((p, ['⑥ 未投放校验失败：目标仓不可解析（%s）' % err]))
            continue
        try:
            sha, old = di.remote_file_sha(repo, 'docs/入单/' + fname, tok, ref=di.branch_of(proj))
        except Exception as e:
            warn.append((p, ['⑥ 投放校验网络异常（%s）：未阻断' % e]))
            continue
        m = re.search(r'-(\d+[Rr]?)\.md$', fname)
        num = m.group(1) if m else '<号>'
        tip = ('先投再提交：python3 protocol/bin/deliver_instr.py --proj %s --only %s' % (proj, num))
        if not sha:
            bad.append((p, ['⑥ 未投放：对方仓 %s 的 docs/入单/ 无 %s' % (repo, fname), tip]))
        else:
            try:
                cur = open(p, encoding='utf-8').read()
            except Exception:
                cur = ''
            if old.strip() != cur.strip():
                bad.append((p, ['⑥ 内容与对方仓不一致（改了单没重投）', tip]))
    return bad, warn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--staged", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--strict", action="store_true", help="--all 时也按红处理（清历史账用）")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--skip-deliver", action="store_true",
                    help="跳过⑥投放校验（离线/机房网络故障时用；正常提交不许带）")
    a = ap.parse_args()
    if a.selftest:
        return selftest()

    if a.staged:
        paths = files_staged()
        if not paths:
            print("派单闸：本次无 INSTR 改动，放行")
            return 0
        ok, bad, warn = lint(paths)
        dbad, dwarn = (([], [])) if a.skip_deliver else delivery_check(paths)
        bad = bad + dbad
        warn = warn + dwarn
        rc_bad = bool(bad)
    elif a.all:
        ok, bad, warn = lint([], texts=iter_all())
        rc_bad = bool(bad) and a.strict
    else:
        print("需要 --staged / --all / --selftest")
        return 2

    if a.json:
        print(json.dumps({"ok": ok, "bad": [{"f": b[0], "r": b[1]} for b in bad],
                          "warn": [{"f": w[0], "r": w[1]} for w in warn]}, ensure_ascii=False, indent=1))
    else:
        print("派单闸：通过 %d / 红 %d / 提醒 %d" % (ok, len(bad), len(warn)))
        for f, rs in bad:
            print("  ✗ %s" % os.path.basename(f))
            for r in rs:
                print("      " + r)
        for f, ws in warn:
            if not any(f == b[0] for b in bad):
                print("  · %s：%s" % (os.path.basename(f), "；".join(ws)))
    if rc_bad:
        print("派单闸未过：补齐上面红项再提交（无 DDL 的单进不了仓）")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
