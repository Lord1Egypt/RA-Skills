#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine_registry.py — 统一注册表（P3 · mod-v1.0.0）

把「预置 curated」与「发现 discovered」统一为 name → executor 视图：
  - curated：调用方显式 register（静态引擎）
  - discovered：从候选池 active/validated 生成执行器（mcp_tool 精确工具调用；http_api 待 P5 适配器）

定位：**只提供注册与查找**，不改 router/lifecycle/tiering 的既有语义；
动态引擎是否参与搜索，由调用方（compensation.execute / 后续 P4）显式取用。

安全：不执行不可信代码；执行器只封装声明式调用（channel.search / tool 调用）。
"""
import json
import threading

_REG = {}
_LOCK = threading.Lock()


def register(name: str, fn, source: str = 'curated', meta: dict = None) -> dict:
    """注册执行器。fn(query, max_results) -> list[{url,title,snippet}]。"""
    if not name or not callable(fn):
        raise ValueError('register 需要 name + callable fn')
    with _LOCK:
        _REG[name] = {'name': name, 'fn': fn, 'source': source,
                      'meta': dict(meta or {})}
    return _REG[name]


def unregister(name: str) -> bool:
    with _LOCK:
        return _REG.pop(name, None) is not None


def get(name: str):
    with _LOCK:
        return _REG.get(name)


def names() -> list:
    with _LOCK:
        return sorted(_REG)


def all_entries() -> list:
    with _LOCK:
        return [dict(v) for v in _REG.values()]


def clear():
    with _LOCK:
        _REG.clear()


def is_known(name: str) -> bool:
    """静态 KNOWN_ENGINES ∪ 注册表 ∪ 候选池 active（宽容，不抛异常）。"""
    try:
        from engine_router import KNOWN_ENGINES, _canon_engine
        if _canon_engine(name) in KNOWN_ENGINES:
            return True
    except Exception:
        pass
    with _LOCK:
        if name in _REG:
            return True
    try:
        from engine_discovery import list_candidates
        return any(c.get('name') == name or c.get('id') == name
                   for c in list_candidates()
                   if c.get('status') in ('validated', 'active'))
    except Exception:
        return False


def _make_mcp_executor(candidate: dict, channel) -> callable:
    """discovered mcp_tool → 精确工具调用执行器。"""
    tool = ((candidate.get('endpoint') or {}).get('tool') or '').strip()
    params = candidate.get('params') or {}
    q_key = params.get('query', 'query')
    m_key = params.get('max_results', 'max_results')

    def fn(query: str, max_results: int = 5):
        if not tool:
            return []
        raw = channel._tool_call(tool, {q_key: query, m_key: max_results})
        # 宽容归一：content[0].text → json；容器键 results/items/…
        if isinstance(raw, str):
            try:
                raw = json.loads(raw)
            except Exception:
                return []
        items = []
        if isinstance(raw, dict):
            for k in ('results', 'items', 'hits', 'data', 'list'):
                if isinstance(raw.get(k), list):
                    items = raw[k]
                    break
        elif isinstance(raw, list):
            items = raw
        out = []
        for h in items or []:
            if isinstance(h, dict) and h.get('url'):
                out.append({'url': h['url'], 'title': h.get('title', ''),
                            'snippet': h.get('snippet', '')})
        return out[:max_results]

    return fn


def sync_discovered(channel=None, statuses=('validated', 'active')) -> dict:
    """从候选池同步 discovered 执行器；返回 {registered, skipped, unsupported}。

    channel：M2 GenericMCPChannel（可为 None → mcp_tool 跳过；http_api 标记 unsupported）。
    """
    try:
        from engine_discovery import list_candidates
    except Exception:
        from scripts.engine_discovery import list_candidates  # type: ignore
    reg, skipped, unsupported = [], [], []
    for c in list_candidates():
        if c.get('status') not in statuses:
            continue
        typ = c.get('type')
        if typ == 'mcp_tool':
            if channel is None:
                skipped.append(c.get('id'))
                continue
            fn = _make_mcp_executor(c, channel)
            register(c['id'], fn, source='discovered',
                     meta={'name': c.get('name'), 'type': typ,
                           'tier': c.get('tier', 'cold'), 'tool': (c.get('endpoint') or {}).get('tool')})
            if c.get('name'):
                register(c['name'], fn, source='discovered',
                         meta={'candidate_id': c['id'], 'type': typ})
            reg.append(c['id'])
        else:
            unsupported.append(c.get('id'))
    return {'registered': reg, 'skipped': skipped, 'unsupported': unsupported}


def report() -> dict:
    entries = all_entries()
    return {'count': len(entries),
            'by_source': {s: sum(1 for e in entries if e['source'] == s)
                          for s in {e['source'] for e in entries}},
            'names': [e['name'] for e in entries][:50]}


if __name__ == '__main__':
    import sys
    print(json.dumps(report(), ensure_ascii=False, indent=2))
    sys.exit(0)
