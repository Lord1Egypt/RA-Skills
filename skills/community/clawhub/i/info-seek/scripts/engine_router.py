#!/usr/bin/env python3
"""engine_router.py — 引擎路由（策略② · 可用性探测 + 白名单路由）（mod-v1.1.0 白名单管理）

配置级即生效，无新依赖：
  - 白名单：env INFOSEEK_ENGINE_WHITELIST（逗号分隔引擎名，如 "exa,tavily,duckduckgo-html"）
            优先于 references/engine-routes.json 的 whitelist 字段；空 = 全部放行。
  - 可用性探测：INFOSEEK_ENGINE_PROBE=1 启用（默认 off，避免搜索首查变慢）。
    免费引擎做 HTTP 连通探测（复用 probe_http 逻辑），剔除不可达引擎；
    结果落盘 ~/.infoseek/engine_routes.json（TTL=INFOSEEK_PROBE_TTL，默认 600s），
    TTL 内复用缓存，探测仅首次或过期时发生。
  - 键控引擎：白名单过滤 + key 存在性检查（无 key 直接剔除，零网络开销）。

用法（pipeline 自动调用）：
  from engine_router import route_engines
  engines = route_engines([("Exa", fn), ...])
"""
import json
import os
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).parent.parent
_CACHE_PATH = Path(os.environ.get(
    'INFOSEEK_ROUTE_CACHE', str(Path.home() / '.infoseek' / 'engine_routes.json')))

# 免费引擎 → 探测 URL（配置文件可覆盖）
_DEFAULT_PROBE_URLS = {
    'DuckDuckGo-HTML': 'https://duckduckgo.com/html/?q=test',
    'Bing-RSS': 'https://www.bing.com/search?q=test&format=rss',
    'Jina-AI': 'https://r.jina.ai/http://example.com',
    'Wikipedia': 'https://zh.wikipedia.org/wiki/Special:Search?search=test',
}

_mem_cache = {'ts': 0.0, 'data': None}  # 进程内探测结果缓存


CONFIG_PATH = ROOT / 'references' / 'engine-routes.json'
_AUDIT_PATH = Path(os.environ.get('INFOSEEK_DATA_DIR')
                   or (Path.home() / '.infoseek')) / 'engine-whitelist.audit.log'

# 合法引擎全集（与 pipeline 预置一致；新增平台在此扩展）
KNOWN_ENGINES = {
    'duckduckgo-html', 'bing-rss', 'jina-ai', 'wikipedia',
    'exa', 'tavily', 'zhipu', 'metaso', 'tinyfish', 'qveris',
    'cn-ai-web', 'workbuddy-websearch', 'workbuddy-websearch(sim)',
    'anysearch', 'mwmbl',
}
ENGINE_ALIASES = {
    'workbuddy': 'workbuddy-websearch', 'wb': 'workbuddy-websearch',
    'ddg': 'duckduckgo-html', 'bing': 'bing-rss', 'jina': 'jina-ai', 'wiki': 'wikipedia',
}

_CONFIG_CACHE = {'mtime': None, 'data': None}
_ENV_SHADOW_WARNED = False
_WRITE_LOCK = threading.Lock()
_LOCK_PATH = CONFIG_PATH.parent / '.engine-routes.lock'


@contextmanager
def _rw_guard():
    """线程锁 + POSIX 文件锁，保护 read-modify-write；锁内清缓存读最新磁盘。"""
    with _WRITE_LOCK:
        _lf = None
        try:
            _LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
            _lf = open(_LOCK_PATH, 'a+')
            try:
                import fcntl
                fcntl.flock(_lf, fcntl.LOCK_EX)
            except ImportError:
                pass  # 非 POSIX：仅线程锁
        except Exception:
            _lf = None
        _CONFIG_CACHE['mtime'] = None
        _CONFIG_CACHE['data'] = None
        try:
            yield
        finally:
            if _lf is not None:
                try:
                    import fcntl
                    fcntl.flock(_lf, fcntl.LOCK_UN)
                except ImportError:
                    pass
                _lf.close()


