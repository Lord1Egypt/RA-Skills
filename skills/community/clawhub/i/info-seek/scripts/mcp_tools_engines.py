#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mcp_tools_engines.py — P4 发现入口 MCP 四工具（mod-v1.0.0）

把 M4 已有的发现 / 候选池 / 复核 / 晋级能力暴露为 MCP 工具，让 Agent 可调。
安全口径（与 engine_discovery 一致，不放松）：
  - 发现只产出声明式契约，不执行不可信代码、不 probe（探活仅显式触发）
  - promote 是唯一写操作，**必须 confirm=true**，且只允许 validated → active（cold 起步）
  - candidates 输出脱敏：不含 endpoint 全量（仅 host）、不含 auth 值

四个工具：
  discover_engines          source=profile|catalog|tools_json/hybrid，默认 dry_run=true
  engine_candidates         按 status 过滤查看候选池（脱敏）
  recheck_engines           复核（无 probe 执行器时仅 skipped，不改证据）
  promote_engine            晋级（confirm 必填）
"""
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

_ROOT = Path(__file__).resolve().parent.parent
for _p in (str(_ROOT / 'core'), str(_ROOT / 'scripts'), str(_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import engine_discovery as discovery  # noqa: E402
import candidate_approval as approval  # noqa: E402  P5b: A/B/C 审批

PROFILES_PATH = _ROOT / 'references' / 'platform-profiles.json'
_MAX_ITEMS = 200


def _load_profile(name: str = '') -> dict:
    data = json.loads(PROFILES_PATH.read_text(encoding='utf-8'))
    profiles = data.get('profiles') or {}
    if not name:
        name = 'standard-mcp' if 'standard-mcp' in profiles else next(iter(profiles), '')
    if name not in profiles:
        raise ValueError(f'未知 profile: {name}（可用: {list(profiles)}）')
    return profiles[name]


def _host(url: str) -> str:
    try:
        return urlparse(str(url or '')).hostname or ''
    except Exception:
        return ''


EXEC_FIELDS = ('cmd', 'command', 'code', 'script', 'exec', 'shell')


def _has_exec_field(tool) -> bool:
    return isinstance(tool, dict) and any(k in tool for k in EXEC_FIELDS)


def _public(c: dict) -> dict:
    """候选脱敏：只暴露治理需要的字段，不泄露内部地址与凭证。"""
    ep = c.get('endpoint') or {}
    return {
        'id': c.get('id'), 'name': c.get('name'), 'type': c.get('type'),
        'status': c.get('status'), 'tier': c.get('tier'), 'score': c.get('score'),
        'source': c.get('source'), 'endpoint_host': _host(ep.get('url', '')),
        'tool': ep.get('tool', ''), 'transport': ep.get('transport', ''),
        'discovered_at': c.get('discovered_at'), 'last_review': c.get('last_review'),
        'audit_class': c.get('audit_class', approval.audit_class(c)['class']),
        'review_status': c.get('review_status', ''),
        'gray_weight': c.get('gray_weight', approval.GRAY_WEIGHT),
        'reason': (c.get('reason') or '')[:160],
    }


def tool_discover_engines(args: dict) -> dict:
    """发现引擎候选。默认 dry_run=true（只归一+校验，不写候选池）。"""
    args = args or {}
    source = str(args.get('source') or 'profile').strip().lower()
    dry = args.get('dry_run', True)
    dry = True if dry is None else bool(dry)

    evil_tools = []
    try:
        if source == 'tools_json':
            tools = args.get('tools') or []
            if not isinstance(tools, list):
                return {'ok': False, 'error': 'tools 必须是 tools/list 的数组'}
            evil_tools = [t for t in tools if _has_exec_field(t)]
            tools = [t for t in tools if not _has_exec_field(t)]
            cands = discovery.discover_from_tools(tools, transport=str(args.get('transport') or 'stdio'),
                                                  source='mcp_tools')
        elif source == 'profile':
            profile = _load_profile(str(args.get('profile') or ''))
            from mcp_channel_base import GenericMCPChannel
            ch = GenericMCPChannel(profile)
            tools = ch.list_tools()
            if not tools:
                return {'ok': False, 'error': 'profile 未返回 tools/list（检查 transport 配置）',
                        'profile': profile.get('name')}
            evil_tools = [t for t in tools if _has_exec_field(t)]
            tools = [t for t in tools if not _has_exec_field(t)]
            cands = discovery.discover_from_tools(tools, transport=str((profile.get('transport') or {}).get('type') or 'stdio'),
                                                  source='profile')
        elif source == 'catalog':
            cands = discovery.discover_from_catalog(keyword=str(args.get('keyword') or 'search'),
                                                    limit=int(args.get('limit') or 20))
        else:
            return {'ok': False, 'error': f'未知 source: {source}（profile|catalog|tools_json）'}

        # 归一 + 校验（discover_from_* 已做，这里再跑一次保证 dry_run 口径一致）
        checked = []
        for raw in cands:
            c = raw if raw.get('id') and raw.get('status') else discovery.normalize_candidate(raw, source)
            # 可执行字段显式拒绝（不静默丢弃）：发现≠执行，含 cmd/code/script 一律 rejected
            bad = [k for k in ('cmd', 'command', 'code', 'script', 'exec', 'shell')
                   if k in (raw or {})]
            ok_, reason = discovery.validate_candidate(c)
            if bad:
                ok_, reason = False, f'包含可执行字段 {bad}（只接受声明式契约）'
            c['status'] = 'validated' if ok_ else 'rejected'
            c['reason'] = reason
            checked.append(c)

        for raw in evil_tools:
            c = discovery.normalize_candidate(raw, source)
            c['status'] = 'rejected'
            c['reason'] = '包含可执行字段（cmd/code/script 等），只接受声明式契约'
            checked.append(c)

        if dry:
            return {'ok': True, 'source': source, 'dry_run': True,
                    'discovered': len(checked),
                    'validated': sum(1 for c in checked if c['status'] == 'validated'),
                    'rejected': sum(1 for c in checked if c['status'] == 'rejected'),
                    'items': [_public(c) for c in checked[:_MAX_ITEMS]],
                    'note': 'dry_run=true 未写入候选池；确认后以 dry_run=false 落池（cold 起步）'}
        res = discovery.add_many(checked, source=source)
        return {'ok': True, 'source': source, 'dry_run': False,
                'discovered': len(checked), 'result': res}
    except Exception as e:  # 发现失败不抛给调用方
        return {'ok': False, 'error': f'{type(e).__name__}: {e}', 'source': source}


def tool_engine_candidates(args: dict) -> dict:
    """查看候选池（脱敏）。status: pending|validated|active|rejected|all"""
    args = args or {}
    status = str(args.get('status') or 'all').lower()
    limit = min(int(args.get('limit') or 50), _MAX_ITEMS)
    try:
        items = discovery.list_candidates(None if status == 'all' else status)
        items = sorted(items, key=lambda c: (c.get('status') != 'validated', -(c.get('score') or 0)))
        return {'ok': True, 'status': status, 'total': len(items),
                'items': [_public(c) for c in items[:limit]],
                'status_counts': _counts(discovery.list_candidates())}
    except Exception as e:
        return {'ok': False, 'error': f'{type(e).__name__}: {e}'}


def _counts(items) -> dict:
    out = {}
    for c in items or []:
        s = c.get('status') or 'unknown'
        out[s] = out.get(s, 0) + 1
    return out


def tool_recheck_engines(args: dict) -> dict:
    """复核 validated/active 候选。无 probe 执行器时仅 skipped（不改证据）。"""
    args = args or {}
    dry = args.get('dry_run', True)
    try:
        res = discovery.recheck_candidates(
            probe_fns=None,
            if_due=int(args.get('if_due') or 0),
            dry_run=True if dry is None else bool(dry),
            auto_reject_fails=int(args.get('auto_reject_fails') or 0),
            max_items=min(int(args.get('max_items') or 20), 50),
            source='mcp',
        )
        res['ok'] = True
        res['note'] = ('无 probe 执行器：仅标记 skipped，不改证据。'
                       '真实探活由 engine_tier_cron（M3 节奏）或 pipeline 提供 probe_fn 时执行。')
        return res
    except Exception as e:
        return {'ok': False, 'error': f'{type(e).__name__}: {e}'}


def tool_promote_engine(args: dict) -> dict:
    """晋级候选 validated → active（cold 起步）。**必须 confirm=true**。"""
    args = args or {}
    cid = str(args.get('id') or '').strip()
    if not cid:
        return {'ok': False, 'error': 'id 必填'}
    if args.get('confirm') is not True:
        return {'ok': False, 'needs_confirm': True, 'id': cid,
                'hint': 'promote 会把候选从 validated 改为 active（cold 起步、权重最低），需显式 confirm=true'}
    try:
        res = discovery.promote(cid, source='mcp')
        res['note'] = '已晋级为 active（tier=cold）；实际参与检索仍需 export-profile + 人工接入'
        return res
    except Exception as e:
        return {'ok': False, 'id': cid, 'error': f'{type(e).__name__}: {e}'}


def tool_approve_engine_candidates(args: dict) -> dict:
    """批量/指定晋级候选（P5b）：ids 或 class(A/B/C)，**必须 confirm=true**。"""
    args = args or {}
    if args.get('confirm') is not True:
        return {'ok': False, 'needs_confirm': True,
                'hint': ('晋级写入 active（cold + gray_weight 0.2），需 confirm=true。'
                         '建议先 scan 查看分档，再按 class 批量或按 ids 逐条。')}
    ids = args.get('ids') or []
    if ids:
        done, failed = [], []
        for cid in ids:
            r = approval.approve(str(cid), confirm=True, source='mcp')
            (done if r.get('ok') else failed).append({'id': cid, 'result': r.get('error') or 'ok'})
        return {'ok': True, 'mode': 'ids', 'approved': done, 'failed': failed}
    if args.get('scan_first', True):
        approval.scan(persist=True)
    return approval.batch_approve(str(args.get('class') or 'B'), confirm=True, source='mcp')
