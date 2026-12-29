#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从全文生成指针页（v1.68 起，挂 D-26 附 / D-45 体系外，不新增规则条号）

背景（2026-12-20）：
  v1.52 定的双模是「作者侧私有仓放全文、公开仓放指针页」，但指针页一直是手写，
  v1.60 之后再没生成过。结果：v1.66 / v1.67 发布时全文已更新，指针页仍停在
  v1.60、只列到「十五」章；三家施工方拉的副本永远对不上真源，巡查恒红。
  `rules_publish.sh` 里也完全没有 pointer 逻辑。

本脚本把指针页生成变成一条命令：
  · 头：rules_version + 最近 N 条 rules_version_note + 固定的指针说明块
  · 目录：全文所有 `## ` / `### ` 标题行，逐条列出（不含任何判据正文）
  · 尾：与全文的锁定关系说明

用法：
  python3 protocol/bin/mk_pointer.py --from <全文.md> --out <产物.md> [--mode pointer|full|digest]
  python3 protocol/bin/mk_pointer.py --from <全文.md> --print [--mode ...]  # 只打不写
  python3 protocol/bin/mk_pointer.py --from <全文.md> --check <产物.md> [--mode ...]  # 按形态校验是否同步

T3-A（原样迁自 hub，扩三形态）：
  pointer（默认）：版本头 + 标题清单 + 锁定说明，无判据正文，与 hub 版逐字节相同
  full           ：指纹头 + 完整正文；full_sha256/sha1/bytes 仅对正文算（不含头）
  digest         ：版本头 + 标题清单 + 最近 NOTE_KEEP 条变更历全文（不截断）
  三形态均不含生成时间戳，保证同输入幂等。
"""
import argparse
import hashlib
import re
import sys

NOTE_KEEP = 6          # 头里保留最近几条 rules_version_note
NOTE_CLIP = 160        # 每条 note 截到多少字（指针页只给摘要，全文在私有仓）
HEADER = """# 规则正文（指针页）

**正文不在这里。** 这是指针页：只列条号与标题，不含任何判据文字。

```
指  针   protocol/RULES.ref.json（semver / full_sha1 / full_sha256 / pointer_sha256）
正  文   tvbox342078879/520pro 的 protocol/DELIVERY-RULES.md（git 真源，全文只此一份）
下  发   git 真源（v1.68 · FT-20261224-03：keysrv 的 manifest/action=rules 已降历史只读，不再分发规则）
拉取     bash protocol/bin/pull_rules.sh <repo>
校验     本页 sha256 必须等于 RULES.ref.json 的 pointer_sha256，不等判 STALE_RULES
校验补充（v1.54）：无 git 仓的自包含包靠 pointer_sha256 / pointer_bytes 验副本时效。

```
"""

FOOTER = """
> 本页与全文的对应关系由 `RULES.ref.json` 的 `full_sha1` / `full_sha256` 锁定；改全文必须同时改此处版本头与 RULES.ref.json（用 `sync_ref.py --from-git` 写 full_*），再跑 `mk_pointer.py --check` 确认本页已同步。
"""

FULL_HEADER_TPL = """# 规则正文（全文副本）

> 本副本由 protocol/bin/mk_pointer.py --mode full 从真源生成，**勿手改**。
> 真源：tvbox342078879/520pro / protocol/DELIVERY-RULES.md
> full_sha256: {sha256}
> full_sha1:   {sha1}
> full_bytes:  {nbytes}
> semver:      {ver}

