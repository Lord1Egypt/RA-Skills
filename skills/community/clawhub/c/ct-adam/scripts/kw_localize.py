#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kw_localize 薄客户端（2026-12-09 IP 保护迁移）。

⚠️ 本文件不再是词法真源。词库/映射/展开/文献翻译已整体迁后端
`ct-py-backend/src/handlers/kw_localize_ops.py`（action=kw_localize，词典在
src/assets/lexicon/）。本文件只做 V2 analyze 薄调用，暴露与旧模块逐字兼容的 API。

语言检测（detect_lang/has_cjk）已内联到 query_entity.py（无 IP、不走网络）——
本模块**不再**提供 detect_lang；任何调用方不得从此处 import 它。

失败语义（各调用方已有降级/确认门，本模块不伪造结果）：
  - localize/localize_for_source 等：后端不可用 → 返回 (原文本, "miss")，
    调用方按既有确认门处理；
  - localize_literature：后端不可用 → 返回 translated=False 的空结果，
    调用方（topic_translator / plan_runner）已降级原文；
  - expand_keyword：后端不可用 → None。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SKILL_ROOT = _HERE.parent


def _v2():
    """定位 v2_client：本技能 adapters 优先，其次兄弟技能（ct-registry /
    ct-literature / ct-protocol 均已配 run_analyze）。一份薄壳服务全家族。

    注意：v2_client 模块名在多技能重名，必须用 importlib 按文件路径加载，
    不能靠 sys.path 切换后 import（首次 import 会缓存错误技能的版本）。
    """
    import importlib.util
    candidates = [_SKILL_ROOT / "adapters" / "v2_client.py"]
    # 本技能客户端优先，兄弟技能兜底（meta-analysis / ct-advisor 无自带客户端）。
    # 2026-12-09 权限已在后端注册表修复：ct-registry / ct-safety 补 analyze op、
    # ct-protocol 新增注册——各技能用自己的 skill 身份调 analyze 均合法，
    # 不再靠「选一个有权客户端」绕过（那是 workaround，已废弃）。
    for sibling in ("ct-literature", "ct-registry", "ct-protocol"):
        candidates.append(_SKILL_ROOT.parent / sibling / "adapters" / "v2_client.py")
    for p in candidates:
        if not p.is_file():
            continue
        try:
            spec = importlib.util.spec_from_file_location("_kw_v2_%d" % id(p), str(p))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            if hasattr(mod, "run_analyze"):
                return mod
        except Exception:
            continue
    return None


def detect_lang(text):
    """CJK 语言检测（无 IP 通用正则，内联不走网络；与历史实现逐字等价）。"""
    if not text:
        return "en"
    for ch in text:
        o = ord(ch)
        if (0x4E00 <= o <= 0x9FFF) or (0x3400 <= o <= 0x4DBF) or \
           (0x3000 <= o <= 0x303F) or (0xFF00 <= o <= 0xFFEF):
            return "zh"
    return "en"


def _has_cjk(text):
    return detect_lang(text) == "zh"


def _call(op, **kwargs):
    client = _v2()
    if client is None:
        raise RuntimeError("kw_localize 后端客户端不可用")
    final = client.run_analyze("kw_localize", {"op": op, **kwargs})
    if not isinstance(final, dict) or "result" not in final:
        raise RuntimeError("kw_localize 后端未返回结果")
    return final["result"]


def localize(text, target_lang):
    try:
        r = _call("localize", text=text, target_lang=target_lang)
        if isinstance(r, (list, tuple)) and len(r) == 2:
            return tuple(r)
    except Exception:
        pass
    return text, "miss"


def localize_for_source(text, source):
    try:
        r = _call("localize_for_source", text=text, source=source)
        if isinstance(r, (list, tuple)) and len(r) == 2:
            return tuple(r)
    except Exception:
        pass
    return text, "miss"


def localize_with_fallback(text, target_lang):
    try:
        r = _call("localize_with_fallback", text=text, target_lang=target_lang)
        if isinstance(r, (list, tuple)) and len(r) == 2:
            return tuple(r)
    except Exception:
        pass
    return text, "miss"


def bilingual_pair(text):
    try:
        r = _call("bilingual_pair", text=text)
        if isinstance(r, (list, tuple)) and len(r) == 2:
            return tuple(r)
    except Exception:
        pass
    return text, text


def suggest(text, target_lang):
    try:
        return _call("suggest", text=text, target_lang=target_lang)
    except Exception:
        return None


def class_token_of(text):
    try:
        return _call("class_token_of", text=text)
    except Exception:
        return None


def kw_match_candidates(text, source=None):
    try:
        return _call("kw_match_candidates", text=text, source=source) or []
    except Exception:
        return []


def expand_keyword(base, intent="auto"):
    try:
        return _call("expand_keyword", base=base, intent=intent)
    except Exception:
        return None


def localize_literature(topic, mesh_expand=True, online_fallback=True):
    try:
        r = _call("localize_literature", topic=topic,
                  mesh_expand=mesh_expand, online_fallback=online_fallback)
        if isinstance(r, dict):
            return r
    except Exception:
        pass
    return {"topic_zh": topic, "topic_en": topic, "translated": False,
            "hits": [], "untranslated": [], "sources": []}


def literature_gate_records(info):
    try:
        return _call("literature_gate_records", info=info) or []
    except Exception:
        return []


def _lit_load_dict():
    try:
        return _call("load_dict")
    except Exception:
        return {"zh2en": {}, "mesh": {}}


_LEXICON_CACHE = {}


def load_lexicon(name):
    """取后端词典原文（`term_map` / `mesh` / `drug_name_map` / `kw_lexicon`）。

    IP 保护（R15.1）：词典真源唯一在 `ct-py-backend/src/assets/lexicon/`，技能端
    不再携带明文。本函数是技能侧唯一读取入口，进程内缓存，避免热路径反复往返。

    为什么不是 `load_dict`：`load_dict` 产出的是**加工后**的 zh2en multi-map 与扁平
    mesh，丢了 `mesh_terms_mapping.json` 的 `terms.<name>.zh` 字段、也丢了 term_map
    的英文 key。消费方（mesh_mapper 的中文加分、abstract_translator 的英→中标注）
    依赖这些字段，用 `load_dict` 只能降级；`load_lexicon` 原样返回，消费方逻辑一字不改。

    返回 dict；后端不可用 / 名称非法 → `{}`。调用方按「无词表」降级，**不得本地重建**
    （R15.2 fail-close：宁可功能降级，也不在技能端落回算法/词典明文）。

    ⚠️ 返回的是**进程内缓存的同一对象**，调用方只读，禁止原地修改（要改先 `dict(d)`）。
    空表**不缓存**：否则后端一次抖动/未部署，长驻进程（工作台服务）会整个生命周期
    都拿不到词典；不缓存空表则后端恢复后下一次调用即可恢复。
    """
    key = str(name or "").strip()
    if key in _LEXICON_CACHE:
        return _LEXICON_CACHE[key]
    try:
        d = _call("load_lexicon", name=key)
    except Exception:
        return {}
    if not isinstance(d, dict) or not d:
        return {}
    _LEXICON_CACHE[key] = d
    return d


__all__ = ["detect_lang", "_has_cjk", "localize", "localize_for_source", "localize_with_fallback",
           "bilingual_pair", "suggest", "class_token_of", "kw_match_candidates",
           "expand_keyword", "localize_literature", "literature_gate_records",
           "_lit_load_dict", "load_lexicon"]
