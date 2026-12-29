#!/usr/bin/env python3
# canon_check.py 缺件期的等价判据（第三方可复跑，禁自述等价）。
# 复跑：python3 verify/canon_check_equiv.py      命中=rc0；不命中=rc2
# 判定源：WANT 为固化真源文本（逐字来自知源App审计侧 2026-12-08 批复）；
#        只读 core-8.md 逐字比对，命中数==1 才 PASS。不含任何自述分支。
import hashlib, pathlib, sys

CORE8 = "通用层/rules/core-8.md"
WANT = "**交付动作受控词（2026-12-08 修订，作废原\"必须二选一明确问、分别点头\"）**\n  - 推代码（默认必做，不问人）：commit/push 自己仓 `tvbox342078879/520pro` 的 main + hub `inbox/520`。未推 = 未交付（D-01）。\n  - 发线上（自动，受闸）：`publish.sh` 门2（COS / GH Release / 更新清单）；须 `deliver_gate rc=0` 且 版本·清单·md5 三值一致，不符即 BLOCK，不问人。\n  - 推仓库（自动，受闸）：包/APK/文档 → WorkBuddy「资料库」→「我的资料」→「03-520Pro」夹（交付单进其子夹「01-交付单」）；`parent=GMeFNeBTxuo3yXwzhrnnCj`（03-520Pro）/`PCUm8Qz3jH99uXxqcn8GvP`（01-交付单）、`space=dPQlQDHy2BUBWH2Zecy8Kd`，工具=宿主 `LibraryUpload`；落库前须 `node-info` 实查 title+parent 确为本仓夹（B-06），回执必带 `node_id` + `parent_id`，缺一按未交付。不是百度网盘/bdpan/COS/GitHub；不是各仓 App 内的「云盘」「网盘转存」页；也不是豆包资料库。旧值 `7VFU0secUZrWXqsCtjUgqc` 实指 i安→APK（2026-12-11 实查纠正，作废）。\n  - 「推\"单字仍禁用；判据不是\"人点头\"，是上面三条各自过闸。"

def main():
    p = pathlib.Path(__file__).resolve().parent.parent / CORE8
    if not p.exists():
        print("VERDICT=EQUIV-FAIL 原因:core-8.md 缺失")
        return 2
    s = p.read_text(encoding="utf-8")
    n = s.count(WANT)
    print("逐字自检命中: %d" % n)
    print("WANT_SHA256=%s" % hashlib.sha256(WANT.encode("utf-8")).hexdigest())
    print("FILE_SHA256=%s" % hashlib.sha256(s.encode("utf-8")).hexdigest())
    if n != 1:
        print("VERDICT=EQUIV-FAIL 原因:命中数!=1")
        return 2
    print("VERDICT=EQUIV-PASS")
    return 0

if __name__ == "__main__":
    sys.exit(main())
