#!/usr/bin/env python3
"""secret_scan.py — 520pro 明文密钥扫描（落实 core-8 规则 5「零明文凭证」）

用法: python3 secret_scan.py [--profile default|release] [--strict] [repo_root]
检测: GitHub PAT(ghp_/github_pat_)、user:pass@host、api_key/secret/password/access_key
      赋值、拼接拆解形态（"ghp_" + "AA.."）、.git/config 残留 token。
      ★ v0.8.14（工程B）补齐行业九类：私钥块/AKIA/ASIA/xox/AIza/sk-（借鉴 Memory Palace
      pre_publish_check 模式表）；新增三级判定——
        FAIL：密钥命中 / .example.json 含真实节点 id（B1/B5）
              凭据文件（.gh_token 等）已追踪或未被忽略（2026-11-13 新判据，见 scan_credential_files）
              文件 >10MB（2026-11-13 git-as-DB 边界闸，见 scan_oversized——
              低频写/读多/小文件/结构化四条件，docs/工程纪律.md §8；
              防 179MB 生态包混进仓库那类事）
        WARN：文档个人绝对路径 / 本地 endpoint（B2/B3，--strict 升级为红，B4 分级）
来源: tvbox-eco/verify/secret_scan.py 迁移改造（去 kill-switch 依赖）。
设计要点:
- 只扫描 **git 视角** 下的文件（已追踪 + 未被 .gitignore 排除的未追踪文件），
  不扫运行时产物 —— 避免误拦业务数据。非 git 环境退化为全盘（跳 .git）。
- 额外强制扫 .git/config：bootstrap 曾踩 token 落 .git/config 的坑（e18514a 修复，
  此处兜底复查），该文件不在 git 视角文件列表里，必须单列。
- 不输出完整明文（仅掩码前后各 2-4 字符）。发现即 exit 2，verify.sh 据此记红。
- 三态纪律：本脚本自身可跑通才产出红/绿结论；异常退出由调用方记「无法判定」。
"""
import os
import re
import subprocess
import sys

# impl: B-05 S5   ← 九类凭证模式扫描（事后可见，拦不住已经写下的）
PATTERNS = [
    re.compile(r'ghp_[A-Za-z0-9]{20,}'),
    re.compile(r'github_pat_[A-Za-z0-9_]{20,}'),
    re.compile(r'https?://[^/\s:@]+:[^/\s:@]{12,}@'),  # user:pass@host
    re.compile(r'(?i)(?:api[_-]?key|secret|password|access[_-]?key)\s*[:=]\s*["\']?[A-Za-z0-9_\-]{16,}'),
    # ★ v0.8.14（工程B·B1）：补齐行业九类密钥形态（借鉴 Memory Palace pre_publish_check 模式表）
    re.compile(r'-----BEGIN (?:RSA|OPENSSH|EC|DSA|PGP) PRIVATE KEY(?: BLOCK)?-----'),
    re.compile(r'AKIA[0-9A-Z]{16}'),                       # AWS 长期凭证
    re.compile(r'ASIA[0-9A-Z]{16}'),                       # AWS 临时凭证
    re.compile(r'xox[baprs]-[A-Za-z0-9-]{10,}'),           # Slack
    re.compile(r'AIza[0-9A-Za-z_\-]{35}'),                 # Google API
    re.compile(r'sk-[A-Za-z0-9]{16,}'),                    # OpenAI 风格
]
# ★ 个人绝对路径（B2·WARN 级）：换机断链的根因不是"路径写错"，是"把本机路径当地址"。
#   动态构建（借鉴 MP build_personal_path_scan_regex）：从当前环境取前缀，不写死某台机器。
def _personal_path_re():
    homes = {os.path.expanduser('~'), '/root', '/Users'}
    roots = ['/workspace', '/home'] + sorted(h for h in homes if h)
    alt = '|'.join(re.escape(r) for r in roots if r)
    return re.compile(r'(?:^|[^\w])(' + alt + r')/[^\s"\'`)>]{2,}')
