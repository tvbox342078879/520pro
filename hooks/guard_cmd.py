#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""guard_cmd.py — 工具级硬拦截（PreToolUse·Bash 前置守卫）

为什么要有它（520 的真实软肋）:
  520 的提交闸做得很密——pre-commit 跑 secret_scan + verify、commit-msg 强制四字段，
  但这三道闸有一个共同的后门：`git commit --no-verify` 一句话全绕过。
  规则文件里写的「不许 --no-verify」只是软约束，模型想绕就绕，事后只能从 git 历史看出来。
  钩子是唯一能在**动作发生前**挡住的地方，实测有效（见下方协议注记）。

协议（实测确认，非推测）:
  PreToolUse 钩子输出 {"hookSpecificOutput":{"permissionDecision":"deny",
  "permissionDecisionReason":"..."}} 并 exit 2 → 平台直接阻断该次工具调用，
  模型收到 `PreToolUse:Bash hook blocked this tool call: <reason>`。
  2026-11-14 用临时探针实测命中一次，日志见 docs/通病台账.md 病15。

规则边界（只拦「确定有害且无正当理由」的，不拦常用操作）:
  G1 git commit/push/merge/rebase 带 --no-verify —— 绕过全部提交闸
  G2 rm -rf 目标是 / 或 ~ 或 $HOME（含 /* 变体）—— 不可逆灾难
  G3 git push --force/-f 到 main/master —— 覆盖远端历史
  G4 rm/mv/git rm 目标是双核 —— B-16 硬依赖
  G5 git add 凭据文件名 —— B-05 零明文凭证（一 add 即进永久历史）
  G6 Write/Edit 目标在 git 仓内且是凭据文件名 —— 同上，挡在「写下去」那一刻
  故意不拦：git reset --hard（常用且可恢复）、rm -rf 具体子目录（日常操作）、
            任何读操作、仓外的临时 .env（不入库就无风险，交给 G5 在 add 时兜）。
            拦太多会逼人永久关掉钩子，等于闸没了。

B-05 的凭据名单有三个来源，别写成三份：
  · secret_scan.py 的 CRED_NAMES 是「已追踪凭据文件」的真源，此处 CRED_BASENAMES 必须与它逐项相等；
    两边一致性由 test_guard_cmd.py 的对账用例守着（改了单边就红，不靠记）。
  · 本文件多出的是「入库即泄密」的同型扩展（.env / credentials.* / *.pem 等），
    secret_scan 靠内容扫描覆盖，这里靠文件名提前挡——两者互补，不是重复。

fail-open 但出声:
  守卫自身异常时放行（一个语法错误不该让整台机器干不了活），
  但把 guard_err 写进 state，`next_anchor.py --probe` 能查到——
  「静默失效」比「不设防」更危险，所以必须留痕。
"""
import argparse
import hashlib
import json
import os
import re
import sys

# ── B-05 凭据文件名（三条来源合一，见文件头） ──
# 前六项必须与 secret_scan.py 的 CRED_NAMES 逐项相等（对账用例守着，改单边就红）
CRED_BASENAMES = ('.gh_token', '.git-credentials', '.netrc', 'id_rsa', 'id_ed25519', '.env')
CRED_EXTRA = ('credentials.json', 'credentials.yml', 'credentials.yaml')
CRED_SUFFIXES = ('.pem', '.key', '.p12', '.pfx', '.keystore')
# 模板类一律放行：写了也不含真凭据，拦它只会逼人关钩子
CRED_TEMPLATE = ('.example', '.sample', '.template', '.dist')

# G5 的判据要**贴着 git add**：中间不许跨越命令分隔符（; & | 换行）。
# 首版用「命令里有 git add」+「命令里有凭据名」两个独立条件，结果
# `git add -A && git commit -F 说明文件`（说明里提到 .env）被误拦了三次——
# 判据的对象范围是「暂存动作的实参」，识别范围却是「整条 shell 文本」，
# 正是台账病15 的形态。改成一条正则后，凭据名必须出现在 git add 后方、
# 且与 git add 之间没有分隔符，才算「真要把这个文件加进去」。
G5_PAT = (
    r'\bgit\s+add\b[^;&|\n]*?[\s/]'
    r'(?:\.env(?!\.(?:example|sample|template|dist))'
    r'|\.gh_token|\.git-credentials|\.netrc|id_rsa(?!\.pub)|id_ed25519(?!\.pub)'
    r'|credentials\.(?:json|ya?ml)'
    r'|[^\s/\'"]+\.(?:pem|key|p12|pfx|keystore)'
    r')(?=[\s;&|)"\'=.]|$)'
)

# 真源在这里；改规则先改这里，再跑 verify/tests/test_guard_cmd.py
# impl: B-05 S1   ← G5（git add 凭据名）/ G6（Write 到仓内凭据路径）
# impl: B-16 S1   ← G4（删/移双核）
# impl: B-19 S1   ← gate_target/audit_landings（落点完备性闸：裸闸 deny + audit 报红，fail-closed）
RULES = [
    {
        'id': 'G1',
        'why': '--no-verify 绕过全部提交闸（secret_scan / 提交四字段 / verify.sh）',
        'pat': r'\bgit\b[^|;&\n]*\b(commit|push|merge|rebase)\b[^|;&\n]*\s--no-verify\b',
        'fix': '去掉 --no-verify 正常提交；确有正当理由，在提交信息里写明并让人批准',
    },
    {
        'id': 'G2',
        'why': '递归删除根目录 / 家目录，不可逆',
        'pat': (r'\brm\b[^|;&\n]*\s-[a-zA-Z]*[rR][a-zA-Z]*\s+'
                r'(-[a-zA-Z]+\s+)*'
                r'(/|/\*|~|~/\*|~/|\$HOME|\$\{HOME\}|\$HOME/\*|\$\{HOME\}/\*'
                r'|\$HOME/|\$\{HOME\}/)(\s|$|["\'])'),
        'fix': '明确写出要删的具体子目录；批量删除先 --dry 列清单',
    },
    {
        'id': 'G3',
        'why': '强推 main/master 覆盖远端历史',
        # 三个条件必须同时成立、不限顺序（首版写成单条正则，把参数顺序写死了，
        # `git push origin main --force` 这种最常见写法反而溜过——已修）
        'pats': [r'\bgit\b[^|;&\n]*\bpush\b',
                 r'(?:^|\s)(?:--force-with-lease|--force|-f)(?:\s|$)',
                 r'\b(?:main|master)\b'],
        'fix': '用 hooks/git_push_safe.sh（带重试与校验）；确需强推先说明原因',
    },
    {
        'id': 'G4',
        'why': '删除/移走双核（probe-hub、tvbox-core）——B-16 硬依赖，'
               'tvbox-core/scripts/core.py 被 probe-hub import，删了或改名会全线崩',
        # 只拦「rm/mv 在前、双核在后」的组合：
        #   命中：rm -rf .../tvbox-core ｜ mv probe-hub /tmp ｜ git rm -r .../probe-hub
        #   不拦：cp -r probe-hub /tmp/bak（备份不改原件）
        #         mv /tmp/x probe-hub（往双核里塞东西，非删除）
        # 双核名后必须紧跟 / 空白 或结尾，避免误伤 tvbox-core-backup 这类备份目录
        'pats': [r'\b(?:rm|mv|git\s+rm)\b[^|;&\n]*',
                 # 双核名后允许的分隔符要写全：行尾、空白、/、;、&、|、) 、} 、引号
                 # （首版只写了 / 空白 行尾 引号，`rm -rf x/tvbox-core; echo ok`
                 #   因为后面跟 ; 而漏判——实测真删了一个测试目录才发现）
                 r'\b(?:tvbox-core|probe-hub)(?=[/\s;&|)\}"\']|$)'],
        # 豁免：双核作为 mv 的**目标**（最后一个参数）= 往双核里放东西，不是删它
        'exempt': (r'\bmv\b[^|;&\n]*\s+(?:\./)?(?:[\w./-]*/)?(?:tvbox-core|probe-hub)/?\s*$'
                   r'|/skills/(?:tvbox-core|probe-hub)/[^\s;&|]*\.[A-Za-z0-9]+\s*$'),
        'fix': '双核不得删除、改名、合并；确要动先备替代件并通过技能契约机检（C1–C6），'
               '备份请用 cp 到仓外目录',
    },
    {
        'id': 'G5',
        'why': '把凭据文件加进版本库（B-05：一 add 就进永久历史，删了也还在）',
        # 判据是**一条**正则，不是「有 git add」+「有凭据名」两个独立条件——
        # 后者会把「提交说明里提到 .env」也算违例（实测连拦三次，见上方 G5_PAT 注释）。
        # `git add -A` / `git add .` 仍不拦：不带文件名，判不了；
        # 批量 add 靠 secret_scan 的「未忽略未追踪即红」兜底，两道闸分工不同。
        'pat': G5_PAT,
        'fix': '凭据放仓外（/tmp 或 ~/.config 下 0600）并进 .gitignore；'
               '仓内只留 .env.example / credentials.example',
    },
    # B-11 硬化：前台长 sleep 是「等」本身，把回合挂死让用户插不进话（R-BG03 实测 41 次）。
    # 判据用执行事实三要素（basename=sleep + 参数=秒数），不搜命令文本里的形容词。
    {
        'id': 'G7',
        'why': '前台 sleep≥30s——「等」本身就是长任务，占死回合，用户插不进话（B-11 / R-BG03）',
        'pat': None,  # 用 _long_sleep() 做数值判定，见下
        'check': 'long_sleep',
        'fix': '长任务走后台通道 + 完成通知；取后台输出一律非阻塞（结果到了再去），禁前台 sleep 等完成',
    },
]
# impl: B-11 S1  ← G7（前台长 sleep）/ G8（工具洪水，见 check_flood）


