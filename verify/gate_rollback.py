#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# impl: B-21 S4   ← 收工闸：无回滚点/未演练/无备份 → BLOCK；PASS 才落凭据供 Stop 拽回
"""gate_rollback.py — B-21 收工闸（总册 3.1③，fail-closed）

① 票有 rollback.ref 且 git cat-file -e 通过      否则 BLOCK
② 票有 restore 且可解析                          否则 BLOCK
③ 本票触及账本/包/云函数时，对应 .bak 存在        否则 BLOCK
④ rollback_drill.pass = true                     否则 BLOCK
⑤ 本闸自身异常 → 返回 1（不许 return 0 放行）

用法: python3 verify/gate_rollback.py <ticket_id>
"""
import json
import os
import re
import subprocess
import sys
from datetime import datetime

HOME = os.path.expanduser('~')
TICKET = sys.argv[1] if len(sys.argv) > 1 else ''
LEDGER_KEYS = ('.json', 'ledger', '映射表', '账本', '包', '云函数', 'COS')


def main():
    if not TICKET:
        return ('BLOCK', ['缺 ticket_id'])
    T = os.path.join(HOME, '.codebuddy', 'tickets', TICKET + '.json')
    if not os.path.isfile(T):
        return ('BLOCK', ['无票 ' + TICKET])
    d = json.load(open(T, encoding='utf-8'))
    fails = []
    rb = d.get('rollback') or {}
    ref, sha = rb.get('ref', ''), rb.get('sha', '')
    # ①
    if not ref or not sha:
        fails.append('①无 rollback.ref/sha')
    else:
        c = subprocess.run('git -C %s cat-file -e %s' % (d.get('project_path', ''), sha),
                           shell=True, capture_output=True)
        if c.returncode != 0:
            fails.append('①cat-file -e 失败(rc=%d)' % c.returncode)
    # ②
    restore = rb.get('restore', '')
    # 用正则而非字面量：建点脚本生成的是 `git -C <project_path> reset --hard <ref>`，
    # 字面量 'git reset --hard' 会误判合法 restore 为不可解析（首版假 BLOCK）。
    if not re.search(r'\bgit\b[^;&|\n]*\breset\s+--hard\b', restore) or (ref and ref not in restore):
        fails.append('②restore 不可解析: ' + restore[:80])
    # ③
    scope = ' '.join(d.get('scope') or [])
    if any(k in scope for k in LEDGER_KEYS):
        bdir = os.path.join(HOME, '.codebuddy', 'backup', TICKET)
        if not os.path.isdir(bdir) or not os.listdir(bdir):
            fails.append('③触及账本/包/云函数但无 .bak 备份')
    # ④
    drill = d.get('rollback_drill') or {}
    if drill.get('pass') is not True:
        fails.append('④rollback_drill.pass != true (verdict=%s)' % drill.get('verdict', 'none'))
    return ('PASS' if not fails else 'BLOCK', fails)


if __name__ == '__main__':
    try:
        verdict, fails = main()
        ts = datetime.now().astimezone().isoformat(timespec='seconds')
        print(json.dumps({'ticket': TICKET, 'verdict': verdict, 'fails': fails, 'ts': ts}, ensure_ascii=False))
        # P0-2：唯一收工凭据——只有 PASS 才落凭据，且写前备份 + 原子替换（B-21③）。
        # stop_guard.py#judge_rollback 只读此凭据：有票改动却无 PASS 凭据 → Stop 拽回。
        if verdict == 'PASS' and TICKET:
            sd = os.path.join(HOME, '.codebuddy', '.520_state')
            os.makedirs(sd, exist_ok=True)
            cf = os.path.join(sd, 'last_gate_rollback.json')
            try:
                if os.path.isfile(cf):
                    import shutil
                    shutil.copy2(cf, cf + '.bak')
                tmp = cf + '.tmp'
                json.dump({'ticket': TICKET, 'verdict': 'PASS', 'ts': ts,
                           'ref': (json.load(open(os.path.join(HOME, '.codebuddy', 'tickets', TICKET + '.json'),
                                                  encoding='utf-8')).get('rollback') or {}).get('ref', '')},
                          open(tmp, 'w', encoding='utf-8'), ensure_ascii=False)
                os.replace(tmp, cf)
            except Exception:
                pass  # 凭据落盘失败不改闸判定（闸判定已 PASS），但 stop_guard 会拽回
        sys.exit(0 if verdict == 'PASS' else 2)
    except Exception as ex:
        # ⑤ fail-closed：自身异常返回 1，绝不 return 0 放行
        print(json.dumps({'ticket': TICKET, 'verdict': 'UNKNOWN', 'reason': '闸自身异常: %s' % ex}, ensure_ascii=False))
        sys.exit(1)
