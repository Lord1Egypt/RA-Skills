#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""融资融券模块：总量汇总（1日/多日）、明细 Top20、个股历史、余额趋势。"""

import re
from datetime import datetime, timedelta

from config import (
    FINANCING_BASE,
    FINANCING_CHART_FRE,
    FINANCING_CHART_MARKETS,
    FINANCING_CHART_URL,
    FINANCING_DETAIL_SORTS,
    FINANCING_MARKETS,
    FINANCING_PERIODS,
    FINANCING_TREND_MAX_DAYS,
    STOCK_INFO_BASE,
)
from utils import (
    StockStarError,
    compact_to_date,
    http_get,
    http_get_json,
    parse_cn_number,
    parse_plain_number,
    resolve_stock,
    search_stock,
    strip_tags,
)

_DATA_SOURCE = "证券之星融资融券"
_PERIOD_LABELS = {"1d": "1日", "3d": "3日", "5d": "5日", "10d": "10日"}

# 各表列顺序（与页面表头一致）
_SUMMARY_MARKET_FIELDS = [
    "financing_balance", "financing_balance_ratio", "financing_buy", "financing_repay",
    "financing_net_buy", "securities_lending_balance", "securities_lending_volume",
    "securities_lending_sell", "securities_lending_repay", "securities_lending_net_sell",
    "margin_total_balance", "margin_balance_diff",
]
_SUMMARY_TIMESERIES_FIELDS = [
    "financing_balance", "financing_balance_ratio", "financing_buy", "financing_repay",
    "financing_net_buy", "securities_lending_balance", "securities_lending_volume",
    "securities_lending_sell", "securities_lending_repay", "securities_lending_net_sell",
]
_DETAIL_FIELDS = [
    "financing_balance", "financing_balance_ratio", "financing_buy", "financing_repay",
    "financing_net_buy", "securities_lending_balance", "securities_lending_volume",
    "securities_lending_sell", "securities_lending_repay", "securities_lending_net_sell",
]
_STOCK_FIELDS = [
    "financing_balance", "financing_balance_ratio", "financing_buy", "financing_repay",
    "financing_net_buy", "securities_lending_balance", "securities_lending_volume",
    "securities_lending_sell", "securities_lending_repay", "securities_lending_net_sell",
    "margin_total_balance", "margin_balance_diff",
]


# ---------------------------------------------------------------------------
# URL
# ---------------------------------------------------------------------------

def _check_market(market, allow_all=True):
    valid = list(FINANCING_MARKETS)
    if not allow_all:
        valid = [m for m in valid if m != "all"]
    if market not in valid:
        raise StockStarError(f"市场参数不正确：{market}（可选：{'、'.join(valid)}）")


def _check_period(period):
    if period not in FINANCING_PERIODS:
        raise StockStarError(f"周期参数不正确：{period}（可选：{'、'.join(FINANCING_PERIODS)}）")


def summary_url(market="all", period="1d"):
    _check_market(market)
    _check_period(period)
    if market == "all":
        return FINANCING_BASE + "/" if period == "1d" else f"{FINANCING_BASE}/all/{period}"
    return f"{FINANCING_BASE}/{market}" if period == "1d" else f"{FINANCING_BASE}/{market}/{period}"


def detail_url(market="all", period="1d", sort="net"):
    _check_market(market)
    _check_period(period)
    if sort not in FINANCING_DETAIL_SORTS:
        raise StockStarError(f"排序参数不正确：{sort}（可选：net、rqye）")
    if sort == "net":
        if market == "all":
            return FINANCING_BASE + "/details" if period == "1d" else f"{FINANCING_BASE}/details/all/{period}"
        return f"{FINANCING_BASE}/details/{market}" if period == "1d" else f"{FINANCING_BASE}/details/{market}/{period}"
    if market == "all":
        return (f"{FINANCING_BASE}/details/all/rqye" if period == "1d"
                else f"{FINANCING_BASE}/details/all/{period}/rqye")
    return (f"{FINANCING_BASE}/details/{market}/rqye" if period == "1d"
            else f"{FINANCING_BASE}/details/{market}/{period}/rqye")


def stock_url(code, period="1d"):
    _check_period(period)
    suffix = "" if period == "1d" else f"_{period}"
    return f"{STOCK_INFO_BASE}/financing_{code}{suffix}.shtml"


def chart_url(market="all", start="20251224", fre=FINANCING_CHART_FRE):
    if market not in FINANCING_CHART_MARKETS:
        raise StockStarError("融资余额趋势仅支持总计(all)、沪市(sh)、深市(sz)，北交所暂无趋势数据。")
    return FINANCING_CHART_URL.format(market=FINANCING_CHART_MARKETS[market], start=start, fre=fre)


