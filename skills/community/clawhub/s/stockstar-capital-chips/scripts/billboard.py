#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""龙虎榜模块：榜单抓取解析、筛选排序、席位明细、上榜原因、个股历史。"""

import html as _html
import re

from config import (
    BILLBOARD_API_URL,
    BILLBOARD_BASE,
    BILLBOARD_INSTITUTION_CODE,
    BILLBOARD_INSTITUTION_KEYWORDS,
    BILLBOARD_MARKET_ORDER,
    BILLBOARD_MARKETS,
    BILLBOARD_MAX_HISTORY_PAGES,
    STOCK_INFO_BASE,
)
from utils import (
    StockStarError,
    compact_to_date,
    gather,
    http_get,
    http_get_json,
    normalize_date,
    parse_plain_number,
    resolve_stock,
    search_stock,
    strip_tags,
)

_DATA_SOURCE = "证券之星龙虎榜"
_API_REFERER = "https://quote.stockstar.com/BillBoard/"


# ---------------------------------------------------------------------------
# URL 与抓取
# ---------------------------------------------------------------------------

def list_url(market, date=None):
    """最新榜单：/BillBoard/{market}.htm；指定日期：/BillBoard/{market}_{date}.html。"""
    if date:
        return f"{BILLBOARD_BASE}/{market}_{date}.html"
    return f"{BILLBOARD_BASE}/{market}.htm"


def fetch_page(market, date=None):
    return http_get(list_url(market, date))


def fetch_seats(tid):
    """调用席位明细接口（路径参数 tid，便于 CDN 缓存）。"""
    payload = http_get_json(BILLBOARD_API_URL.format(tid=tid), headers={"Referer": _API_REFERER})
    if not isinstance(payload, dict) or payload.get("ret") != 0:
        msg = payload.get("msg") if isinstance(payload, dict) else ""
        raise StockStarError(msg or f"席位明细接口返回失败（tid={tid}）")
    return parse_seats(payload)


def _to_int(text):
    value = parse_plain_number(text)
    return int(value) if value is not None else None


def _norm_seat(item, side):
    amount_key = "buyAmount" if side == "buy" else "sellAmount"
    pct_key = "buyAmountPct" if side == "buy" else "sellAmountPct"
    return {
        "rank": item.get("rank"),
        "org_name": item.get("orgName") or "",
        "org_code": item.get("orgCode") or "",
        "amount": item.get(amount_key),
        "ratio": item.get(pct_key),
        "trade_date": compact_to_date(item.get("tradeDate")),
    }


def _is_institution(seat):
    name = seat.get("org_name") or ""
    return seat.get("org_code") == BILLBOARD_INSTITUTION_CODE or any(k in name for k in BILLBOARD_INSTITUTION_KEYWORDS)


def parse_seats(payload):
    """把席位接口返回的 data.databuy / data.datasell 归一化。"""
    data = (payload or {}).get("data") or {}
    buy = [_norm_seat(it, "buy") for it in (data.get("databuy") or [])]
    sell = [_norm_seat(it, "sell") for it in (data.get("datasell") or [])]
    return {
        "buy": buy,
        "sell": sell,
        "institution": {
            "buy": any(_is_institution(s) for s in buy),
            "sell": any(_is_institution(s) for s in sell),
        },
    }


# ---------------------------------------------------------------------------
# 列表页解析
# ---------------------------------------------------------------------------

def _parse_summary(html):
    mapping = {
        "stock_count": "lhbSummaryStockCount",
        "record_count": "lhbSummaryRecordCount",
        "total_amount": "lhbSummaryTotalAmount",
        "total_net_buy": "lhbSummaryTotalNet",
        "net_buy_records": "lhbSummaryBuyCount",
        "net_sell_records": "lhbSummarySellCount",
    }
    summary = {}
    for key, sid in mapping.items():
        m = re.search(r'id="%s"[^>]*>([^<]*)<' % sid, html)
        value = parse_plain_number(_html.unescape(m.group(1))) if m else None
        if key in ("stock_count", "record_count", "net_buy_records", "net_sell_records"):
            summary[key] = int(value) if value is not None else None
        else:
            summary[key] = value
    return summary


def _parse_reason_chips(html):
    reasons = []
    for m in re.finditer(r'<button[^>]*class="lhb-reason-chip[^"]*"[^>]*>(.*?)</button>', html, re.S):
        tag, inner = m.group(0), m.group(1)
        rid = re.search(r'data-reason-filter="([^"]*)"', tag)
        label = re.search(r'data-reason-label="([^"]*)"', tag)
        if not rid or not label or not rid.group(1).strip():
            continue  # 跳过“全部”按钮
        cnt = re.search(r'lhb-chip-count">(\d+)<', inner)
        reasons.append({
            "id": rid.group(1).strip(),
            "name": _html.unescape(label.group(1)),
            "count": int(cnt.group(1)) if cnt else None,
        })
    return reasons


