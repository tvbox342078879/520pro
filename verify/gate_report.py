#!/usr/bin/env python3
"""G3 汇报闭环判据（v4 S4 → INSTR-094 D4）：交付型会话必须有进展卡，status 四枚举。

094 D4 改动（状态枚举统一）：
  · 枚举 / 状态路径 / 时间字段的单一真源 = verify/progress_schema.json（写入侧同读）；
  · 不认识的值 → UNKNOWN（rc=2，不许默认放行）——旧逻辑有云端卡时 unknowns 被吞成绿；
  · 未传 --text → UNKNOWN（rc=2），杜绝空默认假绿；
  · 本地卡路径从 progress_draft.json 收敛到 schema.state_rel（.520_state/last_report.json）。

三态：
  ① 交付型会话无 progress 卡 → 红（本地卡 或 云函数 op=list）
  ② status 非 schema 枚举 → UNKNOWN（094：不认识的值不许默认放行）
  ③ 卡 7 天无更新 → 黄（提醒级，不阻断）
  云函数读失败一律 CANNOT（记无法判定），不冒充"没有项目"。

用法: python3 verify/gate_report.py [--text "交付文本"] [--local PATH] [--cloud-json PATH]
退出码：0=绿（黄不阻断）；1=红；2=UNKNOWN（未传 --text / 输入不可读 / 状态非枚举）
"""
import json, os, sys, datetime, subprocess

CLOUD = "https://1540733190-ft53p2ehtn.ap-guangzhou.tencentscf.com"
_SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'progress_schema.json')


def load_schema(path=None):
    """单一真源；不可读时空枚举——任何 status 都判 UNKNOWN，不默认放行。"""
    try:
        d = json.load(open(path or _SCHEMA_PATH, encoding='utf-8'))
        return tuple(d['statuses']), d['state_rel'], d['time_field']
    except Exception:
        return (), os.path.join('.codebuddy', '.520_state', 'last_report.json'), 'at'


def _load(path):
    try:
        return json.load(open(path, encoding='utf-8'))
    except Exception:
        return None


def check(text='', local=None, cloud_cards=None, today=None, text_given=True, schema=None):
    statuses, state_rel, time_field = schema if schema is not None else load_schema()
    today = today or datetime.date.today()
    reds, yellows, unknowns = [], [], []
    is_delivery = any(k in text for k in ('交付', '出包', 'commit', '推远端', '推仓库'))

    # 094 空默认反例：调用方未传 --text → 不判绿
    if not text_given:
        unknowns.append('未传 --text：交付判定未启用（不得空默认判绿）')

    lp = local or os.path.join(os.path.expanduser('~'), '.codebuddy', state_rel)
    local_card = _load(lp)
    cards = cloud_cards
    if cards is None:
        try:
            out = subprocess.run(
                ['curl', '-sS', '--max-time', '10', '-G', CLOUD,
                 '--data-urlencode', 'action=progress', '--data-urlencode', 'op=list'],
                capture_output=True, text=True, timeout=14)
            d = json.loads(out.stdout)
            cards = d.get('data', {}).get('projects', [])
        except Exception:
            cards = None

    if is_delivery:
        # ① 缺卡判定：本地卡或云端卡任一存在即算有卡
        has_local = bool(local_card and isinstance(local_card, dict))
        has_cloud = bool(cards) if cards is not None else None
        if not has_local and has_cloud is False:
            reds.append('交付型会话无 progress 卡（本地卡缺 + 云端 list 空）')
        elif not has_local and has_cloud is None:
            unknowns.append('云端 progress 无法判定（读失败），本地无卡')

        # ② status 枚举：非 schema 枚举 → UNKNOWN（094：不默认放行）
        for src, card in ([('本地', local_card)] if local_card else []):
            st = card.get('status')
            if st not in statuses:
                unknowns.append('%s progress status 非四枚举：%s（判 UNKNOWN）' % (src, st))
        if cards:
            for c in cards:
                st = c.get('status')
                if st not in statuses:
                    unknowns.append('云端项目 %s status 非四枚举：%s' % (c.get('project'), st))

        # ③ 7 天黄：时间字段取 schema（兼容历史 updated_at/updated）
        pairs = [('本地', local_card)] if local_card else []
        if cards:
            pairs += [(('云端/' + str(c.get('project'))), c) for c in cards]
        for src, card in pairs:
            upd = (card.get(time_field) or card.get('updated_at') or card.get('updated') or '')[:10]
            try:
                days = (today - datetime.date.fromisoformat(upd)).days
                if days > 7:
                    yellows.append('%s 卡停更 %d 天' % (src, days))
            except Exception:
                pass

    for r in reds:
        print('  ✗ [gate-report] ' + r)
    for u in unknowns:
        print('  · [gate-report] ' + u)
    for y in yellows:
        print('  ⚠ [gate-report] ' + y)
    if not reds and not unknowns:
        print('  ✓ [gate-report] 交付会话有卡、status 四枚举%s'
              % (('（' + yellows[0] + '）') if yellows else ''))

    # 094：任何 UNKNOWN 都不许 PASS（旧逻辑有卡片时 unknowns 被吞成默认绿）
    if reds:
        return 1
    if unknowns:
        return 2
    return 0


if __name__ == '__main__':
    argv = sys.argv
    text_given = '--text' in argv
    text = argv[argv.index('--text') + 1] if text_given else ''
    local = argv[argv.index('--local') + 1] if '--local' in argv else None
    cloud_cards = None
    if '--cloud-json' in argv:
        _c = _load(argv[argv.index('--cloud-json') + 1])
        if isinstance(_c, dict):
            cloud_cards = _c.get('data', {}).get('projects', [])
        elif isinstance(_c, list):
            cloud_cards = _c
    sys.exit(check(text=text, local=local, cloud_cards=cloud_cards, text_given=text_given))