PERSONAL_PATH_RE = _personal_path_re()
# ★ 本地 endpoint/key（B3·WARN 级）：127.0.0.1:端口/私网 IP:端口 出现在文档=发布面泄露
ENDPOINT_RE = re.compile(
    r'(?<![\w.])(?:https?://)?(?:127\.0\.0\.1|localhost|10\.\d{1,3}\.\d{1,3}\.\d{1,3}'
    r'|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})'
    r':\d{2,5}(?:/[^\s"\'`)>]*)?')
# ★ 模板真值（B5·FAIL 级）：.example.json 里不该出现"像真实节点 id"的值
#   （空间节点 id 实测 22 位混合大小写 base62；模板里出现=私产进了分发件）
NODE_ID_RE = re.compile(r'\b(?=[A-Za-z0-9]{22}\b)(?=[A-Za-z0-9]*[A-Z])(?=[A-Za-z0-9]*[a-z])(?=[A-Za-z0-9]*[0-9])[A-Za-z0-9]{22}\b')
# 拼接拆解形态：k = "ghp_" + "AAAABBBB" + ...（连续明文正则漏报，针对性补强）
CONCAT_RE = re.compile(r'(?:ghp_|github_pat_)(?:"\s*\+\s*"[\w]{4,})+')
# .git/config 专用：remote URL 里夹 token（x-access-token:xxx@ / user:token@）
GITCONFIG_RE = re.compile(r'(?:x-access-token|oauth|token)\s*[:=]\s*\S{8,}|https?://[^/\s:@]+:[^/\s@]{8,}@')

# ---- 发布档（--profile release）追加模式 ----
RELEASE_PATTERNS = [
    re.compile(r'sk-[A-Za-z0-9_\-]{20,}'),                                  # OpenAI 风格
    re.compile(r'(?i)\btoken\s*[:=]\s*["\']?[A-Za-z0-9_\-\.]{20,}'),        # token=xxx
    re.compile(r'(?i)\bpass(?:word|wd)\s*[:=]\s*["\']?[A-Za-z0-9_\-\.!@#%^&*]{12,}'),
    re.compile(r'(?i)\b(?:secret|apikey|api_key|access_key|private_key)\s*[:=]\s*["\']?[A-Za-z0-9_\-\.]{16,}'),
]
RELEASE_ALLOW = re.compile(r'(?i)(your[_-]?token|xxx+|placeholder|<[^>]{2,20}>|\*\*\*|REDACTED|CHANGEME)')
# ★ 卫生项豁免（2026-11-12·工程F·A 口径，M7 有意例外）
#   历史档案里的个人路径/本地端口是"当时的现场记录"，改成中性词会让历史失真（就查不到
#   "那次是在哪台机器的哪个目录下测的"）。故这些**只按文件名模式豁免**，必须写理由；
#   活文档（SKILL.md / README / docs / 现行手册）不在此列——它们必须改文本，不许豁免。
#   判据：能被新文档命中的模式越窄越好；宽到"所有 md"就等于关掉了这条闸。
HYGIENE_EXEMPT = (
    ('CHANGELOG.md', '历史档案：记录当时的路径/端口，改了就失真'),
    ('legacy_', '历史代码快照：保留原样供对照，不参与分发运行'),
    ('references/S', '阶段经验档案（S 编号）：当时的现场记录'),
)


def hygiene_exempt(rel):
    """命中返回豁免理由，否则 None。只认文件名/路径后缀，不做内容判断。"""
    for pat, reason in HYGIENE_EXEMPT:
        if rel.endswith(pat) or pat in rel:
            return reason
    return None


# ★ RK-520-20261211-002 第二步：存量卫生项走 baseline 按【行指纹】登记，原文一个字不改。
#   baseline 每行 "<相对路径>|<该行内容 sha1 前16>"。命中=存量现场记录（当时取证，改了就失真），
#   不红；未命中=新行，照红。这是【行级】不是文件级——HYGIENE_EXEMPT 是文件级豁免（RK-002 已否决
#   用它挡历史 DLV：往已豁免文件塞新行也会过），baseline 按行指纹才能做到"存量放行、新行照红"。
BASELINE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             'secret_scan.baseline')


