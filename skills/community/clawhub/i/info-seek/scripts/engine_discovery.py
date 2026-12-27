#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine_discovery.py — 引擎发现 + 声明式契约归一 + 候选池（M4 · mod-v1.3.0）

「发现只是入口，不是信任」：
    discover → normalize → validate(SSRF/协议) → 候选池(cold 起步) → 人工 promote → export-profile → M2 消费

发现源：
    ① MCP tools/list（平台能力发现）
    ② public_apis_catalog（公开 API 目录）
    ③ 用户声明式模板（JSON）

安全边界（硬性）：
    - 只接受声明式契约，**不含任何 code/cmd 字段**（stdio cmd 一律拒绝）
    - URL 仅 https；localhost / 私网 / 回环 / 链路本地 / 元数据地址 / 非 http(s) 协议一律拒绝
    - 不动态 import/eval；不自动调用未知端点（probe 仅显式触发）
    - 不自动写 router/tiering/platform-profiles（导出片段，人工确认）

零回归：不修改 engine_router / engine_lifecycle / engine_tiering / pipeline / platform_adapter。

CLI：
  python -m engine_discovery scan-mcp [--profile standard-mcp] [--dry-run]
  python -m engine_discovery scan-tools tools.json
  python -m engine_discovery scan-catalog --keyword "search engine" --limit 20
  python -m engine_discovery add template.json
  python -m engine_discovery list [--status validated]
  python -m engine_discovery promote <id> / reject <id> [--reason ...]
  python -m engine_discovery prune [--drop-rejected]
  python -m engine_discovery export-profile <id>
  python -m engine_discovery report

复核（并入 M3 节奏）：`recheck_candidates()` 由 `engine_tier_cron.py` 默认阶段调用，
    试调 1 次 + 质量分（0-100），连续失败可选自动 reject（--auto-reject-fails N）。