def _load_config() -> dict:
    """读取 engine-routes.json（mtime 感知缓存：改文件即失效重载，未改不重读）。"""
    try:
        m = CONFIG_PATH.stat().st_mtime_ns
    except Exception:
        return {'whitelist': [], 'probe': {}}
    if _CONFIG_CACHE['data'] is not None and _CONFIG_CACHE['mtime'] == m:
        return _CONFIG_CACHE['data']
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding='utf-8'))
        if not isinstance(data, dict):
            data = {'whitelist': [], 'probe': {}}
    except Exception:
        data = {'whitelist': [], 'probe': {}}
    _CONFIG_CACHE['data'] = data
    _CONFIG_CACHE['mtime'] = m
    return data


def _canon_engine(name: str) -> str:
    """引擎名归一：小写、去空白、下划线→连字符、别名展开。"""
    n = str(name or '').strip().lower().replace(' ', '-').replace('_', '-')
    return ENGINE_ALIASES.get(n, n)


def validate_engines(names):
    """返回 (valid_canon:set, invalid:list)。未知引擎拒绝。"""
    valid, invalid = set(), []
    for n in names:
        c = _canon_engine(n)
        if c in KNOWN_ENGINES:
            valid.add(c)
        else:
            invalid.append(str(n))
    return valid, invalid


def _atomic_write_config(cfg: dict) -> None:
    """原子写：同目录临时文件 + os.replace，防半写损坏。"""
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(CONFIG_PATH.parent), prefix='.engine-routes.', suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        os.replace(tmp, CONFIG_PATH)
        # 写后清缓存：防同秒内多次写 mtime 相同导致缓存不失效
        _CONFIG_CACHE['mtime'] = None
        _CONFIG_CACHE['data'] = None
    finally:
        if os.path.exists(tmp):
            try:
                os.unlink(tmp)
            except OSError:
                pass


