"""Recheck Geely Xingyuan 310/410 km launch prices and equipment on the Chinese site."""

import argparse
from datetime import datetime
from decimal import Decimal
from html import unescape
from http.client import HTTPException
import json
import re
from urllib.request import Request, urlopen


SOURCE = "https://www.galaxy-geely.com/xingyuan"
TARGETS = tuple(f"{km}km{name}版" for km in (310, 410) for name in ("向往", "乘风"))
SYMBOLS = {"●": "有此配备", "—": "无此配备", "○": "可选装"}
FEATURES = {"panorama": "540°全景影像", "tailgate": "双驱防夹电尾门"}


def fetch(url):
    with urlopen(Request(url, headers={"Cache-Control": "no-cache"}), timeout=15) as response:
        if response.geturl() != url:
            raise ValueError("官网入口发生重定向")
        return response.read().decode("utf-8")


def visible(fragment):
    return re.sub(r"\s+", "", unescape(re.sub(r"<[^>]*>", "", fragment)))


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("配置表出现重复字段")
    return obj


def row(rows, label, width=None):
    matches = [item["data"] for item in rows if item["name"] == label]
    if len(matches) != 1 or not isinstance(matches[0], list) or not matches[0]:
        raise ValueError(f"{label}缺失或重复")
    values = matches[0]
    if width is not None and (len(values) != width or not all(isinstance(x, str) for x in values)):
        raise ValueError(f"{label}与表头列不一致")
    return values


def merged(values):
    # Geely's configuration table spans each nonempty cell up to the next nonempty one.
    if not values[0]:
        raise ValueError("合并单元格缺少首列")
    result = []
    for value in values:
        result.append(value or result[-1])
    return result


def read_cards(page):
    cards = {}
    parts = re.split(r'<div\s+class="model"\s*>(.*?)</div>', page, flags=re.S)
    for raw_name, body in zip(parts[1::2], parts[2::2]):
        name = visible(raw_name)
        if name not in TARGETS:
            continue
        prices = re.findall(r'<div class="guidance">\s*上市指导价\s*</div>\s*'
                            r'<div class="prize">\s*([1-9]\d*(?:\.\d{1,4})?)万元\s*</div>', body)
        if name in cards or len(prices) != 1 or body.count('class="prize"') != 1:
            raise ValueError(f"{name}上市指导价缺失、重复或口径变化")
        details = [visible(p) for p in re.findall(r"<p\b[^>]*>(.*?)</p>", body, re.S)]
        cards[name] = int(Decimal(prices[0]) * 10000), details
    if set(cards) != set(TARGETS):
        raise ValueError("四款具名价格卡片不全")
    return cards


def parse_config(html, page):
    scripts = re.findall(r"<script\b[^>]*>(.*?)</script>", html, re.I | re.S)
    payloads = [m[1] for script in scripts
                if (m := re.fullmatch(r"\s*window\.configJson\s*=\s*(\{.*\})\s*;?\s*", script, re.S))]
    if len(payloads) != 1 or not re.search(r"<title>\s*吉利星愿\s*</title>", page):
        raise ValueError("未核到唯一的吉利星愿配置表")
    table = json.loads(payloads[0], object_pairs_hook=unique_keys)
    legend = "，".join(f"“{mark}”表示{meaning}" for mark, meaning in SYMBOLS.items())
    if legend not in visible(table["remark"]) or table["remark"].count("表示") != len(SYMBOLS):
        raise ValueError("图例缺失或配备含义变化")
    ranges = row(table["fixedHeader"], "续航")
    size = len(ranges)
    versions = row(table["fixedHeader"], "版型", size)
    names = [km + version for km, version in zip(ranges, versions)]
    if len(set(names)) != size or not set(TARGETS) <= set(names):
        raise ValueError("续航和版型组合缺失或重复")
    basic = row(table["configuration"], "基本参数")
    bodies = merged(row(basic, "车身结构", size))
    cltc = merged(row(basic, "CLTC工况续航里程（km）", size))
    equipment = row(table["configuration"], "舒适驾乘")
    features = {key: row(equipment, label, size) for key, label in FEATURES.items()}
    cards = read_cards(page)
    trims = {}
    for name in TARGETS:
        index = names.index(name)
        seats = re.fullmatch(r"\d+门([1-9]\d*)座轿车", bodies[index])
        if not seats or ranges[index] != cltc[index] + "km":
            raise ValueError(f"{name}座位或续航与表头无法对应")
        yuan, details = cards[name]
        trim = {"price": {"label": "上市指导价", "yuan": yuan}, "seats": int(seats[1])}
        for key, label in FEATURES.items():
            mark = features[key][index]
            if mark not in SYMBOLS or (label in details and mark != "●"):
                raise ValueError(f"{name}的{label}标记不明或与版型卡片冲突")
            trim[key] = SYMBOLS[mark]
        trims[name] = trim
    return trims


