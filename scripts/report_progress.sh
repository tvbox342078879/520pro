#!/usr/bin/env bash
# report_progress.sh —— B-20/S-12 正门：报进度 + 写本地凭据（供 stop_guard/next_anchor 读）
# 用法: bash scripts/report_progress.sh <项目> <版本> <四态> <下一步> <evidence> <reporter>
# 四态: 进行中|待验收|已交付|已阻塞（INSTR-094 中文四枚举；英文作废，不留别名）。
#       枚举 / 状态路径 / 时间字段的单一真源 = verify/progress_schema.json（§1.3）；
#       evidence 必填；网络失败记 CANNOT 不冒充已报；非法状态写不进去（rc=2），不是报警后照写。
set -euo pipefail
CB="${BOOT_HOME:-$HOME}/.codebuddy"
URL="https://1540733190-ft53p2ehtn.ap-guangzhou.tencentscf.com"

# §1.3 单一真源：写入侧与读取侧读同一 schema，禁两处写死
SCHEMA="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/verify/progress_schema.json"
[ -f "$SCHEMA" ] || { echo "FAIL|状态契约缺失：$SCHEMA（INSTR-094 §1.3）"; exit 2; }
eval "$(python3 - "$SCHEMA" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding='utf-8'))
print("STATUS_RE='%s'" % '|'.join(d['statuses']))
print("DEFAULT_STATUS='%s'" % d['statuses'][0])
print("STATE_REL='%s'" % d['state_rel'])
print("TIME_FIELD='%s'" % d['time_field'])
PY
)"

PROJECT="${1:?project}"; VERSION="${2:-}"; STATUS="${3:-$DEFAULT_STATUS}"
NEXT="${4:-}"; EV="${5:-}"; REPORTER="${6:-model}"

# 四态硬校验：不在 schema 枚举内直接拒（写不进去）
ok=0
IFS='|' read -ra _STATUSES <<< "$STATUS_RE"
for s in "${_STATUSES[@]}"; do [ "$STATUS" = "$s" ] && ok=1 && break; done
[ "$ok" = 1 ] || { echo "FAIL|status 非法（四枚举：$STATUS_RE；英文值作废不留别名）"; exit 2; }
[ -n "$EV" ] || { echo "FAIL|evidence 必填（文件:行号 或 commit）"; exit 2; }

RESP=$(curl -sS --max-time 15 -G "$URL" \
  --data-urlencode action=progress --data-urlencode op=report \
  --data-urlencode "project=$PROJECT" --data-urlencode "version=$VERSION" \
  --data-urlencode "status=$STATUS" --data-urlencode "next=$NEXT" \
  --data-urlencode "evidence=$EV" --data-urlencode "reporter=$REPORTER" \
  -w '\n%{http_code}') || { echo "CANNOT|网络失败，未报（不冒充已报）"; exit 2; }

CODE=$(printf '%s' "$RESP" | tail -1)
[ "$CODE" = "200" ] || { echo "FAIL|HTTP $CODE（400=参数非法，503=云端读失败记无法判定）"; exit 2; }
mkdir -p "$CB/$(dirname "$STATE_REL")"
printf '{"%s":"%s","project":"%s","status":"%s","evidence":"%s"}\n' \
  "$TIME_FIELD" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$PROJECT" "$STATUS" "$EV" \
  > "$CB/$STATE_REL"
echo "REPORT_OK $PROJECT $STATUS"
