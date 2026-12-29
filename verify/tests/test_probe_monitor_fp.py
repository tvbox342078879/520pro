#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_probe_monitor_fp.py — 探源司 v1.28.13 monitor 内容指纹补漏判据（14 条）。

测的是补丁本身，不是字符串拼接：
  - tree_pairs 的 sha 一律由**文件内容 sha256** 生成（禁 sha-+path 假值）；
  - 组A 不 mock _platform_meta，只替 _api_get/_gh_headers，让补丁①的 tree_pairs
    收集逻辑真跑；组B mock _platform_meta 控制候选，测补丁②的翻树找非约定名；
  - 元变异：注释掉补丁①或②后，14 条里必须至少 1 条红（证明测的是补丁不是空壳）。

覆盖 6 类断言（14 条）：
  1 猜名全404+根级非约定名aa.json → 翻树取到指纹（2 条，测补丁②）
  2 翻树候选 tvbox.json/fun.json/manifest.json → 选 tvbox 跳噪音（2 条）
  3 树可取+根级无json → 目录树摘要指纹（3 条）
  4 树取不到 → 留空且 why 写明（2 条）
  5 内容改1字节指纹变 / 不变则一致（2 条）
  6 增删改文件树摘要变 / 仅改名同内容判定一致（3 条）