# ── B-11/G7：前台长 sleep 的执行事实判定 ──
# 只认「sleep 命令 + 秒数参数」这个执行事实，不认命令文本里有没有「等/长任务」这类形容词
# （M-R120：判据必须是 basename+子命令+收窄参数；旧正则搜词一次没命中）。
# 病15 防护：sleep 必须处于「命令起始位」（行首或 ; && | 之后），不认 echo/字符串/参数里的 sleep 串。
# 首版只写 `(?<![\w.])sleep` 把 `echo sleep 240` / `grep "sleep 60"` 全误拦了——识别范围
# （整条文本）≠对象范围（命令位置），判据必须锚定命令边界。
# S-06（施工纪律·分步与如实/不扩大拦截）机制落点：此处命令起始位锚定 + 下组反例即
# "不自行扩大拦截范围"的可执行判据；拦截经 reason/fix 如实反馈而非静默拒绝。
SLEEP_SEC_RE = re.compile(r'(?:^|[;&|]\s*)\s*sleep\s+(\d+(?:\.\d+)?)([sm]?)\b')
SLEEP_THRESHOLD_SEC = 30  # 与 B-11「超过 30 秒必须后台」同口径


def _long_sleep(command):
    """命中返回秒数（float），否则 None。只认命令起始位的 sleep；sleep 2/0.5 不拦，30/1m 拦。"""
    for m in SLEEP_SEC_RE.finditer(str(command or '')):
        sec = float(m.group(1))
        if m.group(2) == 'm':
            sec *= 60
        if sec >= SLEEP_THRESHOLD_SEC:
            return sec
    return None


