#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine_tiering.py — 引擎冷热分级 + 定期复核（M3 · mod-v1.1.0）

在既有二元健康态（engine_lifecycle）与准入治理（engine_router）之上，新增**分级层**：

  hot     主力（近期连续成功，权重 1.0）
  warm    中性/备用（初值；权重 0.8）
  cold    观察（近期失败或长期未用；权重 0.4）
  retired 退役（持续失败；权重 0，复核通过可复活）

特性：
- **滞回防抖**：连续 N 次证据才迁移 + 冷却期（COOLDOWN_SECONDS），避免 flapping
- **人工 pin**：`set_tier(pin=True)` 后不受自动逻辑改 tier（仍记录证据）
- **定期复核**：`revalidate()` / `recheck_all(if_due)`，retired → cold 复活路径
- **并发安全**：沿用 M1 `_rw_guard`（线程锁 + POSIX 文件锁 + 锁内清缓存 + 原子 replace）
- **存储分离（v1.1.0）**：治理文件只存人工 pin；运行时证据写数据目录（engine-tiers-runtime.json），读取时合并，避免回写包内治理文件
- **审计**：变更落 engine-tier.audit.log
- **零回归**：消费接口 `order_engines()` 默认 off（INFOSEEK_ENGINE_TIERING 未设 → 原样返回）

不改 engine_lifecycle.py / engine_router.py 任何一行（仅 import 其校验与探测能力）。

CLI：
  python -m engine_tiering list
  python -m engine_tiering set hot exa --pin
  python -m engine_tiering unpin exa
  python -m engine_tiering recheck [--if-due 86400] [--dry-run]
  python -m engine_tiering report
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
_DEFAULT_GOV_PATH = ROOT / 'references' / 'engine-tiers.json'
TIERS_PATH = Path(os.environ.get('INFOSEEK_TIERS_PATH') or _DEFAULT_GOV_PATH)


def _runtime_path() -> Path:
    """运行时证据文件（自动观察/复核），与治理文件分离。

    - INFOSEEK_TIERS_RUNTIME_PATH 优先
    - TIERS_PATH 被显式改到非默认位置（测试/自定义）→ 同目录 engine-tiers-runtime.json
    - 默认 → INFOSEEK_DATA_DIR（或 ~/.infoseek）/engine-tiers-runtime.json
    """
    v = os.environ.get('INFOSEEK_TIERS_RUNTIME_PATH', '').strip()
    if v:
        return Path(v)
    try:
        if TIERS_PATH.resolve() != _DEFAULT_GOV_PATH.resolve():
            return TIERS_PATH.parent / 'engine-tiers-runtime.json'
    except Exception:
        pass
    base = Path(os.environ.get('INFOSEEK_DATA_DIR') or (Path.home() / '.infoseek'))
    return base / 'engine-tiers-runtime.json'
_AUDIT_PATH = Path(os.environ.get('INFOSEEK_DATA_DIR')
                   or (Path.home() / '.infoseek')) / 'engine-tier.audit.log'

TIERS = ('hot', 'warm', 'cold', 'retired')
RANK = {'retired': 0, 'cold': 1, 'warm': 2, 'hot': 3}
TIER_WEIGHT = {'hot': 1.0, 'warm': 0.8, 'cold': 0.4, 'retired': 0.0}
DEFAULT_TIER = 'warm'


def _env_int(name, default):
    try:
        v = os.environ.get(name, '')
        return int(v) if str(v).strip() != '' else int(default)
    except (TypeError, ValueError):
        return int(default)


# 状态机阈值（env 可覆盖；测试可直接改模块属性）
HOT_ENTER = _env_int('INFOSEEK_TIER_HOT_STREAK', 3)       # warm→hot / cold→warm
HOT_DEMOTE = _env_int('INFOSEEK_TIER_HOT_DEMOTE', 2)      # hot→warm
COLD_ENTER = _env_int('INFOSEEK_TIER_COLD_STREAK', 4)     # warm→cold
RETIRE_FAILS = _env_int('INFOSEEK_TIER_RETIRE_FAILS', 6)  # cold→retired
REVIVE_STREAK = _env_int('INFOSEEK_TIER_REVIVE_STREAK', 2)  # retired→cold（复核成功）
COOLDOWN_SECONDS = _env_int('INFOSEEK_TIER_COOLDOWN', 300)
REVIEW_TTL = _env_int('INFOSEEK_TIER_REVIEW_TTL', 86400)