def _audit(action: str, before, after, source: str = 'api') -> None:
    """白名单变更审计（脱敏：只记引擎名/操作/来源）。"""
    try:
        _AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
        rec = {'ts': time.strftime('%Y-%m-%dT%H:%M:%S'), 'action': action,
               'before': sorted(before or []), 'after': sorted(after or []), 'source': source}
        with open(_AUDIT_PATH, 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    except Exception:
        pass


def get_whitelist() -> list:
    """当前文件白名单（canon 归一，已排序）。"""
    return sorted({_canon_engine(n) for n in _load_config().get('whitelist', []) if str(n).strip()})


def _apply_write(valid_sorted, before, source, action):
    """锁内原子写 + 审计（调用方持 _rw_guard）。"""
    cfg = dict(_load_config())
    cfg['whitelist'] = list(valid_sorted)
    _atomic_write_config(cfg)
    _audit(action, before, valid_sorted, source)


def _load_whitelist_locked():
    """锁内读最新白名单（canon set）。"""
    return {_canon_engine(n) for n in _load_config().get('whitelist', []) if str(n).strip()}


def set_whitelist(names, allow_empty: bool = False, source: str = 'api', dry_run: bool = False) -> dict:
    """覆盖白名单（校验 + 零引擎防护 + 原子写 + 审计；并发安全）。"""
    valid, invalid = validate_engines(names)
    if invalid:
        raise ValueError(f'未知引擎: {invalid}（合法集: {sorted(KNOWN_ENGINES)}）')
    if not valid and not allow_empty:
        raise ValueError('set 后白名单为空 = 全放行（清除白名单）；如确需请 allow_empty=True')
    if dry_run:
        return {'ok': True, 'dry_run': True, 'whitelist': sorted(valid)}
    with _rw_guard():
        before = sorted(_load_whitelist_locked())
        _apply_write(sorted(valid), before, source, 'set')
    return {'ok': True, 'whitelist': sorted(valid)}


def add_engine(name: str, source: str = 'api', dry_run: bool = False) -> dict:
    """新增单个引擎（幂等；并发安全）。"""
    c = _canon_engine(name)
    if c not in KNOWN_ENGINES:
        raise ValueError(f'未知引擎: {name}（合法集: {sorted(KNOWN_ENGINES)}）')
    if dry_run:
        cur = set(get_whitelist()); cur.add(c)
        return {'ok': True, 'dry_run': True, 'whitelist': sorted(cur)}
    with _rw_guard():
        cur = _load_whitelist_locked()
        if c in cur:
            return {'ok': True, 'unchanged': True, 'whitelist': sorted(cur)}
        before = sorted(cur)
        cur.add(c)
        _apply_write(sorted(cur), before, source, 'add')
    return {'ok': True, 'whitelist': sorted(cur)}


def remove_engine(name: str, source: str = 'api', dry_run: bool = False) -> dict:
    """移除单个引擎（拒绝删空；并发安全）。"""
    c = _canon_engine(name)
    if dry_run:
        cur = set(get_whitelist()); cur.discard(c)
        if not cur:
            raise ValueError('移除后白名单为空 = 全放行；如需清空请 set [] --allow-empty')
        return {'ok': True, 'dry_run': True, 'whitelist': sorted(cur)}
    with _rw_guard():
        cur = _load_whitelist_locked()
        if c not in cur:
            return {'ok': True, 'unchanged': True, 'whitelist': sorted(cur)}
        before = sorted(cur)
        cur.discard(c)
        if not cur:
            raise ValueError('移除后白名单为空 = 全放行；如需清空请 set [] --allow-empty')
        _apply_write(sorted(cur), before, source, 'remove')
    return {'ok': True, 'whitelist': sorted(cur)}


def _warn_env_shadow() -> None:
    global _ENV_SHADOW_WARNED
    if _ENV_SHADOW_WARNED:
        return
    if _load_config().get('whitelist'):
        print('[engine] 检测到 INFOSEEK_ENGINE_WHITELIST，文件 whitelist 被忽略（env 优先）',
              file=sys.stderr)
    _ENV_SHADOW_WARNED = True


def engine_whitelist() -> set:
    """白名单引擎名集合（canon 小写）；env 优先，其次配置文件；空 = 全部放行。

    M1 治理：env 分支同样校验（未知名告警，不静默）；env 存在且文件非空时告警遮蔽。
    """
    raw = os.environ.get('INFOSEEK_ENGINE_WHITELIST', '')
    if raw:
        _warn_env_shadow()
        names = [n for n in raw.split(',') if n.strip()]
        _valid, invalid = validate_engines(names)
        if invalid:
            print(f'[engine] env 白名单含未知引擎: {invalid}（不会匹配任何引擎）', file=sys.stderr)
        return {_canon_engine(n) for n in names}
    cfg = _load_config()
    return {_canon_engine(n) for n in cfg.get('whitelist', []) if str(n).strip()}


def probe_enabled() -> bool:
    """探测开关：INFOSEEK_ENGINE_PROBE=1 优先；其次配置文件 probe.enabled；默认关。"""
    v = os.environ.get('INFOSEEK_ENGINE_PROBE', '')
    if v:
        return v not in ('0', 'false', 'False', 'no', 'off')
    return bool(_load_config().get('probe', {}).get('enabled', False))


def _probe_timeout() -> float:
    """探测超时秒：env > 配置 > 默认 5。"""
    v = os.environ.get('INFOSEEK_PROBE_TIMEOUT', '')
    if v:
        try:
            return float(v)
        except ValueError:
            pass
    return float(_load_config().get('probe', {}).get('timeout', 5.0))


def _probe_ttl() -> int:
    """探测缓存 TTL 秒：env > 配置 > 默认 600。"""
    v = os.environ.get('INFOSEEK_PROBE_TTL', '')
    if v:
        try:
            return int(v)
        except ValueError:
            pass
    return int(_load_config().get('probe', {}).get('ttl', 600))


def _probe_urls() -> dict:
    """探测 URL 表：配置文件 probe.urls 覆盖默认。"""
    urls = dict(_DEFAULT_PROBE_URLS)
    urls.update(_load_config().get('probe', {}).get('urls', {}) or {})
    return urls


def probe_http(url: str, timeout: float) -> tuple:
    """返回 (ok, elapsed, err)——GA12 起委托 net_probe 唯一真源（同构签名，严格 200）。"""
    try:
        from net_probe import probe_http as _probe
    except Exception:
        from scripts.net_probe import probe_http as _probe  # type: ignore
    return _probe(url, timeout)


def _refresh_probe_cache(force: bool = False) -> dict:
    """加载探测结果缓存（磁盘 → 内存）；过期/缺失 → 返回空。"""
    if force or not _mem_cache['data']:
        try:
            if _CACHE_PATH.exists():
                _mem_cache['data'] = json.loads(_CACHE_PATH.read_text(encoding='utf-8'))
        except Exception:
            _mem_cache['data'] = None
    data = _mem_cache['data'] or {}
    if force:
        return {}
    ts = data.get('ts', 0)
    if time.time() - ts > _probe_ttl():
        return {}
    return data.get('result', {})


def _save_probe_cache(result: dict) -> None:
    _mem_cache['data'] = {'ts': time.time(), 'result': result}
    try:
        _CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        _CACHE_PATH.write_text(json.dumps({'ts': time.time(), 'result': result},
                                          ensure_ascii=False), encoding='utf-8')
    except Exception:
        pass  # 缓存写失败不影响路由


def _probe_free(name: str) -> bool:
    """免费引擎可用性（缓存 + 探测）；不存在探测配置 → 放行。"""
    urls = _probe_urls()
    url = urls.get(name)
    if not url:
        return True
    cached = _refresh_probe_cache()
    if name in cached:
        return bool(cached[name].get('ok'))
    ok, _, _ = probe_http(url, _probe_timeout())
    cached[name] = {'ok': ok, 'ts': time.time()}
    _save_probe_cache(cached)
    return ok


def route_engines(engines: list) -> list:
    """路由过滤引擎列表：白名单 + 键控 key 检查 + 可选免费探测。返回 [(name, fn), ...]。"""
    if not engines:
        return engines
    wl = engine_whitelist()
    do_probe = probe_enabled()
    out = []
    for name, fn in engines:
        key = name.lower()
        if wl and key not in wl:
            continue  # 白名单精确控制：名单外一律剔除
        if key in ('exa', 'tavily', 'zhipu', 'metaso', 'tinyfish', 'qveris'):
            env_map = {'exa': 'EXA_API_KEY', 'tavily': 'TAVILY_API_KEY',
                       'zhipu': 'ZHIPU_API_KEY', 'metaso': 'METASO_API_KEY',
                       'tinyfish': 'TINYFISH_API_KEY', 'qveris': 'QVERIS_API_KEY'}
            if not os.environ.get(env_map[key]):
                continue  # 无 key 的键控引擎直接剔除（零网络开销）
        elif do_probe and not _probe_free(name):
            continue  # 探测确认不可达的免费引擎剔除（TTL 内复用缓存）
        out.append((name, fn))
    return out


def cli() -> int:
    """CLI：查看当前路由决策（白名单 + 探测结果）。"""
    import sys
    print('=== infoseek 引擎路由（engine_router v1.0.0 · 策略②）===')
    print(f'白名单: {sorted(engine_whitelist()) or "(空=全部放行)"}')
    print(f'探测: {"开启" if probe_enabled() else "关闭"} '
          f'(timeout={_probe_timeout()}s ttl={_probe_ttl()}s cache={_CACHE_PATH})')
    if engine_whitelist():
        print(f'键控过滤结果: {sorted(engine_whitelist())} 中保留已配置 key 者')
    for name, url in _probe_urls().items():
        if probe_enabled():
            ok, dt, err = probe_http(url, _probe_timeout())
            print(f'  {name:16s} {"✅" if ok else "❌ " + err} ({dt}s)')
        else:
            print(f'  {name:16s} (探测关闭)')
    return 0


def cli_main(argv=None) -> int:
    """CLI 子命令（M1）：list/set/add/remove/validate；无参=查看。"""
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ('view', 'show'):
        return cli()
    cmd = args[0]
    rest = args[1:]
    names = [n for a in rest if not a.startswith('-') for n in a.split(',') if n.strip()]
    dry = '--dry-run' in rest
    allow = '--allow-empty' in rest
    try:
        if cmd == 'list':
            print(json.dumps({'whitelist': get_whitelist(),
                              'env_override': bool(os.environ.get('INFOSEEK_ENGINE_WHITELIST'))},
                             ensure_ascii=False))
            return 0
        if cmd == 'validate':
            valid, invalid = validate_engines(names)
            print(json.dumps({'valid': sorted(valid), 'invalid': invalid}, ensure_ascii=False))
            return 0 if not invalid else 1
        if cmd == 'set':
            r = set_whitelist(names, allow_empty=allow, source='cli', dry_run=dry)
        elif cmd == 'add':
            if not names:
                raise ValueError('add 需 1 个引擎名')
            r = add_engine(names[0], source='cli', dry_run=dry)
        elif cmd == 'remove':
            if not names:
                raise ValueError('remove 需 1 个引擎名')
            r = remove_engine(names[0], source='cli', dry_run=dry)
        else:
            print('用法: engine_router.py [list|set|add|remove|validate] ...', file=sys.stderr)
            return 2
        print(json.dumps(r, ensure_ascii=False))
        return 0
    except Exception as e:
        print(f'ERROR: {e}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(cli_main())