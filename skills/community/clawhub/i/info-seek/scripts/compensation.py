#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""compensation.py — 覆盖/隔离判定与补偿触发（P2 · mod-v1.0.0）

模式（INFOSEEK_COMPENSATE）：
  off（默认）  不评估，零开销
  dryrun       评估 + 生成补充清单 + 审计，但不改变搜索结果
  on           执行补充（P3）：按计划调用统一注册表执行器，合并去重

判定信号：
  覆盖不足：no_engine / no_result / low_result / low_engines
  网络隔离：某引擎连续失败 ≥ ISO_STREAK → 进入冷却 ISO_COOLDOWN 秒
"""
import concurrent.futures as cf
import json
import os
import time
from pathlib import Path

MIN_RESULTS = int(os.environ.get('INFOSEEK_COMP_MIN_RESULTS', '3') or 3)
MIN_ENGINES = int(os.environ.get('INFOSEEK_COMP_MIN_ENGINES', '2') or 2)
ISO_STREAK = int(os.environ.get('INFOSEEK_COMP_ISO_STREAK', '2') or 2)
ISO_COOLDOWN = int(os.environ.get('INFOSEEK_COMP_ISO_COOLDOWN', '300') or 300)
MAX_ADD = int(os.environ.get('INFOSEEK_COMP_MAX_ADD', '3') or 3)

_DECISION_PATH = Path(os.environ.get('INFOSEEK_DATA_DIR')
                      or (Path.home() / '.infoseek')) / 'compensation-decisions.jsonl'

_STATE = {'fail_streak': {}, 'cooldown_until': {}}


def mode() -> str:
    v = str(os.environ.get('INFOSEEK_COMPENSATE', 'off')).strip().lower()
    return v if v in ('off', 'dryrun', 'on') else 'off'


def reset_state():
    _STATE['fail_streak'].clear()
    _STATE['cooldown_until'].clear()


def _iso_engines(engine_stats: dict, now: float) -> list:
    """更新连续失败计数与冷却；返回当前处于隔离冷却的引擎。"""
    for eng, st in (engine_stats or {}).items():
        if st.get('fail'):
            _STATE['fail_streak'][eng] = _STATE['fail_streak'].get(eng, 0) + 1
            if _STATE['fail_streak'][eng] >= ISO_STREAK:
                _STATE['cooldown_until'][eng] = now + ISO_COOLDOWN
        else:
            _STATE['fail_streak'][eng] = 0
    return [e for e, until in _STATE['cooldown_until'].items() if until > now]


def assess(query: str, result_count: int, engines_called: int,
           engine_stats: dict = None, now: float = None) -> dict:
    """覆盖/隔离评估 → {need, reasons, signals, isolated}。"""
    now = time.time() if now is None else now
    stats = engine_stats or {}
    reasons = []
    if engines_called == 0:
        reasons.append('no_engine')
    if result_count == 0:
        reasons.append('no_result')
    elif result_count < MIN_RESULTS:
        reasons.append('low_result')
    if engines_called < MIN_ENGINES:
        reasons.append('low_engines')
    iso = _iso_engines(stats, now)
    if iso:
        reasons.append('isolation')
    # 触发只看「覆盖」类信号；隔离仅作为附加原因记录（避免非主力引擎隔离导致每条都补）
    coverage = [r for r in reasons if r in ('no_engine', 'no_result', 'low_result', 'low_engines')]
    return {'query': str(query)[:120], 'need': bool(coverage),
            'reasons': reasons, 'isolated': iso,
            'signals': {'result_count': result_count, 'engines_called': engines_called,
                        'min_results': MIN_RESULTS, 'min_engines': MIN_ENGINES}}


def plan(limit: int = MAX_ADD) -> list:
    """从候选池取补充清单（validated/active，按 score 降序）。不执行。"""
    try:
        from engine_discovery import list_candidates
    except Exception:
        try:
            from scripts.engine_discovery import list_candidates  # type: ignore
        except Exception:
            return []
    items = [c for c in list_candidates() if c.get('status') in ('validated', 'active')]
    items.sort(key=lambda c: (-int(c.get('score') or 0), c.get('id', '')))
    return [{'id': c['id'], 'name': c.get('name'), 'score': c.get('score', 0),
             'tier': c.get('tier', 'cold')} for c in items[:limit]]


def observe(query: str, result_count: int, engines_called: int,
            engine_stats: dict = None, candidates: list = None) -> dict:
    """运行时观测入口：off 直接返回；dryrun/on 评估 + 计划 + 审计（不执行）。"""
    m = mode()
    if m == 'off':
        return {'mode': 'off', 'need': False}
    a = assess(query, result_count, engines_called, engine_stats)
    if not a['need']:
        return {'mode': m, **a, 'plan': []}
    p = candidates if candidates is not None else plan()
    rec = {'ts': time.strftime('%Y-%m-%dT%H:%M:%S'), 'mode': m,
           'query': a['query'], 'reasons': a['reasons'],
           'isolated': a['isolated'], 'signals': a['signals'],
           'plan': p, 'executed': False}
    _record(rec)
    return {'mode': m, **a, 'plan': p}


def execute(plan: list, query: str, max_results: int = 5, timeout: float = 8.0,
            registry_lookup=None) -> dict:
    """P3：按计划执行补充（仅 mode=on）。默认 off/dryrun → 不执行。"""
    m = mode()
    if m != 'on':
        return {'executed': False, 'reason': f'mode_{m}', 'results': [], 'used': []}
    lookup = registry_lookup
    if lookup is None:
        try:
            from engine_registry import get as lookup
        except Exception:
            def lookup(_k):
                return None
    results, used, errors = [], [], []
    for item in plan or []:
        key = item.get('id') or item.get('name')
        entry = lookup(key) if key else None
        if not entry:
            continue
        try:
            with cf.ThreadPoolExecutor(max_workers=1) as ex:
                out = ex.submit(entry['fn'], query, max_results).result(timeout=timeout) or []
            results.extend(out)
            used.append(key)
        except Exception as e:
            errors.append({'key': key, 'error': str(e)[:120]})
        if len(used) >= MAX_ADD:
            break
    seen, merged = set(), []
    for r in results:
        u = (r or {}).get('url')
        if u and u not in seen:
            seen.add(u)
            merged.append(r)
    merged = merged[:max_results]
    _record({'ts': time.strftime('%Y-%m-%dT%H:%M:%S'), 'mode': m,
             'query': str(query)[:120], 'executed': bool(used),
             'used': used, 'errors': errors, 'result_count': len(merged)})
    return {'executed': bool(used), 'results': merged, 'used': used, 'errors': errors}


def _record(rec: dict) -> None:
    try:
        _DECISION_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(_DECISION_PATH, 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    except Exception:
        pass


def report() -> dict:
    return {'mode': mode(), 'min_results': MIN_RESULTS, 'min_engines': MIN_ENGINES,
            'iso_streak': ISO_STREAK, 'iso_cooldown': ISO_COOLDOWN,
            'max_add': MAX_ADD,
            'isolated': [e for e, until in _STATE['cooldown_until'].items()
                         if until > time.time()]}


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == 'assess':
        q = ' '.join(sys.argv[2:])
        print(json.dumps(assess(q, 0, 0), ensure_ascii=False, indent=2))
    else:
        print(json.dumps(report(), ensure_ascii=False, indent=2))
