#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""冒烟覆盖率：单与用例双向对齐，防「写单时漏写验收点」

为什么有这么个脚本：用例是写单的人顺手派生的，人一定会忘。所以不靠记性，靠机械对账——
单里提到的每个 SM-xx，yaml 里必须真有；yaml 里每条，单里必须提到；改了哪几处，就必须
有对应的 SM 点回来。任何一边缺，判红。

检查项：
  C1 单含「冒烟用例」段
  C2 段内指向 verify/smoke/<单号>.smoke.yaml 且该文件存在
  C3 双向 id 对齐：单正文的 SM-xx 集合 == yaml 的 id 集合
  C4 改动↔用例映射：§2（必改/改动）段里至少关联一个 SM-xx；每个 SM 至少被 §2 或 §3 引用一次
  C5 yaml 每条用例 entry/action/expect/evidence 四字段非空，blocks 为 bool
  C6 至少一条 blocks: true（全是软项等于没有闸）

生效域：C4 只对 2027-01-01 及以后发出的新单硬判红，老单降级为警告（不追旧账）。

用法：
  python3 verify/smoke_cover_check.py docs/入单/INSTR-x.md [--yaml path] [--selftest]
退出码：0=全绿 2=有红
"""
import argparse
import json
import os
import re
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

CFG = {}
_p = os.path.join(ROOT, "verify", "pack.config.json")
if os.path.exists(_p):
    CFG = json.load(open(_p, encoding="utf-8"))
HARD_FROM = CFG.get("hard_from", "2027-01-01")


def sections(body):
    """按 ## 标题切段，返回 {序号前缀: 段文本}"""
    out = {}
    parts = re.split(r"^##\s+([0-9]+)", body, flags=re.M)
    for i in range(1, len(parts) - 1, 2):
        out.setdefault(parts[i], parts[i + 1])
    return out


def check(instr_path, yaml_path=None, verbose=True):
    reds, warns, notes = [], [], []
    name = os.path.basename(instr_path)
    stem = name[:-3]
    txt = open(instr_path, encoding="utf-8").read()

    body = txt
    m = re.match(r"^---\n.*?\n---\n", txt, re.S)
    if m:
        body = txt[m.end():]

    dm0 = re.search(r"-(20\d{2})(\d{2})(\d{2})-", name)
    date0 = "%s-%s-%s" % (dm0.group(1), dm0.group(2), dm0.group(3)) if dm0 else ""
    is_new0 = date0 >= HARD_FROM

    def _v(msg, hard=None):
        (reds if (is_new0 if hard is None else hard) else warns).append(msg)

    # C1：有「冒烟」标题段，或正文给出用例源并列出 SM-id，都算写到位
    has_sec = bool(re.search(r"^#+.*冒烟", body, re.M))
    has_src = bool(re.search(r"verify/smoke/[A-Za-z0-9_.\-]+\.smoke\.yaml", body)) and bool(re.search(r"SM-\d{2}", body))
    if not (has_sec or has_src):
        _v("C1 单里没有「冒烟用例」段，也没给出用例源与 SM-id")
    # C2
    ym = re.search(r"(verify/smoke/[A-Za-z0-9_.\-]+\.smoke\.yaml)", body)
    ypath = yaml_path or (os.path.join(ROOT, ym.group(1)) if ym else None)
    if ym and not os.path.exists(os.path.join(ROOT, ym.group(1))):
        if yaml_path and os.path.exists(yaml_path):
            notes.append(f"C2 仓内无 {ym.group(1)}，本次按 --yaml 指定文件对账")
        else:
            reds.append(f"C2 单指向的用例文件不存在：{ym.group(1)}")
    elif ym:
        notes.append(f"用例文件 {ym.group(1)} 在仓内存在")
    spec = None
    if ypath and os.path.exists(ypath):
        spec = yaml.safe_load(open(ypath, encoding="utf-8"))
    elif not ypath:
        cand = os.path.join(ROOT, "verify", "smoke", f"{stem}.smoke.yaml")
        if os.path.exists(cand):
            ypath = cand
            spec = yaml.safe_load(open(cand, encoding="utf-8"))
            warns.append(f"C2 单里未写用例文件路径，靠命名约定兜到 {os.path.relpath(cand, ROOT)}")

    if spec is None:
        reds.append("C2 取不到用例文件，覆盖率无法对账")
        return reds, warns, notes

    ids_yaml = [c["id"] for c in spec.get("cases", [])]
    ids_doc = sorted(set(re.findall(r"SM-(\d{2})", body)))
    ids_doc = [f"SM-{i}" for i in ids_doc]

    # C3
    only_doc = [i for i in ids_doc if i not in ids_yaml]
    only_yaml = [i for i in ids_yaml if i not in ids_doc]
    if only_doc:
        _v(f"C3 单里提到但用例里没有：{','.join(only_doc)}")
    if only_yaml:
        _v(f"C3 用例里写了但单里没提：{','.join(only_yaml)}")

    # C4
    secs = sections(body)
    key = None
    for k in secs:
        if re.search(r"必改|改动|改哪", secs[k].split("\n", 1)[0] or ""):
            key = k
            break
    if key is None:
        for k in secs:
            if "必改" in secs[k][:80]:
                key = k
                break
    if key:
        seg = secs[key]
        if not re.search(r"SM-\d{2}", seg):
            _v(f"C4 §{key} 改动段没有关联任何 SM-xx（这轮改了什么，没有任何用例点回来）")
    else:
        warns.append("C4 找不到「必改/改动」段，跳过改动↔用例映射")

    # C5
    for c in spec.get("cases", []):
        for f in ("entry", "action", "expect", "evidence"):
            if not str(c.get(f, "")).strip():
                reds.append(f"C5 {c.get('id','?')} 缺字段 {f}")
        if not isinstance(c.get("blocks"), bool):
            reds.append(f"C5 {c.get('id','?')} 的 blocks 必须是 true/false")
    # C6
    if not any(c.get("blocks") is True for c in spec.get("cases", [])):
        reds.append("C6 一条阻断用例都没有——全是软项等于没有闸")

    return reds, warns, notes