"""
import hashlib
import ipaddress
import json
import os
import re
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).parent.parent
CAND_PATH = Path(os.environ.get('INFOSEEK_CANDIDATES_PATH')
                 or (ROOT / 'references' / 'engine-candidates.json'))
_AUDIT_PATH = Path(os.environ.get('INFOSEEK_DATA_DIR')
                   or (Path.home() / '.infoseek')) / 'engine-discovery.audit.log'

MAX_CANDIDATES = int(os.environ.get('INFOSEEK_DISCOVERY_MAX', '200') or 200)
MAX_URL_LEN = 2048
CAND_REVIEW_TTL = int(os.environ.get('INFOSEEK_DISCOVERY_REVIEW_TTL', '86400') or 86400)
DISCOVERY_PROBE_TIMEOUT = float(os.environ.get('INFOSEEK_DISCOVERY_PROBE_TIMEOUT', '5') or 5)
_SLUG_RE = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
_SEARCH_HINT = ('search', 'query', 'web', '检索', '搜索')

# 内网/保留段（字面 IP 判定；域名不做 DNS 解析，避免触发网络）
_PRIVATE_NETS = tuple(ipaddress.ip_network(n) for n in (
    '10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '127.0.0.0/8',
    '169.254.0.0/16', '0.0.0.0/8', '100.64.0.0/10', '192.0.0.0/24',
    '192.0.2.0/24', '198.18.0.0/15', '198.51.100.0/24', '203.0.113.0/24',
    '224.0.0.0/4', '240.0.0.0/4',
))
_BAD_HOSTS = {'localhost', 'localhost.localdomain', 'metadata.google.internal',
              'metadata', 'instance-data', '169.254.169.254'}

_CACHE = {'mtime': None, 'data': None}
_WRITE_LOCK = threading.Lock()
_LOCK_PATH = CAND_PATH.parent / '.engine-candidates.lock'


# ─────────────────────────── 存储 / 并发 ───────────────────────────

@contextmanager
def _rw_guard():
    with _WRITE_LOCK:
        lf = None
        try:
            _LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
            lf = open(_LOCK_PATH, 'a+')
            try:
                import fcntl
                fcntl.flock(lf, fcntl.LOCK_EX)
            except ImportError:
                pass
        except Exception:
            lf = None
        _CACHE['mtime'] = None
        _CACHE['data'] = None
        try:
            yield
        finally:
            if lf is not None:
                try:
                    import fcntl
                    fcntl.flock(lf, fcntl.LOCK_UN)
                except ImportError:
                    pass
                lf.close()


def _load() -> dict:
    try:
        m = CAND_PATH.stat().st_mtime_ns
    except Exception:
        return {'_meta': {'schema': 1}, 'candidates': {}}
    if _CACHE['data'] is not None and _CACHE['mtime'] == m:
        return _CACHE['data']
    try:
        data = json.loads(CAND_PATH.read_text(encoding='utf-8'))
        if not isinstance(data, dict):
            data = {}
    except Exception:
        data = {}
    data.setdefault('_meta', {'schema': 1})
    data.setdefault('candidates', {})
    _CACHE['data'] = data
    _CACHE['mtime'] = m
    return data


def _atomic_write(data: dict):
    CAND_PATH.parent.mkdir(parents=True, exist_ok=True)
    data.setdefault('_meta', {})['schema'] = 1
    data['_meta']['updated'] = time.strftime('%Y-%m-%dT%H:%M:%S')
    fd, tmp = tempfile.mkstemp(dir=str(CAND_PATH.parent),
                              prefix='.engine-candidates.', suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, CAND_PATH)
        _CACHE['mtime'] = None
        _CACHE['data'] = None
    finally:
        if os.path.exists(tmp):
            try:
                os.unlink(tmp)
            except OSError:
                pass


def _audit(action, cid, before, after, source='cli', extra=None):
    try:
        _AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
        rec = {'ts': time.strftime('%Y-%m-%dT%H:%M:%S'), 'action': action,
               'id': cid, 'before': before, 'after': after, 'source': source}
        if extra:
            rec.update(extra)
        with open(_AUDIT_PATH, 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    except Exception:
        pass


# ─────────────────────────── SSRF / 契约校验 ───────────────────────────

def check_url(url: str):
    """URL 安全校验 → (ok, reason)。仅 https；禁私网/回环/元数据/凭据。"""
    if not url or len(url) > MAX_URL_LEN:
        return False, 'url_missing_or_too_long'
    try:
        p = urlparse(url)
    except Exception:
        return False, 'url_parse_error'
    if p.scheme not in ('http', 'https'):
        return False, 'scheme_not_allowed'
    host = (p.hostname or '').strip().lower()
    if not host:
        return False, 'no_host'
    if host in _BAD_HOSTS or host.endswith(('.localhost', '.local', '.internal')):
        return False, 'blocked_host'
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None
    if ip is not None:
        if (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
                or ip.is_multicast or ip.is_unspecified
                or any(ip in net for net in _PRIVATE_NETS if net.version == ip.version)):
            return False, 'private_ip'
    if p.scheme != 'https':
        return False, 'http_not_allowed'
    if p.username or p.password:
        return False, 'userinfo_forbidden'
    return True, ''


def validate_candidate(c: dict):
    """契约校验 → (ok, reason)。"""
    if not isinstance(c, dict):
        return False, 'not_object'
    name = str(c.get('name') or '').strip().lower()
    if not _SLUG_RE.match(name) or len(name) > 64:
        return False, 'bad_name'
    typ = c.get('type')
    if typ not in ('mcp_tool', 'http_api'):
        return False, 'bad_type'
    ep = c.get('endpoint') or {}
    if not isinstance(ep, dict):
        return False, 'bad_endpoint'
    tr = ep.get('transport') or ('stdio' if typ == 'mcp_tool' else 'http')
    if tr not in ('stdio', 'http'):
        return False, 'bad_transport'
    if ep.get('cmd'):
        return False, 'stdio_cmd_forbidden'   # 禁止任意命令执行
    if tr == 'stdio':
        tool = str(ep.get('tool') or '').strip()
        if not tool or len(tool) > 128:
            return False, 'missing_tool'
        return True, ''
    return check_url(str(ep.get('url') or '').strip())


def _slug(text: str) -> str:
    s = re.sub(r'[^a-z0-9]+', '-', str(text or '').strip().lower()).strip('-')
    s = re.sub(r'-{2,}', '-', s)
    return s[:48] or 'engine'


def _sig(c: dict) -> str:
    ep = c.get('endpoint') or {}
    key = f"{c.get('type')}|{ep.get('transport')}|{ep.get('url')}|{ep.get('tool')}"
    return hashlib.sha1(key.encode('utf-8')).hexdigest()[:12]


def _make_id(name: str, c: dict) -> str:
    return f"{name}-{_sig(c)[:6]}"


def normalize_candidate(raw: dict, source: str = 'template') -> dict:
    """宽松归一为声明式契约（无 code 字段）。"""
    raw = raw if isinstance(raw, dict) else {}
    name = _slug(raw.get('name') or raw.get('title') or 'engine')
    typ = raw.get('type') or ('mcp_tool' if raw.get('tool') else 'http_api')
    if typ not in ('mcp_tool', 'http_api'):
        typ = 'http_api'
    ep = dict(raw.get('endpoint') or {})
    if raw.get('tool') and not ep.get('tool'):
        ep['tool'] = str(raw['tool'])
    if raw.get('url') and not ep.get('url'):
        ep['url'] = str(raw['url'])
    ep.setdefault('transport', 'stdio' if typ == 'mcp_tool' else 'http')
    params = dict(raw.get('params') or {})
    params.setdefault('query', 'query')
    params.setdefault('max_results', 'max_results')
    c = {'name': name, 'type': typ, 'source': source,
         'endpoint': {k: ep.get(k, '') for k in ('transport', 'url', 'tool')},
         'params': params,
         'auth': raw.get('auth') or 'none', 'cost': raw.get('cost') or '$0',
         'status': 'pending', 'tier': 'cold', 'score': int(raw.get('score') or 0),
         'reason': '', 'discovered_at': int(time.time()), 'validated_at': 0}
    c['id'] = _make_id(name, c)
    return c


# ─────────────────────────── 发现源（H1） ───────────────────────────

def _looks_like_search(tool: dict) -> bool:
    nm = str(tool.get('name') or '').lower()
    desc = str(tool.get('description') or '').lower()
    schema = json.dumps(tool.get('inputSchema') or {}).lower()
    return (any(k in nm for k in ('search', 'query', 'web'))
            or any(k in desc for k in _SEARCH_HINT)
            or '"query"' in schema or '"q"' in schema)


def _infer_params(tool: dict) -> dict:
    props = ((tool.get('inputSchema') or {}).get('properties') or {})
    keys = [str(k) for k in props.keys()]
    q = next((k for k in keys if k.lower() in ('query', 'q', 'search_query')), 'query')
    m = next((k for k in keys if k.lower() in ('max_results', 'limit', 'num', 'count')), 'max_results')
    return {'query': q, 'max_results': m}


def discover_from_tools(tools, transport: str = 'stdio', source: str = 'mcp_tools') -> list:
    """MCP tools/list → 候选（过滤非 search 工具）。"""
    out = []
    for t in (tools or []):
        if not isinstance(t, dict) or not _looks_like_search(t):
            continue
        out.append(normalize_candidate({
            'name': _slug(t.get('name')), 'type': 'mcp_tool',
            'endpoint': {'transport': transport, 'tool': str(t.get('name') or '')},
            'params': _infer_params(t)}, source=source))
    return out


def discover_from_catalog(keyword: str = 'search', limit: int = 20,
                          search_fn=None, source: str = 'catalog') -> list:
    """public_apis_catalog → 候选（http_api）。"""
    if search_fn is None:
        try:
            from public_apis_catalog import search_free_api as search_fn
        except Exception:
            try:
                from scripts.public_apis_catalog import search_free_api as search_fn  # type: ignore
            except Exception:
                return []
    try:
        entries = search_fn(keyword=keyword, limit=limit) or []
    except Exception:
        return []
    out = []
    for e in entries:
        if not isinstance(e, dict):
            continue
        url = e.get('url') or e.get('link') or e.get('href')
        if not url:
            continue
        auth = str(e.get('auth') or 'none')
        out.append(normalize_candidate({
            'name': _slug(e.get('name')), 'type': 'http_api',
            'endpoint': {'transport': 'http', 'url': str(url)},
            'auth': 'none' if auth.lower() in ('no', 'none', '') else 'key',
            'cost': '$0'}, source=source))
    return out


# ─────────────────────────── 候选池（H2-H4） ───────────────────────────

def add_candidate(raw, source: str = 'template', dry_run: bool = False) -> dict:
    """归一 + 校验 + 去重 + 限额 + 入池（状态 validated/rejected）。"""
    c = raw if isinstance(raw, dict) and raw.get('id') and raw.get('status') else \
        normalize_candidate(raw, source=source)
    ok, reason = validate_candidate(c)
    c['status'] = 'validated' if ok else 'rejected'
    c['reason'] = reason
    c['tier'] = 'cold'          # 候选一律 cold 起步（发现≠信任）
    c['validated_at'] = int(time.time()) if ok else 0
    if dry_run:
        return {'ok': True, 'dry_run': True, 'candidate': c}
    with _rw_guard():
        data = _load()
        cands = data['candidates']
        for k, v in cands.items():
            if k == c['id'] or _sig(v) == _sig(c):
                return {'ok': False, 'duplicate': True, 'id': k,
                        'status': v.get('status'), 'candidate': v}
        if len(cands) >= MAX_CANDIDATES:
            return {'ok': False, 'full': True, 'reason': 'candidate_limit',
                    'limit': MAX_CANDIDATES}
        cands[c['id']] = c
        _atomic_write(data)
    _audit('add', c['id'], None, c['status'], source, {'reason': reason})
    return {'ok': True, 'id': c['id'], 'status': c['status'],
            'reason': reason, 'candidate': c}


def add_many(items, source: str = 'mcp_tools') -> dict:
    """批量入池（逐条独立；返回统计）。"""
    res = {'added': 0, 'validated': 0, 'rejected': 0, 'duplicate': 0, 'full': 0}
    for it in items or []:
        r = add_candidate(it, source=source)
        if r.get('duplicate'):
            res['duplicate'] += 1
        elif r.get('full'):
            res['full'] += 1
        elif r.get('ok'):
            res['added'] += 1
            res['validated' if r['status'] == 'validated' else 'rejected'] += 1
    return res


def get_candidate(cid: str):
    return (_load().get('candidates') or {}).get(cid)


def list_candidates(status: str = None) -> list:
    items = list((_load().get('candidates') or {}).values())
    if status:
        items = [c for c in items if c.get('status') == status]
    return sorted(items, key=lambda c: (-int(c.get('score') or 0), c.get('id', '')))


def promote(cid: str, source: str = 'cli') -> dict:
    """validated → active（pending/rejected 不可直接晋级）。"""
    with _rw_guard():
        data = _load()
        c = (data.get('candidates') or {}).get(cid)
        if not c:
            raise ValueError(f'候选不存在: {cid}')
        if c.get('status') != 'validated':
            raise ValueError(f"仅 validated 可晋级（当前 {c.get('status')}）")
        before = c['status']
        c['status'] = 'active'
        c['tier'] = 'cold'
        _atomic_write(data)
    _audit('promote', cid, before, 'active', source)
    return {'ok': True, 'id': cid, 'status': 'active', 'tier': 'cold'}


def reject(cid: str, reason: str = '', source: str = 'cli') -> dict:
    with _rw_guard():
        data = _load()
        c = (data.get('candidates') or {}).get(cid)
        if not c:
            raise ValueError(f'候选不存在: {cid}')
        before = c.get('status')
        c['status'] = 'rejected'
        if reason:
            c['reason'] = reason
        _atomic_write(data)
    _audit('reject', cid, before, 'rejected', source, {'reason': reason})
    return {'ok': True, 'id': cid, 'status': 'rejected'}


def prune(drop_rejected: bool = False, source: str = 'cli') -> dict:
    """清理：drop_rejected=True 删除 rejected 项。"""
    removed = []
    with _rw_guard():
        data = _load()
        cands = data.get('candidates') or {}
        if drop_rejected:
            for k in [k for k, v in cands.items() if v.get('status') == 'rejected']:
                cands.pop(k, None)
                removed.append(k)
        _atomic_write(data)
    if removed:
        _audit('prune', ','.join(removed[:10]), 'rejected', 'deleted', source,
               {'count': len(removed)})
    return {'ok': True, 'removed': removed, 'count': len(removed)}


def export_profile(cid: str) -> dict:
    """active 的 mcp_tool 候选 → M2 platform-profiles 片段（不落盘，人工确认）。"""
    c = get_candidate(cid)
    if not c:
        raise ValueError(f'候选不存在: {cid}')
    if c.get('status') != 'active':
        raise ValueError(f"仅 active 可导出（当前 {c.get('status')}）")
    if c.get('type') != 'mcp_tool':
        raise ValueError('仅 mcp_tool 可导出 profile（http_api 需适配器）')
    ep = c.get('endpoint') or {}
    prof = {
        'name': c['name'],
        'provider': 'discovered-mcp',
        'transport': {'type': 'stdio', 'cmd_env': 'INFOSEEK_MCP_CMD', 'cmd': ''},
        'discover': {'match': {'name_regex': '^' + re.escape(ep.get('tool', '')) + '$'}},
        'args': {'query': [c['params']['query']], 'max_results': [c['params']['max_results']]},
        'call': {'mode': 'direct_tool'},
    }
    return {'profile_key': c['name'], 'profile': prof,
            'note': '人工确认后追加到 references/platform-profiles.json 的 profiles 下'}


# ─────────────────────────── 试调复核 / 质量分（并入 M3 节奏） ───────────────────────────

def _router_probe_http(url: str, timeout: float) -> bool:
    """复用 engine_router.probe_http（net_probe 真源）；不可用 → False。"""
    try:
        from engine_router import probe_http
    except Exception:
        try:
            from scripts.engine_router import probe_http  # type: ignore
        except Exception:
            return False
    try:
        ok, _, _ = probe_http(url, timeout)
        return bool(ok)
    except Exception:
        return False


def _probe_http_candidate(c: dict, timeout: float) -> dict:
    """HTTP 候选探针：可达即通过（count=0 → 线索级 40 分）。"""
    url = str((c.get('endpoint') or {}).get('url') or '')
    if not url:
        return {'ok': False, 'count': 0, 'results': []}
    return {'ok': _router_probe_http(url, timeout), 'count': 0, 'results': []}


def _open_profile_channel():
    """配置了 INFOSEEK_PLATFORM_PROFILE 时开一个 M2 通用通道（health 通过才算可用）。"""
    prof = os.environ.get('INFOSEEK_PLATFORM_PROFILE', '').strip()
    if not prof:
        return None
    try:
        from platform_adapter import _make_profile_channel
    except Exception:
        try:
            from scripts.platform_adapter import _make_profile_channel  # type: ignore
        except Exception:
            return None
    try:
        ch = _make_profile_channel(prof)
        return ch if ch.health() else None
    except Exception:
        return None


def _probe_mcp_candidate(ch, c: dict) -> dict:
    """MCP 候选探针：经 profile 通道试调 1 次，按真实结果计分。"""
    try:
        res = ch.search('infoseek discovery probe', 5) or []
        return {'ok': bool(res), 'count': len(res), 'results': res}
    except Exception:
        return {'ok': False, 'count': 0, 'results': []}


def build_default_probes(candidates=None, timeout=None, mcp_channel=None) -> dict:
    """按候选类型生成默认探针（P0）：http_api→可达探测；mcp_tool→profile 试调。

    无可用探针的候选不进入返回 dict，由 recheck_candidates 记 skipped（语义不变）。
    """
    t = DISCOVERY_PROBE_TIMEOUT if timeout is None else float(timeout)
    items = candidates
    if items is None:
        items = [c for c in list_candidates() if c.get('status') in ('validated', 'active')]
    ch = mcp_channel if mcp_channel is not None else _open_profile_channel()
    probes = {}
    for c in items or []:
        cid = c.get('id')
        if not cid:
            continue
        typ = c.get('type')
        if typ == 'http_api':
            probes[cid] = (lambda cc, _t=t: _probe_http_candidate(cc, _t))
        elif typ == 'mcp_tool' and ch is not None:
            probes[cid] = (lambda cc, _ch=ch: _probe_mcp_candidate(_ch, cc))
    return probes


def quality_score(ok: bool, count: int = 0, with_url: int = 0) -> int:
    """质量分 0-100：通过=40 基础；有效条数每条 +4（≤40）；带 url 比例最高 +20。"""
    if not ok:
        return 0
    c = min(max(int(count or 0), 0), 10)
    s = 40 + c * 4
    total = max(int(count or 0), 0)
    if total > 0:
        s += int(20 * min(max(int(with_url or 0), 0), total) / total)
    return int(min(100, s))


def _eval_probe(out) -> dict:
    """probe 返回宽容解析 → {ok,count,with_url}。"""
    if isinstance(out, bool):
        return {'ok': out, 'count': 0, 'with_url': 0}
    if isinstance(out, dict):
        results = out.get('results') or out.get('hits') or []
        count = int(out.get('count') or len(results) or 0)
        wu = sum(1 for h in results if isinstance(h, dict) and h.get('url'))
        return {'ok': bool(out.get('ok', count > 0)), 'count': count, 'with_url': wu}
    return {'ok': False, 'count': 0, 'with_url': 0}


def recheck_candidates(probe_fns: dict = None, if_due: int = None, dry_run: bool = False,
                       auto_reject_fails: int = 0, max_items: int = 50,
                       source: str = 'tier_cron') -> dict:
    """复核 validated/active 候选：试调 1 次 + 质量分 + 证据累积（并入 M3 复核节奏）。

    - 仅 status ∈ {validated, active}
    - TTL 门控（默认 CAND_REVIEW_TTL）；无 probe_fn → skipped（不改证据）
    - 连续失败达 auto_reject_fails → rejected（opt-in，默认 0 不自动）
    """
    if_due = CAND_REVIEW_TTL if if_due is None else int(if_due)
    now = int(time.time())
    snap = (_load().get('candidates') or {})
    targets = [cid for cid, c in snap.items()
               if c.get('status') in ('validated', 'active')
               and (if_due <= 0 or now - int(c.get('last_review', 0)) >= if_due)][:max_items]
    res = {'checked': [], 'passed': [], 'failed': [], 'skipped': [], 'rejected': []}
    for cid in targets:
        c = get_candidate(cid)
        if not c:
            continue
        probe = (probe_fns or {}).get(cid) or (probe_fns or {}).get(c.get('name'))
        if probe is None:
            res['skipped'].append(cid)
            continue
        if dry_run:
            res['checked'].append(cid)
            continue
        try:
            r = _eval_probe(probe(c))
        except Exception:
            r = {'ok': False, 'count': 0, 'with_url': 0}
        with _rw_guard():
            data = _load()
            cc = (data.get('candidates') or {}).get(cid)
            if not cc:
                continue
            t = int(time.time())
            cc['last_review'] = t
            cc['review_count'] = int(cc.get('review_count', 0)) + 1
            if r['ok']:
                cc['ok_streak'] = int(cc.get('ok_streak', 0)) + 1
                cc['fail_streak'] = 0
                cc['score'] = quality_score(True, r['count'], r['with_url'])
                cc['verified_at'] = t
                cc['tier'] = 'cold'   # 发现项仍 cold，升格由 M3 复核/人工决定
            else:
                cc['fail_streak'] = int(cc.get('fail_streak', 0)) + 1
                cc['ok_streak'] = 0
                cc['score'] = 0
                if auto_reject_fails and cc['fail_streak'] >= int(auto_reject_fails):
                    cc['status'] = 'rejected'
                    cc['reason'] = 'auto_reject_after_failures'
                    res['rejected'].append(cid)
            _atomic_write(data)
        res['checked'].append(cid)
        (res['passed'] if r['ok'] else res['failed']).append(cid)
    if res['checked']:
        _audit('recheck', ','.join(res['checked'][:10]), None,
               {'passed': len(res['passed']), 'failed': len(res['failed']),
                'rejected': len(res['rejected'])}, source)
    return res


def report() -> dict:
    items = list_candidates()
    by = {}
    for c in items:
        by[c.get('status', '?')] = by.get(c.get('status', '?'), 0) + 1
    return {'total': len(items), 'by_status': by,
            'limit': MAX_CANDIDATES,
            'sources': {s: sum(1 for c in items if c.get('source') == s)
                        for s in ('mcp_tools', 'catalog', 'template')}}


# ─────────────────────────── CLI ───────────────────────────

def _cli(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ('list', 'report'):
        print(json.dumps(report() if (not args or args[0] == 'report')
                         else list_candidates(), ensure_ascii=False, indent=2))
        return 0
    cmd, rest = args[0], [a for a in args[1:] if not a.startswith('--')]
    flags = [a for a in args[1:] if a.startswith('--')]
    try:
        if cmd == 'scan-tools':
            if not rest:
                raise ValueError('usage: scan-tools <tools.json>')
            doc = json.loads(Path(rest[0]).read_text(encoding='utf-8'))
            tools = doc.get('tools') if isinstance(doc, dict) else doc
            cands = discover_from_tools(tools or [])
            print(json.dumps({'discovered': len(cands), 'result': add_many(cands, 'mcp_tools')},
                             ensure_ascii=False, indent=2))
            return 0
        if cmd == 'scan-mcp':
            # 直接连 profile 的 MCP server 拉 tools/list（延迟 import：保持模块零依赖）
            name = ''
            if '--profile' in args:
                i = args.index('--profile')
                name = args[i + 1] if i + 1 < len(args) else ''
            prof_doc = json.loads((ROOT / 'references' / 'platform-profiles.json').read_text(encoding='utf-8'))
            profiles = prof_doc.get('profiles') or {}
            if not name:
                name = 'standard-mcp' if 'standard-mcp' in profiles else next(iter(profiles), '')
            if name not in profiles:
                raise ValueError(f'未知 profile: {name}（可用: {list(profiles)}）')
            prof = profiles[name]
            from mcp_channel_base import GenericMCPChannel
            tools = GenericMCPChannel(prof).list_tools()
            if not tools:
                raise ValueError(f'profile {name} 未返回 tools/list（检查 transport 配置）')
            transport = str((prof.get('transport') or {}).get('type') or 'stdio')
            cands = discover_from_tools(tools, transport=transport, source='profile')
            if '--dry-run' in flags:
                checked = []
                for c in cands:
                    ok_, reason = validate_candidate(c)
                    c = dict(c); c['status'] = 'validated' if ok_ else 'rejected'; c['reason'] = reason
                    checked.append(c)
                print(json.dumps({'profile': name, 'tools': len(tools), 'dry_run': True,
                                  'discovered': len(checked),
                                  'validated': sum(1 for c in checked if c['status'] == 'validated'),
                                  'rejected': sum(1 for c in checked if c['status'] == 'rejected'),
                                  'items': checked}, ensure_ascii=False, indent=2))
                return 0
            print(json.dumps({'profile': name, 'tools': len(tools),
                              'discovered': len(cands), 'result': add_many(cands, 'profile')},
                             ensure_ascii=False, indent=2))
            return 0
        if cmd == 'scan-catalog':
            kw = 'search'
            if '--keyword' in args:
                i = args.index('--keyword')
                kw = args[i + 1] if i + 1 < len(args) else kw
            lim = 20
            if '--limit' in args:
                i = args.index('--limit')
                try:
                    lim = int(args[i + 1])
                except (IndexError, ValueError):
                    pass
            cands = discover_from_catalog(keyword=kw, limit=lim)
            print(json.dumps({'discovered': len(cands), 'result': add_many(cands, 'catalog')},
                             ensure_ascii=False, indent=2))
            return 0
        if cmd == 'add':
            if not rest:
                raise ValueError('usage: add <template.json>')
            raw = json.loads(Path(rest[0]).read_text(encoding='utf-8'))
            print(json.dumps(add_candidate(raw, source='template'), ensure_ascii=False, indent=2))
            return 0
        if cmd == 'promote':
            if not rest:
                raise ValueError('usage: promote <id>')
            print(json.dumps(promote(rest[0]), ensure_ascii=False))
            return 0
        if cmd == 'reject':
            if not rest:
                raise ValueError('usage: reject <id> [--reason ...]')
            reason = ''
            if '--reason' in args:
                i = args.index('--reason')
                reason = args[i + 1] if i + 1 < len(args) else ''
            print(json.dumps(reject(rest[0], reason), ensure_ascii=False))
            return 0
        if cmd == 'prune':
            print(json.dumps(prune(drop_rejected=('--drop-rejected' in flags)),
                             ensure_ascii=False, indent=2))
            return 0
        if cmd == 'export-profile':
            if not rest:
                raise ValueError('usage: export-profile <id>')
            print(json.dumps(export_profile(rest[0]), ensure_ascii=False, indent=2))
            return 0
        raise ValueError(f'未知子命令: {cmd}')
    except Exception as e:
        print(f'[engine-discovery] {e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(_cli())
