#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""search_orchestrator.py — 三层决策链编排（P6 · mod-v1.0.0）

把已交付的三层能力串成**一条可观测的决策链**，供 Agent 在"要不要检索、用哪些引擎、
是否补充、补谁、要不要人审"上做一次性判断。**只读，不发起任何网络检索。**

链路：
  ① 类型识别   type_router.classify        → type / raw_type / score / margin / low_confidence
  ② 子集选择   type_router.apply           → kept / dropped / fallback（受 INFOSEEK_TYPE_ENABLE 控制）
  ③ 冷热分级   engine_tiering.tier_of      → hot / warm / cold / retired（排序与准入提示）
  ④ 补偿判定   compensation.assess         → need / reasons（需实测结果数；无实测则 skipped）
  ⑤ 补充计划   compensation.plan           → 候选清单（上限、按 score）
  ⑥ 审批分档   candidate_approval.audit_class → A/B/C + gray_weight

设计约束：
  - 不写治理文件、不写候选池、不调用任何引擎（execute 不在此模块）
  - 任一步骤失败 → 该步 status=degraded，链继续（可观测的降级优于整体失败）
  - 默认 mode 取环境变量（通常 off），可用 --mode 覆盖且退出时复位

CLI：
  python scripts/search_orchestrator.py plan --query "美股财报"
  python scripts/search_orchestrator.py plan --query "房贷利率" --mode shadow --results 1 --engines-called 2
  python scripts/search_orchestrator.py run --queries sample.jsonl --limit 100 --out plan.json
  python scripts/search_orchestrator.py report --in plan.json
