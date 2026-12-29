#!/usr/bin/env python3
"""闸留痕（v1.42 · 挂 D-26 附三，不新增条号）

问题：rules_audit 判"命中"的口径是「commit message 里出现红码」（如 NO_RECEIPT / EMPTY_PAYLOAD），
即"闸判红一次 = 命中，闸判绿一千次 = 0 命中"。于是所有健康、每次跑都 PASS 的闸永远 INERT——
35 条里只有 D-30 因为历史上红过一次才 ACTIVE。这是尺子量错，不是规则没生效（P-027）。

本脚本给闸提供统一留痕：每次闸跑完（不论 rc），append 一行到 protocol/gates/runlog.jsonl。
rules_audit 读这个账判"活性"，不再靠猜 commit message。

用法（在闸脚本最后调一句）：
    python3 "$HERE/_gate_log.py" D-26 rules_gate.sh 0
    python3 protocol/bin/_gate_log.py D-01 copy_norm.py 1 PASS=0

约定：rc=0 记 ok，非 0 记 fail；两种都算"该闸跑过"，活性按"跑过次数"判，红码另计。
会计两条红即停（v1.71 起，见 D-26 附八）：① 同一脚本同日 fail 连续 **3** 次 → `GATE_STUCK`（闸自己坏了）；② `rules_fresh.sh` **不参与** ①——它的 rc=1 是「本机规则落后」的落后态、不是闸坏，连续 **5** 条才报 `RULES_BEHIND_STUCK`，note 里带 behind_streak=N。两档口径不同，不得合并。
"""
import json, os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(os.path.dirname(HERE), 'gates', 'runlog.jsonl')


def record(rule, gate, rc, note=''):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    line = {
        'ts': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
        'rule': rule,
        'gate': gate,
        'rc': int(rc),
        'note': note,
        'cwd': os.getcwd(),
    }
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps(line, ensure_ascii=False) + '\n')
    return line


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 3:
        print(__doc__)
        sys.exit(3)
    rec = record(a[0], a[1], a[2], ' '.join(a[3:]))
    print('GATE_LOG %s %s rc=%s' % (rec['rule'], rec['gate'], rec['rc']))
    sys.exit(0)
