#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lexicon_auto_adapt.py — L2 影子词典 / holdout 门禁 / 词级回滚（mod-v1.1.0）

L2-a + L2-c 实施（2026-12-14）：
  - 影子词典与主词典**物理隔离**：本模块独立评分，type_router.classify 永不读 shadow
  - 五道门禁 G1-G5；G4「误判增量 = 0」为硬门禁
  - 默认只评估不晋级（INFOSEEK_LEX_SHADOW_ONLY=on）
  - CLI: init / status / mine / evaluate / promote / rollback
  - L2-b: mine 从人工终审样本自动挖候选词（错判样本 → 类内高频 → 跨类去重）
  - L2-d: promote 需 --confirm，按 0.3 灰度权重写入主词典并记录快照
  - L2-e: rollback --scope main 依据快照恢复主词典（词级、可审计）

用法：
  python scripts/lexicon_auto_adapt.py init
  python scripts/lexicon_auto_adapt.py status
  python scripts/lexicon_auto_adapt.py mine --samples <jsonl> [--write]
  python scripts/lexicon_auto_adapt.py evaluate --samples <jsonl> [--shadow <json>]
  python scripts/lexicon_auto_adapt.py promote --word <word> [--confirm]
  python scripts/lexicon_auto_adapt.py rollback --word <word> [--scope shadow|pending|main]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'core'))

import type_router as tr  # noqa: E402

REF = ROOT / 'references'
SHADOW_PATH = REF / 'lexicon-shadow.json'
PENDING_PATH = REF / 'lexicon-pending.json'
LOG_PATH = REF / 'lexicon-autoadapt-log.jsonl'
BASELINE_PATH = REF / 'lexicon-baseline.json'
MAP_PATH = REF / 'engine-type-map.json'

TYPES = ('finance', 'tech', 'sentiment', 'general')
_CANDIDATE_BLOCK = {'差评', '口碑', '投诉', '召回', '翻车', '开源', '机器人'}
GRAY_WEIGHT = 0.3
_STOP_EN = {'the', 'a', 'an', 'of', 'in', 'on', 'for', 'with', 'to', 'and', 'or', 'from',
            'by', 'at', 'is', 'are', 'was', 'were', 'be', 'this', 'that', 'it', 'as',
            '2026', '2025', 'latest', 'progress', 'analysis', 'report', 'news', 'update',
            'new', 'statistics', 'event', 'timeline'}
_STOP_ZH = {'的', '了', '和', '与', '在', '是', '有', '及', '最新', '分析', '报告', '进展'}


def _enabled() -> bool:
    return os.environ.get('INFOSEEK_LEX_AUTOADAPT', 'off').strip().lower() in ('on', '1', 'true')


def _shadow_only() -> bool:
    return os.environ.get('INFOSEEK_LEX_SHADOW_ONLY', 'on').strip().lower() not in ('0', 'off', 'false')