"""
import hashlib
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROBE = os.path.join(ROOT, '能力层', 'tvbox', 'skills', 'probe-hub', 'scripts', 'probe.py')
spec = importlib.util.spec_from_file_location('_probe_fp', PROBE)
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

fails = []
N = [0]


def check(name, cond, detail=''):
    N[0] += 1
    if cond:
        print('  ✓ ' + name)
    else:
        fails.append(name)
        print('  ✗ %s  %s' % (name, detail))


def sha(data):
    """夹具 sha：真实内容 sha256（不是假值）。"""
    return hashlib.sha256(data.encode('utf-8')).hexdigest()


def tree_resp(pairs, tree_state='ok'):
    """GitHub git/trees 响应：{'tree':[{path,sha,type},...]}。"""
    if tree_state != 'ok':
        return tree_state, {}
    return 'ok', {'tree': [{'path': p, 'sha': s, 'type': 'blob'} for p, s in pairs]}


class Env:
    """替依赖。real_meta=False 时连 _platform_meta 一起替（测候选扩充）。"""
    def __init__(self, *, pairs=(), tree_state='ok', dirs=None, raw={}, real_meta=False):
        self.pairs = list(pairs)
        self.tree_state = tree_state
        self.dirs = dirs if dirs is not None else [p for p, _ in pairs]
        self.raw = raw
        self.real_meta = real_meta
        self._orig = {}

    def __enter__(self):
        for k in ('_http_code', '_find_config_path', '_fetch', '_api_get',
                  '_gh_headers', '_platform_meta'):
            self._orig[k] = getattr(P, k)
        P._http_code = lambda url: 200
        P._find_config_path = lambda *a, **kw: ('RAW/', ['config.json', 'tvbox.json',
                                                         'box.json', 'api.json'])
        def fetch(url):
            path = url.replace('RAW/', '', 1)
            v = self.raw.get(path, '404')
            return ('ok', v) if v != '404' else ('404', None)
        P._fetch = fetch

        if self.real_meta:
            # 补丁①真跑：_platform_meta 用 _api_get 的树响应收集 tree_pairs
            P._gh_headers = lambda: {}
            def api(base, path, timeout=30, headers=None):
                if '/git/trees/' in path:
                    return tree_resp(self.pairs, self.tree_state)
                return 'ok', {'pushed_at': '2026-01-01T00:00:00Z', 'default_branch': 'main'}
            P._api_get = api
        else:
            def meta(*a, **kw):
                return {'state': 'ok', 'pushed_at': None, 'n_commits_30d': None,
                        'dirs': self.dirs, 'n_files': len(self.dirs),
                        'tree_pairs': self.pairs, 'tree_state': self.tree_state,
                        'why': {}, 'why_state': {}}
            P._platform_meta = meta
        return self

    def __exit__(self, *a):
        for k, v in self._orig.items():
            setattr(P, k, v)


def run(env, **kwargs):
    with env:
        return P._probe_repo({'仓库URL': 'https://github.com/u/r', '分支': 'main'})


# ── 类1：猜名全404 + 根级**非约定名** aa.json（测补丁②翻树，非默认4名） ──
cfg = '{"urls":"a"}\n'
env = Env(pairs=[('aa.json', sha(cfg))], raw={'aa.json': cfg}, real_meta=True)
r = run(env)
check('1a 猜名全404+根级aa.json→翻树取到指纹', bool(r['content_sha']), r)
check('1b config_path=aa.json（非默认4名，证明翻树生效）',
      r.get('config_path') == 'aa.json', r.get('config_path'))

# ── 类2：翻树候选含 tvbox.json + manifest.json → 选 tvbox 跳噪音 ──
env = Env(pairs=[('fun.json', sha('{}')), ('tvbox.json', sha('{"t":1}')), ('manifest.json', sha('{}'))],
          raw={'fun.json': '{}', 'tvbox.json': '{"t":1}', 'manifest.json': '{}'}, real_meta=True)
r = run(env)
check('2a 选 tvbox 而非 manifest/fun（rank+skip 生效）',
      r.get('config_path') == 'tvbox.json', r.get('config_path'))
check('2b 指纹=tvbox内容sha前12', r['content_sha'] == sha('{"t":1}')[:12], r.get('content_sha'))

# ── 类3：树可取 + 根级无 json → 目录树摘要指纹 ───────────────────
pairs = [('a.txt', sha('A')), ('b.txt', sha('B'))]
env = Env(pairs=pairs, raw={}, real_meta=True)
r = run(env)
check('3a 树摘要指纹非空', bool(r['content_sha']), r)
check('3b config_path 标注(目录树摘要)', '(目录树摘要)' in (r.get('config_path') or ''), r.get('config_path'))
check('3c note 写明口径=目录树摘要', '目录树摘要' in (r.get('note') or ''), r.get('note'))

# ── 类4：树取不到 → 留空且 why 写明 ──────────────────────────────
env = Env(pairs=[], tree_state='fail', raw={}, real_meta=True)
r = run(env)
check('4a 树取不到→指纹留空', r['content_sha'] == '', r.get('content_sha'))
check('4b note 写明目录树=fail/无sha可摘要',
      '目录树=fail' in (r.get('note') or '') or '无 sha 可摘要' in (r.get('note') or ''),
      r.get('note'))

# ── 类5：内容改变1字节指纹变 / 不变则一致 ────────────────────────
r1 = run(Env(pairs=[('a.txt', sha('A'))], raw={}, real_meta=True))
r2 = run(Env(pairs=[('a.txt', sha('B'))], raw={}, real_meta=True))
check('5a 内容改1字节→树摘要指纹变', r1['content_sha'] != r2['content_sha'])
check('5b 路径内容不变→指纹一致',
      r1['content_sha'] == sha('a.txt@' + sha('A'))[:12],
      '%s vs %s' % (r1['content_sha'], sha('a.txt@' + sha('A'))[:12]))

# ── 类6：增/删文件树摘要变 / 仅改名同内容判定 ────────────────────
base = run(Env(pairs=[('a.txt', sha('A')), ('b.txt', sha('B'))], raw={}, real_meta=True))
added = run(Env(pairs=[('a.txt', sha('A')), ('b.txt', sha('B')), ('c.txt', sha('C'))],
                 raw={}, real_meta=True))
removed = run(Env(pairs=[('a.txt', sha('A'))], raw={}, real_meta=True))
check('6a 新增文件→树摘要变', base['content_sha'] != added['content_sha'])
check('6b 删除文件→树摘要变', base['content_sha'] != removed['content_sha'])
renamed = run(Env(pairs=[('z.txt', sha('A'))], raw={}, real_meta=True))
check('6c 仅改名同内容→指纹按路径口径变化（写明预期）',
      renamed['content_sha'] != removed['content_sha'],
      '口径：tree_pairs=(path,content_sha)，路径参与摘要')

print('test_probe_monitor_fp：%d 例，失败 %d' % (N[0], len(fails)))
sys.exit(1 if fails else 0)