def _attr(attrs, name):
    m = re.search(r'%s="([^"]*)"' % re.escape(name), attrs)
    return m.group(1) if m else ""


def _row_reasons(row_html):
    out = []
    for m in re.finditer(r'<button[^>]*class="lhb-reason-tag[^"]*"[^>]*>', row_html):
        tag = m.group(0)
        rid = re.search(r'data-reason-filter="([^"]*)"', tag)
        label = re.search(r'data-reason-label="([^"]*)"', tag)
        if rid and label:
            out.append({"id": rid.group(1).strip(), "name": _html.unescape(label.group(1))})
    return out


def _detail_tids(rest, code, date_compact):
    """从明细面板提取 {原因id: tid} 映射（多原因有 Tab，单原因只有 data-active-tid）。"""
    tid_by_rid = {}
    tabs = re.findall(
        r'<button[^>]*class="lhb-reason-tab[^"]*"[^>]*data-tid="(\d+)"[^>]*>(.*?)</button>',
        rest,
        re.S,
    )
    for tid, text in tabs:
        name = strip_tags(text)
        name = re.split(r"[：:]", name, maxsplit=1)[-1].strip()
        tid_by_rid[str(int(tid[-4:]))] = tid
    if not tid_by_rid:
        m = re.search(r'data-active-tid="(\d+)"', rest)
        if m:
            tid = m.group(1)
            tid_by_rid[str(int(tid[-4:]))] = tid
    return tid_by_rid


def parse_page(html, market):
    """解析单市场龙虎榜页面（最新页或指定日期页）。"""
    title_m = re.search(r"<title>(.*?)</title>", html, re.S)
    title = strip_tags(title_m.group(1)) if title_m else ""
    title_date = re.search(r"(\d{4}-\d{2}-\d{2})", title)
    page_date = title_date.group(1) if title_date else None

    result = {
        "market": market,
        "market_label": BILLBOARD_MARKETS.get(market, market),
        "date": page_date,
        "summary": _parse_summary(html),
        "reasons": _parse_reason_chips(html),
        "items": [],
    }

    # 明细行内嵌了席位表（含 </tbody>），不能按 tbody 边界截取；
    # 直接按股票行起始标签切分，每段直到下一个股票行。
    chunks = re.split(r'<tr class="lhb-stock-row"', html)[1:]
    for chunk in chunks:
        m = re.match(r"([^>]*)>(.*?)</tr>(.*)", chunk, re.S)
        if not m:
            continue
        attrs, row_html, rest = m.group(1), m.group(2), m.group(3)
        code = _attr(attrs, "data-stock-code")
        if not code:
            continue
        net_buy = parse_plain_number(_attr(attrs, "data-net-buy"))
        ratio_m = re.search(r'<td class="col-ratio">\s*([^<]*?)\s*</td>', row_html)
        tid_m = re.search(r'data-(?:active-)?tid="(\d{8})', rest)
        date_compact = tid_m.group(1) if tid_m else None
        if date_compact and not result["date"]:
            result["date"] = compact_to_date(date_compact)
        tid_by_rid = _detail_tids(rest, code, date_compact)
        reasons = []
        for r in _row_reasons(row_html):
            tid = tid_by_rid.get(r["id"])
            if not tid and date_compact:
                tid = f"{date_compact}{code}{int(r['id']):04d}"
            reasons.append({"id": r["id"], "name": r["name"], "tid": tid})
        result["items"].append({
            "code": code,
            "name": _attr(attrs, "data-stock-name"),
            "market": market,
            "market_label": result["market_label"],
            "amount": parse_plain_number(_attr(attrs, "data-amount")),
            "net_buy": net_buy,
            "net_buy_ratio": parse_plain_number(ratio_m.group(1)) if ratio_m else None,
            "volume": parse_plain_number(_attr(attrs, "data-volume")),
            "record_count": _to_int(_attr(attrs, "data-record-count")),
            "buy_records": _to_int(_attr(attrs, "data-buy-records")),
            "sell_records": _to_int(_attr(attrs, "data-sell-records")),
            "reasons": reasons,
        })
    return result


# ---------------------------------------------------------------------------
# 服务层
# ---------------------------------------------------------------------------

