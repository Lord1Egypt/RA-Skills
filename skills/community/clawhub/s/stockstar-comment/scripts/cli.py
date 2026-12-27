#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""证券之星千股千评 Skill — CLI 入口。

命令：
  query <代码或名称>        个股千股千评（好投资评级 / 好价格评级 / 评语 / 六维评分）
  eval  <代码或名称>        AI 估值分析（按小节结构化）
  list  [--page N] [--market all|a|hk] [--limit N]
  search <关键词>           按名称/拼音/代码搜索股票

所有命令均支持 --json 输出 JSON（供 AI 解析）；不加 --json 时输出可读文本。
"""

import argparse
import json
import sys

import api
import parser
from config import AI_DISCLAIMER_NOTE, DATA_NOTE, MARKET_LABELS
from utils import (
    AmbiguousStockError,
    StockStarError,
    resolve_stock,
    search_stock,
)


def cmd_query(args):
    stock = resolve_stock(args.stock)
    data = parser.parse_stock(api.fetch_stock(stock["code"]))
    if not data:
        raise StockStarError(
            f"未找到股票 {stock['code']} 的千股千评数据，请检查代码是否正确"
            "（支持 A 股 6 位代码、港股 5 位代码，或股票名称）。"
        )
    if stock.get("name") and not data.get("name"):
        data["name"] = stock["name"]
    return {
        "status": "ok",
        "data_source": "证券之星千股千评",
        "code": data["code"],
        "name": data["name"],
        "market": data["market"],
        "market_label": MARKET_LABELS.get(data["market"], data["market"]),
        "good_investment_rating": data["good_investment_rating"],
        "good_price_rating": data["good_price_rating"],
        "comment": data["comment"],
        "dimensions": data["dimensions"],
        "links": data["links"],
        "note": DATA_NOTE,
    }


def cmd_eval(args):
    stock = resolve_stock(args.stock)
    data = parser.parse_eval(api.fetch_eval(stock["code"]))
    if not data:
        raise StockStarError(f"股票 {stock['code']} 暂无 AI 估值分析（页面未提供该内容）。")
    return {
        "status": "ok",
        "data_source": "证券之星千股千评·估值分析（AI 生成）",
        "code": data["code"],
        "name": data["name"],
        "title": data["title"],
        "snapshot": data["snapshot"],
        "sections": data["sections"],
        "disclaimer": data["disclaimer"],
        "note": AI_DISCLAIMER_NOTE,
    }


def cmd_list(args):
    if args.page < 1:
        raise StockStarError("页码必须大于等于 1。")
    data = parser.parse_list(api.fetch_list(args.page))
    if not data["items"]:
        raise StockStarError(f"第 {args.page} 页无千股千评数据，可能页码超出范围。")
    items = data["items"]
    if args.market != "all":
        items = [it for it in items if it["market"] == args.market]
    if args.limit is not None:
        items = items[:max(0, args.limit)]
    return {
        "status": "ok",
        "data_source": "证券之星千股千评",
        "page": data["page"] or args.page,
        "pages": data["pages"],
        "total": data["total"],
        "market": args.market,
        "count": len(items),
        "items": items,
        "note": DATA_NOTE,
    }


def cmd_search(args):
    candidates = search_stock(args.keyword, limit=args.limit)
    return {
        "status": "ok",
        "query": args.keyword,
        "count": len(candidates),
        "candidates": candidates,
    }


def render_text(result, command):
    status = result.get("status")
    if status == "failed":
        return f"❌ {result.get('error', '查询失败')}"
    if status == "ambiguous":
        lines = [f"⚠️ {result.get('message', '')}"]
        for c in result.get("candidates", []):
            lines.append(f"  - {c['name']}（{c['code']}，{c.get('market_label', '')}）")
        return "\n".join(lines)

    if command == "query":
        inv = result["good_investment_rating"]
        price = result["good_price_rating"]
        lines = [
            f"📊 {result['name']}（{result['code']}）千股千评",
            f"好投资评级：{inv['stars']}（{inv['score']}）",
            f"好价格评级：{price['stars']}（{price['score']}）",
            f"评语：{result['comment']}",
        ]
        if result.get("dimensions"):
            dims = "｜".join(f"{k} {v}" for k, v in result["dimensions"].items())
            lines.append(f"六维评分：{dims}")
        lines.append(f"> {result.get('note', '')}")
        return "\n".join(lines)

    if command == "eval":
        lines = [f"📄 {result['title']}（AI 生成）"]
        for sec in result.get("sections", []):
            if sec.get("heading"):
                lines.append("")
                lines.append(f"{'#' * max(2, sec.get('level', 2))} {sec['heading']}")
            for p in sec.get("paragraphs", []):
                lines.append(p)
            for b in sec.get("bullets", []):
                lines.append(f"- {b}")
        if result.get("disclaimer"):
            lines.append("")
            lines.append(f"⚠️ {result['disclaimer']}")
        return "\n".join(lines)

    if command == "list":
        lines = [
            f"📋 千股千评 第 {result.get('page')}/{result.get('pages')} 页"
            f"（共 {result.get('total')} 条，当前展示 {result.get('count')} 条）"
        ]
        for it in result.get("items", []):
            inv = it["good_investment_rating"]
            price = it["good_price_rating"]
            lines.append(
                f"{it['code']} {it['name']} [{MARKET_LABELS.get(it['market'], it['market'])}] "
                f"好投资 {inv['stars']}({inv['score']})  好价格 {price['stars']}({price['score']})"
            )
            lines.append(f"  {it['comment']}")
        lines.append(f"> {result.get('note', '')}")
        return "\n".join(lines)

    if command == "search":
        lines = [f"🔍 “{result['query']}” 匹配到 {result['count']} 只股票"]
        for c in result.get("candidates", []):
            lines.append(f"  - {c['name']}（{c['code']}，{c.get('market_label', '')}）")
        return "\n".join(lines)
    return json.dumps(result, ensure_ascii=False)


def build_parser():
    parser_ = argparse.ArgumentParser(
        prog="stockstar-comment",
        description="证券之星千股千评：个股双评级、六维评分、AI 估值分析",
    )
    sub = parser_.add_subparsers(dest="command")

    p_query = sub.add_parser("query", help="查询个股千股千评（评级/评语/六维评分）")
    p_query.add_argument("stock", help="股票代码（A 股 6 位、港股 5 位）或名称")

    p_eval = sub.add_parser("eval", help="查询个股 AI 估值分析")
    p_eval.add_argument("stock", help="股票代码或名称")

    p_list = sub.add_parser("list", help="浏览千股千评列表（30 条/页）")
    p_list.add_argument("--page", type=int, default=1, help="页码，从 1 开始")
    p_list.add_argument("--market", choices=["all", "a", "hk"], default="all", help="市场筛选")
    p_list.add_argument("--limit", type=int, default=None, help="最多返回条数")

    p_search = sub.add_parser("search", help="按名称/拼音/代码搜索股票")
    p_search.add_argument("keyword", help="关键词")
    p_search.add_argument("--limit", type=int, default=10, help="最多返回条数")
    return parser_


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv
    argv = [a for a in argv if a != "--json"]

    parser_ = build_parser()
    args = parser_.parse_args(argv)
    if not args.command:
        parser_.print_help()
        return 0

    handlers = {
        "query": cmd_query,
        "eval": cmd_eval,
        "list": cmd_list,
        "search": cmd_search,
    }
    try:
        result = handlers[args.command](args)
    except AmbiguousStockError as exc:
        result = {"status": "ambiguous", "message": str(exc), "candidates": exc.candidates}
    except StockStarError as exc:
        result = {"status": "failed", "error": str(exc)}

    if as_json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print(render_text(result, args.command))
    return 1 if result.get("status") == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())
