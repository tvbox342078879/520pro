#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rule_wire.py — 规则 S1 可达性（L3）判据（总册【1】b /【2】+ 2026-12-07 A 纠正）。

旧口径「必须在 settings 里直接注册 guard_cmd」作废：此前「假 S1=4」是错判据产物。
事实：hooks/next_anchor.py 在 PreToolUse·Bash 与 Write|Edit 上注册，源码 import
guard_cmd 并调 check()/check_write()，guard_cmd 经 import 链真实运行。

L3 可达 = 三通道任一：
  ① 直接注册：settings 的 command 指向本 impl 脚本（parallel_guard.py）；
  ② import 链：注册脚本静态 `import guard_cmd` 且调用白名单函数
     （guard_cmd.check( / check_write( / gate_target(）；
  ③ git 原生钩子：impl 在 git 实际执行的钩子目录且可执行（commit-msg）
     —— INSTR-093 D5 起单模型：先认 core.hooksPath，再回退 .git/hooks（兼容未迁移仓）。

环境变量：
  WIRE_SETTINGS   覆盖 settings 路径（默认 ~/.codebuddy/settings.json）
  WIRE_HOOKS_DIR  覆盖被解析的注册脚本目录（默认 ~/.codebuddy/hooks；反判据注入）
  WIRE_ROOT       覆盖仓库根（默认脚本所在仓根；git hooks / rule_map 定位）
输出 JSON 到 stdout。
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CALL_WHITELIST = ('check', 'check_write', 'gate_target')


def _home(p):
    return os.path.join(os.path.expanduser('~'), '.codebuddy', p)


def load_settings(path=None):
    p = (path or os.environ.get('WIRE_SETTINGS') or _home('settings.json'))
    with open(p, encoding='utf-8') as f:
        d = json.load(f)
    # 宿主 settings.json 是 {"hooks":{event:...}}；仓内/包内 settings.hooks.json
    # 是扁平 {event:...}（install.sh 合并时套进 hooks 层）。两种都认——装包后判据
    # 直接读包内声明文件，必须与宿主同结论（C 项「声明与包一致」）。
    if 'hooks' in d and isinstance(d['hooks'], dict):
        return p, d
    return p, {'hooks': d}


def collect_registered(settings):
    """返回 [(event, matcher, script_basename)]：settings 里所有 .py/.sh 注册。"""
    out = []
    for event, blocks in (settings.get('hooks') or {}).items():
        if not isinstance(blocks, list):
            continue
        for blk in blocks:
            if not isinstance(blk, dict):
                continue
            matcher = blk.get('matcher', '')
            for h in (blk.get('hooks') or []):
                if not isinstance(h, dict):
                    continue
                cmd = str(h.get('command', ''))
                for m in re.finditer(r'([\w-]+\.(?:py|sh))\b', cmd):
                    out.append((event, matcher, m.group(1)))
    return out


def _read(path):
    try:
        with open(path, encoding='utf-8') as f:
            return f.read()
    except OSError:
        return ''


def analyze_script(path):
    """静态解析单脚本：返回 (imports:set, calls:set)，calls 只认白名单函数。"""
    src = _read(path)
    imports = set()
    if (re.search(r'^\s*import\s+guard_cmd\b', src, re.M)
            or re.search(r'^\s*from\s+guard_cmd\s+import', src, re.M)):
        imports.add('guard_cmd')
    calls = set()
    for fn in CALL_WHITELIST:
        if re.search(r'\bguard_cmd\s*\.\s*%s\s*\(' % fn, src):
            calls.add(fn)
        elif (re.search(r'from\s+guard_cmd\s+import\s+[^#\n]*\b%s\b' % fn, src)
              and re.search(r'\b%s\s*\(' % fn, src)):
            calls.add(fn)
    return imports, calls


def _import_chain(regs, hooks_dir, target_module):
    """找注册脚本中 import target_module 且调用白名单函数的调用链。
    返回 [(event, matcher, caller, fns)]。"""
    chains = []
    for event, matcher, script in regs:
        if script == target_module + '.py':
            continue
        imports, calls = analyze_script(os.path.join(hooks_dir, script))
        if target_module in imports and calls:
            chains.append((event, matcher, script, sorted(calls)))
    return chains


def judge_rules(settings_path=None, hooks_dir=None, root=None, rule_map_path=None):
    sp, settings = load_settings(settings_path)
    hooks_dir = hooks_dir or os.environ.get('WIRE_HOOKS_DIR') or _home('hooks')
    root = root or os.environ.get('WIRE_ROOT') or ROOT
    rmp = rule_map_path or os.path.join(root, 'verify', 'rule_map.json')
    regs = collect_registered(settings)
    rules = json.load(open(rmp, encoding='utf-8')).get('rules') or {}
    rows = []
    for rid, rv in sorted(rules.items()):
        s1 = (rv.get('strength') or {}).get('S1')
        if not s1:
            continue
        impl = s1.split('#')[0].strip()
        anchor = s1.split('#', 1)[1].strip() if '#' in s1 else ''
        base = os.path.basename(impl)
        module = base[:-3] if base.endswith('.py') else base
        events, chain_parts = [], []
        reach, channel = False, ''
        fpath = impl if os.path.isabs(impl) else os.path.join(root, impl)
        l1 = os.path.isfile(fpath)
        src = _read(fpath)
        # ① 直接注册
        direct = [(e, m) for (e, m, s) in regs if s == base]
        if direct:
            reach, channel = True, 'direct'
            events += ['%s/%s' % (e, m) for e, m in direct]
            chain_parts.append('settings → %s（直接注册）' % base)
        # ② import 链
        if not reach:
            chains = _import_chain(regs, hooks_dir, module)
            if chains:
                reach, channel = True, 'import'
                for e, m, caller, cs in chains:
                    events.append('%s/%s' % (e, m))
                    chain_parts.append('%s → import %s → %s' % (caller, module, ','.join(cs)))
        # ③ git 原生钩子（D5 单模型：core.hooksPath 优先，其次 .git/hooks）
        if not reach and not base.endswith('.py'):
            hp = ''
            try:
                hp = subprocess.run(['git', '-C', root, 'config', '--get', 'core.hooksPath'],
                                    capture_output=True, text=True, timeout=5).stdout.strip()
            except Exception:
                hp = ''
            cands = []
            if hp:
                cands.append(hp if os.path.isabs(hp) else os.path.join(root, hp))
            cands.append(os.path.join(root, '.git', 'hooks'))
            for _d in cands:
                gh = os.path.join(_d, base)
                if os.path.isfile(gh) and os.access(gh, os.X_OK):
                    reach, channel = True, 'git-hook'
                    events.append('git:%s' % base)
                    chain_parts.append('%s → 直接执行' % os.path.relpath(gh, root))
                    break
        # L2：锚点在
        if anchor:
            m = re.match(r'([A-Za-z0-9_]+)', anchor)
            key = m.group(1) if m else anchor
            l2 = key in src
        else:
            l2 = l1
        fns = anchor or '—'
        if channel == 'import':
            all_calls = sorted({c for (_, _, _, cs) in _import_chain(regs, hooks_dir, module) for c in cs})
            fns = '%s via %s' % (anchor or module, ','.join(all_calls))
        rows.append({
            'rule': rid, 's1': s1, 'impl': impl,
            'event': ' | '.join(sorted(set(events))) or '—',
            'chain': '；'.join(chain_parts) or '—',
            'fn': fns,
            'L1': '✓' if l1 else '✗', 'L2': '✓' if l2 else '✗',
            '真跑': '真跑' if (reach and l1 and l2) else '未跑',
            'channel': channel or '—',
        })
    fake = [r['rule'] for r in rows if r['真跑'] != '真跑']
    l3 = '✓' if rows and not fake else '✗'
    return {
        'settings_path': sp, 'hooks_dir': hooks_dir, 'root': root,
        'registrations': [{'event': e, 'matcher': m, 'script': s} for e, m, s in regs],
        'rows': rows, 'fake_s1': fake, 'fake_s1_count': len(fake),
        'L3': l3, 'verdict': 'REACHABLE' if l3 == '✓' else 'NOT_REACHABLE',
    }


def judge(path=None):
    """兼容旧签名：返回 L3 可达性结论。"""
    r = judge_rules(settings_path=path)
    return {
        'settings_path': r['settings_path'],
        'registrations': r['registrations'],
        'matched': sorted({x['script'] for x in r['registrations']}),
        'L3': r['L3'], 'verdict': r['verdict'], 'fake_s1': r['fake_s1'],
    }


def _table(rows):
    head = '规则 | 触发事件 | 调用链 | 判据函数 | L1 | L2 | 真跑/未跑'
    sep = '---|---|---|---|---|---|---'
    body = [' | '.join([r['rule'], r['event'], r['chain'], r['fn'],
                        r['L1'], r['L2'], r['真跑']]) for r in rows]
    return '\n'.join([head, sep] + body)


if __name__ == '__main__':
    try:
        r = judge_rules(sys.argv[1] if len(sys.argv) > 1 else None)
        r['table'] = _table(r['rows'])
        print(json.dumps(r, ensure_ascii=False, indent=1))
        sys.exit(0 if r['L3'] == '✓' else 1)
    except Exception as e:
        print(json.dumps({'error': str(e), 'L3': '✗', 'verdict': 'CANNOT'}, ensure_ascii=False))
        sys.exit(2)
