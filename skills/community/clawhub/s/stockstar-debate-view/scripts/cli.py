#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CLI 入口模块：命令解析 + 命令处理函数 + main 入口。

命令概览：
    debate <stock_code>                    查看观点对照结论（默认 summary）
    debate <stock_code> --section factor   查看指定板块
    debate <stock_code> --section updates  查看更新记录
    debate <stock_code> --section all      查看全部板块
    search <keyword>                       模糊搜索股票

设计原则：多空页整页约 5 万字，默认只返回 summary，其余板块按需取，
避免一次调用占满上下文。
"""

import argparse

from config import BASE_URL, SECTION_MAP, SECTION_NAMES
from utils import FetchError, normalize_stock_id, output_json, output_error, output_text
from api import fetch_debate_page, search_stock
from parser import parse_debate_page


def cmd_debate(args):
    """
    查看观点对照（多空）命令。

    参数：
        args: argparse 命名空间，包含 stock_code, section, json
    """
    code = args.stock_code
    section = SECTION_MAP.get(args.section)
    if not section:
        output_error(f"无效的板块：{args.section}")
        return

    try:
        html = fetch_debate_page(code)
    except FetchError:
        output_error(
            f"无法获取股票 {code} 的观点对照数据。",
            error_type="fetch_failed",
            hint="请先用 search 确认股票代码；若代码无误，可能是页面不存在或接口暂时异常，请稍后重试。",
        )
        return

    data = parse_debate_page(html, section)

    if data["empty"]:
        if args.json:
            output_json({
                "stock_name": data.get("stock_name", ""),
                "stock_code": data.get("stock_code", code),
                "section": section,
                "data": None,
                "empty": True,
                "hint": data["hint"],
            })
        else:
            name = data.get("stock_name") or code
            output_text(f"📊 {name} ({data.get('stock_code') or code}) — 暂无观点对照数据\n")
            output_text(data["hint"])
        return

    # 合规：除 all/disclaimer 外，单独解析免责声明并附在输出中
    disclaimer = ""
    if section in ("all", "disclaimer"):
        disclaimer = (data["sections"].get("disclaimer") or {}).get("text", "")
    else:
        extra = parse_debate_page(html, "disclaimer")
        disclaimer = (extra["sections"].get("disclaimer") or {}).get("text", "")

    payload = {
        "stock_name": data.get("stock_name", ""),
        "stock_code": data.get("stock_code", code),
        "company_full_name": data.get("company_full_name", ""),
        "listing_meta": data.get("listing_meta", ""),
        "section": section,
        "data": data["sections"].get(section) if section != "all" else data["sections"],
        "disclaimer": disclaimer,
        "warnings": data.get("warnings", []),
        "source_url": f"{BASE_URL}/dkbl/{normalize_stock_id(code)}",
    }

    # summary 额外附带天平票数 + 最近更新时间，便于一眼看出多空分布与内容新鲜度
    if section == "summary":
        vote = (parse_debate_page(html, "vote")["sections"].get("vote") or {})
        updates = (parse_debate_page(html, "updates")["sections"].get("updates") or {})
        update_items = updates.get("items") or []
        payload["data"] = {**(payload["data"] or {}), "vote": vote}
        payload["last_updated"] = update_items[0]["date"] if update_items else ""
        payload["update_count"] = updates.get("total", len(update_items))

    if args.json:
        output_json(payload)
        return

    # 文本模式：summary 精细排版，其他板块给出结构化预览
    if section == "summary":
        d = payload["data"] or {}
        lines = [
            f"📊 {payload['stock_name']} ({payload['stock_code']}) — 观点对照",
            "",
            f"方向：{d.get('direction', '')} ｜ 置信度：{d.get('credibility', '')}",
        ]
        vote = (d.get("vote") or {})
        if vote:
            lines.append(
                f"天平：偏多 {vote.get('bull')} / 中性 {vote.get('neutral')} / 偏空 {vote.get('bear')}"
            )
        if payload.get("last_updated"):
            lines.append(f"更新：{payload['last_updated']}（共 {payload.get('update_count', 0)} 条）")
        if d.get("conclusion"):
            lines.append("")
            lines.append(d["conclusion"])
        if payload["warnings"]:
            lines.append("")
            lines.append("提示：" + "；".join(payload["warnings"]))
        if disclaimer:
            lines.append("")
            lines.append(f"免责声明：{disclaimer}")
        output_text("\n".join(lines))
    else:
        lines = [f"📊 {payload['stock_name']} ({payload['stock_code']}) — {SECTION_NAMES.get(section, section)}"]
        if section == "all":
            lines.append("已返回全部板块，请使用 --json 获取结构化内容。")
        elif section == "updates":
            upd = payload["data"] or {}
            items = upd.get("items") or []
            lines.append(f"共 {upd.get('total', len(items))} 条")
            for it in items[:5]:
                text = it.get("summary", "")
                if len(text) > 60:
                    text = text[:60] + "…"
                lines.append(f"- {it.get('date', '')}：{text}")
        else:
            d = payload["data"] or {}
            keys = list(d.keys())[:6] if isinstance(d, dict) else []
            lines.append(f"字段：{', '.join(keys) if keys else '无'}")
            lines.append("提示：加 --json 获取该板块完整结构化数据。")
        if payload["warnings"]:
            lines.append("")
            lines.append("提示：" + "；".join(payload["warnings"]))
        if disclaimer:
            lines.append("")
            lines.append(f"免责声明：{disclaimer}")
        output_text("\n".join(lines))


def cmd_search(args):
    """
    模糊搜索股票命令。

    参数：
        args: argparse 命名空间，包含 keyword, json
    """
    keyword = args.keyword.strip()
    candidates = search_stock(keyword)

    if not candidates:
        output_json({
            "keyword": keyword,
            "candidates": [],
            "hint": f"未找到 \"{keyword}\"。建议：① 使用完整名称如\"贵州茅台\" ② 使用股票代码如\"600519\""
        })
        return

    if args.json:
        output_json({"keyword": keyword, "candidates": candidates[:15]})
    else:
        lines = [f'🔍 搜索 "{keyword}" 的结果：']
        for i, c in enumerate(candidates[:10], 1):
            lines.append(f"  {i}. {c.get('name', '')} ({c.get('code', '')})")
        if len(candidates) > 10:
            lines.append(f"  ... 及 {len(candidates) - 10} 条更多结果")
        lines.append("可使用股票代码继续查询。")
        output_text("\n".join(lines))


def main():
    """
    CLI 主入口：构建参数解析器、解析参数、路由到对应命令处理函数。
    """
    sections = "/".join(SECTION_MAP.keys())
    parser = argparse.ArgumentParser(
        description="证券之星多空观点对照工具（仅展示第三方观点，不构成投资建议）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""
使用示例:
  python cli.py debate 600000                        # 结论与方向（默认）
  python cli.py debate 600000 --section versus --json # 多空对战
  python cli.py debate 600000 --section factor --json # 13 因子对照
  python cli.py debate 600000 --section updates --json # 更新记录
  python cli.py debate 600000 --section all --json    # 全部板块
  python cli.py search 浦发                           # 搜索股票

可用板块（--section）: {sections}
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    p_debate = subparsers.add_parser("debate", help="查看观点对照（默认 summary）")
    p_debate.add_argument("stock_code", help="股票代码（如 600000、000001）")
    p_debate.add_argument(
        "--section", default="summary",
        help="板块：summary/product/fact/versus/inquiry/vote/contrast/factor/performance/risk/scene/verify/updates/disclaimer/all",
    )
    p_debate.add_argument("--json", action="store_true", help="以 JSON 格式输出")

    p_search = subparsers.add_parser("search", help="模糊搜索股票")
    p_search.add_argument("keyword", help="股票名称或代码关键词")
    p_search.add_argument("--json", action="store_true", help="以 JSON 格式输出")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    commands = {
        "debate": cmd_debate,
        "search": cmd_search,
    }

    commands[args.command](args)


if __name__ == "__main__":
    main()
