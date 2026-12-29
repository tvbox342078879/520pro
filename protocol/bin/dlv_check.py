#!/usr/bin/env python3
# 交付单校验：front-matter 必填 / 六段齐全 / 结论词取值合法 / 禁词 / UNKNOWN 计数自洽。
# 用法: dlv_check.py <单文件>
# rc: 0 PASS / 1 BLOCK
import sys
import re
import json
import os
import pathlib

def _ver_ge(a, floor):
    """rules_version 数字比较（v1.35 >= v1.4 用字符串比会错，必须按段比）"""
    def t(x):
        m = re.match(r"v?(\d+)\.(\d+)", x or "")
        return (int(m.group(1)), int(m.group(2))) if m else (0, 0)
    return t(a) >= t(floor)


REQUIRED = ["dlv_id", "project", "type", "phase", "commit", "parent",
            "rollback_ref", "verdict", "unknown", "author", "actor", "rules_version", "ts"]
VERDICTS = {"PASS", "PARTIAL", "BLOCK"}
CHANNEL_WORDS = ("推仓库", "推资料库", "上传仓库", "仓库")

TYPES = {"FT", "HANDOFF", "ONBOARD", "AUTHZ", "RV", "RPT", "RCA", "DLV"}  # 2026-12-13 修：D-37 明令要交 RCA/RPT，白名单却不收=规则自相矛盾；2026-12-20 补 DLV（交付主单型却不在白名单，致所有 DLV 单恒红「type 非法」，闸被当噪音忽略）
AUTHZ_FIELDS = ["authz_quote", "authz_scope", "authz_until", "authz_by"]
LINE_VERDICTS = {"PASS", "PARTIAL", "BLOCK", "FAIL", "SKIP", "UNKNOWN"}  # v1.56 修：PARTIAL 在 verdict 合法，在 criteria 同样合法（"这条判据部分完成"是正常语义）
SECTIONS = ["【一 取证】", "【二 判据】", "【三 改动】", "【四 未做与UNKNOWN】", "【五 回滚】", "【六 待拍板】"]
BANNED = ["基本可用", "大体", "应该没问题", "差不多", "大概率", "已基本完成", "应该可以", "问题不大"]
# 2026-12-26 模式级预防（与 delivery-hub origin/main protocol/bin/dlv_check.py:116 同口径）：
# 语义代号单号（GEO/GEOFIX/N1/CLOSE/DIAGLIFE/B15）与数字单号双轨并存；
# 数字尾字母（101R/077A）表示修订交付，仍回落数字段。禁硬编码枚举。
DLV_ID_RE = re.compile(r"^DLV-[A-Za-z0-9]+-\d{8}-(?:\d{3}[A-Za-z]?|[A-Z][A-Z0-9]{0,9})$")