def load_baseline():
    """返回 set[(rel, sha1前16)]；文件不存在=空集（不豁免任何东西，fail-closed 偏严）。"""
    out = set()
    try:
        with open(BASELINE_PATH, encoding='utf-8') as f:
            for line in f:
                line = line.rstrip('\n')
                if not line or line.startswith('#'):
                    continue
                if '|' in line:
                    rel, h = line.rsplit('|', 1)
                    out.add((rel.strip(), h.strip()))
    except OSError:
        pass
    return out


def line_fp(line):
    """行内容指纹：与生成 baseline 时同一算法（sha1 utf-8 前16）。"""
    import hashlib
    return hashlib.sha1(line.encode('utf-8')).hexdigest()[:16]


# M7 有意例外（W7-B）：capability_63/v4_skills 是从 MilkCode APK 解出的上游第三方
# 只读原文资产，其中 JWT/OAuth 安全教程里出现的示例 token 字样（如
# pentest-tools/.../jwt-security.md）是原文教学内容，不是本仓凭证。只读归档、不改写
# （改写即破坏一手真源）。病15：零明文凭证判据的对象是「本仓运行时/配置凭证」，识别
# 范围不该覆盖只读第三方正文。exempt 按目录名匹配整棵子树。
# M7 有意例外（W8-D）：capability_63/runtime_assets 是从同一个 MilkCode APK 解出的
# frida-server / linux-tools arm64 只读二进制实体（225.5MB，8 文件，manifest 逐条 sha 对账）。
# 与 v4_skills 同性质——上游第三方只读归档、不改写、不参与本仓运行时；本机 amd64 未加载执行。
# 大文件闸（>10MB）的对象是「本仓状态文件/incremental 产物」（工程纪律 §8：大对象走资料库），
# 不该覆盖上游只读实体的保真归档。篡改/新增由 runtime_assets_manifest.json 的 bytes/sha 判据捕获。
SKIP_DIRS = ('.git', 'node_modules', '__pycache__', 'v4_skills', 'runtime_assets')
SCAN_EXT = ('.py', '.sh', '.json', '.md', '.yml', '.yaml', '.toml', '.env', '.txt', '.cfg', '.ini')


def mask(s):
    return s[:4] + '…' + s[-2:] if len(s) > 8 else s


# ---- 自指豁免（仅构造行/注释行，非整文件）----
# inspect_hub.py 的对抗用例里必然含伪造密钥字面量（造脏输入），行级豁免防工具自杀
SELF_EXEMPT = {'secret_scan.py'}


def is_self_sample_line(rel, line):
    """扫描器/对抗用例必然出现 'ghp_' 之类的构造字面量；只放宽构造行/注释行。"""
    base = os.path.basename(rel)
    if base == 'secret_scan.py':
        s = line.strip()
        return (s.startswith('#')
                or 're.compile' in line
                or '"ghp_" +' in line
                or '"github_pat_" +' in line)
    if base == 'inspect_hub.py':
        s = line.strip()
        return s.startswith('#') or '"ghp_" +' in line
    return False