def _validate_market(market, allow_all=True):
    valid = list(BILLBOARD_MARKET_ORDER) + (["all"] if allow_all else [])
    if market not in valid:
        raise StockStarError(f"市场参数不正确：{market}（可选：{'、'.join(valid)}）")


def _reason_match(item, reason):
    if not reason:
        return True
    key = reason.strip()
    return any(r["id"] == key or key in r["name"] for r in item["reasons"])


def _filter_and_sort(items, reason=None, net=None, keyword=None, sort="net"):
    out = []
    kw = (keyword or "").strip().lower()
    for it in items:
        if not _reason_match(it, reason):
            continue
        if net == "buy" and not (it["net_buy"] is not None and it["net_buy"] > 0):
            continue
        if net == "sell" and not (it["net_buy"] is not None and it["net_buy"] < 0):
            continue
        if kw and kw not in it["code"].lower() and kw not in it["name"].lower():
            continue
        out.append(it)
    key_funcs = {
        "net": lambda x: x["net_buy"] if x["net_buy"] is not None else float("-inf"),
        "amount": lambda x: x["amount"] if x["amount"] is not None else float("-inf"),
        "ratio": lambda x: x["net_buy_ratio"] if x["net_buy_ratio"] is not None else float("-inf"),
        "volume": lambda x: x["volume"] if x["volume"] is not None else float("-inf"),
    }
    if sort not in key_funcs:
        raise StockStarError(f"排序参数不正确：{sort}（可选：net、amount、ratio、volume）")
    out.sort(key=key_funcs[sort], reverse=True)
    return out


def _merge_reasons(pages, markets):
    merged = {}
    order = []
    for m in markets:
        if m not in pages:
            continue
        for r in pages[m]["reasons"]:
            key = (r["id"], r["name"])
            if key not in merged:
                merged[key] = {"id": r["id"], "name": r["name"], "count": 0, "markets": []}
                order.append(key)
            entry = merged[key]
            if r["count"] is not None:
                entry["count"] = (entry["count"] or 0) + r["count"]
            if m not in entry["markets"]:
                entry["markets"].append(m)
    return [merged[k] for k in order]


def service_list(market="all", date=None, reason=None, net="all", keyword=None, sort="net", limit=None):
    _validate_market(market)
    if net not in ("all", "buy", "sell"):
        raise StockStarError(f"net 参数不正确：{net}（可选：all、buy、sell）")
    date = normalize_date(date)
    markets = BILLBOARD_MARKET_ORDER if market == "all" else [market]
    results = gather({m: (lambda m=m: parse_page(fetch_page(m, date), m)) for m in markets})

    pages, errors = {}, {}
    for m in markets:
        status, value = results[m]
        if status == "ok":
            pages[m] = value
        else:
            errors[m] = str(value)
    if not pages:
        detail = "；".join(f"{BILLBOARD_MARKETS.get(m, m)}：{e}" for m, e in errors.items())
        raise StockStarError(f"获取龙虎榜数据失败：{detail}")

    all_items = [it for m in markets if m in pages for it in pages[m]["items"]]
    resolved_date = date or next((pages[m]["date"] for m in markets if m in pages and pages[m]["date"]), None)
    if not all_items:
        raise StockStarError(f"{resolved_date or '最新交易日'} 无龙虎榜数据（可能为非交易日或数据尚未发布）。")

    filtered = _filter_and_sort(all_items, reason=reason, net=net, keyword=keyword, sort=sort)
    matched = len(filtered)
    if limit is not None:
        if limit < 0:
            raise StockStarError("limit 不能为负数。")
        filtered = filtered[:limit]

    if market == "all":
        summary = {
            "stock_count": len(all_items),
            "record_count": sum(it["record_count"] or 0 for it in all_items),
            "total_amount": round(sum(it["amount"] or 0 for it in all_items), 2),
            "total_net_buy": round(sum(it["net_buy"] or 0 for it in all_items), 2),
            "net_buy_records": sum(it["buy_records"] or 0 for it in all_items),
            "net_sell_records": sum(it["sell_records"] or 0 for it in all_items),
            "source": "computed",
        }
    else:
        summary = dict(pages[markets[0]]["summary"], source="published")

    markets_out = {}
    for m in markets:
        if m not in pages:
            continue
        p = pages[m]
        markets_out[m] = {
            "label": p["market_label"],
            "date": p["date"],
            "summary": dict(p["summary"], source="published"),
            "stock_count": len(p["items"]),
        }

    notes = []
    if market == "all":
        notes.append("三市场合并摘要与排序为本地计算值（各市场页面仅发布单市场摘要）；同一股票多原因时金额按原因累计。")
    else:
        notes.append("summary 为页面发布的全量摘要，不受筛选条件影响。")
    if errors:
        notes.append("部分市场抓取失败：" + "；".join(f"{BILLBOARD_MARKETS.get(m, m)}" for m in errors))
    if reason and matched == 0:
        notes.append("没有匹配该上榜原因的股票，可用 reasons 命令查看当日原因清单。")

    out = {
        "status": "ok",
        "data_source": _DATA_SOURCE,
        "date": resolved_date,
        "market": market,
        "summary": summary,
        "markets": markets_out,
        "reasons": _merge_reasons(pages, markets),
        "filters": {"reason": reason, "net": net, "keyword": keyword, "sort": sort},
        "total_before_filter": len(all_items),
        "matched": matched,
        "count": len(filtered),
        "items": filtered,
        "notes": notes,
    }
    if errors:
        out["missing_markets"] = list(errors.keys())
        out["errors"] = errors
    return out


