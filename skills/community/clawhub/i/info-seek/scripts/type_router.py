#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""type_router.py — 白名单类型启用（P1 · mod-v1.4.0）

三态（INFOSEEK_TYPE_ENABLE）：
  off（默认）  原样返回，零开销
  shadow       只记录"本应启用的子集"，不改变引擎池
  on           返回 白名单 ∩ type_map[类型]；空集 → 回退全集

安全约束：本模块只做**子集选择**，不扩大白名单；传入的 engines 应已过 router 准入。

分类：加权关键词打分 + margin 置信；低置信/无命中 → general。
审计：shadow/on 时写 type-decisions.jsonl（采样上限，避免拖慢主链）。
"""
import json
import os
import re
import time
from pathlib import Path

ROOT = Path(__file__).parent.parent
TYPE_MAP_PATH = Path(os.environ.get('INFOSEEK_TYPE_MAP')
                     or (ROOT / 'references' / 'engine-type-map.json'))
_DECISION_PATH = Path(os.environ.get('INFOSEEK_DATA_DIR')
                      or (Path.home() / '.infoseek')) / 'type-decisions.jsonl'

_CACHE = {'mtime': None, 'data': None}
_LEX_CACHE = {'mtime': None, 'data': None}
_CONFLICT_CACHE = {'mtime': None, 'data': None}
_MODES = ('off', 'shadow', 'on')

LEX_PATH = ROOT / 'references' / 'lexicon-synonyms.json'
CONFLICT_PATH = ROOT / 'references' / 'lexicon-conflicts.json'

# 繁→简字符级映射（零依赖，不引 opencc；仅覆盖语义层词表相关字）
_S2T_MAP = {
    '財': '财', '報': '报', '務': '务', '個': '个', '稅': '税', '貸': '贷',
    '導': '导', '體': '体', '圓': '圆', '機': '机', '顯': '显', '國': '国',
    '網': '网', '數': '数', '據': '据', '產': '产', '業': '业', '經': '经',
    '濟': '济', '費': '费', '證': '证', '監': '监', '會': '会', '萬': '万',
    '億': '亿', '點': '点', '與': '与', '論': '论', '語': '语', '聲': '声',
    '應': '应', '對': '对', '開': '开', '關': '关', '進': '进', '運': '运',
    '動': '动', '設': '设', '計': '计', '資': '资', '訊': '讯', '線': '线',
    '內': '内', '兩': '两', '製': '制', '餘': '余', '價': '价', '銷': '销',
    '售': '售', '場': '场', '營': '营', '護': '护', '險': '险', '賠': '赔',
    '償': '偿', '標': '标', '準': '准', '規': '规', '則': '则', '區': '区',
    '縣': '县', '潔': '洁', '輿': '舆', '歸': '归', '納': '纳', '餘': '余',
}


def to_simplified(text: str) -> str:
    """繁体 → 简体（字符级查表，未覆盖字原样保留）。"""
    return ''.join(_S2T_MAP.get(ch, ch) for ch in str(text or ''))


def _lex_enabled() -> bool:
    # v2.7.23：数据支持默认开启（473 准确率不退化、低置信 133→34、#201 跨类误判已修正）
    # 设 INFOSEEK_LEX_SEMANTIC=0 可回退关闭
    return os.environ.get('INFOSEEK_LEX_SEMANTIC', 'on').strip().lower() in ('on', '1', 'true')


def _load_lex() -> dict:
    try:
        m = LEX_PATH.stat().st_mtime_ns
    except Exception:
        return {}
    if _LEX_CACHE['data'] is not None and _LEX_CACHE['mtime'] == m:
        return _LEX_CACHE['data']
    try:
        d = json.loads(LEX_PATH.read_text(encoding='utf-8'))
    except Exception:
        d = {}
    _LEX_CACHE.update({'mtime': m, 'data': d})
    return d


def detect_lex_conflicts() -> dict:
    """读取跨类同词冲突显式声明（不参与计分，供审计与守护）。"""
    try:
        m = CONFLICT_PATH.stat().st_mtime_ns
    except Exception:
        return {}
    if _CONFLICT_CACHE['data'] is not None and _CONFLICT_CACHE['mtime'] == m:
        return _CONFLICT_CACHE['data']
    try:
        d = json.loads(CONFLICT_PATH.read_text(encoding='utf-8'))
    except Exception:
        d = {}
    _CONFLICT_CACHE.update({'mtime': m, 'data': d})
    return d


def _canon(name: str) -> str:
    try:
        from engine_router import _canon_engine
    except Exception:
        from scripts.engine_router import _canon_engine  # type: ignore
    return _canon_engine(name)


def _load() -> dict:
    try:
        m = TYPE_MAP_PATH.stat().st_mtime_ns
    except Exception:
        return {'margin': 1.0, 'keywords': {}, 'types': {}}
    if _CACHE['data'] is not None and _CACHE['mtime'] == m:
        return _CACHE['data']
    try:
        data = json.loads(TYPE_MAP_PATH.read_text(encoding='utf-8'))
        if not isinstance(data, dict):
            data = {}
    except Exception:
        data = {}
    data.setdefault('margin', 1.0)
    data.setdefault('keywords', {})
    data.setdefault('types', {})
    _CACHE['data'] = data
    _CACHE['mtime'] = m
    return data


def mode() -> str:
    v = str(os.environ.get('INFOSEEK_TYPE_ENABLE', 'off')).strip().lower()
    return v if v in _MODES else 'off'


def _kw_hit(kw: str, q: str) -> bool:
    """关键词命中判定：纯 ASCII 关键词须词边界，避免 PE 命中 open / AI 命中 said。

    中文关键词仍用子串（中文无空格边界）；ASCII 关键词两侧不得紧邻字母数字，
    因此 "AI芯片" 命中、"openai" 不命中 pe。
    """
    k = str(kw).lower()
    if not k:
        return False
    if re.search(r'[a-z0-9]', k) and not re.search(r'[\u4e00-\u9fff]', k):
        return re.search(r'(?<![a-z0-9])' + re.escape(k) + r'(?![a-z0-9])', q) is not None
    return k in q


def _suppressed(kw: str, q: str, rules: list) -> bool:
    """关键词级语境排除：kw 命中但同现「冲突词」时不计分（不做全局提权）。

    例：tech 的「开源」在「开源证券/开源节流/开源众包」中不算技术信号；
        sentiment 的「口碑」在「口碑歌曲/简谱」中不算舆情信号。
    规则来自 type_map.suppress，可逐条增删（可回滚、可审计）。
    """
    if not rules:
        return False
    k = str(kw).lower()
    for r in rules:
        if not isinstance(r, dict):
            continue
        if str(r.get('kw') or '').lower() != k:
            continue
        for w in (r.get('with') or []):
            if str(w).lower() in q:
                return True
    return False


def _is_negated(q: str, kw: str, negs: list, window: int) -> bool:
    """关键词是否被近邻否定词修饰（否定词结尾 → kw 起点距离 ≤ window）。"""
    idx = q.find(str(kw).lower())
    if idx < 0:
        return False
    for neg in negs:
        p = q.rfind(str(neg).lower(), 0, idx + len(str(kw)))
        if p >= 0 and 0 <= idx - (p + len(str(neg))) <= window:
            return True
    return False


def _apply_l1(q: str, scores: dict, cfg: dict) -> float:
    """L1 词元语义层：同义归一 + 繁简归一 + general 特征 + 否定降权（就地改 scores）。"""
    lex = _load_lex()
    if not lex:
        return 0.0
    qn = q  # classify 入口已完成繁简归一，这里直接用
    kws_by_type = cfg.get('keywords') or {}
    suppress = cfg.get('suppress') or {}
    for t, amap in (lex.get('synonyms') or {}).items():
        for alias, canon in (amap or {}).items():
            if to_simplified(alias) in qn and str(canon) in (kws_by_type.get(t) or {}):
                if not _suppressed(str(canon), qn, suppress.get(t) or []):
                    scores[t] = scores.get(t, 0.0) + float(kws_by_type[t][canon])
    # general 特征降权 0.5×：只用于抬高 general 置信度，不压过领域实体词；
    # 长提示覆盖短提示（「是什么意思」命中后不再重复计「意思」）。
    _gh = float(lex.get('general_hint_weight', 0.5))
    _covered = []
    hint = 0.0
    for kw, w in sorted((lex.get('general_hints') or {}).items(),
                        key=lambda kv: -len(str(kv[0]))):
        k = str(kw)
        if k in qn and not any(k in c for c in _covered):
            hint += float(w) * _gh
            _covered.append(k)
    negs = lex.get('negations') or []
    if negs:
        nw = float(lex.get('neg_weight', 0.3))
        win = int(lex.get('neg_window', 2))
        for t, kws in kws_by_type.items():
            for kw, w in (kws or {}).items():
                if _kw_hit(kw, qn) and _is_negated(qn, kw, negs, win):
                    scores[t] -= float(w) * (1.0 - nw)
    return hint


def classify(query: str) -> dict:
    """加权关键词分类 → {type, scores, score, margin, low_confidence}。"""
    cfg = _load()
    q = str(query or '').lower()
    if _lex_enabled():
        q = to_simplified(q)   # 繁简归一在词典命中之前，原词典与 L1 共用同一 q
    scores = {}
    suppress = cfg.get('suppress') or {}
    for t, kws in (cfg.get('keywords') or {}).items():
        s = 0
        rules = suppress.get(t) or []
        for kw, w in (kws or {}).items():
            if not _kw_hit(kw, q):
                continue
            if _suppressed(kw, q, rules):
                continue      # 语境排除：多义词在特定搭配下不计分
            s += float(w)
        scores[t] = s
    hint = 0.0
    if _lex_enabled():
        hint = _apply_l1(q, scores, cfg) or 0.0
    if not scores:
        return {'type': 'general', 'scores': {}, 'score': 0.0,
                'margin': 0.0, 'low_confidence': True}
    ordered = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    best, best_s = ordered[0]
    second_s = ordered[1][1] if len(ordered) > 1 else 0.0
    margin = best_s - second_s
    low = best_s <= 0 or margin < float(cfg.get('margin', 1.0))
    # L1 general 特征只抬高 general 置信度，不参与领域间 margin（避免
    # 「ai 图片」tech=1 / general=0.5 时 margin 被压到 0.5 而误判低置信）。
    if low and hint > 0:
        low = False
    return {'type': 'general' if (best_s <= 0 or margin < float(cfg.get('margin', 1.0))) else best,
            'scores': scores, 'score': best_s, 'margin': margin,
            'general_hint': round(hint, 2), 'low_confidence': low}


def enabled_for_type(qtype: str) -> set:
    """type_map 启用子集（canon 名）；未知类型/空 → 空集（表示回退全集）。"""
    cfg = _load()
    t = (cfg.get('types') or {}).get(qtype)
    if not t:
        t = (cfg.get('types') or {}).get('general') or {}
    return {_canon(e) for e in (t.get('engines') or []) if str(e).strip()}


def excluded_for_type(qtype: str) -> set:
    """type_map 排除集（canon 名）；用于「全集减例外」。"""
    cfg = _load()
    t = (cfg.get('types') or {}).get(qtype)
    if not t:
        t = (cfg.get('types') or {}).get('general') or {}
    return {_canon(e) for e in (t.get('exclude') or []) if str(e).strip()}


def apply(engines: list, query: str):
    """按类型过滤引擎池；返回 (engines, decision)。

    默认 off → 原样返回。shadow → 原样返回但记录本应结果。on → 白名单∩type_map（空集回退）。
    """
    m = mode()
    if m == 'off' or not engines:
        return engines, None
    res = classify(query)
    allowed = enabled_for_type(res['type'])
    excluded = excluded_for_type(res['type'])
    if not allowed and not excluded:
        decision = {'mode': m, 'type': res['type'], 'fallback': True,
                    'reason': 'empty_type_set', 'before': len(engines), 'after': len(engines)}
        _record(query, decision, res)
        return engines, decision
    if allowed:
        filtered = [(n, f) for n, f in engines
                    if _canon(n) in allowed and _canon(n) not in excluded]
    else:  # 全集减例外
        filtered = [(n, f) for n, f in engines if _canon(n) not in excluded]
    decision = {'mode': m, 'type': res['type'], 'fallback': False,
                'before': len(engines), 'after': len(filtered),
                'kept': [n for n, _ in filtered],
                'dropped': [n for n, _ in engines
                            if n not in {k for k, _ in filtered}]}
    _record(query, decision, res)
    if m == 'shadow' or not filtered:
        if m == 'on' and not filtered:
            decision['fallback'] = True
            decision['reason'] = 'empty_intersection'
        return engines, decision
    return filtered, decision


def _record(query: str, decision: dict, cls: dict) -> None:
    try:
        _DECISION_PATH.parent.mkdir(parents=True, exist_ok=True)
        sc = cls.get('scores') or {}
        ordered = sorted(sc.items(), key=lambda kv: kv[1], reverse=True)
        raw = ''
        if ordered and ordered[0][1] > 0:
            # 唯一最高分才具方向性；并列（margin=0）不可用于词典建议
            if len(ordered) == 1 or ordered[0][1] > ordered[1][1]:
                raw = ordered[0][0]
        rec = {'ts': time.strftime('%Y-%m-%dT%H:%M:%S'), 'query': str(query)[:120],
               'classified': cls.get('type'), 'score': cls.get('score'),
               'margin': cls.get('margin'), 'low_confidence': cls.get('low_confidence'),
               'raw_type': raw, **decision}
        with open(_DECISION_PATH, 'a', encoding='utf-8') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    except Exception:
        pass


def report() -> dict:
    cfg = _load()
    return {'mode': mode(), 'margin': cfg.get('margin', 1.0),
            'types': {t: sorted({_canon(e) for e in (v.get('engines') or [])})
                      for t, v in (cfg.get('types') or {}).items()},
            'keywords': {t: len(v or {}) for t, v in (cfg.get('keywords') or {}).items()},
            'path': str(TYPE_MAP_PATH)}


def _cli(argv=None) -> int:
    import sys
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] == 'report':
        print(json.dumps(report(), ensure_ascii=False, indent=2))
        return 0
    if args[0] == 'classify':
        q = ' '.join(args[1:])
        print(json.dumps(classify(q), ensure_ascii=False, indent=2))
        return 0
    print('[type-router] 用法: report | classify <query>', file=sys.stderr)
    return 2


if __name__ == '__main__':
    import sys
    sys.exit(_cli())
