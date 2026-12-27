#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""query_sample_kit.py — 真实 query 样本表：采集 / 校正 / 校验 / 复验预演（mod-v1.2.1）

用途：为 B 复验（type_enable 真实流量验证）准备一份「可人工校正的 query 样表」，
并把它一键跑成 shadow 跑量 + 门禁结论。

设计口径：
  - 样本只能来自真实流量（decisions / 访问日志）；基准集只能标 synthetic 做流程演练
  - 人工校正列（label / label_status）与机器参考列（label_hint）分离，避免"参考标签当金标"
  - 未 confirmed 的样本默认不参与验收判定（rehearse 会报告 confirmed 比例）

子命令：
  template                     生成空白样表（CSV + JSONL 表头）
  sample --from benchmark|goldset|decisions --n 300 [--stratify label]
  to-csv --in sample.jsonl --out sample.csv
  validate --in sample.jsonl
  stat --in sample.jsonl
  rehearse --in sample.jsonl --out-dir <dir>     # shadow-run + check 一键
  prep --from benchmark --n 300 --out-dir <dir>  # sample + csv + validate + stat

用法（目标机真实样本）：
  python scripts/query_sample_kit.py sample --from decisions \\
      --path ~/.infoseek/type-decisions.jsonl --n 300 --out sample.jsonl
  python scripts/query_sample_kit.py to-csv --in sample.jsonl --out sample.csv   # 人工填 label
  python scripts/query_sample_kit.py validate --in sample.jsonl
  python scripts/query_sample_kit.py rehearse --in sample.jsonl --out-dir ./rehearsal