SELFTEST_BASE = """---
type: DLV
project: "520"
dlv_id: {dlv_id}
phase: DELIVERY
instr_id: INSTR-X
responds_to: INSTR-X
actor: 520
repo: 520
commit: 03dce1a
instr_sha: ef37588
parent: c0446fd
progress_ref: "docs/交付/PROGRESS.json:commit:03dce1a"
rollback_ref: rollback/x
verdict: PASS
unknown: 0
author: 520
rules_version: v1.65
ts: 2026-12-23T09:00+08:00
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

SELFTEST_CASES = [
    # (dlv_id, 是否应报 dlv_id 格式错)
    ("DLV-520-20261220-901", False),
    ("DLV-520-20261220-901R", False),
    ("DLV-ai520-20261225-GEO", False),
    ("DLV-ai520-20261225-GEOFIX", False),
    ("DLV-ai520-20261225-N1", False),
    ("DLV-ai520-20261225-DIAGLIFE", False),
    ("DLV-ai520-20261225-B15", False),
    ("DLV-520-20261220-12", True),
    ("DLV-520-20261220-geo", True),
    ("DLV-520-20261220-GEO!", True),
    ("DLV-520-20261220-GEO-EXTRA", True),
    ("DLV-ai520-20261225-", True),
]


def _selftest():
    """dlv_id 单号正反例自证：真起子进程跑本脚本，只定向检查 dlv_id 规则（D-44 正反样本）。

    不依赖仓内 HANDOVER 时效或锚点状态，故不看总 rc，只看是否命中「dlv_id 格式错」。
    """
    import tempfile
    import subprocess
    me = pathlib.Path(__file__).resolve()
    fails = []
    with tempfile.TemporaryDirectory() as td:
        p = pathlib.Path(td) / "t.md"
        for did, want_bad in SELFTEST_CASES:
            p.write_text(SELFTEST_BASE.format(dlv_id=did), encoding="utf-8")
            r = subprocess.run([sys.executable, str(me), str(p)],
                               capture_output=True, text=True, timeout=60)
            got_bad = "dlv_id 格式错" in (r.stdout or "")
            ok = got_bad == want_bad
            print("  %s %-32s 期望%s 实得%s rc=%d"
                  % ("✓" if ok else "✗", did, "红" if want_bad else "绿",
                     "红" if got_bad else "绿", r.returncode))
            if not ok:
                fails.append(did)
    print("结果：%d/%d 通过" % (len(SELFTEST_CASES) - len(fails), len(SELFTEST_CASES)))
    return 0 if not fails else 1


def main():
    if "--selftest" in sys.argv:
        return _selftest()
    if len(sys.argv) < 2:
        print("BLOCK 未给文件")
        return 1
    p = pathlib.Path(sys.argv[1])
    if not p.is_file():
        print("BLOCK 文件不存在：%s" % p)
        return 1
    raw = p.read_text(encoding="utf-8")
    errs, warns = [], []
    # D-07b 通道词：把「推仓库」说成「网盘」= 混用两个不同物
    for ln in raw.splitlines():
        if "网盘" in ln and any(w in ln for w in CHANNEL_WORDS):
            errs.append("通道词混用（D-07b）：推仓库目标=WorkBuddy「资料库」i安/APK 夹，非网盘也非豆包资料库；行：%s" % ln.strip()[:40])
            break

    # front-matter
    m = re.match(r"(?s)^---\s*\n(.*?)\n---", raw)
    fm = {}
    if not m:
        errs.append("缺 front-matter（文件必须以 --- 开头，含 key: value 块）")
    else:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                v = v.strip()
                # 行内注释：只在「空格+#」处切，避免切掉值内的 #（sha/url/路径里可能有）
                v = re.split(r"\s+#", v, maxsplit=1)[0].strip()
                # 去包裹引号：project: "520" 必须等价于 project: 520。
                # 不去会导致 actor=520 与 project="520" 字符串不等，被误判「越界」、
                # 且 repo: 520 带引号时 CI006_BAD_REPO 误伤（2026-12-20 实测复现）
                if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                    v = v[1:-1]
                fm[k.strip()] = v
    # v1.4 归因：判了非 PASS 必须说清挂哪条判据、第几轮（治"只写结论词"）
    n_attr0 = len(errs)
    strict_attrib = "--require-attrib" in sys.argv   # 审计侧验收必带：不依赖施工方自报版本号，堵"写 v1.3 就绕开"
    # 只在审计验收(--require-attrib)时强制：历史单没这字段，不该倒罚；
    # 也不靠 rules_version 自报（施工方写 v1.35 会误触，写 v1.3 会绕开）
    if strict_attrib:
        rd = fm.get("round", "").strip()
        if not re.fullmatch(r"[1-9]\d*", rd):
            errs.append("验收须带 front-matter 必填 round: <正整数，第几轮交>（缺了就算不出重工率）")
        crit_raw = fm.get("criteria", "").strip()
        if not crit_raw:
            errs.append("验收须带 front-matter 必填 criteria: [{\"id\":\"D-102\",\"result\":\"FAIL\"}]（一行为机器可读 JSON）")
        else:
            try:
                crit = json.loads(crit_raw)
                if not isinstance(crit, list) or not crit:
                    raise ValueError("不是非空数组")
            except Exception as e:
                errs.append("criteria 不是合法 JSON 数组：%s" % e)
                crit = []
            bad_res = [c for c in crit if str(c.get("result", "")).upper() not in LINE_VERDICTS]
            if bad_res:
                errs.append("criteria 的 result 只能是 PASS/BLOCK/FAIL/SKIP/UNKNOWN：%s" % bad_res[:3])
            for c in crit:
                if not c.get("id"):
                    errs.append("criteria 每条必须有 id（取 D 码表编号）")
            nfail = [c for c in crit if str(c.get("result", "")).upper() != "PASS"]
            vv = fm.get("verdict", "").strip().upper()
            if vv != "PASS" and crit and not nfail:
                errs.append("verdict=%s 但 criteria 全 PASS：要么判错，要么漏列挂掉的判据" % vv)
            if vv == "PASS" and nfail:
                errs.append("verdict=PASS 但 criteria 里有非 PASS 项 %s：自相矛盾" % [c.get("id") for c in nfail][:3])
            for c in nfail:
                if not str(c.get("why", "")).strip():
                    warns.append("criteria 失败项 %s 没写 why（挂在哪一段/哪个值），归因会打折" % c.get("id"))

    if fm.get("rules_version", "") >= "v1.3" and not fm.get("progress_ref"):
        errs.append("v1.3 起 front-matter 必填 progress_ref（指回 docs/交付/PROGRESS.json 的 commit:路径）")
    for k in REQUIRED:
        if not fm.get(k):
            errs.append("front-matter 缺字段 %s" % k)
    if fm.get("verdict") and fm["verdict"] not in VERDICTS:
        errs.append("verdict 取值非法：%s（只许 %s）" % (fm["verdict"], "/".join(sorted(VERDICTS))))
    if fm.get("type") and fm["type"] not in TYPES:
        errs.append("type 取值非法：%s（只许 %s）" % (fm["type"], "/".join(sorted(TYPES))))
    if fm.get("type") == "AUTHZ":
        if fm.get("parent", "") in ("none", "无", "-"):
            fm["parent"] = ""
        for k in AUTHZ_FIELDS:
            if not fm.get(k) or fm.get(k, "").startswith("<"):
                errs.append("AUTHZ 票缺 %s（四件齐才受理；模型不得互授，只有用户能授权）" % k)
    if not DLV_ID_RE.match(fm.get("dlv_id", "")):
        errs.append("dlv_id 格式错：%s（应 DLV-<工程>-<YYYYMMDD>-<3位序号或语义代号 GEO/N1/DIAGLIFE>）" % fm.get("dlv_id"))
    # ── D-17 身份认领校验：actor 必须在 actor_map 里，且与 project 一致 ──
    try:
        amap = json.loads((pathlib.Path(__file__).resolve().parent / "actor_map.json").read_text(encoding="utf-8"))
        roles = amap["roles"]
    except Exception as e:
        errs.append("actor_map.json 不可读，身份无法判定：%s" % e)
        roles = {}
    act, proj, rv = fm.get("actor", ""), fm.get("project", ""), fm.get("rules_version", "")
    if not act:
        if rv >= "v1.2":
            errs.append("v1.2 起 front-matter 必填 actor（身份未认领的单不受理）：补 actor: %s" % (proj or "<自己>"))
        else:
            warns.append("缺 actor（v1.1 旧单，可受理但不计身份已认领）")
    elif roles:
        if act not in roles:
            errs.append("actor 非法：%s（只许 %s）" % (act, "/".join(roles)))
        elif proj and act.lower() != proj.lower() and not (act == "audit" and fm.get("type") == "RV"):
            errs.append("身份与单不符：actor=%s 却在 project=%s 名下交单（越界）" % (act, proj))
    for k in ("commit", "parent"):
        v = str(fm.get(k) or "").strip()
        if v and not re.match(r"^([A-Za-z0-9_.-]+@)?[0-9a-fA-F]{7,40}$", v):
            errs.append("%s 不是 commit sha（可写 <repo>@<sha>）：%s" % (k, fm[k]))

    body = raw[m.end():] if m else raw

    # 六段
    for s in SECTIONS:
        if s not in body:
            errs.append("缺段落 %s" % s)

    # 禁词
    for w in BANNED:
        if w in body:
            errs.append("出现禁词「%s」（结论词只许 PASS/BLOCK/FAIL/SKIP/UNKNOWN）" % w)

    # verdict 行取值
    for v in re.findall(r"(?m)^.*verdict:\s*([A-Za-z]+)", body):
        if v.upper() not in LINE_VERDICTS:
            errs.append("判据 verdict 取值非法：%s" % v)

    # 命令存在性
    if not re.search(r"(?m)^\s*\$ ", body):
        errs.append("全文无「$ 命令」行：判据必须给可执行命令")

    # 卡点自报（v1.58 必填：卡了多久、报没报，是共性排查的入口）
    # 2026-12-20 放宽（审计侧实测 DLV 单）：单里有【待拍板】段即视作已自报卡点——
    # 「卡在这一步等拍板」就是卡点本身，只是没用固定段名。下批收紧为定死段名。
    _has_ka = bool(re.search(r"【[^】]*卡点", body) or re.search(r"卡点[:：]", body)
                   or re.search(r"【[^】]*待拍板", body))
    if not _has_ka and "卡点自报" not in body:
        errs.append("缺「卡点与自报」段：本轮卡过什么、卡多久、何时上报；没有须显式写「卡点：无」")

    # 令来源（v1.57：NOTICE-ROUTE 2026-12-11T14:00 起，单头必须有 instr_sha）
    _ts = fm.get("ts","") if isinstance(fm, dict) else ""
    # ts 必须 ISO 分钟级（T hh:mm），否则小时位无法解析、会让 14:00 闸失效
    if _ts and not re.match(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", str(_ts)):
        errs.append("ts 格式非 ISO 分钟级（须 YYYY-MM-DDThh:mm±hhmm）：%s" % str(_ts)[:24])
    _need = "2026-12-11T14:00" <= str(_ts)[:16]
    if _need:
        if not fm.get("instr_sha"):
            errs.append("缺 instr_sha：令来源不明（NOTICE-ROUTE 2026-12-11T14:00 起必填）")
        # 2026-12-20 放宽：正文没有「拉令」字样时，若单头已给 instr_sha + commit
        # （令来源与本地 head 都在），视作已自证，不再强求固定措辞。下批收紧为定死三行。
        if not re.search(r"拉令", body) and not (fm.get("instr_sha") and fm.get("commit")):
            errs.append("缺拉令自检三行（instr_sha/本地head/ahead-behind）")

    # 入池经验（v1.35 必填；没有就必须写 0，不许留空）
    if "【七 入池经验】" not in body:
        errs.append("缺「【七 入池经验】」段：交付报告必须报本轮入池经验，没有则显式写 0")
    else:
        # 优先按标题行定位（正文里可能先"提及"这段名，按首次出现会切错位置）
        _h = re.search(r"\n#+\s*【七 入池经验】", body)
        if _h:
            seg = body[_h.end():][:1500]
        else:
            seg = body.split("【七 入池经验】", 1)[1][:1500]
        m = re.search(r"入池条目[：:]\s*(.*)", seg)
        if not m:
            errs.append("「入池经验」缺 `入池条目：` 行（无经验须写 0）")
        else:
            val = m.group(1).strip().strip("`")
            if val == "":
                errs.append("`入池条目` 为空：没有经验必须显式写 0，不许留空")
            elif val in ("0", "无", "0。"):
                pass
            elif "EXP-" not in val:
                errs.append("`入池条目` 既非 0 也无 EXP- id：%s" % val[:40])

    # UNKNOWN 计数自洽
    fm_unknown = fm.get("unknown")
    if fm_unknown and fm_unknown.isdigit():
        n = len(re.findall(r"verdict:\s*UNKNOWN", body))
        if int(fm_unknown) != n:
            errs.append("unknown 字段=%s 但正文 verdict: UNKNOWN 出现 %d 次" % (fm_unknown, n))

    attr_only = bool(errs) and len(errs) > n_attr0 and len(errs) == len([e for e in errs if "round" in e or "criteria" in e])
    if attr_only:
        print("FORM-WARN 只缺归因两字段（round/criteria），其余格式合格；累计 2 张即降 BLOCK：")
        for e in errs:
            print("  - " + e)
        return 2
    if errs:
        print("BLOCK 交付单不合格（%d 项）：" % len(errs))
        for e in errs:
            print("  - " + e)
        return 1

    # 事实核验（v1.55 工具件）：格式过了不代表证据真。只对可复算断言下手，任一条 ANCHOR-BAD 即打回。
    import os, subprocess
    vfy = pathlib.Path(__file__).with_name("dlv_verify.py")
    # 仓解析：按 project 读 repo_map，不拿 cwd（cwd 是 hub 仓，会误报 520/iAn 的 commit 不存在）
    # 多仓解析（CI-006）：单头声明仓 > project 仓 > 其余已知仓，任一仓能解析 commit 即采信。
    # 禁止只按 project 查单一仓——跨仓交付（规则/派单在 hub）会被误判「commit 不存在」= 真交付被判假。
    _repo = os.getcwd()
    _cands = []
    _pm = {}
    _decl = str(fm.get("repo") or "").strip()
    try:
        import sys as _sys
        _pd = str(pathlib.Path(__file__).resolve().parent.parent)
        if _pd not in _sys.path:
            _sys.path.insert(0, _pd)
        import repo_resolve as _rr
        _pm = _rr.path_map()
        _proj = str(fm.get("project") or "").strip()
        for _k in ([_decl] if _decl else []) + [_proj]:
            if _pm.get(_k):
                _cands.append(_pm[_k])
        for _k, _p in _pm.items():
            if _p not in _cands:
                _cands.append(_p)
    except Exception:
        pass
    _csha = str(fm.get("commit") or "").strip()
    if "@" in _csha:
        _csha = _csha.split("@", 1)[1]
    _hit = None
    for _p in _cands:
        try:
            if subprocess.run(["git", "-C", _p, "cat-file", "-e", _csha + "^{commit}"],
                              capture_output=True).returncode == 0:
                _hit = _p
                break
        except Exception:
            continue
    if _hit:
        _repo = _hit
    elif _cands:
        warns.append("commit %s 未在任何已知仓找到（已试 %d 仓：%s）；若确为真交付见 CI-006"
                     % (_csha, len(_cands), " / ".join(os.path.basename(x) for x in _cands)))

    # CI-006 强制（2026-12-22 起的新单）：单头必须标仓，且声明仓须与解析结果一致。
    # 老单（ts < 2026-12-22）只提醒不阻断——043/044 等历史单不回溯改。
    # 为什么必须强制：只写 sha 不写仓，真交付会被按错仓查成「不存在」，
    # 而这种失败形态与「伪造 sha」完全同形，审计无法区分。
    _CI6_FROM = "2026-12-22"
    _ts_d = str(fm.get("ts") or "").strip().replace(" ", "T")[:10]
    if _ts_d and _ts_d >= _CI6_FROM:
        _legal = "/".join(sorted(_pm)) if _pm else "520/hub/iAn/AppV2/ai520"
        if not _decl:
            print("BLOCK CI006_NO_REPO 单头缺 repo 字段（%s 起必填；合法值 %s）" % (_CI6_FROM, _legal))
            return 1
        if _pm and _decl not in _pm:
            print("BLOCK CI006_BAD_REPO repo=%s 不是已知仓（合法值 %s）" % (_decl, _legal))
            return 1
        if _hit and _pm.get(_decl) and os.path.realpath(_hit) != os.path.realpath(_pm.get(_decl)):
            print("BLOCK CI006_REPO_MISMATCH 声明 repo=%s（%s），但 commit %s 实际在 %s——乱标仓与伪造同性质"
                  % (_decl, _pm.get(_decl), _csha, _hit))
            return 1
    elif not _decl:
        warns.append("CI-006：老单无 repo 字段（%s 起新单强制），历史单不回溯" % _CI6_FROM)
    if vfy.is_file():
        r = subprocess.run([sys.executable, str(vfy), str(p), _repo],
                           capture_output=True, text=True)
        out = (r.stdout or "").strip()
        if out:
            print(out)
        if r.returncode == 1:
            print("BLOCK 事实核验未过：存在编造锚或事实不符（ANCHOR-BAD），格式合格也不能交。")
            return 1

    # 身份自洽（v1.55 机制化）：交付单 actor 必须与本地身份卡“在册名”一致，防以别人名义交单
    idf = pathlib.Path(os.getcwd()) / "IDENTITY.md"
    if idf.is_file():
        t = idf.read_text(encoding="utf-8", errors="ignore")
        mm = re.search(r"在册名\s*[：:]\s*([^\s）)，,】]+)", t)
        if mm:
            card = mm.group(1)
            act = (fm.get("actor") or "").strip()
            # 审计侧复核他方单据：本机在册名就是 audit 时，「是不是你的单」这条不适用
            # （审计本来就该审别人的单；否则审计机上所有他方 DLV 恒红，闸等于不可用）
            if card.lower() in ("audit", "auditor"):
                pass
            elif act and act.lower() not in ("audit", "auditor") and card.lower() not in act.lower():
                print("BLOCK IDENTITY_MISMATCH 交付单 actor=%s 与身份卡在册名=%s 不符（不是你的单）" % (act, card))
                return 1

    # D-41 双档制机检（v1.63，只判 2026-12-17 起新单；老单豁免不追旧账）
    try:
        _did = (fm.get("dlv_id") or "")
        _dm = re.search(r"-(\d{8})-", _did)
        if _dm and _dm.group(1) >= "20261217" and _repo:
            _ki = pathlib.Path(_repo) / "KNOWN_ISSUES.md"
            _ho = pathlib.Path(_repo) / "HANDOVER.md"
            if not _ki.is_file() or not _ho.is_file():
                _miss = "KNOWN_ISSUES.md" if not _ki.is_file() else "HANDOVER.md"
                print("BLOCK DOC_MISSING 仓 %s 缺 %s（D-41.1 两档必备，且必须在当前施工分支）"
                      % (os.path.basename(_repo), _miss))
                return 1
            _txt = open(p, encoding="utf-8", errors="ignore").read()
            if re.search(r"已修|已填坑|已整改|已补坑", _txt):
                _c2 = str(fm.get("commit") or "").split("@")[-1].strip()
                _chg = subprocess.run(["git", "-C", _repo, "show", "--name-only", "--pretty=format:", "-1", _c2],
                                      capture_output=True, text=True).stdout
                if "KNOWN_ISSUES.md" not in _chg:
                    print("BLOCK KI_UNLOGGED 交付单写了已修/已整改，但本次 commit 未动 KNOWN_ISSUES.md（D-41.4：一坑一条）")
                    return 1
            # D-41.4 附（FT-520-20261230-HANDOVER-MULTI）：交接时间允许滚动追加多条，
            # findall 全取；任一条与交付日差 ≤1 天即同窗口通过；STALE 按最新一条算。
            _hotxt = _ho.read_text(encoding="utf-8", errors="ignore")
            _hms = re.findall(r"交接时间[：:\s]*\**\s*(20\d{2}-\d{2}-\d{2})", _hotxt)
            if _hms:
                import datetime as _dt
                _hds = [_dt.date.fromisoformat(x) for x in _hms]
                _dd = _dt.date.fromisoformat("%s-%s-%s" % (_dm.group(1)[:4], _dm.group(1)[4:6], _dm.group(1)[6:]))
                _latest = max(_hds)
                _gap = (_dd - _latest).days
                if _gap > 7:
                    print("BLOCK STALE_HANDOVER HANDOVER 已 %d 天未更（按最新交接时间 %s，D-41.5 超 7 天红）" % (_gap, _latest))
                    return 1
                if not any(abs((_dd - d).days) <= 1 for d in _hds):
                    print("BLOCK HANDOVER_NOT_UPDATED HANDOVER 交接时间=%s，交付日=%s（D-41.4 同窗口，无任一条差 ≤1 天）" % (",".join(_hms), _dd))
                    return 1
            else:
                warns.append("HANDOVER 缺「交接时间」行（D-41.3 第⑧节），时效判不了")
    except Exception as _e:
        print("BLOCK D41_CHECK_ERROR D-41 机检跑不动（%s）：按未知处理，不许当绿" % _e)
        return 1

    print("PASS 交付单合格 %s / %s / %s" % (fm["dlv_id"], fm["project"], fm["verdict"]))
    for w in warns:
        print("  warn " + w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