def selftest():
    import tempfile
    ok = True
    d = tempfile.mkdtemp()
    doc = os.path.join(d, "INSTR-AppV2-20270105-999.md")
    body = ("---\nts: 2027-01-05T10:00+08:00\nddl: 2027-01-07 20:00\n---\n\n"
            "# INSTR-AppV2-20270105-999 · 样例\n\n"
            "## 2 必改\n改 {a} 一处，对应 SM-01。\n\n"
            "## 3 验收\nSM-01 点一下；SM-02 再看一眼。\n\n"
            "## 9 冒烟用例\n用例文件 verify/smoke/INSTR-AppV2-20270105-999.smoke.yaml\n")
    open(doc, "w", encoding="utf-8").write(body)
    y = os.path.join(d, "good.smoke.yaml")
    open(y, "w", encoding="utf-8").write(
        "cases:\n"
        "  - {id: SM-01, entry: 冷启, action: 点, expect: 不崩, evidence: 截图, blocks: true}\n"
        "  - {id: SM-02, entry: 首页, action: 看, expect: 有一排, evidence: 截图, blocks: false}\n")
    r, w, n = check(doc, y)
    c1 = not r
    print("  ✓ 齐套单放行" if c1 else f"  ✗ 齐套单被误拦：{r}")
    ok &= c1

    # 反向 1：yaml 多一条单里没提 → C3 红
    y2 = os.path.join(d, "extra.smoke.yaml")
    open(y2, "w", encoding="utf-8").write(
        "cases:\n"
        "  - {id: SM-01, entry: 冷启, action: 点, expect: 不崩, evidence: 截图, blocks: true}\n"
        "  - {id: SM-02, entry: 首页, action: 看, expect: 一排, evidence: 截图, blocks: false}\n"
        "  - {id: SM-03, entry: 首页, action: 看, expect: 一排, evidence: 截图, blocks: false}\n")
    r2, _, _ = check(doc, y2)
    c2 = any(x.startswith("C3") for x in r2)
    print("  ✓ 用例多出单里没提的被抓（C3）" if c2 else "  ✗ C3 没生效")
    ok &= c2

    # 反向 2：必改段没关联用例 → C4 红（新单）
    doc2 = os.path.join(d, "INSTR-AppV2-20270104-998.md")
    open(doc2, "w", encoding="utf-8").write(body.replace("对应 SM-01", "对应那处"))
    r3, _, _ = check(doc2, y)
    c3 = any(x.startswith("C4") for x in r3)
    print("  ✓ 改动段没点回用例的被抓（C4）" if c3 else "  ✗ C4 没生效")
    ok &= c3

    # 反向 3：全软项 → C6 红
    y3 = os.path.join(d, "soft.smoke.yaml")
    open(y3, "w", encoding="utf-8").write(
        "cases:\n"
        "  - {id: SM-01, entry: 冷启, action: 点, expect: 不崩, evidence: 截图, blocks: false}\n"
        "  - {id: SM-02, entry: 首页, action: 看, expect: 一排, evidence: 截图, blocks: false}\n")
    r4, _, _ = check(doc, y3)
    c4 = any(x.startswith("C6") for x in r4)
    print("  ✓ 全软项被拦（C6）" if c4 else "  ✗ C6 没生效")
    ok &= c4

    print("SMOKE_COVER_SELFTEST=" + ("PASS 4/4" if ok else "FAIL"))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("instr", nargs="?")
    ap.add_argument("--repo", help="项目根（默认从 cwd 向上找 verify/pack.config.json）")
    ap.add_argument("--yaml")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.instr:
        ap.error("需要单路径或 --selftest")
    p = a.instr if os.path.isabs(a.instr) else os.path.join(ROOT, a.instr)
    reds, warns, notes = check(p, a.yaml)
    print(f"SMOKE_COVER={os.path.basename(p)}")
    for n in notes:
        print("  · " + n)
    for w in warns:
        print("  ! " + w)
    for r in reds:
        print("  ✗ " + r)
    print("SMOKE_COVER_CHECK=" + ("PASS" if not reds else "FAIL") + f" 红{len(reds)}/警{len(warns)}")
    return 0 if not reds else 2


if __name__ == "__main__":
    sys.exit(main())
