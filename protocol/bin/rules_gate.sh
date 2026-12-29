#!/usr/bin/env bash
# 规则副本一致性闸（v1.37 · 挂 D-26 附 / D-17 附三，不新增条号）
# 三处一致才算过：
#   ① 本地 protocol/DELIVERY-RULES.md 的 blob == origin/main 上的 blob（副本时效）
#   ② 规则头 rules_version == VERSION.json 的 semver（版本不手抄两处）
#   ③ VERSION.json 的 rules_blob == 本地 blob（版本真源跟随文件）
#
# 用法：
#   bash protocol/bin/rules_gate.sh --write           # 人改完规则后跑一次，自动写版本真源
#   bash protocol/bin/rules_gate.sh [--check] [hub根] # 校验（默认）
#
# 退出码：0=PASS ｜ 5=FAIL（STALE_REF / STALE_RULES / VERSION_DRIFT / VERSION_STALE / REMOTE_UNREADABLE / POINTER_MISMATCH / REGISTRY_MISMATCH）｜ 2=缺文件
set -u
MODE="${1:---check}"
HUB="${2:-$(cd "$(dirname "$0")/../.." && pwd)}"
RULES="$HUB/protocol/DELIVERY-RULES.md"
VER="$HUB/protocol/VERSION.json"

if [ ! -f "$RULES" ]; then echo "RULES_GATE FAIL NO_RULES 缺 $RULES；本仓是全文仓，正文应随仓分发，缺失说明开工包不完整——重取开工包，不要手抄一份补进来"; exit 2; fi

head_semver=$(sed -n 's/^rules_version:[[:space:]]*//p' "$RULES" | head -1 | tr -d '\r ')
if [ -z "$head_semver" ]; then echo "RULES_GATE FAIL NO_SEMVER 规则头缺 rules_version 字段；正文被改坏了（头行是版本唯一标识），从 git 取回原文，不要手工补一行"; exit 2; fi

# FAMILY-001 修复（2026-12-12）：VERSION 的 note 写明「rules_blob 为文件内容 sha1」，
# 但这里用 git hash-object 算的是 blob hash（sha1("blob <len>\0"+content)），两者不同值，
# 导致 VERSION_STALE 恒亮、而 --write 又会把 VERSION 写坏成 blob hash，与 [RULES] 段（内容 sha1）互殴。
# 统一为内容 sha1，与三家副本比较口径一致。
local_blob=$(sha1sum "$RULES" | cut -d' ' -f1)

if [ "$MODE" = "--write" ]; then
  python3 - "$VER" "$head_semver" "$local_blob" <<'PY'
