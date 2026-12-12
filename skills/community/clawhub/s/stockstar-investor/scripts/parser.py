#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HTML 解析模块：解析线索挖掘页面的 HTML，提取结构化信号数据。

页面结构（2026-12 改版后）：
- 每个线索分组由 <div class="clue_title2"><p>类别<span>(N条)</span></p></div> 标识
- 每个分组下 <ul class="clue_ul"> 包含表头 <li> 与数据 <li>
- 数据行 clue_id 包含 4 个字段：线索名 / 变化类别 / 边际变化总结 / 重要性
- 类别来自分组标题，不再出现在数据行内
- clue_detail 内为 detail_wenda 时间线（日期/标签/态度/问答原文/详情链接）

包含：
- parse_signal_page: 解析信号页面 HTML，返回结构化信号列表
- _parse_timeline: 解析时间线，可选提取提问/回复原文
- _extract_text: 从 HTML 标签中提取纯文本
- _decode_html_entities: 解码 HTML 实体
"""

import re
import html as html_module


# 表头行首列文本
_HEADER_NAME = "线索名"
# 详情按钮文本，解析 clue_id 字段时需要过滤
_BUTTON_TEXTS = ("展开详情", "收起详情")
# 分组标题：<div class="clue_title2"><p>研发管线<span>(1条)</span></p></div>
_GROUP_RE = re.compile(r'class="clue_title2"[^>]*>\s*<p>(.*?)</p>', re.DOTALL)
# 分组标题中的条数：兼容全角/半角括号
_COUNT_RE = re.compile(r'[（(]\s*(\d+)\s*条\s*[)）]')


def _decode_html_entities(text):
    """解码 HTML 实体（如 &#183; → ·）"""
    if not text:
        return ""
    return html_module.unescape(text)