# ---------------------------------------------------------------------------
# 解析
# ---------------------------------------------------------------------------

def _parse_meta(html):
    date_m = re.search(r"数据日期：\s*(\d{4}-\d{2}-\d{2})", html)
    title_m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
    title = strip_tags(title_m.group(1)) if title_m else ""
    period = "1d"
    pm = re.search(r"（(\d+)日）", title)
    if pm:
        period = f"{pm.group(1)}d"
    return {"date": date_m.group(1) if date_m else None, "title": title, "period": period}


def _parse_kpi(html):
    """解析 KPI 卡片（多日汇总页/明细页/个股页）；1 日汇总页回退到图表上方的文字摘要。"""
    kpi = {}
    for m in re.finditer(
        r'<div class="rzrq_kpi_name">(.*?)</div>\s*<div class="rzrq_kpi_value[^"]*">(.*?)</div>',
        html,
        re.S,
    ):
        name, display = strip_tags(m.group(1)), strip_tags(m.group(2))
        kpi[name] = {"value": parse_cn_number(display), "display": display}
    if not kpi:
        for m in re.finditer(r"<p>([^<：:]+)[：:]\s*<span[^>]*>([^<]+)</span></p>", html):
            name, display = m.group(1).strip(), m.group(2).strip()
            kpi[name] = {"value": parse_cn_number(display), "display": display}
    return kpi


def _table_rows(table_html):
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", table_html, re.S)
    return [[strip_tags(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)] for r in rows]


def _row_dict(fields, cells, prefix=None):
    """按字段顺序把单元格转成数值 + raw 展示值；ratio 字段按百分数解析。"""
    row = dict(prefix or {})
    raw = {}
    for i, field in enumerate(fields):
        text = cells[i] if i < len(cells) else ""
        raw[field] = text
        if field == "financing_balance_ratio":
            row[field] = parse_plain_number(text)
        else:
            row[field] = parse_cn_number(text)
    row["raw"] = raw
    return row


def _parse_summary_rows(table_html):
    rows = _table_rows(table_html)
    if not rows:
        return None, []
    header = "".join(rows[0])
    if "市场" in header:
        kind = "market"
        data_rows = rows[2:]
        out = []
        for cells in data_rows:
            if len(cells) < 13:
                continue
            out.append(_row_dict(_SUMMARY_MARKET_FIELDS, cells[1:13], prefix={"market": cells[0]}))
        return kind, out
    kind = "timeseries"
    data_rows = rows[2:]
    out = []
    for cells in data_rows:
        if len(cells) < 11:
            continue
        out.append(_row_dict(_SUMMARY_TIMESERIES_FIELDS, cells[1:11], prefix={"trade_date": cells[0]}))
    return kind, out


def parse_summary(html, period="1d"):
    meta = _parse_meta(html)
    tables = re.findall(r'<table[^>]*class="rzrq_table"[^>]*>(.*?)</table>', html, re.S)
    kind, rows = _parse_summary_rows(tables[0]) if tables else (None, [])
    return {
        "date": meta["date"],
        "title": meta["title"],
        "period": meta["period"] if meta["period"] != "1d" else period,
        "kpi": _parse_kpi(html),
        "table_kind": kind,
        "rows": rows,
    }


def parse_detail(html, period="1d"):
    meta = _parse_meta(html)
    note_m = re.search(r'class="rzrq_detail_note">(.*?)</span>', html, re.S)
    note = strip_tags(note_m.group(1)) if note_m else ""
    sort = "rqye" if "融券余额" in note else "net"
    tables = re.findall(r'<table[^>]*class="rzrq_table"[^>]*>(.*?)</table>', html, re.S)
    rows = _table_rows(tables[0]) if tables else []
    items = []
    for cells in rows[2:]:
        if len(cells) < 13:
            continue
        row = _row_dict(_DETAIL_FIELDS, cells[3:13], prefix={
            "code": cells[0], "name": cells[1], "trade_date": cells[2],
        })
        items.append(row)
    return {
        "date": meta["date"],
        "title": meta["title"],
        "period": meta["period"] if meta["period"] != "1d" else period,
        "sort": sort,
        "note": note,
        "kpi": _parse_kpi(html),
        "items": items,
    }