--- 以下为正文 ---
"""

FULL_SEP = "--- 以下为正文 ---\n"


def build(full_text):
    lines = full_text.splitlines()
    ver = ""
    notes = []
    for ln in lines:
        if ln.startswith("rules_version:") and not ver:
            ver = ln.split(":", 1)[1].strip()
        elif ln.startswith("rules_version_note:"):
            notes.append(ln)
    notes = notes[:NOTE_KEEP]                       # 最近的在前（全文按新→旧排列）
    # 指针页只给摘要：note 正文截断，避免把全文的篇幅搬进指针页
    clipped = []
    for ln in notes:
        if len(ln) > NOTE_CLIP:
            ln = ln[:NOTE_CLIP].rstrip() + "…（摘要截断，全文见私有仓）"
        clipped.append(ln)
    notes = clipped

    heads = [ln.rstrip() for ln in lines
             if re.match(r"^#{2,3} ", ln) and not ln.startswith("### 附")]
    # 二级/三级标题即条号目录；### 附 类附录标题不收
    n_line = len(lines)
    # 条号统计口径与 rules_audit 一致：D-NN 且不是 D-NN.N 子条
    n_rule = len(set(re.findall(r"D-\d{2}(?!\.\d)", full_text)))

    out = []
    out.append("rules_version: %s" % (ver or "?"))
    out.extend(notes)
    out.append("")
    out.append(HEADER)
    out.append("条号目录（全文 %d 行 / %d 条 D-NN，本页仅存标题）：" % (n_line, n_rule))
    out.append("")
    out.extend(heads)
    out.append(FOOTER)
    return "\n".join(out) + "\n"


def _version(full_text):
    for ln in full_text.splitlines():
        if ln.startswith("rules_version:"):
            return ln.split(":", 1)[1].strip()
    return "?"


def build_full(full_text):
    """指纹头 + 完整正文；指纹仅对正文部分算，iAn 侧去头后须等于 RULES.ref.json full_*。"""
    b = full_text.encode("utf-8")
    hdr = FULL_HEADER_TPL.format(
        sha256=hashlib.sha256(b).hexdigest(),
        sha1=hashlib.sha1(b).hexdigest(),
        nbytes=len(b),
        ver=_version(full_text) or "?",
    )
    assert hdr.endswith(FULL_SEP)
    return hdr + full_text


def build_digest(full_text):
    """版本头 + 标题清单 + 最近 NOTE_KEEP 条变更历全文（不截断）。"""
    lines = full_text.splitlines()
    ver = _version(full_text)
    notes = [ln for ln in lines if ln.startswith("rules_version_note:")][:NOTE_KEEP]
    heads = [ln.rstrip() for ln in lines
             if re.match(r"^#{2,3} ", ln) and not ln.startswith("### 附")]
    n_line = len(lines)
    n_rule = len(set(re.findall(r"D-\d{2}(?!\.\d)", full_text)))
    out = ["rules_version: %s" % (ver or "?")]
    out.extend(notes)                       # 变更历全文不截断
    out.append("")
    out.append(HEADER)
    out.append("条号目录（全文 %d 行 / %d 条 D-NN，本页仅存标题与变更历全文）：" % (n_line, n_rule))
    out.append("")
    out.extend(heads)
    out.append(FOOTER)
    return "\n".join(out) + "\n"


BUILDERS = {
    "pointer": build,
    "full": build_full,
    "digest": build_digest,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="src", required=True)
    ap.add_argument("--mode", choices=sorted(BUILDERS), default="pointer",
                    help="产物形态（默认 pointer，向后兼容）")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--out")
    g.add_argument("--print", dest="do_print", action="store_true")
    g.add_argument("--check")
    a = ap.parse_args()

    full = open(a.src, encoding="utf-8").read()
    ptr = BUILDERS[a.mode](full)

    if a.do_print:
        sys.stdout.write(ptr)
        return 0
    if a.check:
        cur = open(a.check, encoding="utf-8").read()
        if cur == ptr:
            print("[POINTER] 一致：%s（mode=%s）" % (a.check, a.mode))
            return 0
        cur_b = len(cur.encode())
        ptr_b = len(ptr.encode())
        print("[POINTER] 不一致：当前 %dB / 应为 %dB（差 %+d，mode=%s）"
              % (cur_b, ptr_b, ptr_b - cur_b, a.mode))
        return 5
    open(a.out, "w", encoding="utf-8").write(ptr)
    b = ptr.encode()
    print("[POINTER] 已写 %s mode=%s bytes=%d sha256=%s"
          % (a.out, a.mode, len(b), hashlib.sha256(b).hexdigest()[:16]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