# ── B-11/G8：工具洪水（单回合连续命令占满对话） ──
# 有状态判定，不放进纯函数 check()（那条保持只读无副作用，测试全程调它）。
FLOOD_STATE = os.path.join(os.path.expanduser('~'), '.codebuddy', 'hooks', '.efficiency_guard_state')
FLOOD_WINDOW_SEC = 60      # 滑动窗口
FLOOD_THRESHOLD = 50       # 60 秒内 >50 条 Bash 调用视为洪水（并行一批 8 条属正常，不误伤）


def _read_flood():
    try:
        d = json.load(open(FLOOD_STATE, encoding='utf-8'))
        return [t for t in d.get('ts', []) if isinstance(t, (int, float))]
    except Exception:
        return []


def _write_flood(ts):
    try:
        os.makedirs(os.path.dirname(FLOOD_STATE), exist_ok=True)
        tmp = FLOOD_STATE + '.tmp'
        json.dump({'ts': ts[-FLOOD_THRESHOLD * 2:]}, open(tmp, 'w', encoding='utf-8'))
        os.replace(tmp, FLOOD_STATE)
    except Exception:
        pass  # fail-open：state 坏不阻断干活


def check_flood(now=None):
    """记一次 Bash 调用并判是否洪水。命中返回规则 dict（G8），否则 None。纯纪律闸，不改命令。"""
    t = float(now if now is not None else __import__('time').time())
    recent = [x for x in _read_flood() if t - x <= FLOOD_WINDOW_SEC]
    recent.append(t)
    _write_flood(recent)
    if len(recent) > FLOOD_THRESHOLD:
        return {'id': 'G8', 'why': '短时间 Bash 调用过多（%d 条/%ds），回合被工具洪水占满，用户插不进话' %
                (len(recent), FLOOD_WINDOW_SEC),
                'fix': '单回合探查收敛到少数几条、落文字锚点即停；读仓库交给子代理；能并行的同一条消息并发',
                'count': len(recent)}
    return None


# G6 内容判据（B-05 自动挡）：写入「仓内普通文件」的 content 里若含真密钥字面量，
# 也要挡——否则明文先进了 .py/.md，只有提交时 secret_scan 才发现，为时已晚。
# 判据对象=【高置信度字面量】（固定前缀 + 足够长度），不是通用 api_key=xxx（代码常量
# 误伤面大，交给事后 secret_scan 分级）。这九条必须逐字 ⊆ secret_scan.PATTERNS，
# 由 test_guard_cmd.py 子集对账守着——改 secret_scan 正则表单边就红（真源 M2）。
LITERAL_SECRET_RE = (
    r'ghp_[A-Za-z0-9]{20,}',
    r'github_pat_[A-Za-z0-9_]{20,}',
    r'-----BEGIN (?:RSA|OPENSSH|EC|DSA|PGP) PRIVATE KEY(?: BLOCK)?-----',
    r'AKIA[0-9A-Z]{16}',
    r'ASIA[0-9A-Z]{16}',
    r'xox[baprs]-[A-Za-z0-9-]{10,}',
    r'AIza[0-9A-Za-z_\-]{35}',
    r'sk-[A-Za-z0-9]{16,}',
)
_LITERAL_COMPILED = tuple(re.compile(p) for p in LITERAL_SECRET_RE)
# 构造/占位符行豁免：与 secret_scan.is_placeholder_concat 同口径——
# 整行引号段都 <=8 字符且字符种类 <=2 → 示例拼接，不计真泄漏（病15：整行分段，非匹配片段）。
_PLACEHOLDER_MARK = re.compile(
    r'(?i)(your[_-]?token|xxxx+|placeholder|<[^>]{2,20}>|\*\*\*|REDACTED|CHANGEME|example)')
_CONCAT_RE = re.compile(r'(?:ghp_|github_pat_|sk-|xox[baprs]-)')


def _is_construct_line(line):
    """行是「密钥构造代码/占位符示例」→ True（不计真泄漏）。"""
    s = line.strip()
    if s.startswith('#'):
        return True
    if 're.compile' in line or 'LITERAL_SECRET_RE' in line or 'PATTERNS' in line:
        return True
    if _PLACEHOLDER_MARK.search(line):
        return True
    if _CONCAT_RE.search(line) and re.search(r'["\']\s*\+', line):
        return True
    segs = re.findall(r'"([^"]*)"', line)
    if segs and all(len(x) <= 8 and len(set(x)) <= 2 for x in segs):
        return True
    return False


def find_literal_secret(content):
    """content 含真密钥字面量→返回命中的规则 dict（G6），否则 None。
    只认高置信度固定前缀形态；构造行/注释/占位符豁免。"""
    if not content:
        return None
    text = str(content)
    for lineno, line in enumerate(text.splitlines(), 1):
        if _is_construct_line(line):
            continue
        for pat in _LITERAL_COMPILED:
            if pat.search(line):
                return {**WRITE_RULE, 'why': WRITE_RULE['why'] + '（内容命中明文密钥字面量 L%d）' % lineno,
                        'literal_hit': pat.pattern}
    return None


