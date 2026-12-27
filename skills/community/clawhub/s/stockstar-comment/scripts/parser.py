#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""千股千评页面解析：列表页、个股页（双评级 + 六维雷达）、AI 估值分析页。"""

import re

from config import DIMENSIONS
from utils import normalize_url, rating_obj, strip_tags


def _stars_score(block):
    """从 fa-stars 区块计算 0-5 分（0.5 步长）。

    页面用 gold 星 + half-star（内含 1 颗 gold）+ gray 星表示半星：
    gold 总数减去 half-star 数量的一半即为分数。
    """
    gold = len(re.findall(r'class="svg-star gold"', block))
    half = len(re.findall(r'class="half-star"', block))
    score = gold - 0.5 * half
    return max(0.0, min(5.0, score))


def _market_of(code, link):
    if "hk.stockstar.com" in (link or "") or len(code) == 5:
        return "hk"
    return "a"


def parse_list(html):
    """解析千股千评列表页（每页 30 条）。"""
    result = {"total": None, "page": None, "pages": None, "items": []}

    m = re.search(r"共\s*(\d+)\s*条，第\s*(\d+)\s*/\s*(\d+)\s*页", html)
    if m:
        result["total"] = int(m.group(1))
        result["page"] = int(m.group(2))
        result["pages"] = int(m.group(3))

    ul = re.search(r'<ul class="qgqp_list">(.*?)</ul>', html, re.S)
    if not ul:
        return result

    for li in re.findall(r"<li>(.*?)</li>", ul.group(1), re.S):
        head = re.search(
            r'<div class="qgqp_dm"><a href="([^"]+)"[^>]*>([^<]+)</a></div>\s*'
            r'<div class="qgqp_name"><a[^>]*>([^<]+)</a>',
            li,
        )
        if not head:
            continue
        link, code, name = head.group(1), head.group(2).strip(), head.group(3).strip()
        text_m = re.search(r'<div class="qgqp_text">(.*?)</div>', li, re.S)
        pj_m = re.search(r'<div class="qgqp_pj">(.*?)<div class="qgqp_money">', li, re.S)
        money_m = re.search(r'<div class="qgqp_money">(.*?)<div class="qgqp_detail">', li, re.S)
        detail_m = re.search(r'<div class="qgqp_detail">(.*?)</div>', li, re.S)
        links = re.findall(r'<a href="([^"]+)"[^>]*>\s*([^<]+?)\s*</a>', detail_m.group(1)) if detail_m else []
        eval_url = next((normalize_url(u) for u, _ in links if "/Comment/Eval/" in u), None)
        market = _market_of(code, link)
        result["items"].append({
            "code": code,
            "name": name,
            "market": market,
            "comment": strip_tags(text_m.group(1)) if text_m else "",
            "good_investment_rating": rating_obj(_stars_score(pj_m.group(1)) if pj_m else None),
            "good_price_rating": rating_obj(_stars_score(money_m.group(1)) if money_m else None),
            "detail_url": normalize_url(link),
            "eval_url": eval_url,
        })
    return result


def _parse_dimensions(block):
    """解析六维雷达：优先从 SVG aria-label 读取，回退到 <title>。"""
    m = re.search(r"千股千评六维指标：([^\"]+)", block)
    if not m:
        return {}
    dims = {}
    for part in re.split(r"[，,]", m.group(1)):
        tokens = part.strip().split()
        if len(tokens) >= 2:
            try:
                dims[tokens[0]] = float(tokens[-1])
            except ValueError:
                continue
    return dims