def service_detail(code_or_name, market=None, date=None, reason=None):
    stock = resolve_stock(code_or_name)
    code = stock["code"]
    date = normalize_date(date)
    if market == "all":
        market = None
    if market:
        _validate_market(market, allow_all=False)
    markets = [market] if market else BILLBOARD_MARKET_ORDER
    results = gather({m: (lambda m=m: parse_page(fetch_page(m, date), m)) for m in markets})

    found = None
    pages = {}
    for m in markets:
        status, value = results[m]
        if status != "ok":
            continue
        pages[m] = value
        for it in value["items"]:
            if it["code"] == code:
                found = (m, value["date"], it)
                break
        if found:
            break
    if not found:
        target = date or next((p["date"] for p in pages.values() if p["date"]), None)
        raise StockStarError(f"{target or '最新交易日'} 龙虎榜中未找到 {code}（该股当日未上榜，或代码有误）。")

    m, resolved_date, item = found
    reasons = item["reasons"]
    if reason:
        key = reason.strip()
        reasons = [r for r in reasons if r["id"] == key or key in r["name"]]
        if not reasons:
            names = "；".join(f"{r['id']}={r['name']}" for r in item["reasons"])
            raise StockStarError(f"该股当日上榜原因中未找到“{reason}”。可用原因：{names}")

    seat_tasks = {r["tid"]: (lambda tid=r["tid"]: fetch_seats(tid)) for r in reasons if r.get("tid")}
    seat_results = gather(seat_tasks) if seat_tasks else {}

    reasons_out = []
    for r in reasons:
        tid = r.get("tid")
        entry = {"id": r["id"], "name": r["name"], "tid": tid}
        if tid and tid in seat_results:
            status, value = seat_results[tid]
            if status == "ok":
                entry.update({"status": "ok", "seats": {"buy": value["buy"], "sell": value["sell"]},
                              "institution": value["institution"]})
            else:
                entry.update({"status": "failed", "error": str(value)})
        else:
            entry.update({"status": "failed", "error": "未找到席位明细 tid"})
        reasons_out.append(entry)

    stock_out = {k: item[k] for k in (
        "code", "name", "market", "market_label", "amount", "net_buy", "net_buy_ratio",
        "volume", "record_count", "buy_records", "sell_records",
    )}
    notes = ["席位为买入金额/卖出金额最大的前五名（万元，占比为占当日成交金额比例）；机构专用席位以 org_code=jgmmtj 或名称含“机构专用”识别。"]
    failed = [r["name"] for r in reasons_out if r.get("status") != "ok"]
    if failed:
        notes.append("以下上榜原因的席位明细获取失败：" + "；".join(failed))
    return {
        "status": "ok",
        "data_source": _DATA_SOURCE,
        "date": resolved_date,
        "market": m,
        "market_label": BILLBOARD_MARKETS[m],
        "stock": stock_out,
        "reasons": reasons_out,
        "notes": notes,
    }


def service_reasons(market="all", date=None):
    _validate_market(market)
    date = normalize_date(date)
    markets = BILLBOARD_MARKET_ORDER if market == "all" else [market]
    results = gather({m: (lambda m=m: parse_page(fetch_page(m, date), m)) for m in markets})
    pages, errors = {}, {}
    for m in markets:
        status, value = results[m]
        if status == "ok":
            pages[m] = value
        else:
            errors[m] = str(value)
    if not pages:
        raise StockStarError("获取龙虎榜数据失败：" + "；".join(errors.values()))
    resolved_date = date or next((pages[m]["date"] for m in markets if m in pages and pages[m]["date"]), None)
    reasons = _merge_reasons(pages, markets)
    if not reasons:
        raise StockStarError(f"{resolved_date or '最新交易日'} 无龙虎榜上榜原因数据（可能为非交易日或数据尚未发布）。")
    out = {
        "status": "ok",
        "data_source": _DATA_SOURCE,
        "date": resolved_date,
        "market": market,
        "count": len(reasons),
        "reasons": reasons,
    }
    if errors:
        out["missing_markets"] = list(errors.keys())
        out["errors"] = errors
    return out


