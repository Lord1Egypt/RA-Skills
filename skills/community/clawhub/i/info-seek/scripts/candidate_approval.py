#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""candidate_approval.py — 候选审批分档 A/B/C + cold 灰度（P5b · mod-v1.0.0）

三档审批（默认最严，C 默认关）：
  A  人工逐条 approve            —— 任何不满足 B/C 条件的候选
  B  阈值达标 → 进入待审队列       —— score ≥ 70（默认），仍需人工/批量确认
  C  自动晋级（cold 灰度）         —— score ≥ 80 且 (mcp_tool 或 域名白名单)，**默认关**

灰度：晋级一律 `tier=cold` + `gray_weight=0.2`，权重仅作排序提示，不改变白名单准入。

开关：
  INFOSEEK_CAND_AUTO_APPROVE=on         C 档自动晋级（默认 off）
  INFOSEEK_CAND_AUTO_MAX=3              单次自动晋级上限（默认 3）
  INFOSEEK_CAND_DOMAIN_ALLOWLIST=a,b    追加 C 档域名白名单

零回归：只读写 engine-candidates.json 与审计日志，不触碰白名单/type_map/tiering。

CLI：
  python scripts/candidate_approval.py scan           # 重算分档（只读判定，落 review_status）
  python scripts/candidate_approval.py auto           # 执行 C 档自动晋级（需开关 on）
  python scripts/candidate_approval.py approve <id> --confirm
  python scripts/candidate_approval.py batch --class B --confirm
  python scripts/candidate_approval.py report