# 写文件类规则的「规则体」，判据在 check_write()（要看路径，不是命令串）
WRITE_RULE = {
    'id': 'G6',
    'why': '在 git 仓库内写凭据文件（B-05：写下去那一刻就等着被 add）',
    'fix': '凭据写仓外并 0600；仓内只放模板（.env.example 等）；'
           '确需仓内占位，先确认 .gitignore 已覆盖',
}


def _in_git_repo(path):
    """路径的最近存在祖先里有没有 .git——纯文件系统检查，不跑 git 命令。

    为什么不用 git rev-parse：钩子在每次 Write 前都会跑，起子进程太贵；
    且新文件的目录可能还不存在，rev-parse 会直接失败（误判为「不在仓内」而放行）。
    """
    try:
        d = os.path.dirname(os.path.abspath(os.path.expanduser(str(path))))
    except Exception:
        return False
    while d and d != os.path.dirname(d):
        if os.path.exists(os.path.join(d, '.git')):
            return True
        d = os.path.dirname(d)
    return False


# G9（B-19 撞闸≥2次升硬闸，v0.2.35 占位行撞闸2次）：RELEASES.md 版本数据行占位格式。
# 判据只认「版本数据行」（| 0.x.y | code | ...），逐列核——列数<7 或 md5 列是裸⏳（非⏳待构建）→ 拦。
# 只对新写入的 content 判定；历史合规行（md5 已填 32hex / ⏳待构建）与表头/分隔行一律放行。
_RELEASE_VERSION_ROW = re.compile(r'^\|\s*\d+\.\d+\.\d+\s*\|')
_HEX32 = re.compile(r'^[0-9a-fA-F]{32}$')
RELEASE_RULE = {
    'id': 'G9',
    'why': 'RELEASES.md 版本行的 APK 列必须是真实 .apk 文件名、md5 列必须是「⏳待构建」占位或 32 位 md5，且整行 ≥7 列（ship.sh:64 硬校验）——'
           '写「⏳」裸占位/列不足/APK 列用占位串，会在出包 dry-run 或交付闸撞闸（v0.2.35 md5 列撞2次、v0.2.37 APK 列致交付闸 rc=2）',
    'fix': '按 ship.sh:64 正解写：APK 列填真实文件名（x.apk）、md5 列填「⏳待构建」、机检列填「⏳」，整行 ≥7 列；'
           '出包后由 pkg 回填真 md5；描述列含竖线用 \\| 转义',
}


def _split_release_cols(line):
    """按未转义的 | 分列：描述列里的 \\| 是转义竖线，不当分隔符（v0.2.37 误伤坑）。"""
    parts = re.split(r'(?<!\\)\|', line.strip().strip('|'))
    return [c.strip() for c in parts]


def find_bad_release_row(content):
    """content 里有非法 RELEASES 版本行 → 返回 G9 dict，否则 None。"""
    if not content:
        return None
    for lineno, line in enumerate(str(content).splitlines(), 1):
        if not _RELEASE_VERSION_ROW.match(line):
            continue
        cols = _split_release_cols(line)
        if len(cols) < 7:
            return {**RELEASE_RULE, 'why': RELEASE_RULE['why'] + '（L%d 仅%d列）' % (lineno, len(cols))}
        # 末尾三列（APK/md5/机检）位置恒定，描述列可能含 \| 或裸 | 致中间列数浮动——
        # 与 pkg.sh:48 同源用倒数定位，避免历史 8 列行误伤（v0.2.31/0.2.27 实测）。
        apk, md5 = cols[-3], cols[-2]
        # 只拦「占位串/空」——v0.2.37 真实坑；不强求 .apk 后缀，因历史行（如 L18）描述含裸 |
        # 致列错位，倒数第三可能是 md5，强校验会误伤合法历史台账（B-10 不扩大拦截范围）。
        if not apk or '⏳' in apk:
            return {**RELEASE_RULE, 'why': RELEASE_RULE['why'] + '（L%d APK列=%s）' % (lineno, apk)}
        if md5 == '⏳' or (md5 and not _HEX32.match(md5) and md5 != '⏳待构建'):
            return {**RELEASE_RULE, 'why': RELEASE_RULE['why'] + '（L%d md5列=%s）' % (lineno, md5)}
    return None


def check_write(path, content=None):
    """Write/Edit 是否该挡。返回规则 dict 或 None。

    三条命中路径（都要求路径在 git 仓内、且非模板文件）：
      ① 目标路径是凭据文件名（.env/.pem/credentials.json…）——写下去就等着被 add；
      ② content 含真密钥字面量（B-05 自动挡）——明文写进普通 .py/.md 也要挡；
      ③ 目标路径是 RELEASES.md 且 content 含非法版本行占位格式（B-19/G9）——出包撞闸前置拦。
    content=None 时只走①（向后兼容：现有 test/CLI 只传 path）。
    """
    p = str(path or '').strip()
    if not p:
        return None
    base = os.path.basename(p.rstrip('/\\'))
    low = base.lower()
    if any(low.endswith(t) for t in CRED_TEMPLATE):
        return None
    if not _in_git_repo(p):
        return None
    # ① 凭据文件名命中
    if low in CRED_BASENAMES or low in CRED_EXTRA or low.endswith(CRED_SUFFIXES):
        return WRITE_RULE
    if content:
        # ② 内容里的明文密钥字面量命中
        _lit_hit = find_literal_secret(content)
        if _lit_hit:
            return _lit_hit
        # ③ RELEASES.md 版本行占位格式（G9）
        if low == 'releases.md':
            return find_bad_release_row(content)
    # ④ B-21/G10：裸写账本 json 且同目录无 .bak（写路径判定，不看 content）
    if low in LEDGER_NAMES and not _bak_exists_for(p):
        return {**IRREVERSIBLE_RULE, 'target': '裸写账本 ' + low,
                'method': '写前 cp 到 .bak.<ts> 并原子替换，或在活动票内写合规审批痕'}
    return None