def candidate_files(root, staged=False):
    """优先 git 视角(已追踪 + 未忽略未追踪), 退化为全盘(非 git 环境)。

    必须用 `-z` + core.quotePath=false：默认 git ls-files 会给非 ASCII 路径
    加引号转八进制，导致中文名文件全部被静默跳过（tvbox-eco 2026-11-06 实测教训）。

    ★ RK-520-20261211-002 分口（D-27 附二 v1.56）：staged=True 时范围只取
    「本次要提交的文件」(git diff --cached --name-only --diff-filter=ACM -z)，
    给 pre-commit 用；默认 staged=False 仍是全仓体检，给 verify.sh 用。
    一脚本两用必须分口，不许共用默认路径——否则"史上有过个人路径的仓永远提交不了"。
    """
    if staged:
        try:
            r = subprocess.run(
                ['git', '-C', root, '-c', 'core.quotePath=false', 'diff',
                 '--cached', '--name-only', '--diff-filter=ACM', '-z'],
                capture_output=True, text=True, timeout=30)
            if r.returncode != 0:
                return set()   # 调用方按"无法判定"处理（空集 + 显式提示）
            files = set()
            for line in r.stdout.split('\0'):
                if not line.strip():
                    continue
                full = os.path.normpath(os.path.join(root, line))
                if not any(part in set(SKIP_DIRS)
                           for part in os.path.normpath(full).replace('\\', '/').split('/')):
                    files.add(full)
            return files
        except Exception:
            return set()
    try:
        files = set()
        base = ['git', '-C', root, '-c', 'core.quotePath=false', 'ls-files', '-z']
        r1 = subprocess.run(base, capture_output=True, text=True, timeout=30)
        r2 = subprocess.run(base + ['--others', '--exclude-standard'],
                            capture_output=True, text=True, timeout=30)
        # 病15（W7-B）修复：git ls-files 分支原先绕过 SKIP_DIRS，导致只读原文资产
        # （v4_skills）及 .git/node_modules 等目录被追踪时漏过滤。按**路径段**统一排除，
        # 与 os.walk 分支的 dirs[:] 过滤语义对齐（覆盖所有文件收集路径）。
        def _skip(p):
            parts = set(os.path.normpath(p).replace('\\', '/').split('/'))
            return bool(parts & set(SKIP_DIRS))
        if r1.returncode == 0:
            for line in r1.stdout.split('\0'):
                if line.strip():
                    full = os.path.normpath(os.path.join(root, line))
                    if not _skip(full):
                        files.add(full)
        if r2.returncode == 0:
            for line in r2.stdout.split('\0'):
                if line.strip():
                    full = os.path.normpath(os.path.join(root, line))
                    if not _skip(full):
                        files.add(full)
        if files:
            return files
    except Exception:
        pass
    files = set()
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            files.add(os.path.join(dp, fn))
    return files


def is_placeholder_concat(line):
    """判断拼接构造是否为文档示例。

    注意必须对【整行】做引号分段：CONCAT_RE 从 ghp_ 中段起匹配，会把引号
    序列截歪（"ghp_" 的左引号被吃掉），在匹配片段上分段会漏判真实泄漏
    （2026-11-12 实测：k = "ghp_" + "QWERTYUIOPASDFGH" 被误判为示例）。
    规则：整行所有引号段都 <=8 字符且字符种类 <=2 → 示例，不计泄漏。
    """
    segs = re.findall(r'"([^"]*)"', line)
    if not segs:
        return False
    return all(len(x) <= 8 and len(set(x)) <= 2 for x in segs)


def scan_gitconfig(root, found):
    """兜底复查 .git/config（bootstrap token 落盘坑的防线，单列不在 git 视角内）。"""
    gc = os.path.join(root, '.git', 'config')
    if not os.path.isfile(gc):
        return False
    try:
        lines = open(gc, encoding='utf-8', errors='ignore').read().splitlines()
    except Exception:
        return False
    hit = False
    for ln, line in enumerate(lines, 1):
        if '${' in line:  # ${VAR} 是变量展开模板，非明文（bootstrap 文档化写法）
            continue
        for m in GITCONFIG_RE.finditer(line):
            found.append((f".git/config:{ln}", mask(m.group(0))))
            hit = True
    return hit