def parse_stock(html):
    """解析个股千股千评页；页面无数据时返回 None。"""
    title_m = re.search(r'<h1 class="qgqp-single-title">(.*?)</h1>', html, re.S)
    if not title_m:
        return None
    title = strip_tags(title_m.group(1))
    tm = re.match(r"^(.*?)\((\w+)\)\s*千股千评$", title)
    if not tm:
        return None
    name, code = tm.group(1).strip(), tm.group(2)

    section_m = re.search(r'<section class="qgqp-single">(.*?)</section>', html, re.S)
    section = section_m.group(1) if section_m else ""
    rows_m = re.search(
        r'<div class="qgqp-single-row">\s*<span>好投资评级</span>(.*?)'
        r'<div class="qgqp-single-row">\s*<span>好价格评级</span>(.*?)'
        r'</div>\s*<p class="qgqp-single-comment">(.*?)</p>',
        section,
        re.S,
    )
    if not rows_m:
        return None

    links = {}
    actions_m = re.search(r'<div class="qgqp-single-actions">(.*?)</div>', section, re.S)
    if actions_m:
        for url, label in re.findall(r'<a href="([^"]+)"[^>]*>\s*([^<]+?)\s*</a>', actions_m.group(1)):
            links[strip_tags(label)] = normalize_url(url)

    quote_m = re.search(r'<a href="([^"]+)"[^>]*>\s*[^<]*' + re.escape(code), section)
    market = "a" if code.isdigit() and len(code) == 6 else "hk"
    if quote_m and "hk.stockstar.com" in quote_m.group(1):
        market = "hk"

    return {
        "code": code,
        "name": name,
        "market": market,
        "good_investment_rating": rating_obj(_stars_score(rows_m.group(1))),
        "good_price_rating": rating_obj(_stars_score(rows_m.group(2))),
        "comment": strip_tags(rows_m.group(3)),
        "dimensions": _parse_dimensions(section),
        "links": links,
    }


def parse_eval(html):
    """解析 AI 估值分析页（/Comment/Eval/{code}）；无内容时返回 None。"""
    title_m = re.search(r'<h1 class="eval-page-title">(.*?)</h1>', html, re.S)
    title = strip_tags(title_m.group(1)) if title_m else ""
    tm = re.match(r"^(.*?)\((\w+)\)\s*估值分析$", title)
    if not tm:
        return None

    marker = html.find('id="ai_text"')
    if marker < 0:
        return None
    start = html.find(">", marker) + 1
    end = html.find('<div class="eval-ai-disclaimer"', start)
    if end < 0:
        end = html.find("</article>", start)
    content = html[start:end] if end > start else ""

    sections = []
    current = None
    for tag, body in re.findall(r"<(h2|h3|p|li)\b[^>]*>(.*?)</\1>", content, re.S):
        text = strip_tags(body)
        if not text:
            continue
        if tag in ("h2", "h3"):
            current = {"heading": text, "level": 2 if tag == "h2" else 3, "paragraphs": [], "bullets": []}
            sections.append(current)
            continue
        if current is None:
            current = {"heading": "", "level": 0, "paragraphs": [], "bullets": []}
            sections.append(current)
        if tag == "p":
            current["paragraphs"].append(text)
        else:
            current["bullets"].append(text)

    disclaimer_m = re.search(r'<div class="eval-ai-disclaimer">(.*?)</div>', html, re.S)
    disclaimer = strip_tags(disclaimer_m.group(1)) if disclaimer_m else ""

    snapshot = None
    aside_m = re.search(r'<aside class="right".*?</aside>', html, re.S)
    if aside_m:
        aside = aside_m.group(0)
        s_m = re.search(
            r'<span>好投资评级</span>(.*?)<div class="eval-summary-row">\s*<span>好价格评级</span>(.*?)<div class="eval-radar">',
            aside,
            re.S,
        )
        c_m = re.search(r'<p class="eval-summary-comment">(.*?)</p>', aside, re.S)
        if s_m:
            snapshot = {
                "good_investment_rating": rating_obj(_stars_score(s_m.group(1))),
                "good_price_rating": rating_obj(_stars_score(s_m.group(2))),
                "comment": strip_tags(c_m.group(1)) if c_m else "",
            }

    return {
        "code": tm.group(2),
        "name": tm.group(1).strip(),
        "title": title,
        "sections": sections,
        "disclaimer": disclaimer,
        "snapshot": snapshot,
    }