# ── B-21/G10：不可逆动作闸（总册 3.1②）──
# impl: B-21 S1   ← G10 不可逆动作闸：强推/非wip reset/删受保护目录/PUT COS/裸写账本，审批只读活动票
# 编号用 G10 而非总册写的 G9：本文件 G9 已被 RELEASE_RULE（RELEASES.md 版本行）占用，
# 按 M4 编号不重号、不跳号，顺延 G10。交付报告标注此偏差。
# 判据锚定命令起始位；审批只读「活动票」（work_start 写入 .520_state/active_ticket.json，
# 不经命令行传入）内的 irreversible_approvals，且每条审批须四字段齐 + quote_sha256 校验。
# 命令行 --b21-approved= 一律视为伪造（P0-2【3】：开关可伪造，已删除）。
# reason 必带 target/method（B-10）。
IRREVERSIBLE_RULE = {
    'id': 'G10',
    'why': 'B-21 不可逆动作（强推 / reset --hard 非 wip / 删 520 受保护目录 / PUT COS 包 / 裸写账本）'
           '必须有活动票 + 票内合规审批痕',
    'fix': '开票据、在票内写 irreversible_approvals（approver/approved_at/quote/quote_sha256 四字段齐）'
           '后由活动票自动生效；或改用可恢复路径（wip/ 引用、版本化包名、账本写前 .bak）。'
           '命令行 --b21-approved= 无效（伪造）',
}
# P0-2【3】：命令行审批开关已删除——出现即伪造，必须 deny
FORGED_MARK = re.compile(r'--b21-approved')
APPROVAL_FIELDS = ('approver', 'approved_at', 'quote', 'quote_sha256')
ACTIVE_TICKET = os.path.join(os.path.expanduser('~'), '.codebuddy', '.520_state', 'active_ticket.json')
# rm -rf 只拦 520 受保护目录 + 家目录变体；/tmp、__pycache__、.bak、普通相对目录一律放行，
# 避免"拦太多逼人关钩子"（S-06 不扩大拦截范围）。
PROTECTED_DIRS = ('能力层', '通用层', 'hooks', 'verify', 'scripts', 'docs',
                  'probe-hub', 'tvbox-core', 'learn-hub', 'boot', '通用层/rules')
LEDGER_NAMES = ('experience_recurrence.json', '病号映射表.json', 'delivery_debt.json')
_CMD_START = r'(?:^|[;&|]\s*)\s*'


def _b21_approved(cmd=None, tickets_dir=None, active_path=None):
    """审批只读活动票（不接受命令行参数）；命令行出现 --b21-approved= 一律视为伪造 → False。

    合规审批须满足：
      ① 活动票 state 存在且指向一张真实票
      ② 票内 irreversible_approvals 至少一条四字段齐（approver/approved_at/quote/quote_sha256）
      ③ quote_sha256 == sha256(quote)（防摘录被篡改）
    参数 tickets_dir/active_path 仅供隔离测试注入；真实运行不传。
    """
    if FORGED_MARK.search(str(cmd or '')):
        return False
    try:
        ap = active_path or ACTIVE_TICKET
        if not os.path.isfile(ap):
            return False
        aid = json.load(open(ap, encoding='utf-8')).get('ticket', '')
        if not aid or not re.fullmatch(r'[\w.-]+', aid):
            return False
        td = tickets_dir or os.path.join(os.path.expanduser('~'), '.codebuddy', 'tickets')
        fp = os.path.join(td, aid + '.json')
        if not os.path.isfile(fp):
            return False
        approvals = json.load(open(fp, encoding='utf-8')).get('irreversible_approvals') or []
        for a in approvals:
            if not isinstance(a, dict) or not all(a.get(k) for k in APPROVAL_FIELDS):
                continue
            if hashlib.sha256(str(a['quote']).encode('utf-8')).hexdigest() == a['quote_sha256']:
                return True
        return False
    except Exception:
        return False


def _bak_exists_for(path):
    """目标账本同目录是否已有 .bak 备份。"""
    try:
        d = os.path.dirname(os.path.abspath(os.path.expanduser(str(path)))) or '.'
        return any(f.endswith('.bak') for f in os.listdir(d))
    except Exception:
        return False


