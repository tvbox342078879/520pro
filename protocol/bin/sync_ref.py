#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""规则真源指纹同步（v1.71 · 挂 D-26 附八④，不新增条号）

问题：`RULES.ref.json` 里的 `full_sha256` / `full_sha1` / `full_bytes` 是"上一次同步时"
正文的指纹。正文一改，这三个值就过期，而 `pull_rules.sh:58` 拿 `full_sha256` 验完整性——
拿过期指纹验真，结果是"拉对了也判错"；更糟的是有人会拿旧指纹当权威，把正文改回旧值。

定死：**正文是唯一真值，`full_*` 只是它的缓存。** 比对的基准永远是"现在这份正文算出来的
sha"，不是 ref 里记的 sha（D-26 附八④）。

用法：
  python3 protocol/bin/sync_ref.py                  # 从正文重算，写回 RULES.ref.json
  python3 protocol/bin/sync_ref.py --check          # 只比对不写：正文实算 vs ref 记录
  python3 protocol/bin/sync_ref.py --check --json   # 机读输出
  python3 protocol/bin/sync_ref.py --hub <dir>      # 指定仓根（给测试用）

退出码：
  0 = 一致（--check）／写入成功（默认）
  3 = REF_DRIFT  正文实算与 ref 记录不一致（仅 --check）
  2 = 缺文件（正文或 ref 不存在）
"""
import hashlib
import json
import os
import pathlib
import sys
import datetime

HUB_DEFAULT = pathlib.Path(__file__).resolve().parents[2]
RULES_REL = "protocol/DELIVERY-RULES.md"
REF_REL = "protocol/RULES.ref.json"


def digests(path):
    """正文的三种指纹。sha256/sha1 按原始字节算，bytes 是字节数。"""
    b = path.read_bytes()
    return {
        "full_sha256": hashlib.sha256(b).hexdigest(),
        "full_sha1": hashlib.sha1(b).hexdigest(),
        "full_bytes": len(b),
    }


def main(argv):
    hub = HUB_DEFAULT
    if "--hub" in argv:
        hub = pathlib.Path(argv[argv.index("--hub") + 1])
    check_only = "--check" in argv
    as_json = "--json" in argv

    rules = hub / RULES_REL
    ref = hub / REF_REL
    if not rules.exists():
        print("SYNC_REF FAIL NO_RULES 缺 %s" % rules, file=sys.stderr)
        return 2
    if not ref.exists():
        print("SYNC_REF FAIL NO_REF 缺 %s" % ref, file=sys.stderr)
        return 2

    actual = digests(rules)
    d = json.load(open(ref, encoding="utf-8"))

    if check_only:
        diff = {}
        for k, v in actual.items():
            recorded = d.get(k)
            if recorded != v:
                diff[k] = {"recorded": recorded, "actual": v}
        if as_json:
            print(json.dumps({"ok": not diff, "drift": diff, "actual": actual},
                             ensure_ascii=False, indent=2))
        elif diff:
            for k, v in diff.items():
                print("SYNC_REF FAIL REF_DRIFT %s 记录=%s 实算=%s（ref 是缓存不是真值，跑 sync_ref.py 重算）"
                      % (k, v["recorded"], v["actual"]))
        else:
            print("SYNC_REF PASS ref 与正文一致 sha256=%s bytes=%d"
                  % (actual["full_sha256"][:12], actual["full_bytes"]))
        return 3 if diff else 0

    # 写入模式：以正文实算为准，覆盖 full_*
    before = {k: d.get(k) for k in actual}
    d.update(actual)
    d["ref_synced_at"] = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    d["ref_synced_from"] = "sync_ref.py（正文实算，非手填）"
    json.dump(d, open(ref, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    changed = [k for k in actual if before[k] != actual[k]]
    if changed:
        print("SYNC_REF WRITE 更新 %s → sha256=%s sha1=%s bytes=%d"
              % (",".join(changed), actual["full_sha256"][:12],
                 actual["full_sha1"][:12], actual["full_bytes"]))
    else:
        print("SYNC_REF WRITE 无变化（ref 已与正文一致）sha256=%s bytes=%d"
              % (actual["full_sha256"][:12], actual["full_bytes"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
