#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""联合视图：市场级资金面日报（overview）与个股资金面档案（stock）。

- overview：龙虎榜 + 大宗交易 + 融资融券总量，各模块独立抓取、失败隔离。
- stock：单只股票的龙虎榜历史（可选席位）、大宗交易历史、融资融券历史。
只做事实汇总与并列展示，不做评分、不给结论。
"""

import billboard
import blocktrade
import financing
from config import DISCLAIMER
from utils import StockStarError, gather, normalize_date, resolve_stock

_DATA_SOURCE = "证券之星（龙虎榜 / 大宗交易 / 融资融券）"


def _module_error(exc):
    """区分“无数据”与“抓取失败”：无数据返回 empty，其余返回 failed。"""
    msg = str(exc)
    if isinstance(exc, StockStarError) and ("未找到" in msg or "暂无" in msg or "无龙虎榜" in msg or "无大宗交易" in msg):
        return {"status": "empty", "message": msg}
    return {"status": "failed", "error": msg}


def _compact_billboard_item(it):
    return {
        "code": it["code"],
        "name": it["name"],
        "market_label": it["market_label"],
        "amount": it["amount"],
        "net_buy": it["net_buy"],
        "net_buy_ratio": it["net_buy_ratio"],
        "volume": it["volume"],
        "record_count": it["record_count"],
        "reasons": [r["name"] for r in it["reasons"]],
    }


def service_overview(date=None, top=10):
    date = normalize_date(date)
    try:
        top = int(top)
    except (TypeError, ValueError):
        raise StockStarError("top 必须为正整数。")
    if top < 1 or top > 30:
        raise StockStarError("top 取值范围为 1-30。")

    tasks = {
        "billboard": lambda: billboard.service_list(market="all", date=date),
        "blocktrade": lambda: blocktrade.service_summary(date=date),
        "financing": lambda: financing.service_summary(market="all", period="1d"),
    }
    results = gather(tasks, max_workers=3)

    modules = {}
    status, value = results["billboard"]
    if status == "ok":
        items = value["items"]
        by_net = sorted(items, key=lambda x: x["net_buy"] if x["net_buy"] is not None else float("-inf"), reverse=True)
        sells = sorted([x for x in by_net if (x["net_buy"] or 0) < 0], key=lambda x: x["net_buy"])
        modules["billboard"] = {
            "status": "ok",
            "data_date": value["date"],
            "summary": value["summary"],
            "market_summaries": {m: value["markets"][m]["summary"] for m in value["markets"]},
            "top_net_buy": [_compact_billboard_item(x) for x in by_net[:top]],
            "top_net_sell": [_compact_billboard_item(x) for x in sells[:5]],
            "note": "summary 为三市场合并计算值；各市场页面发布的摘要见 market_summaries。",
        }
    else:
        modules["billboard"] = _module_error(value)

    status, value = results["blocktrade"]
    if status == "ok":
        modules["blocktrade"] = {
            "status": "ok",
            "data_date": value["date"],
            "summary": {
                "total_count": value["total_count"],
                "total_amount": value["total_amount"],
                "total_volume": value["total_volume"],
                "premium": value["premium"],
                "flat": value["flat"],
                "discount": value["discount"],
                "unknown": value.get("unknown"),
                "institution": value["institution"],
            },
            "top_by_amount": value["top_by_amount"],
            "note": "summary 为本地计算值（页面不提供汇总）。",
        }
    else:
        modules["blocktrade"] = _module_error(value)

    status, value = results["financing"]
    if status == "ok":
        markets = []
        for row in value["rows"]:
            markets.append({
                "market": row.get("market"),
                "financing_balance": row.get("financing_balance"),
                "financing_balance_ratio": row.get("financing_balance_ratio"),
                "financing_net_buy": row.get("financing_net_buy"),
                "financing_buy": row.get("financing_buy"),
                "financing_repay": row.get("financing_repay"),
                "securities_lending_balance": row.get("securities_lending_balance"),
                "margin_total_balance": row.get("margin_total_balance"),
            })
        modules["financing"] = {
            "status": "ok",
            "data_date": value["date"],
            "kpi": value["kpi"],
            "markets": markets,
            "note": "融资融券数据为盘后披露，页面不支持按历史日期查询；指定历史日期时该模块仍返回最新交易日数据。",
        }
    else:
        modules["financing"] = _module_error(value)

    missing = [k for k, v in modules.items() if v["status"] == "failed"]
    empty = [k for k, v in modules.items() if v["status"] == "empty"]
    if len(missing) + len(empty) == len(modules):
        detail = "；".join(f"{k}：{v.get('error') or v.get('message')}" for k, v in modules.items())
        raise StockStarError(f"资金面日报获取失败（{detail}）")

    data_dates = [v["data_date"] for v in modules.values() if v.get("data_date")]
    resolved_date = date or (data_dates[0] if data_dates else None)
    notes = [
        "各模块独立抓取并分别标注 data_date；某个模块失败或无数据时其余模块照常返回。",
        "overview 只做事实汇总与并列展示，不做评分、不给结论。",
        DISCLAIMER,
    ]
    if date:
        notes.append("指定历史日期时，融资融券页面无法按日查询，其 data_date 可能为最新交易日而非所选日期。")
    return {
        "status": "ok",
        "view": "overview",
        "data_source": _DATA_SOURCE,
        "date": resolved_date,
        "modules": modules,
        "missing": missing,
        "empty": empty,
        "notes": notes,
    }


def service_stock(code_or_name, with_seats=False, limit=5):
    stock = resolve_stock(code_or_name)
    code = stock["code"]
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        raise StockStarError("limit 必须为正整数。")
    if limit < 1:
        raise StockStarError("limit 必须为正整数。")

    tasks = {
        "billboard": lambda: billboard.service_history(code, with_seats=with_seats, limit=limit),
        "blocktrade": lambda: blocktrade.service_stock(code, page=1, limit=limit),
        "financing": lambda: financing.service_stock(code, period="1d"),
    }
    results = gather(tasks, max_workers=3)

    modules = {}
    names = []
    status, value = results["billboard"]
    if status == "ok":
        names.append(value["stock"].get("name") or "")
        modules["billboard"] = {
            "status": "ok",
            "total": value["total"],
            "count": value["count"],
            "items": value["items"],
            "note": "个股龙虎榜历史按页面顺序（最新在前）；with_seats=true 时附带买卖前五席位。",
        }
    else:
        modules["billboard"] = _module_error(value)

    status, value = results["blocktrade"]
    if status == "ok":
        names.append(value["stock"].get("name") or "")
        modules["blocktrade"] = {
            "status": "ok",
            "total": value["total"],
            "count": value["count"],
            "items": value["items"],
            "note": "个股大宗交易页不提供收盘价与折溢率；如需折溢率请用 blocktrade list/summary 按交易日查询。",
        }
    else:
        modules["blocktrade"] = _module_error(value)

    status, value = results["financing"]
    if status == "ok":
        names.append(value["stock"].get("name") or "")
        items = value["items"]
        modules["financing"] = {
            "status": "ok",
            "data_date": value["date"],
            "kpi": value["kpi"],
            "summary": value["summary"],
            "latest": items[0] if items else None,
            "recent": items[:limit],
            "note": "summary 为最近 20 个交易日融资余额变化与融资净买入合计（计算值）。",
        }
    else:
        modules["financing"] = _module_error(value)

    missing = [k for k, v in modules.items() if v["status"] == "failed"]
    empty = [k for k, v in modules.items() if v["status"] == "empty"]
    if len(missing) + len(empty) == len(modules):
        detail = "；".join(f"{k}：{v.get('error') or v.get('message')}" for k, v in modules.items())
        raise StockStarError(
            f"未找到 {code} 的资金面记录（龙虎榜/大宗交易/融资融券均无数据或获取失败）：{detail}"
        )

    name = next((n for n in names if n), "") or stock.get("name", "")
    notes = [
        "各模块独立抓取并分别标注状态；无记录的模块标记为 empty，抓取失败标记为 failed 并列入 missing。",
        "stock 视图只做事实汇总与并列展示，不做评分、不给结论。",
        DISCLAIMER,
    ]
    return {
        "status": "ok",
        "view": "stock",
        "data_source": _DATA_SOURCE,
        "stock": {"code": code, "name": name},
        "modules": modules,
        "missing": missing,
        "empty": empty,
        "notes": notes,
    }


def service_search(keyword, limit=10):
    return billboard.service_search(keyword, limit=limit)
