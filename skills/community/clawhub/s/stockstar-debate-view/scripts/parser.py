#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HTML 解析模块：解析多空观点页面，按板块提取结构化数据。

页面由 13 个锚点板块 + 1 个更新记录模块组成，按锚点顺序切片后逐板块解析：
    nav_zyfx        结论与方向（当前更占优方向、置信度、结论说明）
    nav_product     主营与核心产品
    nav_fact        双方共用事实底座
    nav_versus      多空对战（核心观点、主要证据、关键催化、最脆弱假设）
    nav_inquiry     交叉质询（每轮多头主张/空头反驳/裁判）
    nav_vot         多空天平（偏空/中性/偏多票数）
    nav_contrast    证据强弱对比（四个维度）
    nav_control     多空因子对照（13 因子当前/中期/长期）
    nav_performance 业绩动能交叉校验（预警/关注/正常）
    nav_fact2       利空因子应对与跟踪指标
    nav_scene       情景路径（乐观/中性/悲观）
    nav_verify      后续验证点
    nav_disclaimer  免责声明
    upd_box         更新记录（日期、变更说明、依据公告、详情链接）
"""

import re
import html as html_module

from config import SECTION_IDS, SECTION_NAMES


def _decode_html_entities(text):
    """解码 HTML 实体（如 &#183; → ·）"""
    if not text:
        return ""
    return html_module.unescape(text)