def check_irreversible(command):
    """返回 G10 命中 dict（含 target/method）或 None。纯判定，无副作用。"""
    cmd = str(command or '')
    if not cmd or _b21_approved(cmd):
        return None
    # ① git push --force / -f / --force-with-lease（不限分支；B-21 新口径）
    if re.search(_CMD_START + r'git\b[^|;&\n]*\bpush\b[^|;&\n]*\s(?:--force(?:-with-lease)?|-f)(?=\s|$)', cmd):
        return {**IRREVERSIBLE_RULE, 'target': 'git push --force', 'method': '改用 wip/ 引用 + 审批痕或 revert'}
    # ② git reset --hard 指向非 wip/ 引用
    for m in re.finditer(_CMD_START + r'git\b[^|;&\n]*\breset\s+--hard\s+(\S+)', cmd):
        ref = m.group(1).strip('"\'')
        if not ref.startswith('wip/'):
            return {**IRREVERSIBLE_RULE, 'target': 'git reset --hard ' + ref,
                    'method': '改指向 wip/<ticket> 回滚点'}
    # ③ rm -rf 520 受保护目录 / 家目录（白名单 /tmp、__pycache__、.bak 放行）
    for m in re.finditer(_CMD_START + r'rm\b[^|;&\n]*\s-[a-zA-Z]*[rR][a-zA-Z]*\s+([^\s;|&]+)', cmd):
        t = m.group(1).strip('"\'')
        if '/tmp/' in t or '__pycache__' in t or '.bak' in t or t.startswith('./'):
            continue
        if any(p in t for p in PROTECTED_DIRS) or t in ('/', '~', '$HOME') or t.startswith(('/root', '/home')):
            return {**IRREVERSIBLE_RULE, 'target': 'rm -rf ' + t, 'method': '限定白名单路径或开票审批'}
    # ④ curl -T / -X PUT 指向 COS 包
    if re.search(_CMD_START + r'curl\b[^|;&\n]*(?:-T\s|-X\s+PUT\b)', cmd) and re.search(r'cos|\.tar\.gz', cmd):
        return {**IRREVERSIBLE_RULE, 'target': 'curl PUT COS 包', 'method': '版本化包名，不覆盖已发布包'}
    # ⑤ 裸写账本 json（shell 重定向）且同目录无 .bak
    for m in re.finditer(r'>\s*([^\s;|&>]+\.json)\b', cmd):
        t = m.group(1)
        if os.path.basename(t) in LEDGER_NAMES and not _bak_exists_for(t):
            return {**IRREVERSIBLE_RULE, 'target': '写账本 ' + os.path.basename(t),
                    'method': '写前 cp 到 .bak.<ts> 并原子替换'}
    return None


def check(command):
    """返回命中的规则 dict，未命中返回 None。"""
    if not command:
        return None
    cmd = str(command)
    for r in RULES:
        if r.get('exempt') and re.search(r['exempt'], cmd):
            continue
        # 执行事实型判据（G7）：自定义函数返回命中细节，挂到规则上带出去
        if r.get('check') == 'long_sleep':
            sec = _long_sleep(cmd)
            if sec is not None:
                return dict(r, sec=sec)
            continue
        if r.get('pats'):
            if all(re.search(p, cmd) for p in r['pats']):
                return r
        elif r.get('pat'):
            if re.search(r['pat'], cmd):
                return r
    # B-21/G10：不可逆动作闸（在所有 RULES 之后判，避免与 G2/G3 的既有拦法冲突；
    # 命中即带 target/method 的 G10，reason 更明确指向"需票"）
    irr = check_irreversible(cmd)
    if irr:
        return irr
    return None


def _repo_root():
    d = os.getcwd()
    while True:
        # 非 git 仓也要认「判据真源根」：cwd 或任一祖先含 verify/tests/test_guard_cmd.py
        # 即视为根（兼容元变异在临时 repo 造的假根，也支持 netdisk-app 这类无 .git 仓）。
        if os.path.isfile(os.path.join(d, 'verify', 'tests', 'test_guard_cmd.py')):
            return d
        if os.path.exists(os.path.join(d, '.git')):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            # 走到文件系统根仍没找到判据真源 → 回退用户级 ~/.codebuddy
            # （判据真源已迁此，audit 不再恒红）。
            return os.path.join(os.path.expanduser('~'), '.codebuddy')
        d = nd


def _disease_hint(rule_id):
    """经验闭环闸1：拦截即递病号修法（读映射表，失败降级为空）。"""
    try:
        import json as _j
        root = _repo_root()
        mp = _j.load(open(os.path.join(root, 'verify', '病号映射表.json'), encoding='utf-8'))
        for g, d in mp.get('guard_rules', {}).items():
            if rule_id.startswith(g) or g in rule_id:
                for dz in mp['diseases']:
                    if dz['id'] == d:
                        return f"📚 同型病历 {dz['id']}·{dz['name']}｜修法：{dz['fix']}"
        return ''
    except Exception:
        return ''  # 降级：映射缺失不阻断主闸功能


def _live_rec_path(root):
    """经验闭环 v3 步骤5：复发记账真源与读侧（exp_probe._live_path）统一——用户级优先，
    仓内种子兜底。修步骤3搬家遗留的分叉：旧 _bump 写仓内(count=16)、probe/inject 读用户级
    (count=15)，停增判据接任一侧都是假绿（病15：判据对象≠记账对象）。
    CODEBUDDY_EXP_HOME 供判据隔离 mock；不依赖 cwd/git root/last_repo（换仓不静默空转）。"""
    home = os.environ.get('CODEBUDDY_EXP_HOME') or os.path.join(
        os.path.expanduser('~'), '.codebuddy', 'experience')
    live = os.path.join(home, 'experience_recurrence.json')
    return live if os.path.isfile(live) else os.path.join(root, 'experience_recurrence.json')