_CACHE = {'gov_mtime': None, 'rt_mtime': None, 'data': None}
_WRITE_LOCK = threading.Lock()
_LOCK_PATH = TIERS_PATH.parent / '.engine-tiers.lock'

try:  # 复用 M1 的引擎名校验与别名（只读依赖，无循环）
    from engine_router import KNOWN_ENGINES, _canon_engine as _canon
except Exception:  # pragma: no cover
    from scripts.engine_router import KNOWN_ENGINES, _canon_engine as _canon  # type: ignore


# ─────────────────────────── 存储与并发 ───────────────────────────

@contextmanager
def _rw_guard():
    """线程锁 + POSIX 文件锁；锁内清内存缓存，保证读到最新磁盘。"""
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
        _CACHE.update({'gov_mtime': None, 'rt_mtime': None, 'data': None})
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


def _blank():
    return {'tier': DEFAULT_TIER, 'since': int(time.time()), 'pinned': False,
            'ok_streak': 0, 'fail_streak': 0, 'last_ok': 0, 'last_fail': 0,
            'last_review': 0, 'review_count': 0, 'note': ''}


def _read_file(p: Path):
    """→ (mtime_ns|None, data)。"""
    try:
        m = p.stat().st_mtime_ns
    except Exception:
        return None, {'_meta': {'schema': 1}, 'engines': {}}
    try:
        data = json.loads(p.read_text(encoding='utf-8'))
        if not isinstance(data, dict):
            data = {}
    except Exception:
        data = {}
    data.setdefault('_meta', {'schema': 1})
    data.setdefault('engines', {})
    return m, data


def _load_gov() -> dict:
    return _read_file(TIERS_PATH)[1]


def _load_rt() -> dict:
    return _read_file(_runtime_path())[1]


def _merge(gov: dict, rt: dict) -> dict:
    """治理（人工 pin）∪ 运行时（证据）；pinned 时 tier 以治理为准。"""
    names = set(gov.get('engines') or {}) | set(rt.get('engines') or {})
    out = {'_meta': {'schema': 1}, 'engines': {}}
    for n in names:
        g = (gov.get('engines') or {}).get(n) or {}
        r = (rt.get('engines') or {}).get(n) or {}
        merged = dict(g)
        merged.update(r)
        if g.get('pinned'):
            merged['pinned'] = True
            merged['tier'] = g.get('tier', merged.get('tier', DEFAULT_TIER))
            merged['since'] = g.get('since', merged.get('since', 0))
        else:
            merged['pinned'] = False
            merged['tier'] = r.get('tier') or g.get('tier') or DEFAULT_TIER
        out['engines'][n] = merged
    return out


def _load() -> dict:
    """合并视图（mtime 感知：任一文件变更即失效）。"""
    gm, gov = _read_file(TIERS_PATH)
    rm, rt = _read_file(_runtime_path())
    if (_CACHE['data'] is not None and _CACHE['gov_mtime'] == gm
            and _CACHE['rt_mtime'] == rm):
        return _CACHE['data']
    data = _merge(gov, rt)
    _CACHE['data'] = data
    _CACHE['gov_mtime'] = gm
    _CACHE['rt_mtime'] = rm
    return data


