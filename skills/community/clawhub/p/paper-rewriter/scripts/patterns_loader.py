# -*- coding: utf-8 -*-
"""patterns_loader — 词表加载与缓存（v5.30.0 自 hxt_core 拆出，行为等价重构一期）。

职责单一：内置词表加载/预编译、用户守卫合并、外挂词表（--lexicon）追加、
进程内缓存。hxt_core 保留同名薄包装（api 契约与既有 import 零变化）。
缓存键 = (lang, abspath(extra))；跨模块共享同一缓存（hxt_core.clear_pattern_cache
委托本模块清空）。
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

_PATTERN_CACHE = {}


def load_user_guards():
    """用户自定义术语守卫（v2.2.0，learn_guards.py 生成，scripts/user_guards.json）。

    文件不存在 → 空列表；文件损坏 → stderr 提示后忽略（扫描永不因守卫文件失败
    而中断）。每项 {"term", "allow_before", "allow_after", "lang"}，lang 为
    zh/en；缺省 = 两种词库都生效。"""
    path = os.path.join(HERE, "user_guards.json")
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        gs = data.get("term_guards", [])
        return gs if isinstance(gs, list) else []
    except (OSError, ValueError) as e:
        sys.stderr.write("警告: user_guards.json 无法解析（%s），已忽略——"
                         "可用 learn_guards.py list 检查或直接删除该文件\n" % e)
        return []


def clear_pattern_cache():
    """清空模式缓存（learn_guards.py 同进程测试新守卫时用）。"""
    _PATTERN_CACHE.clear()


def _fkey(path):
    """文件失效键（v5.59.0）：mtime+size——词表/守卫文件变更自动重建缓存。"""
    try:
        st = os.stat(path)
        return "%d-%d" % (st.st_mtime_ns, st.st_size)
    except OSError:
        return "gone"


def load_patterns(lang, extra=None):
    """lang: 'en' | 'zh' -> dict。带缓存，并合并用户自定义守卫（v2.2.0）。

    v5.59.0 缓存升级：键从 (lang, extra) 升级为 (lang, extra, 词表 mtime+size,
    守卫 mtime+size)——词表/守卫文件任何变更自动失效重建（learn_guards 热更新
    与外挂词表编辑免手动 clear；clear_pattern_cache 仍可用作强制清）。

    用户守卫追加在内置 term_guards 之后（guard_hit 任一命中即豁免，顺序无关）；
    内置同名词守卫优先，用户同名条目不重复并入。learn_guards.py 修改文件后
    同进程内需调 clear_pattern_cache() 使缓存失效。

    extra（v5.11.0 HR3）：外挂词表 JSON 路径——多 skill 共享同一外部词表文件
    （单一来源，包内不嵌副本）。schema 与内置词表同名键：vocabulary /
    ai_freq_vocab / term_guards / auto_fixes / aggressive_fixes，逐项追加；
    文件不可读时响亮报错（ValueError），不静默降级。缓存键含 extra 路径。"""
    path = os.path.join(HERE, "patterns_%s.json" % lang)
    guards_path = os.path.join(HERE, "user_guards.json")
    ck = (lang, os.path.abspath(extra) if extra else "",
          _fkey(path), _fkey(guards_path))
    if ck in _PATTERN_CACHE:
        return _PATTERN_CACHE[ck]
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    # 预编译
    for key in ("model_artifacts", "chatbot_artifacts", "knowledge_cutoff"):
        for item in data.get(key, []):
            item["_re"] = re.compile(item["pattern"], re.IGNORECASE if lang == "en" else 0)
    for item in data.get("regex_signals", []):
        item["_re"] = re.compile(item["pattern"], re.IGNORECASE if lang == "en" else 0)
    user_gs = [g for g in load_user_guards() if g.get("lang") in (None, "", lang)]
    if user_gs:
        # 同名词守卫：用户上下文并入内置（非静默丢弃）——生态学用户为内置
        # 已有守卫的 ecosystem 补 forest 前文时，合并后才真正生效。
        merged = {g.get("term", "").lower(): g for g in data.get("term_guards", [])}
        for g in user_gs:
            t = g.get("term", "").lower()
            if t in merged:
                for k in ("allow_before", "allow_after"):
                    merged[t][k] = list(dict.fromkeys(
                        list(merged[t].get(k, []))
                        + [w.lower() for w in g.get(k, [])]))
            else:
                data["term_guards"].append(g)
    if extra:
        try:
            with open(extra, encoding="utf-8") as f:
                ext = json.load(f)
        except Exception as e:
            raise ValueError("外挂词表不可读 %s：%s" % (extra, e))
        if not isinstance(ext, dict):
            raise ValueError("外挂词表须为 JSON 对象：%s" % extra)
        for key in ("vocabulary", "ai_freq_vocab", "term_guards",
                    "auto_fixes", "aggressive_fixes"):
            items = ext.get(key) or []
            if not isinstance(items, list):
                raise ValueError("外挂词表 %s 须为数组：%s" % (key, extra))
            for it in items:
                if key == "term_guards":
                    it = {"term": it.get("term", it.get("when", "")),
                          "allow_before": list(it.get("allow_before", [])),
                          "allow_after": list(it.get("allow_after", []))}
                elif key in ("vocabulary", "ai_freq_vocab"):
                    it = dict(it)
                    it.setdefault("weight", 1.0)
                    it.setdefault("fam", "custom")
                data.setdefault(key, []).append(it)
    _PATTERN_CACHE[ck] = data
    return data