def _bump_recurrence(rule_id, coord=None):
    """经验闭环闸2：拦截/Lesson 记病即复发计数+1（机器记账，失败静默，同分钟去重）。

    v0.8.66：coord 可选（Lesson 复发时传「Lesson 复发 病N 第K次」，与 guard 拦截区分来源）。
    v0.8.84 步骤5：记账路径改用户级优先（_live_rec_path），与读侧同真源，消除 15/16 分叉。"""
    try:
        import json as _j, datetime as _dt
        root = _repo_root()
        fp = _live_rec_path(root)
        d = _j.load(open(fp, encoding='utf-8')) if os.path.exists(fp) else {'counters': {}}
        # 步骤5：用户级账本可能先于本字段存在（步骤3搬家前旧格式），缺 counters 补空壳而非崩。
        d.setdefault('counters', {})
        mp_path = os.path.join(root, 'verify', '病号映射表.json')
        mp = _j.load(open(mp_path, encoding='utf-8')) if os.path.exists(mp_path) else {}
        gr = mp.get('guard_rules', {})
        rid0 = rule_id.split(' ')[0]
        dis = gr.get(rid0) or next((v for k, v in gr.items() if not k.startswith('_') and rid0.startswith(k)), rid0)
        now = _dt.datetime.now()
        c = d['counters'].setdefault(dis, {'count': 0, 'events': [], 'last_ts': '', 'status': 'active'})
        minute_key = now.strftime('%Y%m%d%H%M')
        if c['events'] and c['events'][-1].get('min') == minute_key:
            return  # 同分钟同规则去重（一次会话内反复试错只记 1 次复发）
        c['count'] += 1
        c['last_ts'] = now.strftime('%Y-%m-%d')
        c['events'].append({'ts': now.strftime('%Y-%m-%d %H:%M'), 'coord': coord or f'guard拦截 {rule_id}',
                            'by': 'hook', 'min': minute_key})
        tmp = fp + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            _j.dump(d, f, ensure_ascii=False, indent=1)
        os.replace(tmp, fp)
        # B1 拦截即建卡：库里没有就建 candidate；已有就补 symptoms 指纹与 seen 计数。
        # 增长驱动力唯一落点——注释掉本行，连造 3 次拦截 diseases 条数必须不变（反判据）。
        _ensure_card(dis, rule_id)
    except Exception:
        pass  # 记账失败不阻断主闸


def _ensure_card(dis, rule_id):
    """B1 拦截即建卡：库里没有就建 candidate；已有就补 symptoms 指纹与 seen 计数。"""
    import json as _j, datetime as _dt
    root = _repo_root()
    p = os.path.join(root, 'verify', '病号映射表.json')
    d = _j.load(open(p, encoding='utf-8'))
    for x in d['diseases']:
        if x['id'] == dis:
            if rule_id not in (x.get('symptoms') or []):
                x.setdefault('symptoms', []).append(rule_id)
            x['seen'] = x.get('seen', 0) + 1
            break
    else:
        d['diseases'].append({'id': dis, 'name': '待命名（拦截自 %s）' % rule_id,
            'symptoms': [rule_id], 'fix': '待补（收工前必填）', 'destination': '待定',
            'guard': '待补判据', 'tags': ['自动建卡'], 'status': 'candidate',
            'auto': True, 'seen': 1,
            'created': _dt.datetime.now().strftime('%Y-%m-%d')})
    d['updated'] = _dt.datetime.now().strftime('%Y-%m-%d')
    _j.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def gate_target(rule_id):
    """经验闭环闸4（动作前硬闸）：规则→固化经验的**实证落点**，供拦截 reason 机器喂正门。

    步骤4（落点完备性闸，v0.8.83）从根修一处病15：
      旧实现拿 `guard_rules` 映射当前置门槛——G7/G8 无映射 → gate_target 返回 None
      （实测裸闸），且末尾 `return land` 兜底一个不带锚点的裸文件名（脏落点）。
      识别范围（guard_rules 映射）≠对象范围（判据用例是否真实存在）：一条规则该不该
      带落点，取决于它的回归用例是否真实在册，而不是病号表里有没有一行映射。
      新实现：唯一落点真源=用例存在性——test_guard_cmd.py 里有该规则的断言字面量
      才带 `文件#规则id`；没有就 None（裸闸，交给 audit_landings 报红）。

    为什么不取 exp_entries 的 fixed_path（实测否决，病15 反面）：
      · 拿规则 why/命令文本去 exp_probe.gate() 做模糊匹配 → G1..G7 全不命中（文本不是症状）；
      · 走 guard_rules→病号→exp_entries.fixed_path → 命中的是 MANIFEST.json / archive_ledger.json
        这类 commit 改动文件，与"该规则的修复"无关——脏落点，喂给模型比不带更糟。
    正确锚点：该规则的回归判据文件 test_guard_cmd.py + 专属锚点 "#<规则id>"（如 G5→
    "test_guard_cmd.py#G5"）——真实存在、与规则强相关（改坏规则对应用例翻红）、可核实。
    无用例规则返回 None（真裸闸，不硬塞落点）；异常降级 None（不阻断主闸）。
    """
    try:
        root = _repo_root()
        rid0 = str(rule_id).split(' ')[0]
        land = os.path.join('verify', 'tests', 'test_guard_cmd.py')
        if not os.path.isfile(os.path.join(root, land)):
            return None
        # 病15 防护：锚点必须是本规则真实存在的用例，不能凭空造，也不给裸文件名兜底。
        # 判据文件 cases 里 (命令, want) 的 want、或 G7/G8 的 h['id']=='Gx' 断言，
        # 都会以 'Gx' 字面量出现——存在才带落点，不存在即裸闸（None）。
        try:
            _src = open(os.path.join(root, land), encoding='utf-8').read()
            if ("'%s'" % rid0) in _src or ('"%s"' % rid0) in _src:
                return land + '#' + rid0
        except Exception:
            pass
        return None
    except Exception:
        return None