def _atomic(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix='.' + path.name + '.', suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.unlink(tmp)
            except OSError:
                pass


def _load(path: Path, default: dict) -> dict:
    try:
        d = json.loads(path.read_text(encoding='utf-8'))
        return d if isinstance(d, dict) else dict(default)
    except Exception:
        return dict(default)


def _audit(action: str, detail: dict) -> None:
    try:
        rec = {'ts': time.strftime('%Y-%m-%dT%H:%M:%S'), 'action': action, 'detail': detail}
        with LOG_PATH.open('a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    except Exception:
        pass


def cmd_init() -> int:
    if not SHADOW_PATH.exists():
        _atomic(SHADOW_PATH, {'_meta': {'version': '1.0.0', 'note': 'L2 影子词典；classify 永不读'},
                              'words': {t: {} for t in TYPES}})
    if not PENDING_PATH.exists():
        _atomic(PENDING_PATH, {'_meta': {'version': '1.0.0'}, 'items': []})
    if not BASELINE_PATH.exists():
        _atomic(BASELINE_PATH, {'_meta': {'version': '1.0.0', 'created': time.strftime('%Y-%m-%d')},
                                'snapshots': []})
    LOG_PATH.touch(exist_ok=True)
    _audit('init', {'files': [SHADOW_PATH.name, PENDING_PATH.name, BASELINE_PATH.name]})
    print('initialized:', ', '.join(p.name for p in (SHADOW_PATH, PENDING_PATH, BASELINE_PATH, LOG_PATH)))
    return 0


def cmd_status() -> int:
    sh = _load(SHADOW_PATH, {'words': {}})
    pe = _load(PENDING_PATH, {'items': []})
    bl = _load(BASELINE_PATH, {'snapshots': []})
    n_words = sum(len(v) for v in (sh.get('words') or {}).values())
    print(json.dumps({
        'autoadapt': _enabled(), 'shadow_only': _shadow_only(),
        'shadow_words': n_words, 'pending': len(pe.get('items') or []),
        'snapshots': len(bl.get('snapshots') or []),
        'audit_lines': sum(1 for _ in LOG_PATH.open(encoding='utf-8')) if LOG_PATH.exists() else 0,
    }, ensure_ascii=False, indent=1))
    return 0


def _score(q: str, keywords: dict, suppress: dict, margin: float) -> dict:
    """与 type_router.classify 等价的评分（不含 L1），但不触碰全局状态。"""
    scores = {}
    ql = str(q or '').lower()
    for t, kws in keywords.items():
        s = 0.0
        for kw, w in (kws or {}).items():
            if not tr._kw_hit(str(kw), ql):
                continue
            if tr._suppressed(str(kw), ql, suppress.get(t) or []):
                continue
            s += float(w)
        scores[t] = s
    if not scores:
        return {'type': 'general', 'scores': scores, 'low_confidence': True}
    ordered = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    best, best_s = ordered[0]
    second = ordered[1][1] if len(ordered) > 1 else 0.0
    low = best_s <= 0 or best_s - second < margin
    return {'type': 'general' if low else best, 'scores': scores, 'low_confidence': low}


def _load_samples(path: Path) -> list:
    out = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        try:
            d = json.loads(line)
        except Exception:
            continue
        q, lab = d.get('query'), d.get('label') or d.get('type')
        if q and lab in TYPES:
            out.append({'query': q, 'label': lab, 'source': d.get('label_source', '')})
    return out


def _tokens(q: str) -> list:
    """英文按词、中文按 2-4 字滑窗；过滤意图词与停用词。"""
    text = str(q or '').lower()
    out = []
    for w in re.findall(r"[a-z][a-z&-]{2,}", text):
        if w not in _STOP_EN and w not in _CANDIDATE_BLOCK:
            out.append(w)
    zh = re.findall(r"[\u4e00-\u9fff]+", text)
    for seg in zh:
        for n in (2, 3, 4):
            for i in range(len(seg) - n + 1):
                w = seg[i:i + n]
                if w not in _STOP_ZH and w not in _CANDIDATE_BLOCK:
                    out.append(w)
    return sorted(set(out))


def _main_keywords() -> dict:
    cfg = tr._load()
    return {t: dict(v or {}) for t, v in (cfg.get('keywords') or {}).items()}


def mine_candidates(samples: list, min_doc: int = 2, keywords: dict = None) -> dict:
    """从错判样本挖候选词：类内高频 + 跨类去重 + 主词典去重。"""
    kw = keywords if keywords is not None else _main_keywords()
    existing = {w for ws in kw.values() for w in ws}
    cfg = tr._load()
    params = (cfg.get('suppress') or {}, float(cfg.get('margin', 1.0)))
    wrong = [s for s in samples
             if _score(s['query'], kw, *params)['type'] != s['label']]
    by_label = {}
    for s in wrong:
        by_label.setdefault(s['label'], []).append(s['query'])
    out = {}
    for label, qs in by_label.items():
        freq = {}
        for q in qs:
            for w in _tokens(q):
                freq[w] = freq.get(w, 0) + 1
        picked = {}
        for w, n in sorted(freq.items(), key=lambda kv: (-kv[1], kv[0])):
            if n < min_doc or w in existing:
                continue
            other = sum(1 for lab, others in by_label.items()
                        if lab != label for q in others if w in q.lower())
            if other > n:                      # 跨类冲突：其他类出现更多则不收
                continue
            ev = [q for q in qs if w in q.lower()][:3]
            picked[w] = {'weight': 2, 'docs': n, 'evidence': ev}
        if picked:
            out[label] = picked
    return {'wrong_samples': len(wrong), 'candidates': out}


def cmd_mine(a) -> int:
    samples = _load_samples(Path(a.samples))
    if not samples:
        print('no valid samples'); return 2
    res = mine_candidates(samples, int(a.min_doc), _main_keywords())
    if a.write:
        sh = _load(SHADOW_PATH, {'words': {}})
        sh.setdefault('words', {})
        added = 0
        for t, words in res['candidates'].items():
            bucket = sh['words'].setdefault(t, {})
            for w, meta in words.items():
                if w not in bucket:
                    bucket[w] = meta['weight']; added += 1
        _atomic(SHADOW_PATH, sh)
        _audit('mine', {'wrong': res['wrong_samples'], 'added': added, 'write': True})
        res['written'] = added
    else:
        _audit('mine', {'wrong': res['wrong_samples'], 'write': False})
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


def cmd_evaluate(a) -> int:
    cfg = tr._load()
    keywords = {t: dict(v or {}) for t, v in (cfg.get('keywords') or {}).items()}
    shadow = _load(Path(a.shadow) if a.shadow else SHADOW_PATH, {'words': {}}).get('words') or {}
    samples = _load_samples(Path(a.samples))
    if not samples:
        print('no valid samples'); return 2

    # G1: 人工确认标签（样本来源可空则 WARN，不阻断骨架阶段）
    g1_bad = [s['query'] for s in samples if s.get('source') and s['source'] != 'human']
    # G2: 意图混杂词黑名单
    shadow_words = {w for ws in shadow.values() for w in ws}
    g2_bad = sorted(w for w in shadow_words if w in _CANDIDATE_BLOCK)
    # G3: 物理隔离——评分前快照主词典，评分后比对
    before = json.dumps(cfg.get('keywords'), ensure_ascii=False, sort_keys=True)

    base_err = sh_err = low_base = low_shadow = 0
    details = []
    for s in samples:
        b = _score(s['query'], keywords, cfg.get('suppress') or {}, float(cfg.get('margin', 1.0)))
        kw2 = {t: dict(v or {}) for t, v in keywords.items()}
        for t, ws in shadow.items():
            for w, weight in (ws or {}).items():
                kw2.setdefault(t, {})[w] = float(weight)
        h = _score(s['query'], kw2, cfg.get('suppress') or {}, float(cfg.get('margin', 1.0)))
        base_err += b['type'] != s['label']
        sh_err += h['type'] != s['label']
        low_base += bool(b['low_confidence'])
        low_shadow += bool(h['low_confidence'])
        if b['type'] != h['type']:
            details.append({'query': s['query'], 'base': b['type'], 'shadow': h['type'], 'gold': s['label']})

    after = json.dumps(cfg.get('keywords'), ensure_ascii=False, sort_keys=True)
    g3_ok = before == after
    delta = sh_err - base_err                       # G4：必须 = 0
    low_gain = low_base - low_shadow                # G5：>0 为好
    acc_base = (len(samples) - base_err) / len(samples)
    acc_shadow = (len(samples) - sh_err) / len(samples)
    lift = round(acc_shadow - acc_base, 4)

    result = {
        'samples': len(samples), 'shadow_words': len(shadow_words),
        'g1_unconfirmed': len(g1_bad), 'g2_blocked_words': g2_bad,
        'g3_physical_isolation': g3_ok,
        'base_errors': base_err, 'shadow_errors': sh_err, 'misjudge_delta': delta,
        'low_base': low_base, 'low_shadow': low_shadow, 'low_conf_gain': low_gain,
        'accuracy_lift': lift, 'verdict': '',
    }
    gates = []
    gates.append(('G1 人工标签', not g1_bad))
    gates.append(('G2 意图混杂词', not g2_bad))
    gates.append(('G3 影子隔离', g3_ok))
    gates.append(('G4 误判增量≤0', delta <= 0))   # 允许减少误判，禁止新增
    gates.append(('G5 低置信不升', low_gain >= 0))
    result['gates'] = {name: bool(ok) for name, ok in gates}
    result['verdict'] = 'reject' if (g2_bad or not g3_ok or delta > 0 or low_gain < 0) else (
        'approve_pending' if low_gain > 0 else 'no_gain')
    result['changed'] = details[:20]
    print(json.dumps(result, ensure_ascii=False, indent=1))

    snap = {'ts': time.strftime('%Y-%m-%dT%H:%M:%S'), 'samples': len(samples),
            'base_errors': base_err, 'shadow_errors': sh_err, 'low_conf_gain': low_gain,
            'lift': lift, 'verdict': result['verdict']}
    bl = _load(BASELINE_PATH, {'snapshots': []})
    bl.setdefault('snapshots', []).append(snap)
    _atomic(BASELINE_PATH, bl)
    _audit('evaluate', {'samples': len(samples), 'verdict': result['verdict'], 'delta': delta})
    return 0 if result['verdict'] != 'reject' else 1


def cmd_promote(a) -> int:
    """审批生效：需 --confirm；按 0.3 灰度权重写入主词典，并留快照供回滚。"""
    sh = _load(SHADOW_PATH, {'words': {}})
    word = a.word
    hit = [(t, float(v[word])) for t, v in (sh.get('words') or {}).items() if word in (v or {})]
    if not hit:
        print(json.dumps({'ok': False, 'reason': 'word not in shadow', 'word': word},
                         ensure_ascii=False)); return 2
    t, raw_w = hit[0]
    preview = {'word': word, 'type': t, 'raw_weight': raw_w,
               'gray_weight': round(raw_w * GRAY_WEIGHT, 4)}
    if not a.confirm:
        print(json.dumps({'ok': False, 'need_confirm': True, **preview},
                         ensure_ascii=False)); return 0
    cfg = _load(MAP_PATH, tr._load())   # 以 MAP_PATH 为真源（测试可重定向）；缺失时回退 tr
    cfg.setdefault('keywords', {}).setdefault(t, {})
    old = cfg['keywords'][t].get(word)
    cfg['keywords'][t][word] = round(raw_w * GRAY_WEIGHT, 4)
    _atomic(MAP_PATH, cfg)                      # 真源落盘
    sh['words'][t].pop(word, None)
    _atomic(SHADOW_PATH, sh)
    bl = _load(BASELINE_PATH, {'snapshots': []})
    bl.setdefault('snapshots', []).append({
        'ts': time.strftime('%Y-%m-%dT%H:%M:%S'), 'action': 'promote',
        'word': word, 'type': t, 'previous': old, 'new': cfg['keywords'][t][word]})
    _atomic(BASELINE_PATH, bl)
    pe = _load(PENDING_PATH, {'items': []})
    pe.setdefault('items', []).append({'word': word, 'type': t, 'status': 'promoted',
                                       'ts': time.strftime('%Y-%m-%dT%H:%M:%S')})
    _atomic(PENDING_PATH, pe)
    _audit('promote', dict(preview, previous=old))
    print(json.dumps({'ok': True, **preview, 'previous': old}, ensure_ascii=False))
    return 0


def cmd_rollback(a) -> int:
    scope = a.scope or 'shadow'
    if scope == 'main':
        cfg = _load(MAP_PATH, tr._load())
        bl = _load(BASELINE_PATH, {'snapshots': []})
        snap = next((x for x in reversed(bl.get('snapshots') or [])
                     if x.get('action') == 'promote' and x.get('word') == a.word), None)
        found, restored = False, None
        for t, ws in (cfg.get('keywords') or {}).items():
            if a.word in (ws or {}):
                found = True
                old = snap.get('previous') if snap else None
                if old is None:
                    ws.pop(a.word, None); restored = 'removed'
                else:
                    ws[a.word] = old; restored = old
        if found and not a.dry_run:
            _atomic(MAP_PATH, cfg)
        _audit('rollback', {'word': a.word, 'scope': 'main', 'removed': int(found),
                            'restored': restored, 'dry_run': bool(a.dry_run)})
        print(json.dumps({'word': a.word, 'scope': 'main', 'removed': int(found),
                          'restored': restored, 'dry_run': bool(a.dry_run)},
                         ensure_ascii=False))
        return 0
    path = SHADOW_PATH if scope == 'shadow' else PENDING_PATH
    d = _load(path, {})
    before = json.dumps(d, ensure_ascii=False, sort_keys=True)
    removed = 0
    if scope == 'shadow':
        for t in list((d.get('words') or {}).keys()):
            if a.word in d['words'][t]:
                del d['words'][t][a.word]; removed += 1
    else:
        items = d.get('items') or []
        d['items'] = [x for x in items if x.get('word') != a.word]
        removed = len(items) - len(d['items'])
    if removed and not a.dry_run:
        _atomic(path, d)
    after = json.dumps(d, ensure_ascii=False, sort_keys=True)
    _audit('rollback', {'word': a.word, 'scope': scope, 'removed': removed,
                        'changed': before != after, 'dry_run': bool(a.dry_run)})
    print(json.dumps({'word': a.word, 'scope': scope, 'removed': removed,
                      'dry_run': bool(a.dry_run)}, ensure_ascii=False))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('init')
    sub.add_parser('status')
    mi = sub.add_parser('mine')
    mi.add_argument('--samples', required=True)
    mi.add_argument('--min-doc', type=int, default=2)
    mi.add_argument('--write', action='store_true')
    ev = sub.add_parser('evaluate')
    ev.add_argument('--samples', required=True)
    ev.add_argument('--shadow', default=None)
    pm = sub.add_parser('promote')
    pm.add_argument('--word', required=True)
    pm.add_argument('--confirm', action='store_true')
    rb = sub.add_parser('rollback')
    rb.add_argument('--word', required=True)
    rb.add_argument('--scope', choices=('shadow', 'pending', 'main'), default='shadow')
    rb.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    fn = {'init': cmd_init, 'status': cmd_status, 'mine': cmd_mine,
          'evaluate': cmd_evaluate, 'promote': cmd_promote,
          'rollback': cmd_rollback}[a.cmd]
    return fn() if a.cmd in ('init', 'status') else fn(a)


if __name__ == '__main__':
    sys.exit(main())