# ---- 凭据文件按**文件名**扫描（B-05 例外口径的机检，2026-11-13）----
# 为什么必须单列：内容扫描对这类文件**天生失效**——`.gh_token` 无扩展名，
# 过不了 SCAN_EXT（见下 p.endswith(SCAN_EXT)），所以哪怕它就躺在库根，PATTERNS 也
# 一次都不会打开它。实测（2026-11-13）：probe.py:6360 `token --set` 写
# SELF_DIR/.gh_token，SELF_DIR 在仓内，此前 .gitignore 无此条 → 一次 --set + add -A
# 即把 PAT 推上公网，而全绿。故此处不依赖内容、不依赖扩展名，只看文件名与 git 状态。
CRED_NAMES = ('.gh_token', '.git-credentials', '.netrc', 'id_rsa', 'id_ed25519',
              # v0.8.60：`.env` 是实际最常见的凭据载体。此前只有 guard_cmd 的 G5 按名字点名拦，
              # 但批量 add（不带文件名）拦不住——这里靠「未忽略未追踪即红」补上这个缺口。
              '.env')

# ★ 零期闸4（v0.8.83）：扩展凭证名登记真源（M1——加名字只改 JSON，不改扫描逻辑）。
# 基础六项保留在此（与 guard_cmd.CRED_BASENAMES 逐项对账，test_guard_cmd 守着）；
# 基础之外的自造名（如 cred_store.json）必须登记到 verify/cred_names.json 才纳入扫描，
# 未登记的自造名脱离防线——本闸让「登记」成为唯一正门。
CRED_REGISTRY = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             'verify', 'cred_names.json')


def load_cred_registry():
    """读扩展凭证名登记真源。返回 (extra_names, extra_suffixes, err)。
    err 非空=无法判定（文件缺失/损坏），由调用方记红，fail-closed。"""
    import json
    if not os.path.isfile(CRED_REGISTRY):
        return (), (), f'扩展凭证名登记真源缺失：{CRED_REGISTRY}'
    try:
        with open(CRED_REGISTRY, encoding='utf-8') as f:
            data = json.load(f)
        names = tuple(x for x in data.get('extra_names', []) if isinstance(x, str) and x)
        suffixes = tuple(x for x in data.get('extra_suffixes', []) if isinstance(x, str) and x)
        return names, suffixes, ''
    except Exception as e:
        return (), (), f'扩展凭证名登记真源损坏：{type(e).__name__}'


# ★ git-as-DB 边界（v0.8.30）：单文件上限——908 蓝图 §4.5 的落地判据
MAX_FILE_BYTES = 10 * 1024 * 1024


def scan_credential_files(root, found, noted):
    """凭据文件三态：已追踪=红（已进历史）／未追踪未忽略=红（随时被 add）／未追踪已忽略=合法。

    noted 里回填合法项（作为「例外已生效」的可见证据，M7 要求例外须留痕）。
    返回 True=判定成立；False=无法判定（非 git 环境/命令异常，调用方记「无法判定」）。
    """
    try:
        r = subprocess.run(['git', '-C', root, '-c', 'core.quotePath=false', 'ls-files', '-z'],
                           capture_output=True, text=True, timeout=30)
        if r.returncode != 0:
            return False
        tracked = {x for x in r.stdout.split('\0') if x.strip()}
    except Exception:
        return False
    # 零期闸4：基础六项 + JSON 登记的扩展名，合并扫描；登记真源损坏即 fail-closed。
    extra_names, _extra_sfx, reg_err = load_cred_registry()
    if reg_err:
        found.append((CRED_REGISTRY, reg_err + '（扩展凭证名防线失效，fail-closed）'))
    cred_names = set(CRED_NAMES) | set(extra_names)
    hits = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            if fn not in cred_names:
                continue
            rel = os.path.relpath(os.path.join(dp, fn), root).replace('\\', '/')
            hits.append(rel)
    for rel in hits:
        if rel in tracked:
            found.append((rel, '凭据文件已进版本库（必须移除并轮换该 token）'))
            continue
        try:
            ig = subprocess.run(['git', '-C', root, 'check-ignore', '-q', '--', rel],
                                capture_output=True, timeout=10)
        except Exception:
            return False
        if ig.returncode == 0:
            noted.append(rel)                      # 合法：在库外且被忽略（B-05 例外）
        elif ig.returncode == 1:
            found.append((rel, '凭据文件未被 .gitignore 覆盖（git add -A 会带走它）'))
        else:
            return False                           # check-ignore 异常 → 不判
    return True