def _strip(fragment):
    """从 HTML 片段中提取纯文本，去除所有标签并解码实体"""
    if not fragment:
        return ""
    text = re.sub(r'<[^>]+>', ' ', fragment)
    text = _decode_html_entities(text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def _find_anchor(html, anchor, start=0):
    """定位板块锚点：优先 id，其次 class（如无 id 的 upd_box）"""
    pos = html.find(f'id="{anchor}"', start)
    if pos == -1:
        pos = html.find(f'class="{anchor}"', start)
    return pos


def _slice_section(html, anchor):
    """按板块锚点切片：从锚点起，到下一个板块锚点为止"""
    start = _find_anchor(html, anchor)
    if start == -1:
        return ""
    next_positions = []
    for other in SECTION_IDS:
        pos = _find_anchor(html, other, start + 1)
        if pos > start:
            next_positions.append(pos)
    end = min(next_positions) if next_positions else len(html)
    return html[start:end]


def _pick(block, pattern, group=1):
    """正则取第一处匹配文本（去标签）"""
    m = re.search(pattern, block, re.DOTALL)
    return _strip(m.group(group)) if m else ""


def _pick_all(block, pattern, group=1):
    """正则取全部匹配文本（去标签）"""
    return [_strip(g) for g in re.findall(pattern, block, re.DOTALL)]


# ---------- 各板块解析 ----------

def _parse_header(html):
    """公司全称、证券简称、代码、行业"""
    result = {}
    m = re.search(r'class="debate_title">\s*<h2>(.*?)</h2>\s*<p>(.*?)</p>', html, re.DOTALL)
    if m:
        result["company_full_name"] = _strip(m.group(1))
        meta = _strip(m.group(2))
        result["listing_meta"] = meta
        code_m = re.search(r'(\d{6})\.(SH|SZ|BJ)', meta)
        if code_m:
            result["stock_code"] = code_m.group(1)
    # 北交所等页面可能使用非 SH/SZ 后缀，用面包屑代码兜底
    if "stock_code" not in result:
        code_m = re.search(r'id="breadcrumbCode">\s*\(?(\d{6})\)?', html)
        if code_m:
            result["stock_code"] = code_m.group(1)
    name = re.search(r'id="breadcrumbCompany">(.*?)</span>', html)
    if name:
        result["stock_name"] = _strip(name.group(1))
    return result


def _parse_summary(sec):
    """结论与方向"""
    return {
        "direction": _pick(sec, r'class="current_direction">.*?</p>\s*<p class="detail_text">(.*?)</p>'),
        "credibility": _pick(sec, r'class="detail_top_credibility">.*?</p>\s*<p class="detail_top_middle">(.*?)</p>'),
        "conclusion": _pick(sec, r'class="detail_bot">(.*?)</div>'),
    }


def _parse_product(sec):
    """主营与核心产品"""
    return {"description": _pick(sec, r'class="product_desc">(.*?)</div>')}


def _parse_facts(sec):
    """双方共用事实底座：事实项 / 最新披露 / 来源"""
    facts = []
    for row in re.split(r'<div class="fact_row">', sec)[1:]:
        item = _pick(row, r'class="fact_item">(.*?)</div>')
        contents = _pick_all(row, r'class="fact_content">(.*?)</div>')
        source = _pick(row, r'class="fact_source">(.*?)</div>')
        if not item and not contents:
            continue
        facts.append({
            "item": item,
            "content": contents[0] if contents else "",
            "source": source,
        })
    return {"facts": facts}


def _parse_versus(sec):
    """多空对战：左列多头、右列空头"""
    cols = re.split(r'<div class="vs_col">', sec)[1:]
    sides = []
    for col in cols[:2]:
        side = {"core": "", "evidence": [], "catalyst": "", "weak": {}}
        for blk in re.split(r'<div class="vs_block">', col)[1:]:
            title = _pick(blk, r'class="vs_title[^"]*">(.*?)</p>')

            evs = re.split(r'<div class="ev_item">', blk)[1:]
            if evs:
                for ev in evs:
                    side["evidence"].append({
                        "title": _pick(ev, r'class="ev_title">(.*?)</p>'),
                        "text": _pick(ev, r'class="vs_text">(.*?)</p>'),
                        "source": _pick(ev, r'class="ev_source">(.*?)</span>'),
                    })
                continue

            weak_match = re.search(r'<div class="vs_weak">(.*?)</div>', blk, re.DOTALL)
            if weak_match:
                w = weak_match.group(1)
                side["weak"] = {
                    "title": _pick(w, r'class="vs_title[^"]*">(.*?)</p>'),
                    "text": _pick(w, r'class="vs_text">(.*?)</p>'),
                    "check": _pick(w, r'class="weak_check">(.*?)</p>'),
                    "source": _pick(w, r'class="ev_source">(.*?)</span>'),
                }
                continue

            text = _pick(blk, r'class="vs_text">(.*?)</p>')
            if not text:
                continue
            if "核心观点" in title:
                side["core"] = text
            elif "催化" in title or "触发" in title:
                side["catalyst"] = text
            else:
                side.setdefault("notes", []).append({"title": title, "text": text})
        sides.append(side)

    return {
        "bull": sides[0] if len(sides) > 0 else {},
        "bear": sides[1] if len(sides) > 1 else {},
    }


def _parse_inquiry(sec):
    """交叉质询：每轮含多头主张、空头反驳、裁判"""
    rounds = []
    for rnd in re.split(r'<div class="inquiry_round">', sec)[1:]:
        cards = []
        for card in re.split(r'<div class="in_card in_card_', rnd)[1:]:
            cards.append({
                "side": "bull" if card.startswith("red") else ("bear" if card.startswith("green") else "other"),
                "title": _pick(card, r'class="in_card_title">(.*?)</p>'),
                "text": _pick(card, r'class="in_card_text">(.*?)</p>'),
            })
        judge = re.search(r'class="in_judge[^"]*">(.*?)</div>\s*</div>', rnd, re.DOTALL)
        judge_block = judge.group(1) if judge else rnd
        rounds.append({
            "question": _pick(rnd, r'class="in_round_title">(.*?)</span>'),
            "cards": cards,
            "judge_tag": _pick(judge_block, r'class="judge_tag">(.*?)</span>'),
            "judge_text": _pick(judge_block, r'class="judge_text">(.*?)</p>'),
        })
    return {"rounds": rounds}


def _parse_vote(sec):
    """多空天平"""
    def _value(key):
        m = re.search(
            r'class="vot_col vot_%s">\s*<div class="vot_label">.*?</div>\s*<div class="vot_value">(\d+)</div>' % key,
            sec, re.DOTALL
        )
        return int(m.group(1)) if m else None

    return {
        "bear": _value("bear"),
        "neutral": _value("neutral"),
        "bull": _value("bull"),
        "summary": _pick(sec, r'class="vot_summary">(.*?)</div>'),
    }


def _parse_contrast(sec):
    """证据强弱对比"""
    rows = []
    for row in re.split(r'<div class="contrast_row">', sec)[1:]:
        cards = []
        for m in re.finditer(
            r'<div class="row_card[^"]*">\s*<p class="row_title">(.*?)</p>\s*<p class="row_desc">(.*?)</p>',
            row, re.DOTALL
        ):
            cards.append({"title": _strip(m.group(1)), "text": _strip(m.group(2))})
        dim = _pick(row, r'class="row_dim_name">(.*?)</span>')
        tag = _pick(row, r'class="row_tag[^"]*">(.*?)</span>')
        rows.append({"dimension": dim, "winner": tag, "cards": cards})

    return {
        "rows": rows,
        "foot": _pick_all(sec, r'class="foot_tag">(.*?)</span>'),
    }


def _parse_factors(sec):
    """多空因子对照：13 因子当前/中期/长期"""
    factors = []
    for tr in re.split(r'<div class="ca_tr factors_item', sec)[1:]:
        name = _pick(tr, r'class="ca_fact">(.*?)</span>')
        if not name:
            continue
        tags = _pick_all(tr, r'class="ca_tag[^"]*">(.*?)</span>')
        evidence_block = _pick(tr, r'class="ca_td ca_td_evidence">(.*?)</div>')
        ref = _pick(tr, r'class="ca_ev_ref">(.*?)</span>')
        evidence = evidence_block.replace(ref, "").strip() if ref else evidence_block
        factors.append({
            "name": name,
            "divergence": _pick(tr, r'class="ca_div_tag">(.*?)</span>'),
            "current": tags[0] if len(tags) > 0 else "",
            "mid_term": tags[1] if len(tags) > 1 else "",
            "long_term": tags[2] if len(tags) > 2 else "",
            "evidence": evidence,
            "source": ref,
        })

    counts = {}
    for f in factors:
        counts[f["current"]] = counts.get(f["current"], 0) + 1

    return {"factors": factors, "counts": counts}


def _parse_performance(sec):
    """业绩动能交叉校验"""
    summary = []
    for m in re.finditer(
        r'class="pm_sum_label">(.*?)</span>\s*<span class="pm_sum_num">(\d+)</span>',
        sec, re.DOTALL
    ):
        summary.append({"label": _strip(m.group(1)), "count": int(m.group(2))})

    rows = []
    for tr in re.split(r'<div class="pm_tr">', sec)[1:]:
        item = _pick(tr, r'class="pm_fact">(.*?)</span>')
        if not item:
            continue
        rows.append({
            "item": item,
            "trend": _pick(tr, r'class="pm_td pm_td_trend">(.*?)</div>'),
            "level": _pick(tr, r'class="pm_tag[^"]*">(.*?)</span>'),
            "source": _pick(tr, r'class="pm_ev_ref">(.*?)</span>'),
        })

    return {
        "summary": summary,
        "rows": rows,
        "divergence_hint": _pick(sec, r'class="pm_foot_text">(.*?)</p>'),
    }


def _parse_risk(sec):
    """利空因子应对与跟踪指标"""
    rows = []
    for row in re.split(r'<div class="fact_row">', sec)[1:]:
        item = _pick(row, r'class="fact_item">(.*?)</div>')
        contents = _pick_all(row, r'class="fact_content">(.*?)</div>')
        source = _pick(row, r'class="fact_source">(.*?)</div>')
        if not item and not contents:
            continue
        rows.append({
            "factor": item,
            "measures": contents[0] if len(contents) > 0 else "",
            "metrics": contents[1] if len(contents) > 1 else "",
            "source": source,
        })
    return {"rows": rows}


def _parse_scene(sec):
    """情景路径"""
    scenes = []
    for card in re.split(r'<div class="scene_card">', sec)[1:]:
        items = []
        for m in re.finditer(
            r'class="scene_item_title[^"]*">(.*?)</p>\s*<p class="scene_item_text[^"]*">(.*?)</p>',
            card, re.DOTALL
        ):
            items.append({"title": _strip(m.group(1)), "text": _strip(m.group(2))})
        scenes.append({
            "name": _pick(card, r'class="scene_card_title">(.*?)</span>'),
            "path": _pick(card, r'class="scene_card_no">(.*?)</span>'),
            "items": items,
        })
    return {"scenes": scenes}


def _parse_verify(sec):
    """后续验证点"""
    rows = []
    for tr in re.split(r'<div class="vf_tr">', sec)[1:]:
        tds = re.findall(r'<div class="vf_td [^"]*">(.*?)</div>', tr, re.DOTALL)
        if len(tds) < 4:
            continue
        rows.append({
            "point": _strip(tds[0]),
            "window": _strip(tds[1]),
            "bull_expect": _strip(tds[2]),
            "bear_expect": _strip(tds[3]),
            "source": _strip(tds[4]) if len(tds) > 4 else "",
        })
    return {"rows": rows}


def _parse_updates(sec):
    """更新记录：日期 / 变更说明 / 依据公告 / 详情链接"""
    count_text = _pick(sec, r'class="upd_count">(.*?)</span>')
    count_m = re.search(r'(\d+)', count_text)

    items = []
    for li in re.split(r'<li class="upd_item">', sec)[1:]:
        sources = []
        for sm in re.finditer(r'class="upd_src">(.*?)</div>', li, re.DOTALL):
            src = sm.group(1)
            sources.append({
                "type": _pick(src, r'class="upd_src_tag">(.*?)</span>'),
                "title": _pick(src, r'class="upd_src_text">(.*?)</span>'),
            })

        detail_url = ""
        link = re.search(r'<a[^>]*class="upd_detail"[^>]*>', li)
        if link:
            href = re.search(r'href="([^"]+)"', link.group(0))
            if href:
                detail_url = _decode_html_entities(href.group(1))

        items.append({
            "date": _pick(li, r'class="upd_date">(.*?)</span>'),
            "summary": _pick(li, r'class="upd_intro">(.*?)</p>'),
            "sources": sources,
            "detail_url": detail_url,
        })

    return {
        "total": int(count_m.group(1)) if count_m else len(items),
        "items": items,
    }


def _parse_disclaimer(sec):
    """免责声明"""
    return {"text": _pick(sec, r'class="ds_text">(.*?)</p>')}


def _section_warning(key, value):
    """结构健康检查：捕捉页面改版导致的静默缺字段"""
    name = SECTION_NAMES.get(key, key)
    if value is None:
        return f"{name}（{key}）未解析到内容，页面结构可能已调整"
    if key == "summary":
        if not value.get("direction") or not value.get("credibility"):
            return f"{name}缺少方向或置信度字段，页面结构可能已调整"
    elif key == "factors":
        n = len(value.get("factors", []))
        if n != 13:
            return f"{name}解析到 {n} 个因子（预期 13 个），页面结构可能已调整"
    elif key == "vote":
        vals = [value.get("bull"), value.get("neutral"), value.get("bear")]
        if any(v is None for v in vals) or sum(vals) != 13:
            return f"{name}票数解析异常（{vals}），页面结构可能已调整"
    elif key == "disclaimer":
        if not value.get("text"):
            return f"{name}为空，请核对页面结构"
    elif key == "updates":
        items = value.get("items") or []
        total = value.get("total")
        if total is not None and total != len(items):
            return f"{name}声明 {total} 条但解析到 {len(items)} 条，页面结构可能已调整"
    return ""


# ---------- 主入口 ----------

def parse_debate_page(html, section="summary"):
    """
    解析多空观点页面。

    参数：
        html: 页面完整 HTML
        section: 需要返回的板块（summary/product/fact/versus/inquiry/vote/
                 contrast/factor/performance/risk/scene/verify/updates/
                 disclaimer/all）

    返回：
        dict: {
            "stock_name", "stock_code", "company_full_name", "listing_meta",
            "sections": {...}, "empty": bool, "hint": str, "warnings": list
        }
    """
    result = {"sections": {}, "empty": False, "hint": "", "warnings": []}
    result.update(_parse_header(html))

    summary_sec = _slice_section(html, "nav_zyfx")
    if not summary_sec:
        result["empty"] = True
        result["hint"] = "该股票暂未生成观点对照内容，可改用问答或线索视图查看公开信息。"
        return result

    builders = {
        "summary": ("nav_zyfx", _parse_summary),
        "product": ("nav_product", _parse_product),
        "facts": ("nav_fact", _parse_facts),
        "versus": ("nav_versus", _parse_versus),
        "inquiry": ("nav_inquiry", _parse_inquiry),
        "vote": ("nav_vot", _parse_vote),
        "contrast": ("nav_contrast", _parse_contrast),
        "factors": ("nav_control", _parse_factors),
        "performance": ("nav_performance", _parse_performance),
        "risk": ("nav_fact2", _parse_risk),
        "scene": ("nav_scene", _parse_scene),
        "verify": ("nav_verify", _parse_verify),
        "updates": ("upd_box", _parse_updates),
        "disclaimer": ("nav_disclaimer", _parse_disclaimer),
    }

    targets = list(builders.keys()) if section == "all" else [section]
    for key in targets:
        if key not in builders:
            continue
        anchor, builder = builders[key]
        sec = _slice_section(html, anchor)
        value = builder(sec) if sec else None
        result["sections"][key] = value
        warning = _section_warning(key, value)
        if warning:
            result["warnings"].append(warning)

    return result
