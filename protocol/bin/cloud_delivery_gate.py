#!/usr/bin/env python3
"""D-34 附云侧落库判据（FT-520-20261227-DELIVERY-CONSOLIDATION 附件）。

用法：
  cloud_delivery_gate.py <交付单.md>                 文本口径校验
  cloud_delivery_gate.py --selftest                  16 例文本正反自证
  cloud_delivery_gate.py --verify-cloud <交付单.md>  文本 + 真查资料库节点/父级/sha256
  cloud_delivery_gate.py --verify-cloud --json '<单条JSON>'
  cloud_delivery_gate.py --verify-cloud-selftest     真查四条正反自证（需凭据）

载体：交付单内单个 ```cloud JSON 块。
rc: 0=全绿 / 1=有红 / 2=输入不足或探针不可用。
"""
import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.request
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
SPACE_ID = "dPQlQDHy2BUBWH2Zecy8Kd"
LIB_API = Path.home() / ".codebuddy/skills/library/space_api.py"
PATH_RE = re.compile(r"^我的资料/(?P<folder>01-知源App-iAn|02-知源App-AppV2|03-520Pro|04-交付中枢-审计|05-规则与纪律)/(?:(?P<cat>0[1-4]-[^/]+)/)?(?P<fname>[^/]+)$")
DEAD_ID = "7VFU0secUZrWXqsCtjUgqc"
VAGUE = ("已上传", "已落库", "已归档", "已推送")
DOC_EXT = (".md", ".doc", ".docx", ".pdf", ".html", ".txt")
REQUIRED = ("project", "owner", "filename", "sha256", "size", "node_id", "parent_id")
# 真查自证正例（doc 类真实节点，cloud_sha256=导出正文实测 sha256；由 --verify-cloud-selftest 使用）
POSITIVE = {
    "project": "520", "owner": "520",
    "cloud_path": "我的资料/03-520Pro/RPT-520-20261213-PG-LOCK.md",
    "filename": "RPT-520-20261213-PG-LOCK.md",
    "sha256": "bdcbe146fb37850e93b00cd4f79065b34475621583d7e2afd6291636ef2f67a6",
    "cloud_sha256": "bdcbe146fb37850e93b00cd4f79065b34475621583d7e2afd6291636ef2f67a6",
    "repo_sha256": "f1d2d1a6589b5793d976f56cc98dea0fd19ced7a33fc805b5868d565a60d603f",
    "normalized_sha256": "fb2a06d4cb90a1e8e2be42bde529ec71e0ffbd9a89c84bf42a7658c6306d6e50",
    "match_mode": "NORMALIZED_MATCH", "size": 5628,
    "node_id": "foJpNRYVQdY4f3H5n8lYX0", "parent_id": "GMeFNeBTxuo3yXwzhrnnCj",
}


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


