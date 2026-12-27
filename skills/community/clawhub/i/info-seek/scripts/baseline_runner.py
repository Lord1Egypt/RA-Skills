#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""baseline_runner.py — S0 基线采集器（mod-v1.0.0）

逐条执行 query 基准集，采集端到端与逐引擎表现，分类网络隔离事件，输出可复跑报告。

用法：
  python scripts/baseline_runner.py --benchmark references/query-benchmark-v1.jsonl \
      --out ~/.infoseek/baseline --limit 50
  python scripts/baseline_runner.py --resume          # 断点续跑（按 id 去重）
  python scripts/baseline_runner.py --validate-only   # 只校验基准集

输出：
  results.jsonl / isolation-events.jsonl / baseline_report.json / baseline_report.md

边界：只读采集，不改引擎池/白名单/权重；search_fn 由 pipeline 提供，测试可注入。
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parent.parent
DEFAULT_BENCH = ROOT / 'references' / 'query-benchmark-v1.jsonl'
DEFAULT_OUT = Path(os.environ.get('INFOSEEK_DATA_DIR') or (Path.home() / '.infoseek')) / 'baseline'

_ERR_RULES = (
    ('quota', ('429', 'quota', 'rate limit', 'too many')),
    ('forbidden', ('401', '403', 'unauthorized', 'forbidden', 'api key')),
    ('timeout', ('timed out', 'timeout', '超时')),
    ('dns', ('getaddrinfo', 'name or service', 'name resolution', 'nodename')),
    ('ssl', ('ssl', 'certificate', 'handshake')),
    ('network', ('connection', 'urlopen', 'unreachable', 'network is unreachable',
                 'connection refused', 'reset by peer')),
)


def classify_error(err) -> str:
    msg = str(err or '').lower()
    for kind, keys in _ERR_RULES:
        if any(k in msg for k in keys):
            return kind
    return 'unknown' if msg else 'none'


