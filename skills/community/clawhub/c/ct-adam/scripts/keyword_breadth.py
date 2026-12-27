# -*- coding: utf-8 -*-
"""keyword_breadth 薄客户端（2026-12-09 IP 保护迁移）。

⚠️ 本文件不再是规则真源。宽泛词词典与药物后缀规则已上后端
`ct-py-backend/src/handlers/keyword_breadth_ops.py`（action=keyword_breadth），
本文件只做薄调用 + 进程内 memo，规则明文不再随技能包分发。

API 与旧模块逐字兼容（调用方零改动）：
  is_broad_keyword / choose_primary_keyword / plan_coze_keywords /
  looks_like_drug / specificity_score / _norm

fail-close（红线）：后端不可用 → 一律判「宽泛」/abort，宁可停检索也不放行。
放行会让 CDE/WHO/ChiCTR 等完整翻页端点超 1000 页。这是安全默认值。

性能：进程内 memo 缓存同一判定；同一批检索里重复词只走一次后端。
"""
from __future__ import annotations

import sys
from pathlib import Path

_ADAPTERS = Path(__file__).resolve().parent.parent / "adapters"
if str(_ADAPTERS) not in sys.path:
    sys.path.insert(0, str(_ADAPTERS))

import v2_client as _v2  # noqa: E402

_CACHE: dict = {}
_WARNED = False


def _call(op: str, value):
    """单次后端判定，带 memo。后端不可用时上抛，由各 API 做 fail-close。"""
    key = (op, repr(value))
    if key in _CACHE:
        return _CACHE[key]
    final = _v2.run_analyze("keyword_breadth", {"op": op, "value": value})
    result = final.get("result") if isinstance(final, dict) else None
    if result is None:
        raise RuntimeError("keyword_breadth backend returned no result")
    _CACHE[key] = result
    return result


def _fail_close_note():
    global _WARNED
    if not _WARNED:
        print("[ct_registry][BREADTH][FAIL-CLOSE] 关键词广度判定服务不可用；"
              "按安全默认一律视为『宽泛』并中止检索，避免完整翻页超千页。"
              "请确认 V2 后端 keyword_breadth 算子可用后重跑。")
        _WARNED = True


def _norm(kw):
    try:
        return _call("norm", kw)
    except Exception:
        return str(kw).strip().lower() if kw else ""


def looks_like_drug(kw):
    try:
        return bool(_call("looks_like_drug", kw))
    except Exception:
        return False


def is_broad_keyword(kw):
    """fail-close：后端不可用 → True（判宽泛 → 调用方中止检索）。"""
    if not kw:
        return False
    try:
        return bool(_call("is_broad_keyword", kw))
    except Exception:
        _fail_close_note()
        return True


def specificity_score(kw):
    try:
        return int(_call("specificity_score", kw))
    except Exception:
        return -100


def choose_primary_keyword(words):
    """fail-close：后端不可用 → 保持原序返回，主词判定由 is_broad 兜底。"""
    if not words:
        return list(words)
    try:
        return list(_call("choose_primary_keyword", words))
    except Exception:
        _fail_close_note()
        return list(words)


def plan_coze_keywords(words):
    """fail-close：后端不可用 → action=abort（停检索，要求缩小关键词）。"""
    if not words:
        return {"ordered": [], "primary": "", "broad": False,
                "action": "proceed", "message": "无关键词"}
    try:
        r = _call("plan_coze_keywords", words)
        return dict(r) if isinstance(r, dict) else _abort_plan(words)
    except Exception:
        _fail_close_note()
        return _abort_plan(words)


def _abort_plan(words):
    return {
        "ordered": list(words), "primary": words[0] if words else "",
        "broad": True, "action": "abort",
        "message": "关键词广度判定服务不可用，按安全默认中止检索，请缩小范围后重试。",
    }


__all__ = ["is_broad_keyword", "choose_primary_keyword", "plan_coze_keywords",
           "looks_like_drug", "specificity_score", "_norm"]