def scan_oversized(root, found):
    """git-as-DB 边界闸（2026-11-13，借 908 蓝图 §4.5）：git 视角下任何文件 >10MB 即红。

    与密钥同一文件视角（candidate_files：已追踪 + 未忽略未追踪）——未追踪大文件也算，
    因为 `git add -A` 会带走它。上限 10MB：现状最大文件 probe.py 仅 0.5MB，余量 20 倍。
    """
    for p in candidate_files(root):
        try:
            sz = os.path.getsize(p)
        except OSError:
            continue
        if sz > MAX_FILE_BYTES:
            rel = os.path.relpath(p, root).replace('\\', '/')
            found.append((rel, f'文件 {sz / 1048576:.1f}MB 超 git-as-DB 上限 10MB'
                               f'（工程纪律 §8：进库须低频写/读多/小文件/结构化）'))


def main():
    argv = sys.argv[1:]
    profile = "default"
    if "--profile" in argv:
        i = argv.index("--profile")
        if i + 1 >= len(argv):
            print("用法: secret_scan.py [--profile default|release] [repo_root]", file=sys.stderr)
            sys.exit(2)
        profile = argv[i + 1]
        del argv[i:i + 2]
    if profile not in ("default", "release"):
        print(f"未知 profile: {profile}（可选 default|release）", file=sys.stderr)
        sys.exit(2)
    root = argv[0] if argv else "."
    # RK-002 第一步分口：--staged=范围（本次暂存文件）；--strict=WARN 升级红（判定强度）。
    # 两者正交可组合：pre-commit 用 --staged --strict（本次提交 + 新行红），
    # verify.sh 用 --strict（全仓体检）。"分口"指范围开关不再共用默认全仓路径，
    # 不是禁止与 strict 组合——禁止组合会让"往老单塞新行照样红"失效。
    strict = '--strict' in argv
    staged = '--staged' in argv
    for flag in ('--strict', '--staged'):
        if flag in argv:
            argv = [x for x in argv if x != flag]
    root = argv[0] if argv else "."
    baseline = load_baseline()        # RK-002 第二步：存量按行指纹放行，新行照红

    pats = list(PATTERNS) + (RELEASE_PATTERNS if profile == "release" else [])
    found = []
    exempted = []
    warns = []                        # ★ B2/B3：WARN 级（发布面卫生，不阻断）
    exempted_hygiene = []             # ★ 工程F：历史档案里的同类命中（豁免但可见）
    baseline_hits = 0                 # RK-002：命中 baseline 的存量行数（可见证据）
    for p in candidate_files(root, staged=staged):
        if not p.endswith(SCAN_EXT):
            continue
        rel = os.path.relpath(p, root).replace('\\', '/')
        # ★ INSTR-520-20261215-108 §108-2：docs/入单/ 是收单口——存的是寄件人
        #   原文。要求收件人改寄件人的信 = 破坏令的真实性（108 §1 P2 审计侧担责）。
        #   新投令的个人绝对路径由审计侧 instr_lint ⑦ 在源头拦（108 §5）。
        #   这里只收窄扫描范围，判定内核（WARN/FAIL 语义）一字未动。
        if rel == 'docs/入单' or rel.startswith('docs/入单/'):
            continue
        try:
            lines = open(p, encoding='utf-8', errors='ignore').read().splitlines()
        except Exception:
            continue
        is_md = rel.endswith(('.md', '.txt'))
        hy_ex = hygiene_exempt(rel)
        is_tpl = rel.endswith('.example.json')
        for ln, line in enumerate(lines, 1):
            if is_self_sample_line(rel, line):
                if any(x in line for x in ('ghp_', 'github_pat_')) and rel not in exempted:
                    exempted.append(rel)
                continue
            for pat in pats:
                for m in pat.findall(line):
                    s = m if isinstance(m, str) else m[0]
                    if '${' in s:  # ${...} 变量展开模板非明文
                        continue
                    if profile == "release" and RELEASE_ALLOW.search(s):
                        continue
                    found.append((f"{rel}:{ln}", mask(s)))
            for cm in CONCAT_RE.finditer(line):
                seg = cm.group(0)
                if is_placeholder_concat(line):
                    continue
                found.append((f"{rel}:{ln}", mask(seg)))
            # ★ B5：模板文件里出现真实节点 id 形态 → FAIL（私产随分发件泄露）
            #   只查 .example.json：模板是"给别人用的骨架"，不该带本机真实 id。
            if is_tpl:
                for m in NODE_ID_RE.finditer(line):
                    found.append((f"{rel}:{ln}", f'疑似真实节点id {mask(m.group(0))}'))
            # ★ B2/B3：文档里的个人路径与本地 endpoint → WARN（换机断链/发布面泄露）
            if is_md:
                bucket = exempted_hygiene if hy_ex else warns
                # RK-002 第二步：命中 baseline(行指纹)=存量现场记录，原文不改、放行；
                # 新行（指纹不在 baseline）照红。行级——往老单塞新行照样报。
                if (rel, line_fp(line)) in baseline:
                    baseline_hits += 1
                    continue
                for m in PERSONAL_PATH_RE.finditer(line):
                    bucket.append(('个人绝对路径', f"{rel}:{ln}", m.group(1) + '/…'))
                    break
                for m in ENDPOINT_RE.finditer(line):
                    bucket.append(('本地endpoint', f"{rel}:{ln}", m.group(0)[:40]))
                    break
    scan_gitconfig(root, found)
    cred_noted = []
    cred_ok = scan_credential_files(root, found, cred_noted)
    scan_oversized(root, found)
    if cred_noted:
        print(f"[豁免] 凭据文件 {len(cred_noted)} 个在库外且已被忽略："
              f"{', '.join(cred_noted)}（B-05 例外口径：可代写 0600，但不得入版本库）")
    if not cred_ok:
        print("[无法判定] 凭据文件名扫描未完成（git 不可用）——不得当作通过", file=sys.stderr)
    if exempted:
        print(f"[豁免] 扫描器自身构造行/注释行：{', '.join(sorted(set(exempted)))}")
    if found:
        print(f"✗ 发现 {len(found)} 处疑似明文密钥 [{profile}]")
        for p, s in found[:40]:
            print(f"   {p}  ->  {s}")
        sys.exit(2)
    # ★ B4：WARN/FAIL 分级——文档卫生问题只警告，不阻断；--strict 时升级为红。
    if warns:
        by_kind = {}
        for kind, loc, sample in warns:
            by_kind.setdefault(kind, []).append((loc, sample))
        print(f"[WARN] {len(warns)} 处发布面卫生问题（不阻断；--strict 升级为红）")
        for kind, items in by_kind.items():
            print(f"   · {kind} {len(items)} 处，例：{items[0][0]} -> {items[0][1]}")
        if strict:
            print("✗ --strict：WARN 视同 FAIL")
            sys.exit(2)
    if exempted_hygiene:
        by = {}
        for kind, loc, _ in exempted_hygiene:
            by[loc.rsplit(':', 1)[0]] = by.get(loc.rsplit(':', 1)[0], 0) + 1
        print(f"[豁免] 卫生项 {len(exempted_hygiene)} 处／{len(by)} 个历史档案"
              f"（M7 登记，理由见 secret_scan.py HYGIENE_EXEMPT；活文档不豁免）")
    if baseline_hits:
        print(f"[baseline] 存量卫生行 {baseline_hits} 处命中行指纹登记（原文未改；"
              f"新行照红，见 secret_scan.baseline）")
    print(f"✓ 未发现明文密钥 [{profile}]（含 .git/config 复查 + 大文件闸 ≤10MB）")
    sys.exit(0)


if __name__ == "__main__":
    main()
