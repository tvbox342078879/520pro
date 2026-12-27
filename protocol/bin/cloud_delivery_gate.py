#!/usr/bin/env python3
"""D-34 附云侧落库判据（FT-520-20261227-DELIVERY-CONSOLIDATION 附件）。

用法：cloud_delivery_gate.py <交付单.md> | --selftest
载体：交付单内单个 ```cloud JSON 块（与 conclusion_gate.py 的三载体择一风格一致）。
rc: 0=全绿 / 1=有红 / 2=输入不足。
"""
import json
import re
import sys
from pathlib import Path

PROJECT_FOLDER = {
    "520": ("03-520Pro", "GMeFNeBTxuo3yXwzhrnnCj"),
    "iAn": ("01-知源App-iAn", "SBGVKPwjb0KY0kVFJFzJcN"),
    "AppV2": ("02-知源App-AppV2", "UZ0XzA2OX0guOKo4HCE7Y7"),
    "V2": ("02-知源App-AppV2", "UZ0XzA2OX0guOKo4HCE7Y7"),
    "audit": ("04-交付中枢-审计", "iJnVEZOudNni4OJuZY0KPU"),
}
CATEGORY_FOLDER = {
    "01-交付单": "PCUm8Qz3jH99uXxqcn8GvP",
    "02-日志": "Tup539pz9hL2pSZPOzD1K1",
    "03-报告": "g3EW1TiMXSSHlZHB10fqtU",
    "04-大件": "r3ZnhkkkhUCPOOP7TxsJJF",
}
RULE_FOLDER = ("05-规则与纪律", "4k9EyOmcwEv5vZRm0m5P1r")
PATH_RE = re.compile(r"^我的资料/(?P<folder>01-知源App-iAn|02-知源App-AppV2|03-520Pro|04-交付中枢-审计|05-规则与纪律)/(?:(?P<cat>0[1-4]-[^/]+)/)?(?P<fname>[^/]+)$")
DEAD_ID = "7VFU0secUZrWXqsCtjUgqc"
VAGUE = ("已上传", "已落库", "已归档", "已推送")
DOC_EXT = (".md", ".doc", ".docx", ".pdf", ".html", ".txt")
REQUIRED = ("project", "owner", "filename", "sha256", "size", "node_id", "parent_id")


def extract(raw):
    blocks = re.findall(r"(?s)```cloud\s*\n(.*?)\n```", raw)
    if len(blocks) > 1:
        return None, ["AMBIGUOUS_CARRIER"]
    if not blocks:
        return None, ["NO_CLOUD_PROOF"]
    try:
        obj = json.loads(blocks[0])
    except Exception:
        return None, ["BAD_CLOUD_JSON"]
    return obj if isinstance(obj, dict) else None, []


def check(obj):
    errs = []
    if not isinstance(obj, dict):
        return ["NO_CLOUD_PROOF"]
    for k in REQUIRED:
        if not obj.get(k):
            errs.append("NO_CLOUD_PROOF")
            break
    path = str(obj.get("cloud_path") or "")
    vague_only = not path or (any(v in path for v in VAGUE) and "/" not in path and "我的资料" not in path)
    if vague_only:
        errs.append("CLOUD_PATH_NOT_REPORTED")
    if DEAD_ID in json.dumps(obj, ensure_ascii=False):
        errs.append("DEAD_CLOUD_ID")
    if "未归类" in path or "产物归档" in path:
        errs.append("DEFAULT_UNCLASSIFIED")
    m = None if vague_only else PATH_RE.match(path)
    if not vague_only and not m:
        errs.append("WRONG_CLOUD_PATH")
    if m:
        folder, cat, fname = m.group("folder"), m.group("cat"), m.group("fname")
        proj = obj.get("project")
        if proj == "rule":
            if folder != RULE_FOLDER[0] or cat:
                errs.append("WRONG_CLOUD_PATH")
        else:
            want = PROJECT_FOLDER.get(proj)
            if not want or folder != want[0]:
                errs.append("WRONG_OWNER")
            if cat and cat not in CATEGORY_FOLDER:
                errs.append("WRONG_CLOUD_PATH")
            if proj == "audit":
                if obj.get("owner") == "audit":
                    errs.append("AUDIT_SELF_PUBLISH")
                if not obj.get("delegate_from"):
                    errs.append("DELEGATE_PROOF_MISSING")
            elif proj in PROJECT_FOLDER and obj.get("owner") == "audit":
                errs.append("AUDIT_SELF_PUBLISH")
            expect_parent = CATEGORY_FOLDER.get(cat, (want or (None, None))[1])
            if obj.get("parent_id") and expect_parent and obj["parent_id"] != expect_parent:
                errs.append("WRONG_PARENT_ID")
    fname = str(obj.get("filename") or "")
    if fname.lower().endswith(DOC_EXT):
        if obj.get("match_mode") != "NORMALIZED_MATCH" or not all(
            obj.get(k) for k in ("repo_sha256", "cloud_sha256", "normalized_sha256")
        ):
            errs.append("FAKE_PROOF")
    return sorted(set(errs))