def parse_stock(html, period="1d"):
    meta = _parse_meta(html)
    note_m = re.search(r'id="rzrqDataRange"[^>]*>(.*?)</span>', html, re.S)
    data_range = strip_tags(note_m.group(1)) if note_m else ""
    title = meta["title"]
    tm = re.match(r"^(.*?)\((\d+)\)\s*融资融券历史数据", title)
    name, code = (tm.group(1).strip(), tm.group(2)) if tm else ("", "")
    tables = re.findall(r'<table[^>]*class="rzrq_table"[^>]*>(.*?)</table>', html, re.S)
    rows = _table_rows(tables[0]) if tables else []
    items = []
    for cells in rows[2:]:
        if len(cells) < 13:
            continue
        items.append(_row_dict(_STOCK_FIELDS, cells[1:13], prefix={"trade_date": cells[0]}))
    return {
        "date": meta["date"],
        "title": title,
        "name": name,
        "code": code,
        "period": meta["period"] if meta["period"] != "1d" else period,
        "data_range": data_range,
        "kpi": _parse_kpi(html),
        "items": items,
    }


# ---------------------------------------------------------------------------
# 服务层
# ---------------------------------------------------------------------------

def service_summary(market="all", period="1d"):
    data = parse_summary(http_get(summary_url(market, period)), period)
    if not data["rows"] and not data["kpi"]:
        raise StockStarError("未获取到融资融券总量数据（页面可能改版或无数据）。")
    notes = [
        "金额单位为元、数量单位为股、比例为 %；页面展示值按亿/万四舍五入，数值为按单位换算的近似值。",
        "融资融券数据为盘后披露，date 为页面标注的数据日期。",
    ]
    if data["table_kind"] == "market":
        notes.append("rows 为市场汇总行（沪市/深市/北交所/总计）。")
    elif data["table_kind"] == "timeseries":
        notes.append(f"rows 为按交易日倒序的时间序列，买入/偿还/净买入等为 {_PERIOD_LABELS.get(period, period)}累计口径。")
    return {
        "status": "ok",
        "data_source": _DATA_SOURCE,
        "date": data["date"],
        "period": period,
        "period_label": _PERIOD_LABELS.get(period, period),
        "market": market,
        "market_label": FINANCING_MARKETS[market],
        "title": data["title"],
        "kpi": data["kpi"],
        "table_kind": data["table_kind"],
        "count": len(data["rows"]),
        "rows": data["rows"],
        "notes": notes,
    }


def service_detail(market="all", period="1d", sort="net", limit=None):
    data = parse_detail(http_get(detail_url(market, period, sort)), period)
    if not data["items"]:
        raise StockStarError("未获取到融资融券明细数据（页面可能改版或无数据）。")
    items = data["items"]
    if limit is not None:
        if limit < 0:
            raise StockStarError("limit 不能为负数。")
        items = items[:limit]
    notes = [
        "页面仅展示前 20 名（按融资净买入或融券余额降序），并非全市场完整排名；顶部 KPI 为全市场汇总。",
        "金额单位为元、数量单位为股、比例为 %；数值由页面亿/万展示值换算，为近似值。",
    ]
    return {
        "status": "ok",
        "data_source": _DATA_SOURCE,
        "date": data["date"],
        "period": period,
        "period_label": _PERIOD_LABELS.get(period, period),
        "market": market,
        "market_label": FINANCING_MARKETS[market],
        "sort": sort,
        "sort_label": FINANCING_DETAIL_SORTS[sort],
        "note": data["note"],
        "kpi": data["kpi"],
        "count": len(items),
        "items": items,
        "notes": notes,
    }


def service_stock(code_or_name, period="1d"):
    stock = resolve_stock(code_or_name)
    code = stock["code"]
    data = parse_stock(http_get(stock_url(code, period)), period)
    if not data["items"] and not data["kpi"]:
        raise StockStarError(f"未找到 {code} 的融资融券历史数据（该股可能不是两融标的，或代码有误）。")
    items = data["items"]
    summary = {"trading_days": len(items)}
    if items:
        latest, oldest = items[0], items[-1]
        bal_latest = latest.get("financing_balance")
        bal_oldest = oldest.get("financing_balance")
        vals = [it["financing_balance"] for it in items if it.get("financing_balance") is not None]
        summary.update({
            "latest_date": latest["trade_date"],
            "oldest_date": oldest["trade_date"],
            "financing_balance_change": (bal_latest - bal_oldest)
            if bal_latest is not None and bal_oldest is not None else None,
            "financing_net_buy_sum": round(sum(it["financing_net_buy"] or 0 for it in items), 2),
            "financing_balance_max": {"date": max(items, key=lambda x: x["financing_balance"] or float("-inf"))["trade_date"],
                                      "value": max(vals) if vals else None},
            "financing_balance_min": {"date": min(items, key=lambda x: x["financing_balance"] or float("inf"))["trade_date"],
                                      "value": min(vals) if vals else None},
        })
    notes = [
        f"个股融资融券历史展示{data['data_range'] or '最近 20 个交易日'}数据，按交易日倒序。",
        "金额单位为元、数量单位为股、比例为 %；数值由页面亿/万展示值换算，为近似值。",
    ]
    return {
        "status": "ok",
        "data_source": _DATA_SOURCE,
        "stock": {"code": data["code"] or code, "name": data["name"] or stock.get("name", "")},
        "period": period,
        "period_label": _PERIOD_LABELS.get(period, period),
        "date": data["date"],
        "data_range": data["data_range"],
        "kpi": data["kpi"],
        "summary": summary,
        "count": len(items),
        "items": items,
        "notes": notes,
    }