def _api(name, **kw):
    """只读调用资料库 API；不回显任何签名 URL/凭据。"""
    if not LIB_API.is_file():
        return None
    cmd = [sys.executable, str(LIB_API), name]
    for k, v in kw.items():
        cmd += ["--%s=%s" % (k, v)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except Exception:
        return None
    for ln in (r.stdout or "").splitlines():
        if ln.strip().startswith("{"):
            try:
                return json.loads(ln.strip())
            except Exception:
                continue
    return None


def verify_cloud(obj):
    """文本口径 + 真查资料库：节点是否存在、父级/空间/标题/size、导出内容实际 sha256。"""
    errs = check(obj)
    obs = {}
    if errs:
        return errs, obs
    if not LIB_API.is_file():
        return ["CLOUD_PROBE_UNAVAILABLE"], obs
    d = _api("space.workspace.node-info", nodeId=obj["node_id"])
    node = ((d or {}).get("data") or {}).get("node")
    if not node:
        errs.append("NO_CLOUD_PROOF")
        return sorted(set(errs)), obs
    obs["node_title"] = node.get("title")
    obs["node_parent"] = node.get("parentId")
    obs["node_size"] = node.get("size")
    if node.get("parentId") != obj["parent_id"]:
        errs.append("PARENT_MISMATCH")
    if node.get("spaceId") != SPACE_ID:
        errs.append("WRONG_SPACE")
    if node.get("kind") == "folder":
        errs.append("NOT_A_FILE")
    if obj["filename"] not in (node.get("title"), node.get("name")):
        errs.append("TITLE_MISMATCH")
    pd = _api("space.workspace.node-info", nodeId=obj["parent_id"])
    ptitle = (((pd or {}).get("data") or {}).get("node") or {}).get("title")
    obs["parent_title"] = ptitle
    m = PATH_RE.match(str(obj.get("cloud_path") or ""))
    cat = m.group("cat") if m else None
    want_cat = cat or (RULE_FOLDER[0] if obj.get("project") == "rule"
                       else (PROJECT_FOLDER.get(obj.get("project")) or (None, None))[0])
    if ptitle != want_cat:
        errs.append("WRONG_CLOUD_PATH")
    if obj.get("size") and node.get("size") and str(obj["size"]) != str(node["size"]):
        errs.append("SIZE_MISMATCH")
    # 实测：export-node 的 kind 仅许 doc/database/web/collaboffice；drive 类不支持导出内容
    if node.get("kind") != "doc":
        errs.append("CONTENT_PROBE_UNAVAILABLE")
        return sorted(set(errs)), obs
    t = ((_api("space.manage.export-node", nodeId=obj["node_id"], kind="doc") or {}).get("data") or {}).get("taskId")
    if not t:
        errs.append("CLOUD_PROBE_UNAVAILABLE")
        return sorted(set(errs)), obs
    prog = {}
    for _ in range(10):
        prog = ((_api("space.manage.query-export-progress", taskId=t) or {}).get("data") or {})
        if prog.get("status") == "done":
            break
        time.sleep(0.2)
    url = prog.get("cosUrl")
    if not url:
        errs.append("CLOUD_PROBE_UNAVAILABLE")
        return sorted(set(errs)), obs
    try:
        raw = urllib.request.urlopen(url, timeout=30).read()
    except Exception:
        errs.append("CLOUD_PROBE_UNAVAILABLE")
        return sorted(set(errs)), obs
    actual = hashlib.sha256(raw).hexdigest()
    obs["actual_sha256"] = actual
    obs["actual_bytes"] = len(raw)
    # doc 通道会把 Markdown 转义/插标题，逐字节必变；故 doc 类比对申报 cloud_sha256（导出实测值）
    if obj.get("match_mode") == "NORMALIZED_MATCH":
        if obj.get("cloud_sha256") and obj["cloud_sha256"] != actual:
            errs.append("FAKE_PROOF")
    elif obj.get("sha256") and obj["sha256"] != actual:
        errs.append("FAKE_PROOF")
    return sorted(set(errs)), obs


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


def verify_cloud_selftest():
    if not POSITIVE:
        print("BLOCK 未配置真查正例 POSITIVE（需真实上传一件 file 类证据）")
        return 2
    good = dict(POSITIVE)
    cases = [
        ("反例1 抄别处真node_id填错夹", dict(good, cloud_path="我的资料/03-520Pro/01-交付单/EVIDENCE.json", parent_id=CATEGORY_FOLDER["01-交付单"]), ["PARENT_MISMATCH", "WRONG_PARENT_ID"]),
        ("反例2 sha256编造", dict(good, sha256="0" * 64), ["FAKE_PROOF"]),
        ("反例3 只有路径无节点", dict(good, node_id="FAKE_NODE_DOES_NOT_EXIST"), ["NO_CLOUD_PROOF"]),
        ("正例4 真实上传且sha256一致", good, []),
    ]
    ok = 0
    for name, obj, want in cases:
        errs, obs = verify_cloud(obj)
        tag = " ".join(errs) if errs else "PASS"
        match = (errs == want)
        ok += 1 if match else 0
        print("%s | %s | want=%s got=%s | obs=%s" % (
            "GREEN" if match else "FAIL", name, ",".join(want) or "PASS", tag,
            json.dumps(obs, ensure_ascii=False)))
    print("CLOUD_VERIFY_RESULT %d/%d GREEN" % (ok, len(cases)))
    return 0 if ok == len(cases) else 1


def main():
    args = sys.argv[1:]
    if args == ["--selftest"]:
        return selftest()
    if args == ["--verify-cloud-selftest"]:
        return verify_cloud_selftest()
    verify = False
    as_json = False
    if "--verify-cloud" in args:
        verify = True
        args.remove("--verify-cloud")
    raw = ""
    if "--json" in args:
        as_json = True
        idx = args.index("--json")
        if idx + 1 >= len(args):
            return 2
        raw = args[idx + 1]
        args = args[:idx] + args[idx + 2:]
    if (len(args) != 1) and not as_json:
        print("用法: cloud_delivery_gate.py [--verify-cloud] (<交付单.md> | --json '<单条JSON>') | --selftest | --verify-cloud-selftest", file=sys.stderr)
        return 2
    if as_json:
        try:
            obj = json.loads(raw)
        except Exception:
            print("BLOCK BAD_CLOUD_JSON", file=sys.stderr)
            return 2
        errs = []
    else:
        p = Path(args[0])
        if not p.is_file():
            print("BLOCK 文件不存在：%s" % p, file=sys.stderr)
            return 2
        obj, errs = extract(p.read_text(encoding="utf-8"))
    if verify:
        if not errs:
            errs, obs = verify_cloud(obj)
        else:
            obs = {}
        if errs:
            print("BLOCK " + " ".join(errs) + (" | OBS " + json.dumps(obs, ensure_ascii=False) if obs else ""))
            return 1
        print("PASS CLOUD_VERIFIED " + json.dumps(obs, ensure_ascii=False))
        return 0
    if not errs:
        errs = check(obj)
    if errs:
        print("BLOCK " + " ".join(errs))
        return 1
    print("PASS 云侧落库五证与归属口径全绿（文本校验，未核实物）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