def selftest():
    base = {
        "project": "520", "owner": "520", "cloud_path": "我的资料/03-520Pro/01-交付单/DLV-520.md",
        "filename": "DLV-520.md", "sha256": "a" * 64, "size": 123,
        "node_id": "n1", "parent_id": CATEGORY_FOLDER["01-交付单"],
        "match_mode": "NORMALIZED_MATCH", "repo_sha256": "a" * 64,
        "cloud_sha256": "b" * 64, "normalized_sha256": "a" * 64,
    }
    cases = [
        ("正例 520 自落", dict(base), []),
        ("正例 iAn 自落", dict(base, project="iAn", owner="iAn", cloud_path="我的资料/01-知源App-iAn/01-交付单/DLV-iAn.md", filename="DLV-iAn.md", parent_id=CATEGORY_FOLDER["01-交付单"]), []),
        ("正例 V2 自落", dict(base, project="V2", owner="V2", cloud_path="我的资料/02-知源App-AppV2/03-报告/plan.md", filename="plan.md", parent_id=CATEGORY_FOLDER["03-报告"]), []),
        ("正例 审计单接单方代落", dict(base, project="audit", owner="520", delegate_from="NOTICE-520-20261227-X", cloud_path="我的资料/04-交付中枢-审计/01-交付单/NOTICE.md", filename="NOTICE.md", parent_id=CATEGORY_FOLDER["01-交付单"]), []),
        ("正例 规则进 05", dict(base, project="rule", owner="520", cloud_path="我的资料/05-规则与纪律/交付格式纪律.md", filename="交付格式纪律.md", parent_id=RULE_FOLDER[1]), []),
        ("正例 二进制逐字节", dict(base, filename="bundle.zip", cloud_path="我的资料/03-520Pro/04-大件/bundle.zip", parent_id=CATEGORY_FOLDER["04-大件"]), []),
        ("反例 缺 node_id", {k: v for k, v in base.items() if k != "node_id"}, ["NO_CLOUD_PROOF"]),
        ("反例 空路径", dict(base, cloud_path=""), ["CLOUD_PATH_NOT_REPORTED"]),
        ("反例 只写已落库", dict(base, cloud_path="已落库"), ["CLOUD_PATH_NOT_REPORTED"]),
        ("反例 死 ID", dict(base, cloud_path="我的资料/i安/APK/DLV-520.md", parent_id=DEAD_ID), ["DEAD_CLOUD_ID", "WRONG_CLOUD_PATH"]),
        ("反例 未归类", dict(base, cloud_path="我的资料/📦 产物归档/未归类/DLV-520.md"), ["DEFAULT_UNCLASSIFIED", "WRONG_CLOUD_PATH"]),
        ("反例 520 单落 iAn 夹", dict(base, cloud_path="我的资料/01-知源App-iAn/01-交付单/DLV-520.md"), ["WRONG_OWNER"]),
        ("反例 审计单缺代落凭据", dict(base, project="audit", owner="520", cloud_path="我的资料/04-交付中枢-审计/01-交付单/NOTICE.md"), ["DELEGATE_PROOF_MISSING"]),
        ("反例 审计侧自落", dict(base, project="audit", owner="audit", delegate_from="X", cloud_path="我的资料/04-交付中枢-审计/01-交付单/NOTICE.md"), ["AUDIT_SELF_PUBLISH"]),
        ("反例 parent_id 错", dict(base, parent_id="WRONG"), ["WRONG_PARENT_ID"]),
        ("反例 doc 冒充逐字节", {k: v for k, v in base.items() if k != "normalized_sha256"}, ["FAKE_PROOF"]),
    ]
    ok = 0
    for name, obj, want in cases:
        got = check(obj)
        if got == want:
            ok += 1
        else:
            print("FAIL %s want=%s got=%s" % (name, want, got))
    print("RESULT %d/%d GREEN" % (ok, len(cases)))
    return 0 if ok == len(cases) else 1


def main():
    if len(sys.argv) == 2 and sys.argv[1] == "--selftest":
        return selftest()
    if len(sys.argv) != 2:
        print("用法: cloud_delivery_gate.py <交付单.md> | --selftest", file=sys.stderr)
        return 2
    p = Path(sys.argv[1])
    if not p.is_file():
        print("BLOCK 文件不存在：%s" % p, file=sys.stderr)
        return 2
    obj, errs = extract(p.read_text(encoding="utf-8"))
    if not errs:
        errs = check(obj)
    if errs:
        print("BLOCK " + " ".join(errs))
        return 1
    print("PASS 云侧落库五证与归属口径全绿")
    return 0


if __name__ == "__main__":
    sys.exit(main())