def _change(first, last):
    if first is None or last is None or first == 0:
        return None, None
    change = last - first
    return change, round(change / first * 100, 4)


def service_trend(market="all", days=250):
    if market not in FINANCING_CHART_MARKETS:
        raise StockStarError("融资余额趋势仅支持总计(all)、沪市(sh)、深市(sz)，北交所暂无趋势数据。")
    try:
        days = int(days)
    except (TypeError, ValueError):
        raise StockStarError("days 必须为正整数。")
    if days < 1:
        raise StockStarError("days 必须为正整数。")
    notes = ["趋势接口返回元/股精确值；单次最多约 1 年（250 个交易日），超出部分会被截断。"]
    if days > FINANCING_TREND_MAX_DAYS:
        days = FINANCING_TREND_MAX_DAYS
        notes.append(f"days 超过上限，已按 {FINANCING_TREND_MAX_DAYS} 个交易日处理。")
    start = (datetime.now() - timedelta(days=days * 2 + 30)).strftime("%Y%m%d")
    payload = http_get_json(chart_url(market, start), headers={"Referer": FINANCING_BASE + "/"})
    if not isinstance(payload, dict) or payload.get("ret") != 0:
        raise StockStarError("融资余额趋势接口返回失败，该市场可能暂无趋势数据。")
    raw = sorted(payload.get("data") or [], key=lambda x: x.get("tradedate") or 0)
    raw = raw[-days:]
    if not raw:
        raise StockStarError("暂无融资余额趋势数据。")
    series = [{
        "date": compact_to_date(item.get("tradedate")),
        "financing_balance": item.get("rzye"),
        "securities_lending_volume": item.get("rqyl"),
    } for item in raw]
    first, latest = series[0], series[-1]
    bal_change, bal_pct = _change(first["financing_balance"], latest["financing_balance"])
    vol_change, vol_pct = _change(first["securities_lending_volume"], latest["securities_lending_volume"])
    bal_max = max(series, key=lambda x: x["financing_balance"] or float("-inf"))
    bal_min = min(series, key=lambda x: x["financing_balance"] or float("inf"))
    vol_max = max(series, key=lambda x: x["securities_lending_volume"] or float("-inf"))
    vol_min = min(series, key=lambda x: x["securities_lending_volume"] or float("inf"))
    return {
        "status": "ok",
        "data_source": _DATA_SOURCE + "（图表接口）",
        "market": market,
        "market_label": FINANCING_MARKETS[market],
        "days": len(series),
        "start_date": first["date"],
        "end_date": latest["date"],
        "latest": {
            "date": latest["date"],
            "financing_balance": latest["financing_balance"],
            "securities_lending_volume": latest["securities_lending_volume"],
        },
        "change": {
            "financing_balance": bal_change,
            "financing_balance_pct": bal_pct,
            "securities_lending_volume": vol_change,
            "securities_lending_volume_pct": vol_pct,
        },
        "stats": {
            "financing_balance_max": {"date": bal_max["date"], "value": bal_max["financing_balance"]},
            "financing_balance_min": {"date": bal_min["date"], "value": bal_min["financing_balance"]},
            "securities_lending_volume_max": {"date": vol_max["date"], "value": vol_max["securities_lending_volume"]},
            "securities_lending_volume_min": {"date": vol_min["date"], "value": vol_min["securities_lending_volume"]},
        },
        "series": series,
        "notes": notes,
    }


def service_search(keyword, limit=10):
    candidates = search_stock(keyword, limit=limit)
    return {"status": "ok", "query": keyword, "count": len(candidates), "candidates": candidates}