"""
import json
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

_ROOT = Path(__file__).resolve().parent.parent
for _p in (str(_ROOT / 'core'), str(_ROOT / 'scripts'), str(_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import engine_discovery as disc  # noqa: E402

B_SCORE = int(os.environ.get('INFOSEEK_CAND_B_SCORE', '70'))
C_SCORE = int(os.environ.get('INFOSEEK_CAND_C_SCORE', '80'))
GRAY_WEIGHT = 0.2
BASE_ALLOWLIST = {'api.tavily.com', 'api.exa.ai', 'serpapi.com', 'searchapi.io',
                  'api.bing.microsoft.com', 'www.googleapis.com'}


def _allowlist() -> set:
    extra = os.environ.get('INFOSEEK_CAND_DOMAIN_ALLOWLIST', '')
    return BASE_ALLOWLIST | {x.strip().lower() for x in extra.split(',') if x.strip()}


def _auto_on() -> bool:
    return str(os.environ.get('INFOSEEK_CAND_AUTO_APPROVE', 'off')).strip().lower() in ('1', 'on', 'true', 'yes')


def _auto_max() -> int:
    try:
        return max(0, int(os.environ.get('INFOSEEK_CAND_AUTO_MAX', '3')))
    except Exception:
        return 3


def _host(c: dict) -> str:
    try:
        return (urlparse(str((c.get('endpoint') or {}).get('url') or '')).hostname or '').lower()
    except Exception:
        return ''


def audit_class(c: dict) -> dict:
    """返回 {class, reason, gray_weight}。纯判定，不写库。"""
    score = int(c.get('score') or 0)
    typ = str(c.get('type') or '')
    host = _host(c)
    if score >= C_SCORE and (typ == 'mcp_tool' or (host and host in _allowlist())):
        why = 'score≥%d 且 %s' % (C_SCORE, 'mcp_tool' if typ == 'mcp_tool' else f'域名白名单({host})')
        return {'class': 'C', 'reason': why, 'gray_weight': GRAY_WEIGHT}
    if score >= B_SCORE:
        return {'class': 'B', 'reason': f'score≥{B_SCORE}', 'gray_weight': GRAY_WEIGHT}
    return {'class': 'A', 'reason': f'score<{B_SCORE}', 'gray_weight': GRAY_WEIGHT}


def _update(cid: str, patch: dict, action: str, source: str = 'approval') -> dict:
    with disc._rw_guard():
        data = disc._load()
        c = (data.get('candidates') or {}).get(cid)
        if not c:
            raise ValueError(f'候选不存在: {cid}')
        before = c.get('status')
        c.update(patch)
        c['updated_at'] = int(time.time())
        disc._atomic_write(data)
        disc._audit(action, cid, before, c.get('status'), source,
                    {k: v for k, v in patch.items() if k in ('audit_class', 'review_status',
                                                             'gray_weight', 'approved_by')})
    return c


def scan(persist: bool = True) -> dict:
    """重算 validated 候选的分档（active/rejected 不改状态，仅补 audit_class）。"""
    counts = {'A': 0, 'B': 0, 'C': 0}
    items = []
    cands = disc.list_candidates()
    for c in cands:
        a = audit_class(c)
        counts[a['class']] += 1
        review = ('approved' if c.get('status') in ('active',) else
                  'pending_auto' if a['class'] == 'C' else
                  'pending' if a['class'] == 'B' else 'manual')
        if c.get('status') in ('rejected',):
            review = 'rejected'
        items.append({'id': c['id'], 'name': c.get('name'), 'status': c.get('status'),
                      'score': c.get('score'), **a, 'review_status': review})
        if persist and c.get('status') == 'validated':
            _update(c['id'], {'audit_class': a['class'], 'review_status': review,
                              'gray_weight': a['gray_weight']}, 'classify')
    return {'counts': counts, 'total': len(cands), 'items': items,
            'auto_on': _auto_on(), 'auto_max': _auto_max(),
            'thresholds': {'B': B_SCORE, 'C': C_SCORE}}


def auto_approve() -> dict:
    """C 档自动晋级（cold 灰度）。开关 off → 不执行并说明原因。"""
    if not _auto_on():
        return {'ok': False, 'skipped': True, 'reason': 'INFOSEEK_CAND_AUTO_APPROVE 未开启（默认 off）',
                'hint': '开启后仍需 score≥C 且 mcp_tool/白名单域名；单次上限 INFOSEEK_CAND_AUTO_MAX'}
    limit = _auto_max()
    approved, skipped = [], []
    for c in disc.list_candidates('validated'):
        a = audit_class(c)
        if a['class'] != 'C':
            continue
        if len(approved) >= limit:
            skipped.append({'id': c['id'], 'reason': f'超过单次上限 {limit}'})
            continue
        _update(c['id'], {'status': 'active', 'tier': 'cold', 'gray_weight': a['gray_weight'],
                          'audit_class': 'C', 'review_status': 'approved',
                          'approved_by': 'auto:C', 'approved_at': int(time.time())},
                'auto_approve', 'auto')
        approved.append(c['id'])
    return {'ok': True, 'skipped': False, 'approved': approved, 'deferred': skipped,
            'limit': limit, 'gray_weight': GRAY_WEIGHT}


def approve(cid: str, confirm: bool = False, source: str = 'manual') -> dict:
    if not confirm:
        return {'ok': False, 'needs_confirm': True, 'id': cid,
                'hint': '人工晋级会写入 active（cold + gray_weight 0.2），需 confirm=true'}
    c = disc.get_candidate(cid)
    if not c:
        return {'ok': False, 'error': f'候选不存在: {cid}'}
    if c.get('status') != 'validated':
        return {'ok': False, 'id': cid, 'error': f'仅 validated 可晋级（当前 {c.get("status")}）'}
    a = audit_class(c)
    _update(cid, {'status': 'active', 'tier': 'cold', 'gray_weight': GRAY_WEIGHT,
                  'audit_class': a['class'], 'review_status': 'approved',
                  'approved_by': source, 'approved_at': int(time.time())}, 'approve', source)
    return {'ok': True, 'id': cid, 'status': 'active', 'tier': 'cold',
            'audit_class': a['class'], 'gray_weight': GRAY_WEIGHT}


def batch_approve(cls: str = 'B', confirm: bool = False, source: str = 'manual') -> dict:
    cls = str(cls or 'B').upper()
    if cls not in ('A', 'B', 'C'):
        return {'ok': False, 'error': 'class 必须是 A/B/C'}
    if not confirm:
        return {'ok': False, 'needs_confirm': True, 'class': cls,
                'hint': f'批量晋级 {cls} 档候选需 confirm=true'}
    done, failed = [], []
    for c in disc.list_candidates('validated'):
        if audit_class(c)['class'] != cls:
            continue
        r = approve(c['id'], confirm=True, source=source)
        (done if r.get('ok') else failed).append(r.get('id'))
    return {'ok': True, 'class': cls, 'approved': done, 'failed': failed}


def report() -> dict:
    cands = disc.list_candidates()
    out = {}
    for c in cands:
        k = f"{c.get('status')}/{audit_class(c)['class']}"
        out[k] = out.get(k, 0) + 1
    return {'total': len(cands), 'by_status_class': out,
            'auto_on': _auto_on(), 'gray_weight': GRAY_WEIGHT,
            'thresholds': {'B': B_SCORE, 'C': C_SCORE}}


def _cli(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] == 'report':
        print(json.dumps(report(), ensure_ascii=False, indent=2))
        return 0
    cmd = args[0]
    rest = [a for a in args[1:] if not a.startswith('--')]
    try:
        if cmd == 'scan':
            print(json.dumps(scan(), ensure_ascii=False, indent=2))
            return 0
        if cmd == 'auto':
            print(json.dumps(auto_approve(), ensure_ascii=False, indent=2))
            return 0
        if cmd == 'approve':
            if not rest:
                raise ValueError('usage: approve <id> --confirm')
            print(json.dumps(approve(rest[0], '--confirm' in args), ensure_ascii=False))
            return 0
        if cmd == 'batch':
            cls = 'B'
            if '--class' in args:
                i = args.index('--class')
                cls = args[i + 1] if i + 1 < len(args) else 'B'
            print(json.dumps(batch_approve(cls, '--confirm' in args), ensure_ascii=False))
            return 0
        raise ValueError(f'未知子命令: {cmd}')
    except Exception as e:
        print(f'[candidate-approval] {e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(_cli())
