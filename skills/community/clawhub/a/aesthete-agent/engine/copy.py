#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine/copy.py — 微文案规则与校验(0.75)。

来源:竞品拆解出的文案准则,只保留可机械检查、对中文/英文都成立的条目:

1. placeholder:占位词(lorem/ipsum/TBD/TODO/待定/占位)不得进成品;
2. generic-cta:按钮必须说“做什么”——Submit/提交/确定/OK/点击这里/Learn more 一律不合格,
   正确写法是动词+对象(预约夜场、加入清单、查看文档);
3. apologetic:错误与空状态不道歉,不写 Oops/Sorry/抱歉/对不起,说清发生了什么、怎么改;
4. sentence/rules 其余留给人工。

另有 suggest_cta():按内容关键词给出动词式按钮文案,供 scaffold 使用。
"""
import re

PLACEHOLDER = re.compile(
    r"\b(lorem|ipsum|tbd|todo|placeholder|foo|bar|baz)\b|待定|占位|占位符|示例文本",
    re.I)
GENERIC_CTA = {"submit", "ok", "提交", "确定", "好的", "点击这里", "点击",
               "learn more", "more", "了解更多", "查看", "下一步"}
APOLOGETIC = re.compile(r"\b(oops|sorry)\b|抱歉|对不起|很遗憾", re.I)


def audit_copy(strings):
    """输入字符串列表,返回问题列表 [{sev, rule, text}]。"""
    issues = []
    for s in strings:
        if not isinstance(s, str):
            continue
        t = s.strip()
        if not t:
            continue
        if PLACEHOLDER.search(t):
            issues.append({"sev": "P1", "rule": "placeholder", "text": t[:60]})
        low = t.lower()
        if low in GENERIC_CTA:
            issues.append({"sev": "P1", "rule": "generic-cta", "text": t[:60]})
        if APOLOGETIC.search(t):
            issues.append({"sev": "P2", "rule": "apologetic", "text": t[:60]})
    return issues


def walk_strings(obj, out=None):
    """递归收集 doc 里的所有字符串(跳过 assets 路径与代码)。"""
    if out is None:
        out = []
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("src", "image", "code", "footer", "schema", "world"):
                continue
            walk_strings(v, out)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            walk_strings(v, out)
    return out


def suggest_cta(brief):
    if brief.get("cta"):
        return str(brief["cta"])
    text = " ".join([str(brief.get("goal", ""))] + [str(x) for x in brief.get("content", [])])
    if any(w in text for w in ("展览", "美术馆", "夜间")):
        return "预约看展"
    if any(w in text for w in ("产品", "电商", "商品", "样本")):
        return "预约看样"
    if any(w in text for w in ("会议", "活动", "论坛", "发布")):
        return "预约席位"
    if any(w in text for w in ("文档", "API", "知识库")):
        return "查看文档"
    if any(w in text for w in ("数据", "报告", "研究")):
        return "查看数据"
    return "开始使用"