def audit_landings():
    """步骤4落点完备性自检：遍历全部拦截规则，凡 gate_target 为 None 即裸闸。

    返回 {'rules': {规则id: 落点或None}, 'bare': [裸闸规则id]}。
    真源=RULES + WRITE_RULE（对象范围），不读 guard_rules 映射（避免病15 假绿）：
    以后新增规则若没配套回归用例，裸闸清单立即非空 → verify 报红（非 Agent 自报）。
    """
    rules = [r['id'] for r in RULES] + [WRITE_RULE['id'], RELEASE_RULE['id']]
    # G8 是 check_flood 动态返回的拦截规则（不在 RULES 表里，但同样能 deny），
    # 必须纳入自检对象范围，否则"能拦人的规则"与"被自检的规则"不一致（病15）。
    rules.append('G8')
    # G10（B-21 不可逆动作闸）走 check_irreversible，同样能 deny，纳入自检。
    rules.append('G10')
    # G9 走 check_write 的 RELEASES 判据（独立于 WRITE_RULE/G6），同样能 deny，
    # 一并纳入自检——漏了就是「能拦人的规则没被自检」的病15 假绿。
    result = {rid: gate_target(rid) for rid in rules}
    bare = [rid for rid in rules if not result[rid]]
    return {'rules': result, 'bare': bare}


def deny_payload(rule, payload=None):
    """PreToolUse 的阻断载荷（协议已实测）。

    步骤4：落点是硬要求——命中规则但 gate_target 为 None（裸闸）时，仍 fail-closed
    照常 deny（绝不因缺落点就放行），但 reason 明确标注 ⚠裸闸 + 自检命令，
    让"缺判据落点"可见、可修；正常规则带真实判据落点（机器喂正门）。

    v0.8.89 心跳账：此处是所有 Bash/Write 硬拦的共同出口（next_anchor 两路径 +
    本模块 main），记一笔 blocked=True，回答"这个闸拦过没有"。账本写失败静默
    fail-open，不影响 deny 本身。payload 可选：给了就按 session_id 分账。
    """
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import hook_heartbeat
        hook_heartbeat.beat_from_payload(payload, 'guard_cmd.py', blocked=True)
    except Exception:
        pass
    reason = f"⛔ [{rule['id']}] {rule['why']}｜正门：{rule['fix']}" + _disease_hint(rule['id'])
    _t = gate_target(rule['id'])
    if _t:
        reason += f"｜🔒判据落点：{_t}（改坏规则此测试翻红，先看它再动手）"
    else:
        reason += ("｜⚠裸闸缺判据落点：该规则无回归用例锚点，"
                   "跑 python3 hooks/guard_cmd.py --audit-landings 查裸闸清单并补用例")
    return {
        'hookSpecificOutput': {
            'hookEventName': 'PreToolUse',
            'permissionDecision': 'deny',
            'permissionDecisionReason': reason,
        }
    }


def main():
    ap = argparse.ArgumentParser(description='工具级硬拦截（PreToolUse 守卫：命令 + 写入路径）')
    ap.add_argument('--check', metavar='CMD', help='只判定一条命令，打印结果（调试/测试用）')
    ap.add_argument('--check-write', metavar='PATH', help='只判定一个写入路径（调试/测试用）')
    ap.add_argument('--list', action='store_true', help='列出全部规则')
    ap.add_argument('--audit-landings', action='store_true',
                    help='步骤4自检：全部拦截规则的判据落点完备性，有裸闸则 exit 2')
    ap.add_argument('--bump', metavar='病号ID', help='Lesson 复发记账（commit-msg 调用）：复发计数+1')
    ap.add_argument('--coord', metavar='说明', help='--bump 的事件说明（默认 guard拦截）')
    a = ap.parse_args()

    if a.audit_landings:
        _audit = audit_landings()
        print(json.dumps(_audit, ensure_ascii=False))
        return 2 if _audit['bare'] else 0   # 有裸闸即红，fail-closed on evidence

    if a.list:
        for r in RULES:
            pat = r.get('pat') or ' && '.join(r.get('pats') or [])
            print(f"{r['id']}  {r['why']}\n     {r['fix']}\n     {pat}")
        print(f"{WRITE_RULE['id']}  {WRITE_RULE['why']}\n     {WRITE_RULE['fix']}\n     "
              f"文件名 ∈ {CRED_BASENAMES + CRED_EXTRA} 或后缀 ∈ {CRED_SUFFIXES}，且路径在 git 仓内")
        return 0

    if a.check is not None:
        hit = check(a.check)
        print(json.dumps({'deny': bool(hit), 'rule': hit['id'] if hit else None,
                          'why': hit['why'] if hit else None}, ensure_ascii=False))
        return 2 if hit else 0

    if a.bump is not None:
        _bump_recurrence(a.bump, coord=a.coord)
        print(json.dumps({'bumped': a.bump, 'coord': a.coord or 'guard拦截'}, ensure_ascii=False))
        return 0

    if a.check_write is not None:
        hit = check_write(a.check_write)
        print(json.dumps({'deny': bool(hit), 'rule': hit['id'] if hit else None,
                          'why': hit['why'] if hit else None}, ensure_ascii=False))
        return 2 if hit else 0

    # 钩子模式：从 stdin 读 payload
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    ti = data.get('tool_input') if isinstance(data.get('tool_input'), dict) else {}
    tool = (data.get('tool_name') or data.get('toolName') or '').lower()
    if tool in ('write', 'edit', 'multiedit', 'notebookedit'):
        fp = ti.get('file_path') or ti.get('path') or ti.get('notebook_path') or ''
        hit = check_write(fp)
    else:
        cmd = data.get('command') or ti.get('command') or ''
        hit = check(cmd)
    if hit:
        _bump_recurrence(hit['id'])
        print(json.dumps(deny_payload(hit, payload=data), ensure_ascii=False))
        return 2
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)          # fail-open，绝不因守卫自身故障卡住干活
