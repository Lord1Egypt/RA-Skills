#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""大宗交易模块：每日逐笔明细（多页）、当日汇总、个股大宗交易历史。"""

import re

from config import BLOCKTRADE_BASE, BLOCKTRADE_MAX_PAGES, STOCK_INFO_BASE
from utils import (
    StockStarError,
    gather,
    http_get,
    normalize_date,
    parse_plain_number,
    resolve_stock,
    search_stock,
    strip_tags,
)

_DATA_SOURCE = "证券之星大宗交易"
_TRADE_FIELDS = ("date", "code", "name", "close", "price", "premium", "volume", "amount",
                 "buyer", "seller", "is_institution_buy", "is_institution_sell", "is_fund")


# ---------------------------------------------------------------------------
# 列表页解析
# ---------------------------------------------------------------------------

def list_url(date=None, page=1):
    if date is None:
        return BLOCKTRADE_BASE + "/"
    return f"{BLOCKTRADE_BASE}/{date}_{page}.html"


def parse_list(html):
    result = {"date": None, "page": None, "pages": None, "total": None, "items": []}
    m = re.search(r"共\s*(\d+)\s*条，第\s*(\d+)\s*/\s*(\d+)\s*页", html)
    if m:
        result["total"], result["page"], result["pages"] = int(m.group(1)), int(m.group(2)), int(m.group(3))
    tbody = re.search(r'<table class="bt-table".*?<tbody>(.*?)</tbody>', html, re.S)
    if not tbody:
        return result
    for row in re.findall(r"<tr>(.*?)</tr>", tbody.group(1), re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(cells) < 11:
            continue
        date = strip_tags(cells[0])
        code_m = re.search(r'<a[^>]*class="bt-code-link"[^>]*href="([^"]+)"[^>]*>([^<]+)</a>', cells[1])
        name_m = re.search(r'<a[^>]*class="bt-name-link"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', cells[2], re.S)
        link = (code_m.group(1) if code_m else "") or (name_m.group(1) if name_m else "")
        code = code_m.group(2).strip() if code_m else strip_tags(cells[1])
        name = strip_tags(name_m.group(2)) if name_m else strip_tags(cells[2])
        prem_m = re.search(r'<span class="bt-premium-value">([^<]*)</span>', cells[5])
        premium = parse_plain_number(prem_m.group(1) if prem_m else cells[5])
        detail_m = re.search(r'href="([^"]+)"', cells[10])
        result["items"].append({
            "date": date,
            "code": code,
            "name": name,
            "close": parse_plain_number(strip_tags(cells[3])),
            "price": parse_plain_number(strip_tags(cells[4])),
            "premium": premium,
            "volume": parse_plain_number(strip_tags(cells[6])),
            "amount": parse_plain_number(strip_tags(cells[7])),
            "buyer": strip_tags(cells[8]),
            "seller": strip_tags(cells[9]),
            "is_institution_buy": "bt-inst" in cells[8],
            "is_institution_sell": "bt-inst" in cells[9],
            "is_fund": "fund.stockstar.com" in link,
            "link": link,
            "detail_url": detail_m.group(1) if detail_m else None,
        })
    if result["items"]:
        result["date"] = result["items"][0]["date"]
    return result


def fetch_day(date=None, max_pages=BLOCKTRADE_MAX_PAGES):
    """抓取某一交易日全部页（默认最新交易日）。返回 {date, pages, total, items, missing_pages}。"""
    first = parse_list(http_get(list_url(date, 1)))
    resolved = date or first["date"]
    if first["total"] is None and not first["items"]:
        raise StockStarError(f"{resolved or '最新交易日'} 无大宗交易数据（可能为非交易日或数据尚未发布）。")
    pages = first["pages"] or 1
    last = min(pages, max_pages)
    items = list(first["items"])
    missing = []
    if last > 1:
        results = gather({p: (lambda p=p: parse_list(http_get(list_url(resolved, p)))) for p in range(2, last + 1)})
        for p in range(2, last + 1):
            status, value = results[p]
            if status == "ok":
                items.extend(value["items"])
            else:
                missing.append(p)
    return {
        "date": resolved,
        "pages": pages,
        "fetched_pages": last,
        "total": first["total"],
        "items": items,
        "missing_pages": missing,
    }


# ---------------------------------------------------------------------------
# 筛选 / 排序 / 汇总
# ---------------------------------------------------------------------------

def _match(item, type_=None, institution=None, keyword=None):
    if type_:
        p = item["premium"]
        if p is None:
            return False
        if type_ == "discount" and not p < 0:
            return False
        if type_ == "premium" and not p > 0:
            return False
        if type_ == "flat" and p != 0:
            return False
    if institution == "buy" and not item["is_institution_buy"]:
        return False
    if institution == "sell" and not item["is_institution_sell"]:
        return False
    if institution == "any" and not (item["is_institution_buy"] or item["is_institution_sell"]):
        return False
    kw = (keyword or "").strip().lower()
    if kw and kw not in item["code"].lower() and kw not in item["name"].lower():
        return False
    return True


def _sort(items, sort):
    if sort is None:
        return list(items)
    key_funcs = {
        "premium": (lambda x: x["premium"] if x["premium"] is not None else float("-inf"), True),
        "premium_asc": (lambda x: x["premium"] if x["premium"] is not None else float("inf"), False),
        "amount": (lambda x: x["amount"] if x["amount"] is not None else float("-inf"), True),
        "volume": (lambda x: x["volume"] if x["volume"] is not None else float("-inf"), True),
    }
    if sort not in key_funcs:
        raise StockStarError(f"排序参数不正确：{sort}（可选：premium、premium_asc、amount、volume）")
    key, reverse = key_funcs[sort]
    return sorted(items, key=key, reverse=reverse)


def _compact(item):
    return {k: item[k] for k in _TRADE_FIELDS}


def _bucket(items, pred):
    picked = [it for it in items if pred(it)]
    return {
        "count": len(picked),
        "amount": round(sum(it["amount"] or 0 for it in picked), 2),
        "volume": round(sum(it["volume"] or 0 for it in picked), 2),
    }


def service_list(date=None, page=None, type_=None, institution=None, keyword=None,
                 sort=None, limit=None, max_pages=BLOCKTRADE_MAX_PAGES):
    date = normalize_date(date)
    if page is not None and page < 1:
        raise StockStarError("页码必须大于等于 1。")
    if type_ not in (None, "discount", "premium", "flat"):
        raise StockStarError(f"类型参数不正确：{type_}（可选：discount、premium、flat）")
    if institution not in (None, "buy", "sell", "any"):
        raise StockStarError(f"机构参数不正确：{institution}（可选：buy、sell、any）")

    if page is not None:
        if date is None and page > 1:
            date = parse_list(http_get(list_url(None, 1)))["date"]
            if not date:
                raise StockStarError("最新交易日无大宗交易数据。")
        parsed = parse_list(http_get(list_url(date, page)))
        if parsed["total"] is None and not parsed["items"]:
            raise StockStarError(f"{date or '最新交易日'} 第 {page} 页无大宗交易数据。")
        items = parsed["items"]
        scope, resolved, pages, total = "page", date or parsed["date"], parsed["pages"], parsed["total"]
        matched = [it for it in items if _match(it, type_, institution, keyword)]
        matched = _sort(matched, sort)
        page_no = page
        notes = [f"仅抓取第 {page} 页数据，筛选/排序只作用于该页。"]
    else:
        day = fetch_day(date, max_pages=max_pages)
        items = day["items"]
        scope, resolved, pages, total = "date", day["date"], day["pages"], day["total"]
        matched = [it for it in items if _match(it, type_, institution, keyword)]
        matched = _sort(matched, sort)
        page_no = None
        notes = [f"已抓取当日全部 {day['fetched_pages']} 页（共 {pages} 页）后筛选/排序。"]
        if day["missing_pages"]:
            notes.append("部分页抓取失败：" + "、".join(str(p) for p in day["missing_pages"]))
    matched_count = len(matched)
    if limit is not None:
        if limit < 0:
            raise StockStarError("limit 不能为负数。")
        matched = matched[:limit]
    return {
        "status": "ok",
        "data_source": _DATA_SOURCE,
        "date": resolved,
        "scope": scope,
        "page": page_no,
        "pages": pages,
        "total": total,
        "matched": matched_count,
        "count": len(matched),
        "filters": {"type": type_, "institution": institution, "keyword": keyword, "sort": sort},
        "items": matched,
        "notes": notes,
    }


def service_summary(date=None, max_pages=BLOCKTRADE_MAX_PAGES):
    date = normalize_date(date)
    day = fetch_day(date, max_pages=max_pages)
    items = day["items"]
    if not items:
        raise StockStarError(f"{day['date'] or '最新交易日'} 无大宗交易数据。")
    inst_buy = [it for it in items if it["is_institution_buy"]]
    inst_sell = [it for it in items if it["is_institution_sell"]]
    both = [it for it in items if it["is_institution_buy"] and it["is_institution_sell"]]
    by_amount = sorted(items, key=lambda x: x["amount"] or 0, reverse=True)
    positives = sorted([it for it in items if (it["premium"] or 0) > 0], key=lambda x: x["premium"], reverse=True)
    negatives = sorted([it for it in items if (it["premium"] or 0) < 0], key=lambda x: x["premium"])
    total_amount = round(sum(it["amount"] or 0 for it in items), 2)
    total_volume = round(sum(it["volume"] or 0 for it in items), 2)
    notes = [
        "本汇总为本地计算值（页面不提供汇总），总成交额/量按明细逐笔累加；"
        "折溢率 =（成交价 - 收盘价）/ 收盘价 × 100%，负值为折价、正值为溢价；"
        "折溢率缺失的成交单独计入 unknown（页面未给出收盘价/折溢率）。",
        "机构专用按买卖营业部名称/样式识别，仅反映营业部字段为“机构专用”的成交。",
    ]
    if day["missing_pages"]:
        notes.append("部分页抓取失败，汇总可能不完整：" + "、".join(str(p) for p in day["missing_pages"]))
    return {
        "status": "ok",
        "data_source": _DATA_SOURCE,
        "date": day["date"],
        "source": "computed",
        "total_count": len(items),
        "page_total": day["total"],
        "total_amount": total_amount,
        "total_volume": total_volume,
        "avg_amount": round(total_amount / len(items), 2) if items else None,
        "premium": _bucket(items, lambda x: (x["premium"] or 0) > 0),
        "flat": _bucket(items, lambda x: x["premium"] == 0),
        "discount": _bucket(items, lambda x: (x["premium"] or 0) < 0),
        "unknown": _bucket(items, lambda x: x["premium"] is None),
        "institution": {
            "buy_count": len(inst_buy),
            "buy_amount": round(sum(it["amount"] or 0 for it in inst_buy), 2),
            "sell_count": len(inst_sell),
            "sell_amount": round(sum(it["amount"] or 0 for it in inst_sell), 2),
            "both_count": len(both),
        },
        "top_by_amount": [_compact(it) for it in by_amount[:5]],
        "top_premium": [_compact(it) for it in positives[:3]],
        "top_discount": [_compact(it) for it in negatives[:3]],
        "pages": day["pages"],
        "fetched_pages": day["fetched_pages"],
        "missing_pages": day["missing_pages"],
        "notes": notes,
    }


# ---------------------------------------------------------------------------
# 个股大宗交易历史
# ---------------------------------------------------------------------------

def stock_url(code, page=1):
    if page <= 1:
        return f"{STOCK_INFO_BASE}/blocktrade_{code}.shtml"
    return f"{STOCK_INFO_BASE}/blocktrade_{code}_{page}.shtml"


def parse_stock_page(html):
    result = {"name": "", "code": "", "total": None, "pages": None, "items": []}
    title_m = re.search(r"<title>(.*?)</title>", html, re.S)
    title = strip_tags(title_m.group(1)) if title_m else ""
    tm = re.match(r"^(.*?)\((\d+)\)_大宗交易", title)
    if tm:
        result["name"], result["code"] = tm.group(1).strip(), tm.group(2)
    total_m = re.search(r"共\s*<strong>(\d+)</strong>\s*条记录", html)
    if total_m:
        result["total"] = int(total_m.group(1))
    pages_m = re.search(r'data-pager-count="(\d+)"', html)
    if pages_m:
        result["pages"] = int(pages_m.group(1))
    table_m = re.search(r'<table[^>]*class="globalTable[^"]*"[^>]*>(.*?)</table>', html, re.S)
    if not table_m:
        return result
    tbody_m = re.search(r"<tbody[^>]*>(.*?)</tbody>", table_m.group(1), re.S)
    if not tbody_m:
        return result
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", tbody_m.group(1), re.S):
        cells = [strip_tags(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if len(cells) < 6:
            continue
        result["items"].append({
            "date": cells[0],
            "price": parse_plain_number(cells[1]),
            "volume": parse_plain_number(cells[2]),
            "amount": parse_plain_number(cells[3]),
            "buyer": cells[4],
            "seller": cells[5],
        })
    return result


def service_stock(code_or_name, page=None, limit=None, max_pages=BLOCKTRADE_MAX_PAGES):
    stock = resolve_stock(code_or_name)
    code = stock["code"]
    if page is not None and page < 1:
        raise StockStarError("页码必须大于等于 1。")
    first = parse_stock_page(http_get(stock_url(code, page or 1)))
    if first["total"] is None and not first["items"]:
        raise StockStarError(f"未找到 {code} 的大宗交易历史记录（该股暂无大宗交易，或代码有误）。")
    name = first["name"] or stock.get("name") or ""
    items = list(first["items"])
    pages_total = first["pages"] or 1
    notes = ["个股大宗交易页仅提供成交价、成交量、成交额与买卖营业厅，不提供收盘价与折溢率；折溢率请用 list/summary 按交易日查询。"]
    if page is None and pages_total > 1:
        last = min(pages_total, max_pages)
        results = gather({p: (lambda p=p: parse_stock_page(http_get(stock_url(code, p))))
                          for p in range(2, last + 1)})
        missing = []
        for p in range(2, last + 1):
            status, value = results[p]
            if status == "ok":
                items.extend(value["items"])
            else:
                missing.append(p)
        if missing:
            notes.append("部分页抓取失败：" + "、".join(str(p) for p in missing))
        if pages_total > max_pages:
            notes.append(f"共 {pages_total} 页，仅抓取前 {max_pages} 页。")
    if limit is not None:
        if limit < 0:
            raise StockStarError("limit 不能为负数。")
        items = items[:limit]
    return {
        "status": "ok",
        "data_source": _DATA_SOURCE,
        "stock": {"code": first["code"] or code, "name": name},
        "total": first["total"],
        "pages": pages_total,
        "page": page,
        "count": len(items),
        "items": items,
        "notes": notes,
    }


def service_search(keyword, limit=10):
    candidates = search_stock(keyword, limit=limit)
    return {"status": "ok", "query": keyword, "count": len(candidates), "candidates": candidates}
