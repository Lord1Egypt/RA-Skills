#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""证券之星资金筹码 Skill — CLI 入口。

模块命令：
  billboard list|detail|reasons|history     龙虎榜
  blocktrade list|summary|stock             大宗交易
  financing summary|detail|stock|trend      融资融券
联合视图：
  overview [--date] [--top N]               市场级资金面日报
  stock <代码或名称> [--with-seats] [--limit N]  个股资金面档案
  search <关键词>

所有命令均支持 --json 输出 JSON（供 AI 解析）；不加 --json 时输出可读文本。
"""

import argparse
import json
import sys

import billboard
import blocktrade
import financing
import overview
from config import (
    BILLBOARD_MARKET_ORDER,
    FINANCING_MARKETS,
    FINANCING_PERIODS,
)
from utils import AmbiguousStockError, StockStarError


# ---------------------------------------------------------------------------
# 命令处理
# ---------------------------------------------------------------------------

def handle(args):
    group, action = args.group, getattr(args, "action", None)
    if group == "billboard":
        if action == "list":
            return billboard.service_list(market=args.market, date=args.date, reason=args.reason,
                                          net=args.net, keyword=args.keyword, sort=args.sort, limit=args.limit)
        if action == "detail":
            return billboard.service_detail(args.stock, market=args.market, date=args.date, reason=args.reason)
        if action == "reasons":
            return billboard.service_reasons(market=args.market, date=args.date)
        if action == "history":
            return billboard.service_history(args.stock, with_seats=args.with_seats, limit=args.limit, page=args.page)
    elif group == "blocktrade":
        if action == "list":
            return blocktrade.service_list(date=args.date, page=args.page, type_=args.type,
                                           institution=args.institution, keyword=args.keyword,
                                           sort=args.sort, limit=args.limit)
        if action == "summary":
            return blocktrade.service_summary(date=args.date)
        if action == "stock":
            return blocktrade.service_stock(args.stock, page=args.page, limit=args.limit)
    elif group == "financing":
        if action == "summary":
            return financing.service_summary(market=args.market, period=args.period)
        if action == "detail":
            return financing.service_detail(market=args.market, period=args.period, sort=args.sort, limit=args.limit)
        if action == "stock":
            return financing.service_stock(args.stock, period=args.period)
        if action == "trend":
            return financing.service_trend(market=args.market, days=args.days)
    elif group == "overview":
        return overview.service_overview(date=args.date, top=args.top)
    elif group == "stock":
        return overview.service_stock(args.stock, with_seats=args.with_seats, limit=args.limit)
    elif group == "search":
        return overview.service_search(args.keyword, limit=args.limit)
    raise StockStarError("未知命令，请使用 --help 查看用法。")


# ---------------------------------------------------------------------------
# 文本渲染（仅非 --json 时使用）
# ---------------------------------------------------------------------------

def _wan(v):
    return "--" if v is None else f"{v:,.2f}"


def _signed_wan(v):
    if v is None:
        return "--"
    return ("+" if v > 0 else "") + f"{v:,.2f}"


def _money(v):
    if v is None:
        return "--"
    a = abs(v)
    if a >= 1e8:
        return f"{v / 1e8:.2f}亿"
    if a >= 1e4:
        return f"{v / 1e4:.2f}万"
    return f"{v:.2f}"


def _pct(v):
    return "--" if v is None else f"{v:.2f}%"


def _render_billboard_list(r):
    lines = [f"📈 龙虎榜 {r['date']}（市场：{r['market']}）"]
    s = r["summary"]
    lines.append(
        f"摘要：上榜股票 {s.get('stock_count')} 只｜上榜记录 {s.get('record_count')} 条｜"
        f"成交金额 {_wan(s.get('total_amount'))} 万元｜净买入 {_signed_wan(s.get('total_net_buy'))} 万元｜"
        f"净买入记录 {s.get('net_buy_records')} 条 / 净卖出记录 {s.get('net_sell_records')} 条"
        f"（{'页面发布值' if s.get('source') == 'published' else '本地计算值'}）"
    )
    lines.append(f"筛选后展示 {r['count']} / {r['total_before_filter']} 只：")
    for i, it in enumerate(r["items"], 1):
        reasons = "；".join(x["name"] for x in it["reasons"])
        lines.append(
            f"{i}. {it['code']} {it['name']} [{it['market_label']}] 净买入 {_signed_wan(it['net_buy'])} 万元"
            f"（{_pct(it['net_buy_ratio'])}）成交 {_wan(it['amount'])} 万元 成交量 {_wan(it['volume'])} 万股"
            f"｜{reasons}"
        )
    for n in r.get("notes", []):
        lines.append(f"> {n}")
    return "\n".join(lines)


def _render_seats(seats, side, label):
    rows = seats.get(side) or []
    if not rows:
        return [f"  {label}：暂无"]
    out = [f"  {label}："]
    for s in rows:
        out.append(f"    {s['rank']}. {s['org_name']}  {_wan(s['amount'])} 万元（{_pct(s['ratio'])}）")
    return out


def _render_billboard_detail(r):
    st = r["stock"]
    lines = [
        f"🔍 {st['name']}（{st['code']}）龙虎榜 · {r['date']} · {r['market_label']}",
        f"成交金额 {_wan(st['amount'])} 万元｜净买入 {_signed_wan(st['net_buy'])} 万元（{_pct(st['net_buy_ratio'])}）"
        f"｜成交量 {_wan(st['volume'])} 万股｜上榜记录 {st['record_count']} 条",
    ]
    for i, reason in enumerate(r["reasons"], 1):
        lines.append(f"【原因 {i}】{reason['name']}（tid={reason['tid']}）")
        if reason.get("status") == "ok":
            lines += _render_seats(reason["seats"], "buy", "买入前五")
            lines += _render_seats(reason["seats"], "sell", "卖出前五")
        else:
            lines.append(f"  席位明细获取失败：{reason.get('error', '')}")
    for n in r.get("notes", []):
        lines.append(f"> {n}")
    return "\n".join(lines)


def _render_billboard_reasons(r):
    lines = [f"📋 龙虎榜上榜原因 {r['date']}（市场：{r['market']}，共 {r['count']} 类）"]
    for x in r["reasons"]:
        lines.append(f"  id={x['id']}  {x['name']}（{x['count']} 只；市场：{'、'.join(x['markets'])}）")
    return "\n".join(lines)


def _render_billboard_history(r):
    lines = [f"📜 {r['stock']['name']}（{r['stock']['code']}）龙虎榜历史（共 {r['total']} 条，展示 {r['count']} 条）"]
    for it in r["items"]:
        line = f"  {it['date']}  {it['reason']}  tid={it['tid']}"
        if it.get("seat_status") == "ok":
            b = "、".join(f"{s['org_name']} {_wan(s['amount'])}万" for s in it["seats"]["buy"][:2])
            line += f"｜买入前二：{b}"
        lines.append(line)
    for n in r.get("notes", []):
        lines.append(f"> {n}")
    return "\n".join(lines)


def _render_bt_item(i, idx):
    return (
        f"{idx}. {i['code']} {i['name']} 成交价 {i['price']}（收盘 {i['close']}，折溢率 {_pct(i['premium'])}）"
        f"成交量 {_wan(i['volume'])} 万股 成交额 {_wan(i['amount'])} 万元｜买方 {i['buyer']}｜卖方 {i['seller']}"
    )


def _render_blocktrade_list(r):
    scope = "当日全量" if r["scope"] == "date" else f"第 {r['page']} 页"
    lines = [f"📦 大宗交易 {r['date']}（{scope}，共 {r['total']} 条，展示 {r['count']} 条）"]
    for idx, it in enumerate(r["items"], 1):
        lines.append(_render_bt_item(it, idx))
    for n in r.get("notes", []):
        lines.append(f"> {n}")
    return "\n".join(lines)


def _render_blocktrade_summary(r):
    lines = [
        f"📦 大宗交易日报 {r['date']}（本地计算值）",
        f"成交 {r['total_count']} 笔｜总成交额 {_wan(r['total_amount'])} 万元｜总成交量 {_wan(r['total_volume'])} 万股｜笔均 {_wan(r['avg_amount'])} 万元",
        f"溢价 {r['premium']['count']} 笔（{_wan(r['premium']['amount'])} 万元）｜平价 {r['flat']['count']} 笔｜折价 {r['discount']['count']} 笔（{_wan(r['discount']['amount'])} 万元）",
        f"机构专用：买入 {r['institution']['buy_count']} 笔（{_wan(r['institution']['buy_amount'])} 万元）｜卖出 {r['institution']['sell_count']} 笔（{_wan(r['institution']['sell_amount'])} 万元）｜买卖均为机构 {r['institution']['both_count']} 笔",
    ]
    lines.append("成交额 Top5：")
    for idx, it in enumerate(r["top_by_amount"], 1):
        lines.append(_render_bt_item(it, idx))
    for n in r.get("notes", []):
        lines.append(f"> {n}")
    return "\n".join(lines)


def _render_blocktrade_stock(r):
    lines = [f"📦 {r['stock']['name']}（{r['stock']['code']}）大宗交易历史（共 {r['total']} 条，展示 {r['count']} 条）"]
    for idx, it in enumerate(r["items"], 1):
        lines.append(
            f"{idx}. {it['date']} 成交价 {it['price']} 成交量 {_wan(it['volume'])} 万股 成交额 {_wan(it['amount'])} 万元"
            f"｜买方 {it['buyer']}｜卖方 {it['seller']}"
        )
    for n in r.get("notes", []):
        lines.append(f"> {n}")
    return "\n".join(lines)


def _render_financing_kpi(kpi):
    if not kpi:
        return []
    return ["KPI：" + "｜".join(f"{k} {v.get('display', _money(v.get('value')))}" for k, v in kpi.items())]


def _render_financing_summary(r):
    lines = [f"💹 融资融券 {r['title']}（数据日期 {r['date']}，周期 {r['period_label']}）"]
    lines += _render_financing_kpi(r["kpi"])
    for row in r["rows"]:
        if r["table_kind"] == "market":
            lines.append(
                f"{row['market']}：融资余额 {_money(row['financing_balance'])}（占流通市值 {_pct(row['financing_balance_ratio'])}）"
                f"｜融资买入 {_money(row['financing_buy'])}｜偿还 {_money(row['financing_repay'])}｜净买入 {_money(row['financing_net_buy'])}"
                f"｜融券余额 {_money(row['securities_lending_balance'])}｜融券余量 {_money(row['securities_lending_volume'])}股"
                f"｜两融余额 {_money(row['margin_total_balance'])}"
            )
        else:
            lines.append(
                f"{row['trade_date']}：融资余额 {_money(row['financing_balance'])}（{_pct(row['financing_balance_ratio'])}）"
                f"｜融资买入 {_money(row['financing_buy'])}｜偿还 {_money(row['financing_repay'])}｜净买入 {_money(row['financing_net_buy'])}"
                f"｜融券余额 {_money(row['securities_lending_balance'])}｜融券余量 {_money(row['securities_lending_volume'])}股"
                f"｜融券净卖出 {_money(row['securities_lending_net_sell'])}股"
            )
    for n in r.get("notes", []):
        lines.append(f"> {n}")
    return "\n".join(lines)


def _render_financing_detail(r):
    lines = [f"💹 融资融券明细 {r['date']}（市场：{r['market_label']}，周期 {r['period_label']}，排序：{r['sort_label']}，展示 {r['count']} 条）"]
    lines += _render_financing_kpi(r["kpi"])
    for idx, it in enumerate(r["items"], 1):
        lines.append(
            f"{idx}. {it['code']} {it['name']}：融资余额 {_money(it['financing_balance'])}（{_pct(it['financing_balance_ratio'])}）"
            f"｜融资净买入 {_money(it['financing_net_buy'])}｜融券余额 {_money(it['securities_lending_balance'])}"
        )
    for n in r.get("notes", []):
        lines.append(f"> {n}")
    return "\n".join(lines)


def _render_financing_stock(r):
    lines = [f"💹 {r['stock']['name']}（{r['stock']['code']}）融资融券历史（周期 {r['period_label']}，数据日期 {r['date']}，{r['data_range']}）"]
    lines += _render_financing_kpi(r["kpi"])
    sm = r["summary"]
    if sm.get("trading_days"):
        lines.append(
            f"区间：{sm.get('oldest_date')} → {sm.get('latest_date')}，融资余额变化 {_money(sm.get('financing_balance_change'))}，"
            f"融资净买入合计 {_money(sm.get('financing_net_buy_sum'))}"
        )
    for it in r["items"]:
        lines.append(
            f"{it['trade_date']}：融资余额 {_money(it['financing_balance'])}（{_pct(it['financing_balance_ratio'])}）"
            f"｜融资净买入 {_money(it['financing_net_buy'])}｜融券余额 {_money(it['securities_lending_balance'])}"
            f"｜两融余额 {_money(it['margin_total_balance'])}"
        )
    for n in r.get("notes", []):
        lines.append(f"> {n}")
    return "\n".join(lines)


def _render_financing_trend(r):
    ch, st = r["change"], r["stats"]
    lines = [
        f"📈 {r['market_label']}融资余额趋势（{r['start_date']} → {r['end_date']}，{r['days']} 个交易日）",
        f"最新（{r['latest']['date']}）：融资余额 {_money(r['latest']['financing_balance'])} 元｜融券余量 {_money(r['latest']['securities_lending_volume'])} 股",
        f"区间变化：融资余额 {_money(ch['financing_balance'])} 元（{_pct(ch['financing_balance_pct'])}）｜融券余量 {_money(ch['securities_lending_volume'])} 股（{_pct(ch['securities_lending_volume_pct'])}）",
        f"区间最高：{_money(st['financing_balance_max']['value'])} 元（{st['financing_balance_max']['date']}）｜最低：{_money(st['financing_balance_min']['value'])} 元（{st['financing_balance_min']['date']}）",
    ]
    for n in r.get("notes", []):
        lines.append(f"> {n}")
    return "\n".join(lines)


def _render_module(name, m):
    title = {"billboard": "龙虎榜", "blocktrade": "大宗交易", "financing": "融资融券"}.get(name, name)
    if m.get("status") == "failed":
        return [f"【{title}】获取失败：{m.get('error', '')}"]
    if m.get("status") == "empty":
        return [f"【{title}】无数据：{m.get('message', '')}"]
    dd = m.get("data_date")
    return [f"【{title}】数据日期 {dd}" if dd and dd != "-" else f"【{title}】"]


def _render_overview(r):
    lines = [f"🧭 资金面日报 {r['date']}"]
    bb = r["modules"]["billboard"]
    lines += _render_module("billboard", bb)
    if bb["status"] == "ok":
        s = bb["summary"]
        lines.append(
            f"  上榜 {s['stock_count']} 只 / {s['record_count']} 条，合计成交 {_wan(s['total_amount'])} 万元，"
            f"合计净买入 {_signed_wan(s['total_net_buy'])} 万元"
        )
        for it in bb["top_net_buy"]:
            lines.append(f"  净买入 {it['name']}({it['code']}) {_signed_wan(it['net_buy'])} 万元｜{'；'.join(it['reasons'])}")
    bt = r["modules"]["blocktrade"]
    lines += _render_module("blocktrade", bt)
    if bt["status"] == "ok":
        s = bt["summary"]
        extra = f" / 折溢率缺失 {s['unknown']['count']} 笔" if (s.get("unknown") or {}).get("count") else ""
        lines.append(
            f"  成交 {s['total_count']} 笔，总成交额 {_wan(s['total_amount'])} 万元；溢价 {s['premium']['count']} 笔 / 平价 {s['flat']['count']} 笔 / 折价 {s['discount']['count']} 笔{extra}；"
            f"机构专用买入 {s['institution']['buy_count']} 笔、卖出 {s['institution']['sell_count']} 笔"
        )
    fin = r["modules"]["financing"]
    lines += _render_module("financing", fin)
    if fin["status"] == "ok":
        lines.append("  " + "｜".join(f"{k} {v.get('display', _money(v.get('value')))}" for k, v in fin["kpi"].items()))
    if r.get("missing"):
        lines.append("缺失模块：" + "、".join(r["missing"]))
    for n in r.get("notes", []):
        lines.append(f"> {n}")
    return "\n".join(lines)


def _render_stock_view(r):
    lines = [f"🧭 {r['stock']['name']}（{r['stock']['code']}）资金面档案"]
    bb = r["modules"]["billboard"]
    lines += _render_module("billboard", bb)
    if bb["status"] == "ok":
        for it in bb["items"]:
            lines.append(f"  {it['date']} 上榜：{it['reason']}（tid={it['tid']}）")
            if it.get("seat_status") == "ok":
                inst = it.get("institution", {})
                lines.append(
                    f"    席位：买入前五{'含' if inst.get('buy') else '不含'}机构专用，"
                    f"卖出前五{'含' if inst.get('sell') else '不含'}机构专用"
                )
    bt = r["modules"]["blocktrade"]
    lines += _render_module("blocktrade", bt)
    if bt["status"] == "ok":
        for it in bt["items"]:
            lines.append(f"  {it['date']} 大宗成交价 {it['price']}，成交量 {_wan(it['volume'])} 万股，成交额 {_wan(it['amount'])} 万元")
    fin = r["modules"]["financing"]
    lines += _render_module("financing", fin)
    if fin["status"] == "ok":
        lines.append("  " + "｜".join(f"{k} {v.get('display', _money(v.get('value')))}" for k, v in fin["kpi"].items()))
        sm = fin["summary"]
        if sm.get("trading_days"):
            lines.append(
                f"  近 {sm['trading_days']} 个交易日：融资余额变化 {_money(sm.get('financing_balance_change'))}，融资净买入合计 {_money(sm.get('financing_net_buy_sum'))}"
            )
    if r.get("missing") or r.get("empty"):
        lines.append("缺失模块：" + "、".join(r.get("missing", []) + r.get("empty", [])))
    for n in r.get("notes", []):
        lines.append(f"> {n}")
    return "\n".join(lines)


def _render_search(r):
    lines = [f"🔍 “{r['query']}” 匹配到 {r['count']} 只股票"]
    for c in r["candidates"]:
        lines.append(f"  - {c['name']}（{c['code']}，{c.get('market_label', '')}）")
    return "\n".join(lines)


def render_text(result, group, action):
    status = result.get("status")
    if status == "failed":
        return f"❌ {result.get('error', '查询失败')}"
    if status == "ambiguous":
        lines = [f"⚠️ {result.get('message', '')}"]
        for c in result.get("candidates", []):
            lines.append(f"  - {c['name']}（{c['code']}，{c.get('market_label', '')}）")
        return "\n".join(lines)
    if group == "billboard":
        return {
            "list": _render_billboard_list,
            "detail": _render_billboard_detail,
            "reasons": _render_billboard_reasons,
            "history": _render_billboard_history,
        }[action](result)
    if group == "blocktrade":
        return {
            "list": _render_blocktrade_list,
            "summary": _render_blocktrade_summary,
            "stock": _render_blocktrade_stock,
        }[action](result)
    if group == "financing":
        return {
            "summary": _render_financing_summary,
            "detail": _render_financing_detail,
            "stock": _render_financing_stock,
            "trend": _render_financing_trend,
        }[action](result)
    if group == "overview":
        return _render_overview(result)
    if group == "stock":
        return _render_stock_view(result)
    if group == "search":
        return _render_search(result)
    return json.dumps(result, ensure_ascii=False)


# ---------------------------------------------------------------------------
# 参数解析
# ---------------------------------------------------------------------------

def build_parser():
    parser = argparse.ArgumentParser(
        prog="stockstar-capital-chips",
        description="证券之星资金筹码：龙虎榜、大宗交易、融资融券，以及市场级/个股级联合视图",
    )
    sub = parser.add_subparsers(dest="group")

    # ---- 龙虎榜 ----
    bb = sub.add_parser("billboard", help="龙虎榜（榜单 / 席位明细 / 上榜原因 / 个股历史）")
    bb_sub = bb.add_subparsers(dest="action")

    p = bb_sub.add_parser("list", help="榜单查询（默认三市场合并、最新交易日、净买入降序）")
    p.add_argument("--market", choices=["all"] + BILLBOARD_MARKET_ORDER, default="all", help="市场，默认 all")
    p.add_argument("--date", default=None, help="交易日 YYYY-MM-DD，默认最新")
    p.add_argument("--reason", default=None, help="上榜原因 id 或名称关键词")
    p.add_argument("--net", choices=["all", "buy", "sell"], default="all", help="净买卖筛选")
    p.add_argument("--keyword", default=None, help="代码/名称关键词")
    p.add_argument("--sort", choices=["net", "amount", "ratio", "volume"], default="net", help="排序，默认净买入降序")
    p.add_argument("--limit", type=int, default=None, help="最多返回条数")

    p = bb_sub.add_parser("detail", help="个股上榜原因 + 买卖前五席位")
    p.add_argument("stock", help="股票代码或名称")
    p.add_argument("--market", choices=["all"] + BILLBOARD_MARKET_ORDER, default=None, help="市场（默认自动在三个市场查找）")
    p.add_argument("--date", default=None, help="交易日 YYYY-MM-DD，默认最新")
    p.add_argument("--reason", default=None, help="只取某个上榜原因（id 或名称关键词）")

    p = bb_sub.add_parser("reasons", help="当日上榜原因清单（id、名称、只数）")
    p.add_argument("--market", choices=["all"] + BILLBOARD_MARKET_ORDER, default="all", help="市场，默认 all")
    p.add_argument("--date", default=None, help="交易日 YYYY-MM-DD，默认最新")

    p = bb_sub.add_parser("history", help="个股龙虎榜历史（可选席位明细）")
    p.add_argument("stock", help="股票代码或名称")
    p.add_argument("--with-seats", action="store_true", help="同时获取每条记录的买卖前五席位")
    p.add_argument("--limit", type=int, default=20, help="返回最近 N 条，默认 20；0 表示全部")
    p.add_argument("--page", type=int, default=None, help="只取指定页（默认抓取全部页）")

    # ---- 大宗交易 ----
    bt = sub.add_parser("blocktrade", help="大宗交易（逐笔明细 / 当日汇总 / 个股历史）")
    bt_sub = bt.add_subparsers(dest="action")

    p = bt_sub.add_parser("list", help="逐笔明细（默认抓取当日全部页后筛选排序）")
    p.add_argument("--date", default=None, help="交易日 YYYY-MM-DD，默认最新")
    p.add_argument("--page", type=int, default=None, help="只看某一页（30 条/页），筛选只作用于该页")
    p.add_argument("--type", choices=["discount", "premium", "flat"], default=None, help="折价/溢价/平价")
    p.add_argument("--institution", choices=["buy", "sell", "any"], default=None, help="机构专用席位筛选")
    p.add_argument("--keyword", default=None, help="代码/名称关键词")
    p.add_argument("--sort", choices=["premium", "premium_asc", "amount", "volume"], default=None,
                   help="排序：premium 折溢率从高到低；premium_asc 折价最深在前")
    p.add_argument("--limit", type=int, default=None, help="最多返回条数")

    p = bt_sub.add_parser("summary", help="当日汇总（笔数、成交额、折溢价结构、机构专用统计，均为计算值）")
    p.add_argument("--date", default=None, help="交易日 YYYY-MM-DD，默认最新")

    p = bt_sub.add_parser("stock", help="个股大宗交易历史")
    p.add_argument("stock", help="证券代码或名称（支持 ETF/REITs 等基金代码）")
    p.add_argument("--page", type=int, default=None, help="只取指定页（默认抓取全部页）")
    p.add_argument("--limit", type=int, default=None, help="最多返回条数")

    # ---- 融资融券 ----
    fin = sub.add_parser("financing", help="融资融券（总量汇总 / 明细 Top20 / 个股历史 / 余额趋势）")
    fin_sub = fin.add_subparsers(dest="action")

    p = fin_sub.add_parser("summary", help="总量汇总（1 日为四市场行，多日为按日时间序列）")
    p.add_argument("--market", choices=list(FINANCING_MARKETS), default="all", help="市场，默认 all")
    p.add_argument("--period", choices=FINANCING_PERIODS, default="1d", help="周期，默认 1d")

    p = fin_sub.add_parser("detail", help="个股两融明细 Top20")
    p.add_argument("--market", choices=list(FINANCING_MARKETS), default="all", help="市场，默认 all")
    p.add_argument("--period", choices=FINANCING_PERIODS, default="1d", help="周期，默认 1d")
    p.add_argument("--sort", choices=["net", "rqye"], default="net", help="排序：net 融资净买入（默认）/ rqye 融券余额")
    p.add_argument("--limit", type=int, default=None, help="最多返回条数")

    p = fin_sub.add_parser("stock", help="个股融资融券历史（最近 20 个交易日）")
    p.add_argument("stock", help="股票代码或名称")
    p.add_argument("--period", choices=FINANCING_PERIODS, default="1d", help="周期，默认 1d")

    p = fin_sub.add_parser("trend", help="融资余额/融券余量趋势（约 1 年日序列）")
    p.add_argument("--market", choices=["all", "sh", "sz", "bj"], default="all", help="市场：all/sh/sz（北交所暂无趋势，返回提示）")
    p.add_argument("--days", type=int, default=250, help="返回最近 N 个交易日，默认 250（上限 250）")

    # ---- 联合视图 ----
    p = sub.add_parser("overview", help="市场级资金面日报（龙虎榜 + 大宗交易 + 融资融券）")
    p.add_argument("--date", default=None, help="交易日 YYYY-MM-DD，默认最新")
    p.add_argument("--top", type=int, default=10, help="龙虎榜净买入榜条数，默认 10（1-30）")

    p = sub.add_parser("stock", help="个股资金面档案（龙虎榜历史 + 大宗交易历史 + 融资融券历史）")
    p.add_argument("stock", help="股票代码或名称")
    p.add_argument("--with-seats", action="store_true", help="龙虎榜记录附带买卖前五席位")
    p.add_argument("--limit", type=int, default=5, help="每个模块展示最近 N 条，默认 5")

    p = sub.add_parser("search", help="按名称/拼音/代码搜索股票")
    p.add_argument("keyword", help="关键词（名称按开头匹配）")
    p.add_argument("--limit", type=int, default=10, help="最多返回条数")
    return parser


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv
    argv = [a for a in argv if a != "--json"]

    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.group:
        parser.print_help()
        return 0
    if getattr(args, "action", "x") is None and args.group in ("billboard", "blocktrade", "financing"):
        parser.parse_args([args.group, "--help"])
        return 0

    try:
        result = handle(args)
    except AmbiguousStockError as exc:
        result = {"status": "ambiguous", "message": str(exc), "candidates": exc.candidates}
    except StockStarError as exc:
        result = {"status": "failed", "error": str(exc)}
    except (ValueError, TypeError) as exc:
        result = {"status": "failed", "error": f"参数错误：{exc}"}

    if as_json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print(render_text(result, args.group, getattr(args, "action", None)))
    return 1 if result.get("status") == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())