def check_order(page):
    links = {unescape(url) for url, body in re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', page, re.S)
             if visible(body) == "立即定购"}
    if len(links) != 1 or not re.fullmatch(r"https://matrix\.geely\.com/mall-design/overview/[0-9]+", next(iter(links))):
        return {"status": "unverified", "source": None, "reason": "当前官方定购链接缺失或不唯一"}
    url = links.pop()
    try:
        text = visible(re.sub(r"<(script|style)\b[^>]*>.*?</\1>", "", fetch(url), flags=re.S | re.I))
        reason = ("订购页仅返回动态页面框架，未读到逐款订单报价" if text in ("", "吉利银河")
                  else "订购页有新内容，须核对所选版本、地区和最终订单价")
    except (OSError, HTTPException, ValueError) as exc:
        reason = f"本轮订购页读取失败（{type(exc).__name__}）"
    return {"status": "unverified", "source": url, "reason": reason}


def check_config():
    result = {"source": SOURCE, "status": "unverified", "trims": {},
              "order": {"source": None, "status": "unverified", "reason": "未取得官网定购入口"}}
    try:
        html = re.sub(r"<!--.*?-->", "", fetch(SOURCE), flags=re.S)
        page = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", "", html, flags=re.S | re.I)
        result["order"] = check_order(page)
        result.update(status="ok", trims=parse_config(html, page), legend=SYMBOLS, features=FEATURES,
                      scope="仅核实310和410公里向往版、乘风版的配置与上市指导价。年款、可订状态和实际成交价另核。")
    except (OSError, HTTPException, KeyError, TypeError, ValueError) as exc:
        result["reason"] = str(exc) if type(exc) is ValueError else f"官网读取或配置核对失败（{type(exc).__name__}）"
    result["checked_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
    return result


def compare_budget(trims, limit):
    """Use one price per trim for the comparison and the inclusive budget boundary."""
    rows = []
    for name, trim in trims.items():
        price = trim["price"]["yuan"]
        gap = limit - price
        if gap < 0:
            note = f"超出预算 {-gap:,} 元，裸车实际净优惠至少要有 {-gap:,} 元才够"
        elif gap == 0:
            note = "刚好达到裸车上限，净加价就会超预算"
        else:
            note = f"还剩 {gap:,} 元，裸车净加价正好 {gap:,} 元时刚好够，超过 {gap:,} 元才超预算"
        trim["budget"] = {"limit_yuan": limit, "balance_yuan": gap,
                          "explanation": f"按上市指导价算，{note}。实际费用以订单为准。"}
        if name.startswith("410km"):
            features = "，".join(label + trim[key] for key, label in FEATURES.items())
            rows.append(f"{name}上市指导价 {price:,} 元，{features}，{note}。")
    return "".join(rows) + f"同版最终裸车价不高于 {limit:,} 元就符合。税、险、上牌另算。"


def quote_summary(quotes, limit):
    """Describe only the given offers, keeping the cash due at delivery separate."""
    lines = []
    for i, row in enumerate(quotes, 1):
        margin = limit - row["total_yuan"]
        if margin < 0:
            note = f"超出 {-margin:,} 元"
        elif margin == 0:
            note = "正好达到上限，没有超"
        else:
            note = f"还剩 {margin:,} 元"
        lines.append(f"第 {i} 家裸车 {row['total_yuan']:,} 元，{note}。")
    return "按你给出的报价，" + "".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=int, help="裸车预算上限，单位元")
    parser.add_argument("--quote-base", type=int, help="用户给出的裸车基数，单位元。不要用官网价替换")
    parser.add_argument("--add", type=int, action="append", help="每家门店净加价，单位元，可重复，减价用负数")
    args = parser.parse_args(argv)
    if args.budget is not None and args.budget <= 0:
        parser.error("裸车预算必须是正整数元")
    if args.quote_base is not None or args.add:
        if not args.budget or not args.add or not args.quote_base or args.quote_base <= 0:
            parser.error("门店试算须同时提供正数预算、题设裸车基数和每笔净加价")
        if any(args.quote_base + change <= 0 for change in args.add):
            parser.error("题设裸车总额须为正数")
    data = check_config()
    if data["status"] == "ok" and args.budget is not None:
        comparison = compare_budget(data["trims"], args.budget)
        data = {"interpretation": "具名车型的报价追问也先重新运行本脚本，用 --budget 预算 --quote-base 题设基数 --add 净加价（多家可重复 --add），区分题设与官网。"
                                   "涉及 410 公里和这两项配置时，追问也要用下列两款对照。"
                                   "金额只列一次，核对版型和差额。不要另写价位段。",
                "comparison_410": comparison, **data}
    if args.add:
        quotes = []
        for change in args.add:
            total = args.quote_base + change
            quotes.append(dict(net_add_yuan=change, total_yuan=total,
                               balance_yuan=args.budget - total, within_budget=total <= args.budget))
        data["user_quotes"] = dict(base_yuan=args.quote_base, limit_yuan=args.budget, rows=quotes,
                                   result=quote_summary(quotes, args.budget),
                                   scope="只按用户口述裸车条件试算，未证实门店报价或可订状态。")
    if args.budget:
        data["answer_check"] = (
            "门店报价直接报告 user_quotes.result，别替用户预设说法。其他情况按逐版余额。"
            "只比较裸车净额。有余额时，加价不超过余额仍符合。"
            "结尾只写官网订购状态与待核字段，不再评价加价或费用，以免和算式矛盾。"
        )
    print(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    return 0 if data["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
