#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_pack.py —— 验包编排器：一条命令出「验包结论单」

七步（每步独立判定，任何一步红都写进结论，不吞）：
  1. 取物      仓 HEAD / 分支 / DLV 定位
  2. 资产对账  实物 sha256 是否在 DLV 里有声明（不依赖 DLV 排版，反向比对）
  3. 包身份    包名 / versionCode / versionName / application-label / 签名证书 = 基线
  4. 判据      按 smoke yaml 的 criteria 逐个自跑（不抄施工方输出）
  5. 冒烟      调 smoke_run.py：有回执则对账，无回执=UNVERIFIED（显式写，不算过）
  6. 结论分档  FAIL / PARTIAL / PASS（ACC 永远不在这里出）
  7. 落盘      docs/验包/<instr>.VERIFY.md

用法：
  python3 verify/verify_pack.py INSTR-AppV2-20270102-LICENSE
  python3 verify/verify_pack.py INSTR-... --dlv docs/交付/DLV-xxx.md --no-identity
退出码：0=PASS 1=PARTIAL 2=FAIL 9=工具自身出错
"""
import argparse
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

try:
    import yaml
except ImportError:
    sys.stderr.write("需要 pyyaml\n")
    sys.exit(9)

def _detect_root():
    """项目根：--repo > 环境 VERIFY_PACK_REPO > 从 cwd 向上找 verify/pack.config.json"""
    av = sys.argv
    for i, a in enumerate(av):
        if a == "--repo" and i + 1 < len(av):
            return os.path.abspath(av[i + 1])
        if a.startswith("--repo="):
            return os.path.abspath(a.split("=", 1)[1])
    env = os.environ.get("VERIFY_PACK_REPO")
    if env:
        return os.path.abspath(env)
    p = os.path.abspath(os.getcwd())
    while True:
        if os.path.isfile(os.path.join(p, "verify", "pack.config.json")):
            return p
        np = os.path.dirname(p)
        if np == p:
            return os.path.abspath(os.getcwd())
        p = np


ROOT = _detect_root()
SKILL_SCRIPTS = os.path.dirname(os.path.abspath(__file__))

# ---- 项目配置：换项目只改 verify/pack.config.json，不动本脚本 ----
CFG = {}
_cfg_path = os.path.join(ROOT, "verify", "pack.config.json")
if os.path.exists(_cfg_path):
    CFG = json.load(open(_cfg_path, encoding="utf-8"))


def c(key, default):
    return CFG.get(key, default)


CERTS = [x.lower() for x in c("baseline_certs", [
    "1F7BB270972772aea19b037d602766020252e0ae5d6b0630c175ee96253f0323"])]
APK_DIR = os.path.join(ROOT, c("apk_dir", "docs/交付/apk"))
MAP_DIR = os.path.join(ROOT, c("mapping_dir", "docs/交付/mapping"))
DELIVER_DIR = os.path.join(ROOT, c("deliver_dir", "docs/交付"))
SMOKE_DIR = os.path.join(ROOT, c("smoke_dir", "verify/smoke"))
INSTR_DIR = os.path.join(ROOT, c("instr_dir", "docs/入单"))
OUT_DIR = os.path.join(ROOT, c("evidence_dir", "docs/验包"))
STRIP = c("instr_strip", ["INSTR-AppV2-", "INSTR-ai520-"])


# ---------- helpers ----------
def sh(cmd, cwd=None, env=None):
    p = subprocess.run(cmd, cwd=cwd or ROOT, shell=isinstance(cmd, str),
                       capture_output=True, text=True, env=env)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def find_build_tool(name):
    home = os.environ.get("ANDROID_HOME") or "/home/user/android-sdk"
    for pat in (f"{home}/build-tools/*/{name}", f"/opt/ai520-tools/android-sdk/build-tools/*/{name}"):
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[-1]
    return None


def load_spec(instr):
    for name in (f"{instr}.smoke.yaml", f"{instr}.yaml"):
        p = os.path.join(SMOKE_DIR, name)
        if os.path.exists(p):
            return p, yaml.safe_load(open(p, encoding="utf-8"))
    return None, None


def locate_dlv(instr):
    key = instr
    for pre in STRIP:
        key = key.replace(pre, "")
    cands = sorted(glob.glob(os.path.join(DELIVER_DIR, "DLV-*.md")))
    hit = [c for c in cands if key in os.path.basename(c)]
    return hit[-1] if hit else None


def frontmatter(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    fm = {}
    if not m:
        return fm, text
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            fm[k.strip()] = v.strip()
    return fm, text[m.end():]


# ---------- steps ----------
def step_repo():
    rc, head = sh("git rev-parse --short HEAD")
    _, branch = sh("git rev-parse --abbrev-ref HEAD")
    _, remote = sh("git ls-remote origin ai520")
    return {
        "head": head.strip(),
        "branch": branch.strip(),
        "remote": remote.strip().split("\t")[0][:12] if remote.strip() else "(不可达)",
    }


def step_assets(dlv_path, dlv_text, ver):
    files = []
    for pat in (f"public-{ver['versionName']}-{ver['versionCode']}.apk",
                f"pro-{ver['versionName']}-{ver['versionCode']}.apk",
                f"mapping-public-{ver['versionName']}-{ver['versionCode']}.txt",
                f"mapping-pro-{ver['versionName']}-{ver['versionCode']}.txt"):
        p = os.path.join(APK_DIR, pat)
        if not os.path.exists(p):
            p = os.path.join(MAP_DIR, pat)
        if os.path.exists(p):
            files.append(p)
    rows = []
    for p in files:
        h = sha256(p)
        declared = h in dlv_text.lower() or h[:8] in dlv_text.lower()
        rows.append({"name": os.path.basename(p), "size": os.path.getsize(p),
                     "sha256": h, "declared": declared})
    return rows


def step_identity(spec, apks):
    aapt = find_build_tool("aapt2")
    signer = find_build_tool("apksigner")
    out = []
    for apk in apks:
        info = {"file": os.path.basename(apk)}
        if aapt:
            rc, txt = sh([aapt, "dump", "badging", apk])
            m = re.search(r"package: name='([^']+)' versionCode='([^']+)' versionName='([^']+)'", txt)
            if m:
                info.update(pkg=m.group(1), vc=m.group(2), vn=m.group(3))
            lab = re.search(r"application-label:'([^']*)'", txt)
            info["label"] = lab.group(1) if lab else "(无)"
        if signer:
            rc, txt = sh([signer, "verify", "--print-certs", apk])
            certs = re.findall(r"SHA-256 digest: ([0-9a-fA-F]{64})", txt)
            info["cert"] = certs[0].lower() if certs else "(无)"
        # 判定
        exp_pkg = None
        if spec:
            exp_pkg = spec.get("expect_package")
        bad = []
        if info.get("vc") and spec:
            if str(spec["expect_version"]["versionCode"]) != info.get("vc"):
                bad.append(f"versionCode {info.get('vc')} != {spec['expect_version']['versionCode']}")
            if spec["expect_version"]["versionName"] != info.get("vn"):
                bad.append(f"versionName {info.get('vn')} != {spec['expect_version']['versionName']}")
        if exp_pkg and info.get("pkg") and info["pkg"] not in exp_pkg:
            bad.append(f"包名 {info['pkg']} 不在 {exp_pkg}")
        if info.get("cert") and info["cert"] not in CERTS:
            bad.append("签名证书不在基线列表")
        labels = (spec or {}).get("expect_label") or {}
        is_pro = str(info.get("pkg", "")).endswith(".pro") or "pro" in info.get("file", "")
        want = labels.get("pro") if is_pro else labels.get("public")
        if want and info.get("label") != want:
            bad.append(f"应用名应为 {want}，实为 {info.get('label')}")
        info["bad"] = bad
        out.append(info)
    return out


def step_criteria(spec):
    rows = []
    for c in (spec or {}).get("criteria", []):
        script = os.path.join(ROOT, "verify", c["script"])  # 判据脚本属项目资产
        args = c.get("args") or []
        if not os.path.exists(script):
            rows.append({"label": c.get("label", c["script"]), "rc": 9,
                         "verdict": "MISSING", "summary": "脚本不存在"})
            continue
        rc, txt = sh([sys.executable, script] + args)
        m = re.findall(r"([A-Z0-9_]+)(?:\[[^\]]*\])?=(PASS|FAIL|SKIP[A-Z\-]*|OK)\s*([0-9]+/[0-9]+)?", txt)
        verdict, score = ("?", "")
        if m:
            verdict, score = m[-1][1], m[-1][2]
        else:
            verdict = "PASS" if rc == 0 else "FAIL"
        rows.append({"label": c.get("label", c["script"]), "rc": rc,
                     "verdict": verdict, "score": score,
                     "tail": "\n".join([l for l in txt.strip().splitlines()[-4:]])})
    return rows


def step_cover(instr):
    """单与用例双向对齐：写单时漏写验收点，在这里必须露出来"""
    script = os.path.join(SKILL_SCRIPTS, "smoke_cover_check.py")
    doc = os.path.join(INSTR_DIR, f"{instr}.md")
    if not (os.path.exists(script) and os.path.exists(doc)):
        return {"ok": None, "rc": 9, "text": "（缺单文或脚本，跳过）"}
    rc, txt = sh([sys.executable, script, os.path.relpath(doc, ROOT), "--repo", ROOT])
    return {"ok": rc == 0, "rc": rc, "text": txt}


def step_smoke(instr, receipt):
    script = os.path.join(SKILL_SCRIPTS, "smoke_run.py")
    if not os.path.exists(script):
        return {"state": "TOOL-MISSING", "rc": 9, "text": ""}
    cmd = [sys.executable, script, "--instr", instr, "--repo", ROOT]
    if receipt:
        cmd += ["--receipt", receipt]
    rc, txt = sh(cmd)
    if not receipt:
        return {"state": "NO-RECEIPT", "rc": rc, "text": txt}
    last = [l for l in txt.splitlines() if l.startswith("SMOKE_RESULT=")]
    state = last[-1].split("=", 1)[1].split(" ")[0] if last else "UNKNOWN"
    return {"state": state, "rc": rc, "text": txt}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("instr")
    ap.add_argument("--repo", help="项目根（默认从 cwd 向上找 verify/pack.config.json）")
    ap.add_argument("--dlv")
    ap.add_argument("--receipt")
    ap.add_argument("--no-identity", action="store_true")
    a = ap.parse_args()

    instr = a.instr
    spec_path, spec = load_spec(instr)
    if spec is None:
        spec = {"expect_version": {"versionCode": 0, "versionName": ""}, "cases": [], "criteria": []}
        spec["_missing"] = True

    dlv = a.dlv or locate_dlv(instr)
    dlv_text, fm = "", {}
    if dlv and os.path.exists(dlv):
        dlv_text = open(dlv, encoding="utf-8").read()
        fm, _ = frontmatter(dlv_text)

    repo = step_repo()
    assets = step_assets(dlv, dlv_text, spec["expect_version"])
    apks = [os.path.join(APK_DIR, x["name"]) for x in assets if x["name"].endswith(".apk")]
    identity = [] if a.no_identity else step_identity(spec, apks)
    crit = step_criteria(spec)
    # 真机回执优先级：作者实测（.author.json） > 施工方自填。施工方无真机时只会全 UNVERIFIED，
    # 不能拿它盖掉作者实测到的红。
    receipt = a.receipt
    if not receipt:
        for name in (f"receipt-{instr}.author.json", f"receipt-{instr}.json"):
            cand = os.path.join(DELIVER_DIR, name)
            if os.path.exists(cand):
                receipt = cand
                break
    if receipt and not os.path.exists(receipt):
        receipt = None
    cover = step_cover(instr)
    smoke = step_smoke(instr, receipt)

    # ---- 分档 ----
    hard, soft, pending = [], [], []

    def _hard(r): hard.append(r)
    def _soft(r): soft.append(r)

    if not dlv:
        _soft("未找到 DLV（PARTIAL 封顶）")
    if spec.get("_missing"):
        _soft("无冒烟用例（PARTIAL 封顶；派单闸本应拦住）")
    if cover["ok"] is False:
        _soft("单与用例未对齐（见 smoke_cover_check 红项：这轮改了哪处没有用例点回来）")
    und = [x["name"] for x in assets if not x["declared"]]
    if und:
        _hard("资产未在 DLV 声明: " + ",".join(und))
    if not assets:
        _hard("实物缺失：apk/mapping 未找到")
    for i in identity:
        for b in i["bad"]:
            _hard(f"包身份 {i['file']}：{b}")
    for c in crit:
        if c["verdict"] in ("FAIL", "MISSING"):
            _hard(f"判据 {c['label']}：{c['verdict']} {c.get('score','')}".strip())
        elif c["rc"] not in (0,) and c["verdict"] != "SKIP-DESIGN":
            _hard(f"判据 {c['label']}：rc={c['rc']} {c['verdict']}")
    if smoke["state"] == "FAIL":
        _hard("冒烟阻断用例未通过")
    if smoke["state"] in ("NO-RECEIPT", "PARTIAL", "UNKNOWN", "TOOL-MISSING") and \
            any(c.get("blocks") for c in spec.get("cases", [])):
        pending.append("真机回执未齐：SKIPPED / UNVERIFIED 不计入通过")

    verdict = "PASS"
    if hard:
        verdict = "FAIL"
    elif soft or pending:
        verdict = "PARTIAL"

    reasons = hard
    # ---- 落盘 ----
    lines = [
        f"# 验包结论单 · {instr}", "",
        "> 机器生成，不含 ACC。ACC 由审计侧人签。", "",
        "## 0 抬头", "",
        "| 项 | 值 |", "|---|---|",
        f"| 分支 / HEAD | {repo['branch']} / {repo['head']}（远端 {repo['remote']}） |",
        f"| DLV | {os.path.relpath(dlv, ROOT) if dlv else '（未找到）'} |",
        f"| DLV commit / 声明 verdict | {fm.get('commit','-')} / {fm.get('verdict','-')} unknown={fm.get('unknown','-')} |",
        f"| 冒烟用例 | {os.path.relpath(spec_path, ROOT) if spec_path else '（缺失）'} |",
        f"| 结论 | **{verdict}** |", "",
        "## 1 资产对账（正向：实物 → DLV 是否声明）", "",
        "| 文件 | 字节 | sha256 | DLV 有声明 |", "|---|---|---|---|",
    ]
    for x in assets:
        lines.append(f"| {x['name']} | {x['size']} | `{x['sha256'][:8]}…{x['sha256'][-6:]}` | {'是' if x['declared'] else '**否**'} |")
    lines += ["", "## 2 包身份", ""]
    if identity:
        lines += ["| 包 | 包名 | vc / vn | label | 证书 | 判定 |", "|---|---|---|---|---|---|"]
        for i in identity:
            lines.append(
                f"| {i['file']} | {i.get('pkg','-')} | {i.get('vc','-')} / {i.get('vn','-')} | "
                f"{i.get('label','-')} | {i.get('cert','(未读)')[:12]}{'…' if i.get('cert') else ''} | "
                f"{'绿' if not i['bad'] else '**红**: ' + '；'.join(i['bad'])} |")
    else:
        lines.append("（跳过）")
    lines += ["", "## 3 判据（审计侧自跑，不抄交付单）", ""]
    if crit:
        lines += ["| 判据 | rc | 结果 | 计数 |", "|---|---|---|---|"]
        for c in crit:
            lines.append(f"| {c['label']} | {c['rc']} | {c['verdict']} | {c.get('score','')} |")
    else:
        lines.append("（无）")
    lines += ["", "## 4 冒烟 / 真机", ""]
    if not spec.get("cases"):
        lines.append("（无用例）")
    else:
        lines.append(f"- 回执：`{os.path.relpath(receipt, ROOT) if receipt else '未回'}` → 状态 **{smoke['state']}**")
        lines.append("")
        sm_rows = [l.strip() for l in smoke["text"].splitlines() if l.startswith("  SM-")]
        if not sm_rows:
            sm_rows = [f"{c['id']} UNVERIFIED {c['name']}" + ("【阻断】" if c.get("blocks") else "")
                       for c in spec["cases"]]
        if sm_rows:
            lines += ["| 用例 | 状态 | 名称 |", "|---|---|---|"]
            for l in sm_rows:
                parts = l.split(None, 2)
                if len(parts) == 3:
                    lines.append(f"| {parts[0]} | {parts[1]} | {parts[2]} |")
        probs = [l.strip()[1:].strip() for l in smoke["text"].splitlines() if l.startswith("  !")]
        if probs:
            lines += ["", "问题："] + [f"- {p}" for p in probs]
    lines += ["", "## 5 证据完整性", ""]
    n_cases = len(spec.get("cases", []))
    n_pass = len([l for l in smoke["text"].splitlines() if l.startswith("  SM-") and l.split()[1] == "PASS"])
    lines.append(f"```\n判据 {len([c for c in crit])} 套 · 资产 {len(assets)} 件（未声明 {len(und)}） · "
                 f"包身份 {len(identity)} 包 · 冒烟用例 {n_cases} 条（回执 {n_pass} 条 PASS）\n"
                 f"冒烟状态 {smoke['state']} · 未验项 {max(0, n_cases - n_pass)}\n```")
    lines += ["", "## 6 结论与派生", "", f"**{verdict}**"]
    if reasons:
        lines += [""] + [f"- 硬项：{r}" for r in reasons]
    if soft:
        lines += [f"- 封顶项：{r}" for r in soft]
    if pending:
        lines += [f"- 待补：{b}" for b in pending]
    lines += ["", "---", f"生成时间：{__import__('datetime').datetime.now().isoformat(timespec='seconds')}", ""]

    outdir = OUT_DIR
    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, f"{instr}.VERIFY.md")
    open(out, "w", encoding="utf-8").write("\n".join(lines))

    print(f"VERIFY_PACK={instr}")
    print(f"  assets: {len(assets)} 件, 未声明 {len(und)}")
    print(f"  identity: {len(identity)} 包, 红 {sum(1 for i in identity if i['bad'])}")
    print(f"  criteria: {len(crit)} 套, 红 {sum(1 for c in crit if c['verdict'] in ('FAIL','MISSING'))}")
    print(f"  smoke: {smoke['state']}")
    print(f"  VERDICT={verdict}")
    print(f"  OUT={os.path.relpath(out, ROOT)}")
    return 0 if verdict == "PASS" else (1 if verdict == "PARTIAL" else 2)


if __name__ == "__main__":
    sys.exit(main())