# ---------------------------------------------------------------------------
# 个股龙虎榜历史
# ---------------------------------------------------------------------------

def history_url(code, page=1):
    if page <= 1:
        return f"{STOCK_INFO_BASE}/billboard_{code}.shtml"
    return f"{STOCK_INFO_BASE}/billboard_{code}_{page}.shtml"


def parse_history_page(html):
    result = {"name": "", "code": "", "total": None, "pages": None, "items": []}
    info_m = re.search(
        r'<div class="stockInfo">.*?<h2>(.*?)</h2>\s*<h2 class="h1">\((\d+)\)</h2>',
        html,
        re.S,
    )
    if info_m:
        result["name"] = strip_tags(info_m.group(1))
        result["code"] = info_m.group(2)
    total_m = re.search(r"共\s*<strong>(\d+)</strong>\s*条记录", html)
    if total_m:
        result["total"] = int(total_m.group(1))
    pages_m = re.search(r'data-pager-count="(\d+)"', html)
    if pages_m:
        result["pages"] = int(pages_m.group(1))

    for m in re.finditer(
        r'<a href="/info/billboard_\d+\.shtml"\s+class="more js-longhu-detail"\s+data-tid="(\d+)"',
        html,
    ):
        tid = m.group(1)
        row_start = html.rfind("<tr", 0, m.start())
        row_html = html[row_start:m.start()]
        cells = [strip_tags(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row_html, re.S)]
        if len(cells) < 5:
            continue
        result["items"].append({
            "date": cells[4],
            "code": cells[1],
            "name": cells[2],
            "reason": cells[3],
            "tid": tid,
        })
    return result


def service_history(code_or_name, with_seats=False, limit=20, page=None):
    stock = resolve_stock(code_or_name)
    code = stock["code"]
    if page is not None and page < 1:
        raise StockStarError("页码必须大于等于 1。")
    first = parse_history_page(http_get(history_url(code, page or 1)))
    if first["total"] is None and not first["items"]:
        raise StockStarError(f"未找到 {code} 的龙虎榜历史记录（该股暂无上榜记录，或代码有误）。")

    name = first["name"] or stock.get("name") or ""
    items = list(first["items"])
    pages_total = first["pages"] or 1
    if page is None and pages_total > 1:
        last_page = min(pages_total, BILLBOARD_MAX_HISTORY_PAGES)
        results = gather({p: (lambda p=p: parse_history_page(http_get(history_url(code, p))))
                          for p in range(2, last_page + 1)})
        for p in range(2, last_page + 1):
            status, value = results[p]
            if status == "ok":
                items.extend(value["items"])

    if limit is not None and limit >= 0:
        items = items[:limit] if limit > 0 else items

    if with_seats:
        seat_tasks = {it["tid"]: (lambda tid=it["tid"]: fetch_seats(tid)) for it in items if it.get("tid")}
        seat_results = gather(seat_tasks) if seat_tasks else {}
        for it in items:
            status, value = seat_results.get(it["tid"], ("error", StockStarError("缺少 tid")))
            if status == "ok":
                it["seats"] = {"buy": value["buy"], "sell": value["sell"]}
                it["institution"] = value["institution"]
                it["seat_status"] = "ok"
            else:
                it["seat_status"] = "failed"
                it["seat_error"] = str(value)

    notes = ["历史记录按页面顺序返回（最新在前）；同一股票同一交易日因多项规则上榜时按原因分条展示。"]
    if pages_total > BILLBOARD_MAX_HISTORY_PAGES:
        notes.append(f"历史记录共 {pages_total} 页，仅抓取前 {BILLBOARD_MAX_HISTORY_PAGES} 页。")
    return {
        "status": "ok",
        "data_source": _DATA_SOURCE,
        "stock": {"code": first["code"] or code, "name": name},
        "total": first["total"],
        "pages": pages_total,
        "count": len(items),
        "items": items,
        "notes": notes,
    }


def service_search(keyword, limit=10):
    candidates = search_stock(keyword, limit=limit)
    return {"status": "ok", "query": keyword, "count": len(candidates), "candidates": candidates}