def _atomic_write_to(path: Path, data: dict) -> None:
    """原子写：同目录临时文件 + os.replace；写后清缓存。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    data.setdefault('_meta', {})['schema'] = 1
    data['_meta']['updated'] = time.strftime('%Y-%m-%dT%H:%M:%S')
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=f'.{path.stem}.', suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
        _CACHE.update({'gov_mtime': None, 'rt_mtime': None, 'data': None})
    finally:
        if os.path.exists(tmp):
            try:
                os.unlink(tmp)
            except OSError:
                pass


def _write_gov(data: dict) -> None:
    _atomic_write_to(TIERS_PATH, data)


def _write_rt(data: dict) -> None:
    _atomic_write_to(_runtime_path(), data)


# 兼容旧内部引用（等价于写治理文件）
_atomic_write = _write_gov


def _audit(action, engine, before, after, source='api', extra=None):
    try:
        _AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
        rec = {'ts': time.strftime('%Y-%m-%dT%H:%M:%S'), 'action': action,
               'engine': engine, 'before': before, 'after': after, 'source': source}
        if extra:
            rec.update(extra)
        with open(_AUDIT_PATH, 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    except Exception:
        pass


def _entry(data, engine, create=False):
    e = data['engines'].get(engine)
    if e is None and create:
        e = _blank()
        data['engines'][engine] = e
    return e


def _rt_entry(rt: dict, engine: str, now: int):
    """运行时条目：首次创建时以**合并视图的当前 tier**为起点（保留治理基线）。

    关键：不能用 _blank() 的默认 warm，否则 gov 的 cold/retired 基线会被抹掉。
    """
    engines = rt.setdefault('engines', {})
    e = engines.get(engine)
    if e is None:
        e = _blank()
        e['tier'] = tier_of(engine)
        e['since'] = int(now)
        engines[engine] = e
    return e


def _check_engine(engine) -> str:
    c = _canon(engine)
    if c not in KNOWN_ENGINES:
        raise ValueError(f'未知引擎: {engine}（合法集: {sorted(KNOWN_ENGINES)}）')
    return c


# ─────────────────────────── 状态机 ───────────────────────────

def _next_tier(cur, ok_streak, fail_streak):
    """按证据推导下一态（纯函数，便于复算）。"""
    if cur == 'retired':
        return 'cold' if ok_streak >= REVIVE_STREAK else 'retired'
    if cur == 'hot':
        return 'warm' if fail_streak >= HOT_DEMOTE else 'hot'
    if cur == 'warm':
        if ok_streak >= HOT_ENTER:
            return 'hot'
        if fail_streak >= COLD_ENTER:
            return 'cold'
        return 'warm'
    if cur == 'cold':
        if ok_streak >= HOT_ENTER:
            return 'warm'
        if fail_streak >= RETIRE_FAILS:
            return 'retired'
        return 'cold'
    return DEFAULT_TIER


def _advance(e, ok, now, source):
    """在锁内推进证据与状态；返回 (before, after, changed)。"""
    before = e.get('tier', DEFAULT_TIER)
    if ok:
        e['ok_streak'] = int(e.get('ok_streak', 0)) + 1
        e['fail_streak'] = 0
        e['last_ok'] = int(now)
    else:
        e['fail_streak'] = int(e.get('fail_streak', 0)) + 1
        e['ok_streak'] = 0
        e['last_fail'] = int(now)
    if e.get('pinned'):
        return before, before, False
    nxt = _next_tier(before, e['ok_streak'], e['fail_streak'])
    if nxt != before:
        if now - int(e.get('since', 0)) >= COOLDOWN_SECONDS:
            e['tier'] = nxt
            e['since'] = int(now)
            return before, nxt, True
        # 冷却中：当前 tier 不变，但证据保留（下次 observe 继续累计）
    return before, e.get('tier', before), False


def observe(engine: str, ok: bool, source: str = 'runtime') -> str:
    """记录一次成败证据并推进分级；返回当前 tier。"""
    c = _check_engine(engine)
    now = int(time.time())
    with _rw_guard():
        g = (_load_gov().get('engines') or {}).get(c) or {}
        if g.get('pinned'):
            return g.get('tier', DEFAULT_TIER)   # pin 期间不累积证据（防 unpin 跳级）
        rt = _load_rt()
        e = _rt_entry(rt, c, now)
        before, after, changed = _advance(e, ok, now, source)
        _write_rt(rt)
    if changed:
        _audit('tier_change', c, before, after, source)
    return after


def set_tier(engine: str, tier: str, source: str = 'api',
             pin: bool = True, note: str = '', dry_run: bool = False) -> dict:
    """人工设定分级（默认 pin；校验 + 原子写 + 审计）。"""
    if tier not in TIERS:
        raise ValueError(f'非法 tier: {tier}（合法: {TIERS}）')
    c = _check_engine(engine)
    if dry_run:
        return {'ok': True, 'dry_run': True, 'engine': c, 'tier': tier, 'pin': pin}
    now = int(time.time())
    with _rw_guard():
        gov = _load_gov()
        before = (gov.get('engines') or {}).get(c, {}).get('tier', DEFAULT_TIER)
        e = _entry(gov, c, create=True)
        e['tier'] = tier
        e['since'] = now
        e['pinned'] = bool(pin)
        e['ok_streak'] = 0
        e['fail_streak'] = 0
        if note:
            e['note'] = note
        _write_gov(gov)
        rt = _load_rt()
        if (rt.get('engines') or {}).pop(c, None) is not None:
            _write_rt(rt)   # 人工设定后清运行时证据，避免旧证据回灌
    _audit('set', c, before, tier, source, {'pin': bool(pin)})
    return {'ok': True, 'engine': c, 'before': before, 'tier': tier, 'pin': bool(pin)}


def unpin(engine: str, source: str = 'api') -> dict:
    """解除人工 pin（保留当前 tier，后续由证据驱动）。"""
    c = _check_engine(engine)
    with _rw_guard():
        gov = _load_gov()
        e = _entry(gov, c, create=True)
        was = bool(e.get('pinned'))
        e['pinned'] = False
        e['ok_streak'] = 0
        e['fail_streak'] = 0
        _write_gov(gov)
        rt = _load_rt()
        if (rt.get('engines') or {}).pop(c, None) is not None:
            _write_rt(rt)   # 解除 pin 时清运行时证据，行为从零开始
        tier_now = e.get('tier', DEFAULT_TIER)
    _audit('unpin', c, was, False, source)
    return {'ok': True, 'engine': c, 'tier': tier_now, 'pinned': False}


# ─────────────────────────── 查询与消费 ───────────────────────────

def tiering_enabled() -> bool:
    """消费开关：默认 off（零回归）。"""
    v = os.environ.get('INFOSEEK_ENGINE_TIERING', '')
    return str(v).lower() in ('1', 'true', 'yes', 'on')


def tier_of(engine: str) -> str:
    c = _canon(engine)
    e = _load().get('engines', {}).get(c)
    return (e or {}).get('tier', DEFAULT_TIER)


def tier_weight(engine: str) -> float:
    return TIER_WEIGHT.get(tier_of(engine), TIER_WEIGHT[DEFAULT_TIER])


def order_engines(engines: list, drop_retired: bool = False) -> list:
    """按分级权重稳定排序；关闭时原样返回（零回归）。"""
    if not tiering_enabled() or not engines:
        return engines
    out = [(n, f) for n, f in engines
           if not (drop_retired and tier_of(n) == 'retired')]
    # sorted 稳定：同权重保持原相对顺序
    return sorted(out, key=lambda nf: -TIER_WEIGHT.get(tier_of(nf[0]), 0.8))


def list_tiers() -> dict:
    """canon 名 → tier（只含已有记录）。"""
    return {n: e.get('tier', DEFAULT_TIER)
            for n, e in (_load().get('engines') or {}).items()}


def report() -> dict:
    data = _load()
    engines = data.get('engines') or {}
    by_tier = {t: [] for t in TIERS}
    for n, e in engines.items():
        by_tier.setdefault(e.get('tier', DEFAULT_TIER), []).append(n)
    return {'count': len(engines),
            'by_tier': {t: sorted(v) for t, v in by_tier.items()},
            'pinned': sorted(n for n, e in engines.items() if e.get('pinned')),
            'enabled': tiering_enabled()}


# ─────────────────────────── 复核 / 复活 ───────────────────────────

def revalidate(engine: str, probe_fn=None, source: str = 'recheck') -> bool:
    """复核单引擎：probe_fn(engine)->bool（None 视为通过）；记录复核时间并推进状态。"""
    c = _check_engine(engine)
    ok = True
    if probe_fn is not None:
        try:
            ok = bool(probe_fn(c))
        except Exception:
            ok = False
    now = int(time.time())
    with _rw_guard():
        g = (_load_gov().get('engines') or {}).get(c) or {}
        if g.get('pinned'):
            _audit('revalidate', c, g.get('tier'), g.get('tier'), source,
                   {'ok': bool(ok), 'skipped': 'pinned'})
            return ok
        rt = _load_rt()
        e = _rt_entry(rt, c, now)
        e['last_review'] = now
        e['review_count'] = int(e.get('review_count', 0)) + 1
        before, after, changed = _advance(e, ok, now, source)
        _write_rt(rt)
    _audit('revalidate', c, before, after, source, {'ok': bool(ok)})
    return ok


def _default_probe(name: str) -> bool:
    """CLI 默认复核：复用 engine_router 的探测 URL 表（无探测配置 → 通过）。"""
    try:
        import engine_router as er
    except Exception:
        return True
    urls = er._probe_urls()
    url = urls.get(name)
    if not url:
        for k, v in urls.items():
            if _canon(k) == name:
                url = v
                break
    if not url:
        return True
    try:
        ok, _, _ = er.probe_http(url, er._probe_timeout())
        return bool(ok)
    except Exception:
        return False


def recheck_all(probe_fns: dict = None, if_due: int = None,
                source: str = 'cron', dry_run: bool = False) -> dict:
    """批量复核 cold/retired（TTL 门控；pin 跳过）。返回 {checked, revived, failed, skipped}。"""
    if_due = REVIEW_TTL if if_due is None else int(if_due)
    now = int(time.time())
    snap = _load().get('engines') or {}
    targets = []
    for name, e in list(snap.items()):
        if e.get('pinned'):
            continue
        if e.get('tier') not in ('cold', 'retired'):
            continue
        if if_due > 0 and now - int(e.get('last_review', 0)) < if_due:
            continue
        targets.append(name)

    res = {'checked': [], 'revived': [], 'failed': [], 'skipped': []}
    for name in targets:
        probe = (probe_fns or {}).get(name) or _default_probe
        if dry_run:
            res['skipped'].append((name, 'dry_run'))
            continue
        before = tier_of(name)
        ok = revalidate(name, probe, source=source)
        after = tier_of(name)
        res['checked'].append((name, ok, before, after))
        if RANK.get(after, 0) > RANK.get(before, 0):
            res['revived'].append(name)
        elif not ok:
            res['failed'].append(name)
    return res


# ─────────────────────────── CLI ───────────────────────────

def _cli(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ('list', 'show'):
        print(json.dumps({'tiers': list_tiers(), 'report': report()},
                         ensure_ascii=False, indent=2))
        return 0
    cmd, rest = args[0], args[1:]
    try:
        if cmd == 'report':
            print(json.dumps(report(), ensure_ascii=False, indent=2))
            return 0
        if cmd == 'set':
            names = [a for a in rest if not a.startswith('-')]
            if len(names) < 2:
                raise ValueError('usage: set <hot|warm|cold|retired> <engine...>')
            tier = names[0]
            for n in names[1:]:
                print(json.dumps(set_tier(n, tier, source='cli',
                                          pin=('--no-pin' not in rest)),
                                 ensure_ascii=False))
            return 0
        if cmd == 'unpin':
            for n in [a for a in rest if not a.startswith('-')]:
                print(json.dumps(unpin(n, source='cli'), ensure_ascii=False))
            return 0
        if cmd == 'recheck':
            if_due = REVIEW_TTL
            if '--if-due' in rest:
                i = rest.index('--if-due')
                if_due = int(rest[i + 1]) if i + 1 < len(rest) else REVIEW_TTL
            r = recheck_all(if_due=if_due, source='cli',
                            dry_run=('--dry-run' in rest))
            print(json.dumps(r, ensure_ascii=False, indent=2))
            return 0
        raise ValueError(f'未知子命令: {cmd}')
    except Exception as e:
        print(f'[engine-tier] {e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(_cli())