"""
import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT / 'core'), str(ROOT / 'scripts'), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

BENCH = ROOT / 'references' / 'query-benchmark-v1.jsonl'
GOLDSET = ROOT / 'references' / 'type-goldset-v2.jsonl'
LABELS = ('finance', 'tech', 'sentiment', 'general')
LANGS = ('zh', 'en', 'mixed')
FIELDS = ['id', 'query', 'lang', 'label_hint', 'hint_source', 'label',
          'label_status', 'label_source', 'note']
# 三态来源（采集规则 · 2.7.15）：
#   seed       种子召回派生（只作召回源，不得当标签）
#   classifier 分类器预标（raw_type/classify，须人工终审）
#   human      人工终审（唯一可 confirmed 的来源）
HINT_SOURCES = ('seed', 'classifier', 'human')
LABEL_SOURCES = ('human',)          # label 只允许人工来源


def _load_jsonl(p) -> list:
    out = []
    p = Path(p)
    if not p.exists():
        return out
    for line in p.read_text(encoding='utf-8').splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return out


def _qid(q: str) -> str:
    return 'q' + hashlib.md5(q.strip().lower().encode('utf-8')).hexdigest()[:8]


def _lang(q: str) -> str:
    has_cn = any('\u4e00' <= ch <= '\u9fff' for ch in q)
    has_en = any(ch.isalpha() and ch.isascii() for ch in q)
    return 'mixed' if (has_cn and has_en) else ('zh' if has_cn else 'en')


def _stratified(rows: list, key: str, n: int) -> list:
    """按 key 分层等比抽样（不足则全取；保持稳定顺序）。"""
    groups = {}
    for r in rows:
        groups.setdefault(str(r.get(key) or 'unknown'), []).append(r)
    per = max(1, n // max(1, len(groups)))
    out = []
    for k in sorted(groups):
        out.extend(groups[k][:per])
    return out[:n]


def cmd_template(out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / 'query-sample-template.csv'
    with csv_path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['id', 'query', 'lang(zh/en/mixed)', 'label_hint(参考·勿当金标)',
                    'hint_source(seed/classifier/human)', 'label(finance/tech/sentiment/general)',
                    'label_status(pending/confirmed)', 'label_source(仅 human)', 'note'])
        w.writerow(['q-example-01', '示例：某公司三季度财报', 'zh', 'finance', 'seed', '',
                    'pending', '', '删掉本行后填写'])
    jsonl_path = out_dir / 'query-sample-template.jsonl'
    jsonl_path.write_text('', encoding='utf-8')
    return {'ok': True, 'csv': str(csv_path), 'jsonl': str(jsonl_path),
            'fields': FIELDS, 'note': 'CSV 为人工填写入口；填完用 to-csv 反向导入或直接 validate'}


def cmd_sample(src: str, path: str, n: int, out: Path, hint_from: str = 'seed') -> dict:
    """采集：种子只做召回；label_hint 来源由 hint_from 决定，label 一律留空待人工终审。

    hint_from=seed       用数据集自带 type/label_hint（种子派生，仅召回参考）
    hint_from=classifier 现场 classify() 预标（raw_type/type）
    hint_from=none       不出 hint（纯召回，等人工）
    """
    src = (src or 'benchmark').lower()
    hint_from = (hint_from or 'seed').lower()
    if hint_from not in ('seed', 'classifier', 'none'):
        raise ValueError(f'未知 hint_from: {hint_from}（seed|classifier|none）')
    if src == 'benchmark':
        rows, hint_source, status = _load_jsonl(BENCH), 'seed', 'pending'
    elif src == 'goldset':
        rows, hint_source, status = _load_jsonl(GOLDSET), 'seed', 'pending'
    elif src == 'decisions':
        rows = []
        for r in _load_jsonl(Path(path)):
            rows.append({'query': r.get('query'), 'label_hint': r.get('raw_type') or r.get('classified') or '',
                         'label': '', 'label_status': 'pending', 'hint_source': 'classifier',
                         'note': '来自真实决策记录（分类器预标），必须人工终审'})
        hint_source, status = 'classifier', 'pending'
    else:
        raise ValueError(f'未知 source: {src}（benchmark|goldset|decisions）')

    norm, seen = [], set()
    for r in rows:
        q = str(r.get('query') or '').strip()
        k = ' '.join(q.lower().split())
        if not q or k in seen:
            continue
        seen.add(k)
        _hint = r.get('label_hint') or r.get('type') or ''
        if hint_from == 'none':
            _hint = ''
        elif hint_from == 'classifier':
            try:
                import type_router as _tr
                _c = _tr.classify(q)
                _hint = next((k for k, v in sorted(_c['scores'].items(), key=lambda kv: -kv[1]) if v > 0), '')
            except Exception:
                pass
        norm.append({
            'id': r.get('id') or _qid(q), 'query': q,
            'lang': r.get('lang') or _lang(q),
            'label_hint': _hint,
            'hint_source': r.get('hint_source') or (
                'classifier' if hint_from == 'classifier' else
                ('seed' if hint_from == 'seed' else '')),
            'label': '',
            'label_status': 'pending',
            'label_source': '',
            'note': r.get('note') or ('种子召回派生，需人工终审' if hint_source == 'seed' else ''),
        })
    picked = _stratified(norm, 'label_hint', n) if n < len(norm) else norm
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in picked) + '\n', encoding='utf-8')
    return {'ok': True, 'source': src, 'out': str(out), 'rows': len(picked),
            'hint_source': hint_source,
            'label_hint_dist': dict(Counter(r['label_hint'] or 'unknown' for r in picked))}


def cmd_to_csv(inp: Path, out: Path) -> dict:
    rows = _load_jsonl(inp)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['id', 'query', 'lang', 'label_hint(参考·勿当金标)', 'hint_source',
                    'label(待人工填)', 'label_status', 'label_source', 'note'])
        for r in rows:
            w.writerow([r.get('id'), r.get('query'), r.get('lang'), r.get('label_hint'),
                        r.get('hint_source') or 'seed', r.get('label'),
                        r.get('label_status', 'pending'), r.get('label_source', '') or '',
                        r.get('note', '')])
    return {'ok': True, 'csv': str(out), 'rows': len(rows),
            'hint': 'Excel 打开填 label 列后，用 from-csv 导回 jsonl'}


def _col(row: dict, prefix: str) -> str:
    """表头带括号注释（label(待人工填)）取值。

    前缀必须"整词对齐"：`label` 只匹配 `label` 或 `label(...)`，
    不得命中 `label_hint` / `label_status` / `label_source`
    （否则回导时会把参考标签误当人工标签）。
    """
    pfx = str(prefix).strip().lower()
    for k, v in (row or {}).items():
        if k and str(k).strip().lower() == pfx:
            return str(v or '').strip()
    for k, v in (row or {}).items():
        kk = str(k or '').strip().lower()
        if kk.startswith(pfx) and len(kk) > len(pfx) and kk[len(pfx)] == '(':
            return str(v or '').strip()
    return ''


def cmd_from_csv(inp: Path, out: Path) -> dict:
    with inp.open('r', encoding='utf-8-sig', newline='') as f:
        rd = csv.DictReader(f)
        rows = []
        for r in rd:
            q = _col(r, 'query')
            if not q or q.startswith('示例'):
                continue
            lab = _col(r, 'label(').lower()
            if lab not in LABELS:
                lab = _col(r, 'label').lower() if _col(r, 'label').lower() in LABELS else ''
            rows.append({'id': _col(r, 'id') or _qid(q), 'query': q,
                         'lang': _col(r, 'lang') or _lang(q),
                         'label_hint': _col(r, 'label_hint'),
                         'hint_source': _col(r, 'hint_source') or 'seed',
                         'label': lab,
                         'label_status': 'confirmed' if lab else 'pending',
                         'label_source': 'human' if lab else '',
                         'note': _col(r, 'note')})
            if rows[-1]['label_status'] == 'confirmed' and not rows[-1]['label']:
                rows[-1]['label_status'] = 'pending'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n', encoding='utf-8')
    return {'ok': True, 'out': str(out), 'rows': len(rows),
            'confirmed': sum(1 for r in rows if r['label_status'] == 'confirmed')}


def validate(inp: Path) -> dict:
    rows = _load_jsonl(inp)
    errs, warns = [], []
    seen = set()
    for i, r in enumerate(rows, 1):
        q = str(r.get('query') or '')
        if not q.strip():
            errs.append(f'第 {i} 行 query 为空')
            continue
        if len(q) > 200:
            errs.append(f'第 {i} 行 query 超长（{len(q)}）')
        k = ' '.join(q.lower().split())
        if k in seen:
            warns.append(f'第 {i} 行 query 重复：{q[:40]}')
        seen.add(k)
        if r.get('label') and r['label'] not in LABELS:
            errs.append(f'第 {i} 行 label 非法：{r["label"]}')
        if r.get('lang') and r['lang'] not in LANGS:
            warns.append(f'第 {i} 行 lang 非标准：{r["lang"]}')
        if r.get('label_status') == 'confirmed':
            if not r.get('label'):
                errs.append(f'第 {i} 行标 confirmed 但 label 为空')
            elif r.get('label_source') != 'human':
                errs.append(f'第 {i} 行 confirmed 必须来自人工终审'
                            f'（当前 label_source={r.get("label_source") or "空"}）')
        if r.get('label') and r.get('label_status') != 'confirmed':
            warns.append(f'第 {i} 行有 label 但未确认（不计入验收）')
    confirmed = sum(1 for r in rows if r.get('label_status') == 'confirmed')
    human = sum(1 for r in rows if r.get('label_source') == 'human')
    ratio = round(confirmed / len(rows), 3) if rows else 0.0
    src_cnt = dict(Counter(r.get('label_source') or 'none' for r in rows))
    hint_cnt = dict(Counter(r.get('hint_source') or 'none' for r in rows))
    return {'ok': not errs, 'rows': len(rows), 'confirmed': confirmed,
            'confirmed_ratio': ratio, 'human_source': human,
            'label_source_dist': src_cnt, 'hint_source_dist': hint_cnt,
            'errors': errs[:20], 'warnings': warns[:20],
            'verdict': ('ready' if (not errs and ratio >= 0.8) else
                        'needs_labeling' if not errs else 'invalid'),
            'rule': ('采集规则：种子只做召回（hint_source=seed，不得当标签）；'
                     '分类器预标（classifier）须人工终审；confirmed 只能来自 human；'
                     '真实样本 confirmed ≥ 80% 才可用于验收')}


INTENT_PATTERNS = ('怎么', '如何', '在哪', '哪里', '是什么', '什么意思', '拼音', '读音',
                   '模板', '话术', '文案', '图片', '怎么写', '入口', '官网', '下载',
                   '查询', '最新', '是什么东西', '怎么用', '教程')


def _purpose(row: dict, cls: dict) -> dict:
    """给每条样本定性「用途」：它在复验里承担什么角色、要不要纳入验收分母。"""
    hint = str(row.get('label_hint') or '')
    cur = (cls or {}).get('type')
    low = bool((cls or {}).get('low_confidence'))
    q = str(row.get('query') or '')
    if low and hint and hint != 'general':
        return {'code': 'GAP', 'in_acceptance': '是',
                'purpose': f'缺口验证：主题属 {hint}，当前低置信（未命中/边际不足），用于确认补词后是否能转正',
                'action': '确认主题类别；若确认属该类别，说明这里是词典缺口'}
    if low and hint == 'general':
        return {'code': 'BASE_G', 'in_acceptance': '是',
                'purpose': 'general 基线：应保持低置信并回退全集，用于验证「不过度分类」',
                'action': '确认是否确为通用需求（非金融/科技/舆情）'}
    if any(k in q for k in INTENT_PATTERNS) and cur != 'general':
        return {'code': 'INTENT_MIX', 'in_acceptance': '是',
                'purpose': f'意图混杂复核：含获取/创作类意图词，当前判为 {cur}，用于判断是否该窄化引擎子集',
                'action': '判断是「主题检索」还是「工具型检索」；工具型建议标 general'}
    if cur == hint:
        return {'code': 'POS', 'in_acceptance': '是',
                'purpose': f'正向验证：{hint} 类型识别正确，用于证明真实语料上该类可被识别',
                'action': '确认类别即可'}
    return {'code': 'MISMATCH', 'in_acceptance': '是',
            'purpose': f'误判复核：期望 {hint}、当前判为 {cur}，用于确认是标签问题还是词典问题',
            'action': '确认应属类别；若应属该类别则为词典缺口'}


REVIEW_COLS = ['seq', 'id', 'query', 'lang', 'label_hint', 'current_type',
               'low_confidence', 'score', 'margin', 'purpose_code', 'purpose',
               'action', 'in_acceptance', 'label', 'label_status', 'note']


def review(inp: Path, out_csv: Path, split_dir: Path = None, top_n: int = 20,
           out_md: Path = None) -> dict:
    """生成逐条用途说明的审核表（CSV + 按类别分片 + 汇总）。"""
    try:
        import type_router as tr
    except Exception as e:  # 无分类器时退化为按 hint 分组
        tr = None
        _err = str(e)
    rows = _load_jsonl(inp)
    out = []
    for i, r in enumerate(rows, 1):
        cls = tr.classify(r.get('query', '')) if tr else {}
        pr = _purpose(r, cls)
        out.append({
            'seq': i, 'id': r.get('id') or _qid(str(r.get('query') or '')),
            'query': r.get('query', ''),
            'lang': r.get('lang') or '', 'label_hint': r.get('label_hint') or '',
            'current_type': (cls or {}).get('type') or '',
            'low_confidence': 'Y' if (cls or {}).get('low_confidence') else 'N',
            'score': (cls or {}).get('score', ''), 'margin': (cls or {}).get('margin', ''),
            'purpose_code': pr['code'], 'purpose': pr['purpose'], 'action': pr['action'],
            'in_acceptance': pr['in_acceptance'],
            'label': r.get('label') or '',
            'label_status': ('confirmed' if (r.get('label') and r.get('label_status') == 'confirmed')
                             else 'pending'),
            'note': r.get('note') or '',
        })
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=REVIEW_COLS)
        w.writeheader()
        for r in out:
            w.writerow(r)
    splits = []
    if split_dir:
        split_dir.mkdir(parents=True, exist_ok=True)
        for hint in ('finance', 'tech', 'sentiment', 'general'):
            sub_rows = [r for r in out if r['label_hint'] == hint]
            if not sub_rows:
                continue
            p2 = split_dir / f'review-{hint}.csv'
            with p2.open('w', encoding='utf-8-sig', newline='') as f:
                w = csv.DictWriter(f, fieldnames=REVIEW_COLS)
                w.writeheader()
                for r in sub_rows:
                    w.writerow(r)
            splits.append({'hint': hint, 'path': str(p2), 'rows': len(sub_rows)})
    md_path = None
    target_md = out_md or (out_csv.with_suffix('.md'))
    try:
        code_cn = {'POS': '正向验证', 'INTENT_MIX': '意图混杂', 'GAP': '缺口验证',
                   'BASE_G': 'general 基线', 'MISMATCH': '误判复核'}
        lines = ['# 473 条真实语料审核表', '',
                 '> 来源：百度/搜狗搜索建议（真实用户查询）｜标签为规则草案，需人工确认后改 `label` 与 `label_status`',
                 '', f'共 **{len(out)}** 条。用途分五类：' + '；'.join(
                     f'{code_cn.get(k, k)} {v} 条' for k, v in
                     Counter(r['purpose_code'] for r in out).most_common()), '',
                 '| # | query | 建议类别 | 当前判定 | 低置信 | 用途 | label(待填) |',
                 '|---|-------|---------|---------|-------|------|------------|']
        for r in out:
            lines.append('| {seq} | {q} | {h} | {c} | {lc} | {p} | |'.format(
                seq=r['seq'], q=str(r['query']).replace('|', '/'), h=r['label_hint'],
                c=r['current_type'], lc=r['low_confidence'],
                p=code_cn.get(r['purpose_code'], r['purpose_code'])))
        target_md.parent.mkdir(parents=True, exist_ok=True)
        target_md.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        md_path = str(target_md)
    except Exception:
        md_path = None
    return {'ok': True, 'doc': '逐条用途说明 + 待填 label', 'md': md_path,
            'rows': len(out), 'csv': str(out_csv),
            'purpose_counts': dict(Counter(r['purpose_code'] for r in out)),
            'by_hint_code': {h: dict(Counter(r['purpose_code'] for r in out if r['label_hint'] == h))
                             for h in ('finance', 'tech', 'sentiment', 'general')},
            'splits': splits, 'sample': out[:top_n]}


def stat(inp: Path) -> dict:
    rows = _load_jsonl(inp)
    return {'rows': len(rows),
            'lang': dict(Counter(r.get('lang') or '?' for r in rows)),
            'label_hint': dict(Counter(r.get('label_hint') or '?' for r in rows)),
            'label': dict(Counter(r.get('label') or 'unlabeled' for r in rows)),
            'label_source': dict(Counter(r.get('label_source') or '?' for r in rows)),
            'status': dict(Counter(r.get('label_status') or '?' for r in rows)),
            'avg_len': round(sum(len(str(r.get('query') or '')) for r in rows) / max(1, len(rows)), 1)}


def rehearse(inp: Path, out_dir: Path) -> dict:
    """一键：shadow-run + 门禁 check（有 confirmed 标签则报告分档准确率）。"""
    import type_enable_preflight as pf
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sr = pf.shadow_run(inp, out=None)
    chk = pf.check(inp)
    lab = [r for r in _load_jsonl(inp) if r.get('label') in LABELS]
    acc = None
    if lab:
        import type_router as tr
        hit = sum(1 for r in lab if tr.classify(r['query'])['type'] == r['label'])
        acc = round(hit / len(lab), 3)
    res = {'sample': str(inp), 'rows': sr['queries'],
           'shadow': {k: sr[k] for k in ('queries', 'decisions', 'miss_rate', 'fallback_rate',
                                         'keep_avg', 'drop_avg', 'latency_ms')},
           'preflight': {'verdict': chk['verdict'], 'pass': chk['pass'],
                         'warn': chk['warn'], 'fail': chk['fail'], 'sample': chk['sample']},
           'labeled_accuracy': acc,
           'labeled_rows': len(lab),
           'note': ('labeled_accuracy 仅在人工 confirmed 样本上有意义；'
                    'synthetic 的 label_hint 不作为金标')}
    (out_dir / 'rehearsal.json').write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding='utf-8')
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    t = sub.add_parser('template'); t.add_argument('--out-dir', default='.')
    s = sub.add_parser('sample')
    s.add_argument('--from', dest='src', default='benchmark')
    s.add_argument('--path', default='')
    s.add_argument('--n', type=int, default=300)
    s.add_argument('--hint-from', default='seed', choices=['seed', 'classifier', 'none'])
    s.add_argument('--out', required=True)
    c = sub.add_parser('to-csv'); c.add_argument('--in', dest='inp', required=True); c.add_argument('--out', required=True)
    f = sub.add_parser('from-csv'); f.add_argument('--in', dest='inp', required=True); f.add_argument('--out', required=True)
    v = sub.add_parser('validate'); v.add_argument('--in', dest='inp', required=True)
    st = sub.add_parser('stat'); st.add_argument('--in', dest='inp', required=True)
    rv = sub.add_parser('review')
    rv.add_argument('--in', dest='inp', required=True)
    rv.add_argument('--out', required=True)
    rv.add_argument('--split-dir', default='')
    rv.add_argument('--top-n', type=int, default=20)
    rv.add_argument('--out-md', default='')
    r = sub.add_parser('rehearse'); r.add_argument('--in', dest='inp', required=True); r.add_argument('--out-dir', required=True)
    p = sub.add_parser('prep')
    p.add_argument('--from', dest='src', default='benchmark')
    p.add_argument('--path', default='')
    p.add_argument('--n', type=int, default=300)
    p.add_argument('--out-dir', required=True)
    a = ap.parse_args(argv)
    try:
        if a.cmd == 'template':
            res = cmd_template(Path(a.out_dir))
        elif a.cmd == 'sample':
            res = cmd_sample(a.src, a.path, a.n, Path(a.out), getattr(a, 'hint_from', 'seed'))
        elif a.cmd == 'to-csv':
            res = cmd_to_csv(Path(a.inp), Path(a.out))
        elif a.cmd == 'from-csv':
            res = cmd_from_csv(Path(a.inp), Path(a.out))
        elif a.cmd == 'validate':
            res = validate(Path(a.inp))
        elif a.cmd == 'stat':
            res = stat(Path(a.inp))
        elif a.cmd == 'review':
            res = review(Path(a.inp), Path(a.out),
                         Path(a.split_dir) if getattr(a, 'split_dir', '') else None,
                         a.top_n,
                         Path(a.out_md) if getattr(a, 'out_md', '') else None)
        elif a.cmd == 'rehearse':
            res = rehearse(Path(a.inp), Path(a.out_dir))
        else:
            od = Path(a.out_dir); od.mkdir(parents=True, exist_ok=True)
            sres = cmd_sample(a.src, a.path, a.n, od / 'query-sample.jsonl')
            csv_res = cmd_to_csv(od / 'query-sample.jsonl', od / 'query-sample.csv')
            res = {'sample': sres, 'csv': csv_res,
                   'validate': validate(od / 'query-sample.jsonl'),
                   'stat': stat(od / 'query-sample.jsonl')}
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res.get('ok', True) is not False else 1
    except Exception as e:
        print(f'[query-sample-kit] {type(e).__name__}: {e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