def _extract_text(html_fragment):
    """从 HTML 片段中提取纯文本，去除所有标签并解码实体"""
    if not html_fragment:
        return ""
    text = re.sub(r'<[^>]+>', '', html_fragment)
    text = _decode_html_entities(text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def _paragraphs(fragment):
    """提取片段中所有 <p> 的纯文本列表"""
    return [_extract_text(p) for p in re.findall(r'<p[^>]*>(.*?)</p>', fragment, re.DOTALL)]


def _parse_timeline(detail_html, with_qa=False):
    """
    解析信号详情中的时间线。

    时间线结构（detail_wenda 块）：
    - detail_time：日期
    - detail_item1：变化标签
    - detail_item2：态度（积极/中性/消极）
    - detail_ask / detail_answer：提问与回复原文
    - a.detail_center：详情链接

    参数：
        detail_html: clue_detail 内部 HTML
        with_qa: True 时额外提取提问与回复原文

    返回：
        list[dict]: 每个时间点一个 dict，顺序与页面一致（由旧到新）
    """
    timeline = []

    # 每个时间点是一个 detail_wenda 块
    time_blocks = re.split(r'<div class="detail_wenda"[^>]*>', detail_html)

    for block in time_blocks[1:]:  # 跳过第一个空块
        item = {}

        # 提取日期
        date_match = re.search(r'class="detail_time">\s*(\d{4}-\d{2}-\d{2})', block)
        if date_match:
            item["date"] = date_match.group(1)

        # 提取变化标签（detail_item1）
        label_match = re.search(r'class="detail_item1">\s*(.*?)\s*</li>', block, re.DOTALL)
        if label_match:
            item["label"] = _extract_text(label_match.group(1))

        # 提取态度（detail_item4=积极 / detail_item2=中性 / detail_item3=消极）
        sentiment_match = re.search(r'class="detail_item2[^"]*">\s*(.*?)\s*</li>', block, re.DOTALL)
        if sentiment_match:
            item["sentiment"] = _extract_text(sentiment_match.group(1))

        # 提取详情链接
        link_match = re.search(r'href="(https://stock\.stockstar\.com/dmhd/detail/\d+)"', block)
        if link_match:
            item["detail_url"] = link_match.group(1)

        # 提取提问与回复原文（首个 <p> 是"投资者问/公司名"标签，跳过）
        if with_qa:
            ask_match = re.search(r'class="ask_content">(.*?)</div>', block, re.DOTALL)
            if ask_match:
                ps = _paragraphs(ask_match.group(1))
                question = "\n".join(ps[1:]).strip() if len(ps) > 1 else _extract_text(ask_match.group(1))
                if question:
                    item["question"] = question

            answer_match = re.search(r'class="answer_content">(.*?)</div>', block, re.DOTALL)
            if answer_match:
                ps = _paragraphs(answer_match.group(1))
                answer = "\n".join(ps[1:]).strip() if len(ps) > 1 else _extract_text(answer_match.group(1))
                if answer:
                    item["answer"] = answer

        if item.get("date"):
            timeline.append(item)

    return timeline


def _extract_categories(html):
    """
    提取分组标题及条数。

    新版页面把"线索类别"从数据行移到了分组标题：
        <div class="clue_title2"><p>研发管线<span>(1条)</span></p></div>

    返回：
        list[dict]: 每项含 name / count / pos（标题在 HTML 中的位置）
    """
    categories = []
    for match in _GROUP_RE.finditer(html):
        raw = match.group(1)
        title = _extract_text(re.sub(r'<span[^>]*>.*?</span>', '', raw, flags=re.DOTALL))
        count_match = _COUNT_RE.search(raw)
        count = int(count_match.group(1)) if count_match else 0
        if title:
            categories.append({"name": title, "count": count, "pos": match.start()})
    return categories


def _parse_signal_block(block_html, category="", with_qa=False):
    """
    解析单个信号块，提取结构化数据。

    新版信号块结构：
    - clue_id div: 4 个内容字段（线索名/变化类别/边际变化总结/重要性）+ 详情按钮
    - clue_detail div: 时间线

    参数：
        block_html: 单个信号项的 HTML 内容
        category: 从分组标题得到线索类别
        with_qa: True 时额外提取时间线中的问答原文

    返回：
        dict: 信号数据，解析失败返回 None
    """
    signal = {}

    clue_id_match = re.search(
        r'class="clue_id">(.*?)</div>\s*(?:<div class="clue_detail"|<div class="detail_btn")',
        block_html,
        re.DOTALL,
    )
    if not clue_id_match:
        # 兜底：尝试提取到 clue_detail 为止
        clue_id_match = re.search(r'class="clue_id">(.*?)class="clue_detail"', block_html, re.DOTALL)

    if clue_id_match:
        clue_id_html = clue_id_match.group(1)
        divs = re.findall(r'<div(?:\s+class="[^"]*")?\s*>(.*?)</div>', clue_id_html, re.DOTALL)
        texts = [_extract_text(d) for d in divs]
        texts = [t for t in texts if t and t not in _BUTTON_TEXTS]

        # 新版数据行只有 4 个内容字段，类别由分组标题提供
        if len(texts) >= 4 and texts[0] != _HEADER_NAME:
            signal["name"] = texts[0]
            signal["category"] = category or "其他"
            signal["change_type"] = texts[1]
            signal["summary"] = texts[2]
            signal["importance"] = texts[3]

    # 重要性兜底：直接从 clue_importance 节点提取
    if signal.get("name") and not signal.get("importance"):
        imp_match = re.search(
            r'class="clue_importance[^"]*"[^>]*>\s*(.*?)\s*</div>', block_html, re.DOTALL
        )
        if imp_match:
            signal["importance"] = _extract_text(imp_match.group(1))

    # 提取详情中的时间线
    detail_match = re.search(r'class="clue_detail"[^>]*>(.*?)$', block_html, re.DOTALL)
    if detail_match:
        signal["timeline"] = _parse_timeline(detail_match.group(1), with_qa=with_qa)
    else:
        signal["timeline"] = []

    if signal.get("name"):
        return signal
    return None


def parse_signal_page(html, with_qa=False):
    """
    解析线索挖掘页面 HTML，返回结构化信号列表。

    策略：找到所有包含 clue_id 的 <li> 块，每个块是一个独立信号。
    跳过包含"线索名"的表头块；类别取该信号之前最近的分组标题。

    参数：
        html: 信号页面的完整 HTML 文本
        with_qa: True 时额外提取时间线中的提问与回复原文

    返回：
        dict: {
            "stock_name": str,
            "stock_code": str,
            "categories": [{"name": str, "count": int}],
            "signals": [...]
        }
    """
    result = {"stock_name": "", "stock_code": "", "categories": [], "signals": []}

    # 提取股票名称（处理 HTML 实体 &#183; → ·）
    name_match = re.search(r'nav_header.*?<h2>(.*?)</h2>', html, re.DOTALL)
    if name_match:
        raw_name = _extract_text(name_match.group(1))
        # 去掉 "线索挖掘·" 前缀
        raw_name = re.sub(r'^线索挖掘[···]', '', raw_name).strip()
        result["stock_name"] = raw_name

    # 提取股票代码
    code_match = re.search(r'breadcrumbCode[^>]*>\((\d{6})\)', html)
    if not code_match:
        code_match = re.search(r'\((\d{6})\)', html)
    if code_match:
        result["stock_code"] = code_match.group(1)

    # 空态：只识别空态节点，避免问答正文中的"暂无信息"误判整页为空
    if re.search(r'class="clue_no_list"[^>]*>\s*暂无信息', html):
        return result

    # 提取各线索类别及条数（clue_title2 标题块）
    categories = _extract_categories(html)
    result["categories"] = [{"name": c["name"], "count": c["count"]} for c in categories]

    # 策略：找到所有 <li> 位置和所有 clue_id 位置
    # 每个 clue_id 对应一个 <li>（header 或 data）
    li_positions = [m.start() for m in re.finditer(r'<li\b[^>]*>', html)]
    clue_id_positions = [m.start() for m in re.finditer(r'clue_id', html)]

    # 对每个 clue_id，找到它所在的 <li> 起始位置
    signal_li_starts = []
    for cid_pos in clue_id_positions:
        nearest_li = None
        for li_pos in li_positions:
            if li_pos < cid_pos:
                nearest_li = li_pos
            else:
                break
        if nearest_li is not None:
            signal_li_starts.append(nearest_li)

    # 去重并排序
    signal_li_starts = sorted(set(signal_li_starts))

    # 对每个 <li> 块，提取从该 <li> 到下一个信号 <li>（或页面末尾）之间的内容
    for i, li_start in enumerate(signal_li_starts):
        if i + 1 < len(signal_li_starts):
            li_end = signal_li_starts[i + 1]
        else:
            # 最后一个块：必须取到页面末尾。
            # 不能用 </ul> 截断——详情内部有 detail_list 的 </ul>，会截掉最后的时间线。
            li_end = len(html)

        block_html = html[li_start:li_end]

        # 跳过表头块（新版表头：线索名/变化类别/边际变化总结/重要性）
        if _HEADER_NAME in block_html and '变化类别' in block_html:
            continue

        # 类别取该信号之前最近的分组标题
        category = ""
        for cat in categories:
            if cat["pos"] < li_start:
                category = cat["name"]
            else:
                break

        signal = _parse_signal_block(block_html, category=category, with_qa=with_qa)
        if signal:
            result["signals"].append(signal)

    return result