import json, sys, datetime
ver, sem, blob = sys.argv[1], sys.argv[2], sys.argv[3]
d = {
    "schema": "rules-version/v1",
    "semver": sem,
    "rules_blob": blob,
    "updated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
    "updated_by": "rules_gate.sh --write",
    "note": "版本唯一真源。semver 必须与 DELIVERY-RULES.md 头的 rules_version 相等（闸校验）；rules_blob 为文件内容 sha1，供副本一致性。人手只改一处 semver，本文件由脚本自动写，禁止手改。",
}
json.dump(d, open(ver, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("RULES_GATE WRITE semver=%s blob=%s" % (sem, blob))
# 同步指针：RULES.ref.json 的 semver（keygate 用它做版本一致性）
import os
ref = os.path.join(os.path.dirname(ver), "RULES.ref.json")
if os.path.exists(ref):
    r = json.load(open(ref, encoding="utf-8"))
    if r.get("semver") != sem:
        r["semver"] = sem
        json.dump(r, open(ref, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("RULES_REF SYNC semver=%s" % sem)
PY
  exit 0
fi

if [ ! -f "$VER" ]; then echo "RULES_GATE FAIL NO_VERSION 缺 VERSION.json；跑 bash protocol/bin/rules_gate.sh --write 按正文重建（本仓是全文仓，--write 会按正文重算 rules_blob）"; exit 5; fi

vals=$(python3 -c "
import json
d=json.load(open('$VER'))
print(d.get('semver',''), d.get('rules_blob',''))
")
ver_sem=$(echo "$vals" | cut -d' ' -f1)
ver_blob=$(echo "$vals" | cut -d' ' -f2)

fail=0

if [ "$head_semver" != "$ver_sem" ]; then
  echo "RULES_GATE FAIL VERSION_DRIFT 规则头=$head_semver 但 VERSION.json=$ver_sem（两处手抄不一致）；若正文是对的版本，跑 bash protocol/bin/rules_gate.sh --write 让 VERSION.json 跟随正文头；若正文本身旧，先按 STALE_RULES 处理，不要用 --write 固化"
  fail=1
fi

if [ "$local_blob" != "$ver_blob" ]; then
  echo "RULES_GATE FAIL VERSION_STALE VERSION.json 未跟随规则文件（本地 blob=$local_blob 记录=$ver_blob）；跑 bash protocol/bin/rules_gate.sh --write 让记录跟上正文"
  fail=1
fi

# v1.71（RULECLOSE-A）：STALE_REF —— 本仓 ref 四字段 vs 对本仓正文字节重算（纯本地自比，不 fetch）
# 放在 STALE_RULES 之前：断网时也能先判出「我的 ref 自己就不对」，且不与远端通道故障混报。
# 指针页豁免：hub 是指针页仓（正文 5037B，full_* 记的是 520pro 144218B 全文），
# 若不加豁免则 hub 跑本闸恒红；指针页仓的 ref 正确性由 sync_ref.py --check 的 POINTER_PAGE_GUARD 负责。
RREF="$HUB/protocol/RULES.ref.json"
if [ -f "$RREF" ]; then
  if ! python3 - "$RULES" "$RREF" "$head_semver" <<'PY'
import hashlib, json, sys
rules, refpath, head_sem = sys.argv[1:4]
data = open(rules, 'rb').read()
text = data.decode('utf-8', 'replace')
if '正文不在这里' in text and len(data) < 6000:
    print('RULES_GATE INFO STALE_REF_SKIP 正文是指针页（含「正文不在这里」且 <6000B），full_* 记的是真源全文，跳过本码；指针页仓 ref 正确性由 sync_ref.py --check 的 POINTER_PAGE_GUARD 负责')
    sys.exit(0)
actual = {
    'full_sha256': hashlib.sha256(data).hexdigest(),
    'full_sha1': hashlib.sha1(data).hexdigest(),
    'full_bytes': len(data),
    'semver': head_sem,
}
ref = json.load(open(refpath, encoding='utf-8'))
drift = 0
for k in ('full_sha256', 'full_sha1', 'full_bytes', 'semver'):
    rv, av = ref.get(k), actual[k]
    if k == 'full_bytes':
        try: rv = int(rv)
        except (TypeError, ValueError): pass
    if rv != av:
        print('RULES_GATE FAIL STALE_REF %s 本仓 ref 记=%s 正文实算=%s；跑 bash protocol/bin/sync_ref.py --write 让 ref 跟上正文（不是 --write，那个只刷 VERSION.json）' % (k, rv, av))
        drift += 1
sys.exit(1 if drift else 0)
PY
  then
    fail=1
  fi
fi

if git -C "$HUB" rev-parse --verify -q origin/main >/dev/null 2>&1; then
  # FAMILY-001 修复（2026-12-12）：原写法 rev-parse origin/main 读的是过期 remote-tracking ref，
  # 失败还接 `|| true`，读不到就静默跳过整段 → 典型的「空当没有」。改为先 fetch 再读 FETCH_HEAD，
  # 读不到就 FAIL，不许当通过。
  git -C "$HUB" fetch origin main -q 2>/dev/null || true
  remote_blob=$(git -C "$HUB" show "FETCH_HEAD:protocol/DELIVERY-RULES.md" 2>/dev/null | sha1sum | cut -d' ' -f1)
  # 空管道经 sha1sum 产出空文件 sha1（da39a3ee...），绕过 -z 检查会把通道故障误报为 STALE_RULES；
  # 显式判空 blob，保证「读不到」报 REMOTE_UNREADABLE 而非规则失效（FAMILY-001 同型加固）。
  if [ -z "$remote_blob" ] || [ "$remote_blob" = "da39a3ee5e6b4b0d3255bfef95601890afd80709" ]; then
    echo "RULES_GATE FAIL REMOTE_UNREADABLE 远端规则读不到（fetch 失败或 FETCH_HEAD 为空；空 blob sha1 不算真值），不许当通过；这是通道问题不是规则旧了——查网络/凭据后重跑本闸，不要跑 --write（会把离线状态固化成"已同步"）"
    fail=1
  elif [ "$local_blob" != "$remote_blob" ]; then
    echo "RULES_GATE FAIL STALE_RULES 本地副本($local_blob) != 远端真源($remote_blob)；先 git pull 取回真源再重跑本闸。不要跑 --write——--write 只按本地正文重算 VERSION/ref 指纹，会把落后正文当成新版固化。换机/重装用 bash bootstrap.sh <repo> --install（<repo> 必填，脚本在仓根，不在 protocol/bin/）"
    fail=1
  fi
else
  # v1.54：无 git 仓（自包含包）不再"跳过即 PASS"，改用 RULES.ref 记录的指针页哈希兜底
  RREF="$HUB/protocol/RULES.ref.json"
  want_sha=$(python3 -c "import json;print(json.load(open('$RREF')).get('pointer_sha256',''))" 2>/dev/null || echo "")
  got_sha=$(sha256sum "$RULES" | cut -d' ' -f1)
  if [ -n "$want_sha" ] && [ "$got_sha" != "$want_sha" ]; then
    echo "RULES_GATE FAIL POINTER_MISMATCH 本机规则页(${got_sha:0:12}) != RULES.ref 记录的指针页(${want_sha:0:12})，包不是官方那一版；重下开工包，不要改 RULES.ref 的 pointer_* 去迁就手头这份"
    fail=1
  elif [ -n "$want_sha" ]; then
    echo "RULES_GATE INFO POINTER_OK 无 git 仓，改用指针页 sha256 比对通过"
  else
    echo "RULES_GATE WARN NO_REMOTE 无 origin/main 引用，且 RULES.ref 未记录指针页哈希 → 副本时效未验；补 git remote 或改用带 ref 的开工包，不要靠 --write 把未知洗成通过"
    RCOND=1
  fi
fi

# ④ 规则正文与身份证台账双向一致（v1.38 · D-28 附）
if [ -f "$HUB/protocol/RULES-REGISTRY.json" ]; then
  if ! python3 "$HUB/protocol/bin/rules_audit.py" --consistency >/tmp/rg_reg.txt 2>&1; then
    echo "RULES_GATE FAIL REGISTRY_MISMATCH 正文与 RULES-REGISTRY.json 不一致（新增/退役必须同步台账，见 D-28 附）；改正文的条号必须与台账同批改，跑 --write 不解决这个（它只刷指纹不补条号）"
    sed 's/^/  /' /tmp/rg_reg.txt | head -4
    fail=1
  fi
fi

# 模式判定（v1.52 · 挂 D-26 附）：按 rules_audit 实际读到的那份文件判，不按仓内文件判
REGCHK=0
if [ -f "$HUB/protocol/RULES-REGISTRY.json" ]; then REGCHK=1; fi
RMODE="full"
if grep -q "SKIP_POINTER" /tmp/rg_reg.txt 2>/dev/null; then
  RMODE="pointer"
elif python3 -c "import sys
t=open('$RULES',encoding='utf-8',errors='ignore').read()
sys.exit(0 if ('正文不在这里' in t and len(t.encode())<6000) else 1)" 2>/dev/null; then
  RMODE="pointer"   # 指针页（自包含包常见）：正文不在本机，四处只验三处
fi

if [ "$fail" = "0" ]; then
  if [ "${RCOND:-0}" = "1" ]; then
    echo "RULES_GATE COND-PASS semver=$head_semver blob=$local_blob mode=$RMODE ｜ 头=版本 / 版本=文件 已验，副本时效未验（无 git 且无指针页哈希）"
  elif [ "$RMODE" = "pointer" ]; then
    echo "RULES_GATE PASS semver=$head_semver blob=$local_blob mode=pointer ｜ 副本=真源 / 头=版本 / 版本=文件（正文↔台账由作者侧校验）"
  elif [ "$REGCHK" = "0" ]; then
    echo "RULES_GATE PASS semver=$head_semver blob=$local_blob mode=$RMODE ｜ 三处一致（副本=真源 / 头=版本 / 版本=文件）；无台账可对，正文↔台账由作者侧校验"
  else
    echo "RULES_GATE PASS semver=$head_semver blob=$local_blob mode=full ｜ 四处一致（副本=真源 / 头=版本 / 版本=文件 / 正文=台账）"
  fi
  python3 "$HUB/protocol/bin/_gate_log.py" D-26 rules_gate.sh 0 semver="$head_semver" >/dev/null 2>&1 || true
  exit 0
fi
python3 "$HUB/protocol/bin/_gate_log.py" D-26 rules_gate.sh 5 >/dev/null 2>&1 || true
exit 5