"""
import argparse
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT / 'core'), str(ROOT / 'scripts'), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

DEFAULT_POOL = ['exa', 'zhipu', 'metaso', 'tinyfish', 'bing-rss', 'cn-ai-web',
                'tavily', 'duckduckgo-html', 'jina-ai', 'wikipedia']


def _step(name: str, status: str, out: dict, note: str = '') -> dict:
    return {'step': name, 'status': status, 'output': out, 'note': note}


def _pool(engines=None) -> list:
    return list(engines) if engines else list(DEFAULT_POOL)


def decide(query: str, engines=None, result_count=None, engines_called=None,
           mode: str = None, comp_limit: int = 3) -> dict:
    """单条 query 的完整决策链（只读）。"""
    query = str(query or '').strip()
    chain = []
    pool = _pool(engines)
    t0 = time.perf_counter()

    # ① 类型
    try:
        import type_router as tr
        cls = tr.classify(query)
        chain.append(_step('classify', 'ok', {
            'type': cls['type'], 'raw_type': next(
                (k for k, v in sorted(cls['scores'].items(), key=lambda kv: -kv[1]) if v > 0), ''),
            'score': cls['score'], 'margin': cls['margin'],
            'low_confidence': cls['low_confidence']}))
    except Exception as e:
        cls = None
        chain.append(_step('classify', 'degraded', {}, f'{type(e).__name__}: {e}'))

    # ② 子集
    sel, dec = pool, None
    if cls is not None:
        try:
            import type_router as tr
            old = os.environ.get('INFOSEEK_TYPE_ENABLE')
            if mode:
                os.environ['INFOSEEK_TYPE_ENABLE'] = mode
            try:
                sel, dec = tr.apply([(n, None) for n in pool], query)
                sel = [x[0] if isinstance(x, (tuple, list)) else x for x in (sel or [])]
            finally:
                if mode:
                    if old is None:
                        os.environ.pop('INFOSEEK_TYPE_ENABLE', None)
                    else:
                        os.environ['INFOSEEK_TYPE_ENABLE'] = old
            expected = (dec or {}).get('kept')
            chain.append(_step('subset', 'ok', {
                'mode': (dec or {}).get('mode', tr.mode()),
                'applied': sel,                       # 实际传给执行的引擎
                'expected_kept': expected if expected else sel,   # 本应保留（shadow 可观测）
                'dropped': (dec or {}).get('dropped', []),
                'fallback': bool((dec or {}).get('fallback')),
                'before': len(pool), 'after': len(sel)},
                'off/shadow 返回全集（expected_kept 仅 shadow 有值）；on 返回子集'))
        except Exception as e:
            chain.append(_step('subset', 'degraded', {'kept': pool}, f'{type(e).__name__}: {e}'))

    # ③ 冷热
    try:
        import engine_tiering as et
        tiers = {n: et.tier_of(n) for n in sel}
        order = {'hot': 0, 'warm': 1, 'cold': 2, 'retired': 3}
        ranked = sorted(sel, key=lambda n: order.get(tiers.get(n, 'warm'), 1))
        chain.append(_step('tiering', 'ok', {'tiers': tiers, 'ranked': ranked,
                                             'active': [n for n in ranked if tiers.get(n) != 'retired']}))
    except Exception as e:
        tiers, ranked = {}, list(sel)
        chain.append(_step('tiering', 'degraded', {'tiers': {}, 'ranked': ranked},
                           f'{type(e).__name__}: {e}'))

    # ④ 补偿判定
    comp = None
    if result_count is None:
        chain.append(_step('compensation', 'skipped', {},
                           '无实测结果数：补偿判定需 result_count / engines_called（先执行检索再评估）'))
    else:
        try:
            import compensation as cps
            comp = cps.assess(query, int(result_count), int(engines_called or len(sel)))
            chain.append(_step('compensation', 'ok', {
                'need': comp['need'], 'reasons': comp['reasons'],
                'isolated': comp['isolated'], 'signals': comp['signals']}))
        except Exception as e:
            chain.append(_step('compensation', 'degraded', {}, f'{type(e).__name__}: {e}'))

    # ⑤ 补充计划 + ⑥ 审批分档
    cands = []
    try:
        import compensation as cps
        plan = cps.plan(limit=comp_limit) if (comp or {}).get('need') else []
        chain.append(_step('supplement_plan', 'ok' if (comp or {}).get('need') else 'skipped',
                           {'candidates': [c.get('id') or c.get('name') for c in plan],
                            'count': len(plan)},
                           '' if (comp or {}).get('need') else '补偿未触发，不生成补充清单'))
        try:
            import candidate_approval as ap
            for c in plan:
                a = ap.audit_class(c)
                cands.append({'id': c.get('id') or c.get('name'), 'audit_class': a['class'],
                              'gray_weight': a['gray_weight'], 'reason': a['reason']})
        except Exception:
            pass
        if cands:
            chain.append(_step('approval', 'ok', {'candidates': cands,
                                                 'auto_classes': [c['id'] for c in cands if c['audit_class'] == 'C']},
                               'C 档自动晋级默认关（INFOSEEK_CAND_AUTO_APPROVE）'))
    except Exception as e:
        chain.append(_step('supplement_plan', 'degraded', {}, f'{type(e).__name__}: {e}'))

    degraded = [s['step'] for s in chain if s['status'] == 'degraded']
    return {
        'query': query,
        'final': {
            'type': (cls or {}).get('type'),
            'low_confidence': (cls or {}).get('low_confidence'),
            'engines': sel,
            'engine_count': len(sel),
            'compensation_need': None if comp is None else comp['need'],
            'supplement': [c['id'] for c in cands],
            'degraded_steps': degraded,
        },
        'chain': chain,
        'elapsed_ms': round((time.perf_counter() - t0) * 1000, 3),
    }


def run(queries: Path, limit: int = None, out: Path = None, mode: str = None) -> dict:
    rows = []
    p = Path(queries)
    if p.exists():
        for line in p.read_text(encoding='utf-8').splitlines():
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except Exception:
                    pass
    if limit:
        rows = rows[:int(limit)]
    results = [decide(r.get('query', ''), mode=mode) for r in rows]
    stat = {
        'queries': len(results),
        'type_dist': dict(Counter(r['final']['type'] for r in results)),
        'low_conf_rate': round(sum(1 for r in results if r['final']['low_confidence']) / max(1, len(results)), 3),
        'avg_engines': round(sum(r['final']['engine_count'] for r in results) / max(1, len(results)), 2),
        'degraded': sum(1 for r in results if r['final']['degraded_steps']),
    }
    res = {'mode': mode or 'env', 'stat': stat, 'results': results[:500]}
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding='utf-8')
        res['out'] = str(out)
    return res


def report(inp: Path) -> dict:
    data = json.loads(Path(inp).read_text(encoding='utf-8'))
    rs = data.get('results') or []
    return {'stat': data.get('stat'),
            'steps_status': dict(Counter(s['status'] for r in rs for s in r.get('chain', []))),
            'top_types': dict(Counter(r['final']['type'] for r in rs).most_common(6))}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    pl = sub.add_parser('plan')
    pl.add_argument('--query', required=True)
    pl.add_argument('--mode', choices=['off', 'shadow', 'on'], default=None)
    pl.add_argument('--results', type=int, default=None)
    pl.add_argument('--engines-called', type=int, default=None)
    rn = sub.add_parser('run')
    rn.add_argument('--queries', required=True)
    rn.add_argument('--limit', type=int, default=None)
    rn.add_argument('--mode', choices=['off', 'shadow', 'on'], default=None)
    rn.add_argument('--out', default='')
    rp = sub.add_parser('report')
    rp.add_argument('--in', dest='inp', required=True)
    a = ap.parse_args(argv)
    if a.cmd == 'plan':
        res = decide(a.query, result_count=a.results, engines_called=a.engines_called, mode=a.mode)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    if a.cmd == 'run':
        res = run(Path(a.queries), a.limit, Path(a.out) if a.out else None, a.mode)
        print(json.dumps({k: v for k, v in res.items() if k != 'results'}, ensure_ascii=False, indent=2))
        return 0
    print(json.dumps(report(Path(a.inp)), ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