def load_benchmark(path: Path) -> list:
    rows = []
    with path.open(encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return rows


def validate_benchmark(rows) -> dict:
    req = ('id', 'query', 'type', 'lang')
    bad = [r.get('id', '?') for r in rows if not all(r.get(k) for k in req)]
    ids = [r.get('id') for r in rows]
    dup = len(ids) - len(set(ids))
    return {'total': len(rows), 'invalid': bad[:10], 'invalid_count': len(bad),
            'duplicate_ids': dup,
            'by_type': {t: sum(1 for r in rows if r.get('type') == t)
                        for t in ('finance', 'tech', 'sentiment', 'general')},
            'by_lang': {l: sum(1 for r in rows if r.get('lang') == l)
                        for l in ('zh', 'en', 'mixed')}}


def _default_search():
    sys.path.insert(0, str(ROOT / 'scripts'))
    from infoseek_pipeline import search_web  # 延迟导入，避免 --validate-only 依赖
    return search_web


def _snapshot():
    try:
        from infoseek_pipeline import engine_stats_snapshot
        return engine_stats_snapshot(reset=True)
    except Exception:
        return {}


def run_one(query: str, max_results: int, timeout: float, search_fn) -> dict:
    t0 = time.time()
    try:
        with cf.ThreadPoolExecutor(max_workers=1) as ex:
            fut = ex.submit(search_fn, query, max_results)
            res = fut.result(timeout=timeout) or []
        st = _snapshot()
        return {'ok': True, 'result_count': len(res),
                'elapsed_ms': round((time.time() - t0) * 1000, 1),
                'engine_stats': st, 'engines_called': len(st),
                'error': None, 'error_kind': 'none'}
    except cf.TimeoutError:
        st = _snapshot()
        return {'ok': False, 'result_count': 0,
                'elapsed_ms': round((time.time() - t0) * 1000, 1),
                'engine_stats': st, 'engines_called': len(st),
                'error': f'timeout>{timeout}s', 'error_kind': 'timeout'}
    except Exception as e:
        st = _snapshot()
        return {'ok': False, 'result_count': 0,
                'elapsed_ms': round((time.time() - t0) * 1000, 1),
                'engine_stats': st, 'engines_called': len(st),
                'error': str(e)[:200], 'error_kind': classify_error(e)}


def _load_done(results_path: Path) -> set:
    done = set()
    if results_path.exists():
        with results_path.open(encoding='utf-8') as f:
            for line in f:
                try:
                    done.add(json.loads(line)['id'])
                except Exception:
                    continue
    return done


def run(rows, out_dir: Path, limit=None, max_results=10, timeout=60.0,
        resume=False, search_fn=None) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    results_path = out_dir / 'results.jsonl'
    iso_path = out_dir / 'isolation-events.jsonl'
    done = _load_done(results_path) if resume else set()
    todo = [r for r in rows if r['id'] not in done]
    if limit:
        todo = todo[:limit]
    fn = search_fn or _default_search()
    # 关闭 pipeline 的统计日志：其结束时 snapshot(reset=True) 会清空逐引擎数据
    prev_stats = os.environ.get('INFOSEEK_ENGINE_STATS')
    os.environ['INFOSEEK_ENGINE_STATS'] = '0'
    processed = 0
    try:
        with results_path.open('a', encoding='utf-8') as rf, \
                iso_path.open('a', encoding='utf-8') as iso:
            for r in todo:
                rr = run_one(r['query'], max_results, timeout, fn)
                rec = {'id': r['id'], 'query': r['query'], 'type': r.get('type'),
                       'lang': r.get('lang'), 'length': r.get('length'),
                       'ts': time.strftime('%Y-%m-%dT%H:%M:%S'), **rr}
                rf.write(json.dumps(rec, ensure_ascii=False) + '\n')
                rf.flush()
                for eng, st in (rr.get('engine_stats') or {}).items():
                    if st.get('fail') or st.get('skip'):
                        ev = {'id': r['id'], 'query': r['query'], 'engine': eng,
                              'fail': st.get('fail', 0), 'skip': st.get('skip', 0),
                              'err_kind': classify_error(st.get('err')),
                              'err': st.get('err', ''), 'ts': rec['ts']}
                        iso.write(json.dumps(ev, ensure_ascii=False) + '\n')
                processed += 1
                if processed % 10 == 0:
                    print(f'  ... {processed}/{len(todo)}', flush=True)
    finally:
        if prev_stats is None:
            os.environ.pop('INFOSEEK_ENGINE_STATS', None)
        else:
            os.environ['INFOSEEK_ENGINE_STATS'] = prev_stats
    return {'processed': processed, 'resume_skipped': len(done), 'out': str(out_dir)}


def summarize(out_dir: Path, bench_rows=None) -> dict:
    results_path = out_dir / 'results.jsonl'
    rows = []
    if results_path.exists():
        with results_path.open(encoding='utf-8') as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except Exception:
                    continue
    ok_rows = [r for r in rows if r.get('ok')]
    by_type = {}
    for t in ('finance', 'tech', 'sentiment', 'general'):
        sub = [r for r in rows if r.get('type') == t]
        oks = [r for r in sub if r.get('ok')]
        els = [r['elapsed_ms'] for r in oks]
        by_type[t] = {
            'n': len(sub), 'ok': len(oks),
            'success_rate': round(len(oks) / len(sub), 3) if sub else 0.0,
            'empty_rate': round(sum(1 for r in oks if r['result_count'] == 0) / len(oks), 3) if oks else 0.0,
            'avg_results': round(statistics.mean([r['result_count'] for r in oks]), 1) if oks else 0.0,
            'p50_ms': round(statistics.median(els), 1) if els else 0.0,
        }
    engines = {}
    for r in rows:
        for eng, st in (r.get('engine_stats') or {}).items():
            e = engines.setdefault(eng, {'ok': 0, 'empty': 0, 'fail': 0, 'skip': 0})
            for k in ('ok', 'empty', 'fail', 'skip'):
                e[k] += int(st.get(k, 0))
    iso = {}
    iso_path = out_dir / 'isolation-events.jsonl'
    if iso_path.exists():
        with iso_path.open(encoding='utf-8') as f:
            for line in f:
                try:
                    ev = json.loads(line)
                except Exception:
                    continue
                iso[ev.get('err_kind', 'unknown')] = iso.get(ev.get('err_kind', 'unknown'), 0) + 1
    empty_n = sum(1 for r in ok_rows if r['result_count'] == 0)
    degraded_n = sum(1 for r in rows if r.get('engines_called') == 0)
    summary = {
        'generated_at': time.strftime('%Y-%m-%dT%H:%M:%S'),
        'total': len(rows), 'ok': len(ok_rows),
        'success_rate': round(len(ok_rows) / len(rows), 3) if rows else 0.0,
        'empty_rate': round(empty_n / len(ok_rows), 3) if ok_rows else 0.0,
        'usable_rate': round((len(ok_rows) - empty_n) / len(rows), 3) if rows else 0.0,
        'avg_results': round(statistics.mean([r['result_count'] for r in ok_rows]), 1) if ok_rows else 0.0,
        'degraded': degraded_n,
        'degraded_rate': round(degraded_n / len(rows), 3) if rows else 0.0,
        'by_type': by_type, 'engines': engines, 'isolation': iso,
    }
    (out_dir / 'baseline_report.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')

    lines = ['# Baseline Report', '',
             f"> generated_at: {summary['generated_at']} ｜ total: {summary['total']} ｜ "
             f"success: {summary['success_rate']:.1%} ｜ empty: {summary['empty_rate']:.1%} ｜ "
             f"usable: {summary['usable_rate']:.1%} ｜ avg_results: {summary['avg_results']}", '',
             '## 按类型', '', '| type | n | ok | success | empty | avg_results | p50_ms |',
             '|---|---:|---:|---:|---:|---:|---:|']
    for t, v in by_type.items():
        lines.append(f"| {t} | {v['n']} | {v['ok']} | {v['success_rate']:.1%} | "
                     f"{v['empty_rate']:.1%} | {v['avg_results']} | {v['p50_ms']} |")
    lines += ['', '## 按引擎', '', '| engine | ok | empty | fail | skip |', '|---|---:|---:|---:|---:|']
    for e, v in sorted(engines.items()):
        lines.append(f"| {e} | {v['ok']} | {v['empty']} | {v['fail']} | {v['skip']} |")
    lines += ['', '## 隔离事件', '', '| kind | count |', '|---|---:|']
    for k, v in sorted(iso.items()):
        lines.append(f'| {k} | {v} |')
    (out_dir / 'baseline_report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--benchmark', default=str(DEFAULT_BENCH))
    ap.add_argument('--out', default=str(DEFAULT_OUT))
    ap.add_argument('--limit', type=int, default=None)
    ap.add_argument('--max-results', type=int, default=10)
    ap.add_argument('--timeout', type=float, default=60.0)
    ap.add_argument('--resume', action='store_true')
    ap.add_argument('--validate-only', action='store_true')
    ap.add_argument('--sample-per-type', type=int, default=None,
                    help='按类型分层抽样（每类 N 条），用于大规模基准集的快速基线')
    a = ap.parse_args(argv)
    bench = Path(a.benchmark)
    if not bench.exists():
        print(f'[baseline] 基准集不存在: {bench}', file=sys.stderr)
        return 2
    rows = load_benchmark(bench)
    v = validate_benchmark(rows)
    print('[baseline] 校验:', json.dumps(v, ensure_ascii=False))
    if a.validate_only:
        return 0 if v['invalid_count'] == 0 and v['duplicate_ids'] == 0 else 1
    if a.sample_per_type:
        buckets = {}
        for r in rows:
            buckets.setdefault(r.get('type'), []).append(r)
        rows = [r for t in ('finance', 'tech', 'sentiment', 'general')
                for r in buckets.get(t, [])[:a.sample_per_type]]
        print(f'[baseline] 分层抽样: {len(rows)} 条（每类 ≤{a.sample_per_type}）')
    r = run(rows, Path(a.out), limit=a.limit, max_results=a.max_results,
            timeout=a.timeout, resume=a.resume)
    print('[baseline] 采集:', json.dumps(r, ensure_ascii=False))
    s = summarize(Path(a.out))
    print('[baseline] 汇总:', json.dumps(
        {k: s[k] for k in ('total', 'ok', 'success_rate', 'avg_results')}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
