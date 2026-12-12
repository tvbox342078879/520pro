#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""migrate_progress_status.py · INSTR-094 §4 一次性迁移：进度卡英文四枚举 → 中文四枚举。

背景：094 前 write 侧用 IN_PROGRESS|COMPLETE|BLOCKED|STALE，read 侧用中文四枚举，
     两套并存。094 D4 定稿只认中文四值；本脚本把历史进度卡里的英文值转中文。

对象范围（严格，防病15）：只处理"进度状态卡"——
  · <BOOT_HOME>/.codebuddy/.520_state/last_report.json（写入侧正门产物）
  · <BOOT_HOME>/.codebuddy/progress_draft.json（历史草稿卡路径）
  · --file 显式指定的卡（须 JSON 对象且带 status 字段）
  不扫描 ship_result_*.json / artifact 沙箱 / 其它项目的发布结果——那些不是进度卡。

映射（094 §0 表；不留别名，改完即删除英文）：
  IN_PROGRESS→进行中  COMPLETE→待验收  BLOCKED→已阻塞  STALE→已阻塞

用法:
  python3 scripts/migrate_progress_status.py                 # dry-run：只报不写
  python3 scripts/migrate_progress_status.py --apply         # 实写（写前 .bak 备份）
  python3 scripts/migrate_progress_status.py --file PATH [--apply]
  python3 scripts/migrate_progress_status.py --json          # 机器消费
退出码：0=无需迁移或已迁移；2=发现待迁移（dry-run 提示）；3=无法判定/写失败
"""
import argparse, json, os, shutil, sys

MAP = {
    'IN_PROGRESS': '进行中',
    'COMPLETE': '待验收',
    'BLOCKED': '已阻塞',
    'STALE': '已阻塞',
}


def default_cards():
    base = os.environ.get('BOOT_HOME') or os.path.expanduser('~')
    cb = os.path.join(base, '.codebuddy')
    return [
        os.path.join(cb, '.520_state', 'last_report.json'),
        os.path.join(cb, 'progress_draft.json'),
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--file', action='append', default=None)
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    paths = a.file if a.file else default_cards()

    changed, missing, unreadable, scanned = [], [], [], 0
    for p in paths:
        if not os.path.isfile(p):
            missing.append(p)
            continue
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception:
            unreadable.append(p)
            continue
        if not isinstance(d, dict) or 'status' not in d:
            continue
        scanned += 1
        old = d.get('status')
        if old not in MAP:
            continue
        changed.append((p, old, MAP[old], d))
        if a.apply:
            try:
                shutil.copyfile(p, p + '.bak')
                d['status'] = MAP[old]
                tmp = p + '.tmp'
                with open(tmp, 'w', encoding='utf-8') as fh:
                    json.dump(d, fh, ensure_ascii=False)
                    fh.write('\n')
                os.replace(tmp, p)
            except Exception as e:
                print('WRITE_FAIL %s %s' % (p, e), file=sys.stderr)
                return 3

    lines = []
    for p, old, new, _ in changed:
        lines.append('%s: %s → %s%s' % (p, old, new, ' (已写)' if a.apply else ' (待写)'))
    if a.json:
        print(json.dumps({'changed': [{'path': p, 'from': o, 'to': n}
                                       for p, o, n, _ in changed],
                          'scanned': scanned, 'missing': missing,
                          'unreadable': unreadable, 'applied': bool(a.apply)},
                         ensure_ascii=False))
    else:
        print('扫描进度卡 %d 份；待迁移 %d 处：' % (scanned, len(changed)))
        for ln in lines:
            print('  ' + ln)
        if not changed:
            print('  无需迁移（状态已是中文四枚举或卡不存在）。')
        if missing:
            print('不存在（跳过）：' + ', '.join(missing))

    if unreadable:
        return 3
    if changed and not a.apply:
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
