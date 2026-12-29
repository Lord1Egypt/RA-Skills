"""Recheck SGMW's public trim tables against the Silver Badge directory."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from html import unescape
from http.client import HTTPException
import json
import re
from urllib.error import HTTPError
from urllib.request import Request, urlopen


BASE = "https://www.sgmw.com.cn"
CATALOG = BASE + "/wulingSilverBadge"
LAUNCH = "https://www.saicmotor.com/chinese/xwzx/xwk/2025/62435.shtml"
IDS = {"miniev": {321: "纯电"}, "xingguangs": {301: "纯电", 304: "插混"}}
URLS = {i: BASE + f"/carDetail?id={i}" for ids in IDS.values() for i in ids}
SOURCES = {key: URLS[next(iter(ids))] for key, ids in IDS.items()}
MODELS = {"miniev": "第五代宏光MINIEV", "xingguangs": "五菱星光S 2025款"}
TRIMS = {
    "miniev": ("205km 进阶款", "205km 臻享款", "301km 进阶款", "301km 臻享款"),
    "xingguangs": ("插混 60km 进阶型", "插混 130km 领航型", "插混 130km 旗舰型",
                   "插混 130km 高功率旗舰型", "纯电 510km 领航型", "纯电 510km 旗舰型"),
}
PRICES = {"miniev": "上市价格", "xingguangs": "官方指导价"}
MARKS = {"●": "标配", "-": "无", "○": "选装", "O": "选装"}
FEATURES = {
    "miniev": {"camera": "倒车影像", "radar": "后倒车雷达", "black_roof": "套色车顶（黑色）"},
    "xingguangs": {"cruise": "定速巡航", "acc": "0-130km/h全速域自适应巡航",
                   "front_vent_heat": "前排座椅通风加热", "highway_assist": "高速领航辅助"},
}
LEGENDS = {"miniev": "“●”代表标配；“-”代表无此配置；“○”代表选装；",
           "xingguangs": "●—装备，O—选装，-—不装备"}
NUMBER = r"([1-9]\d?(?:\.\d{1,4})?)"
ERRORS = (ValueError, KeyError, IndexError, TypeError, AttributeError, RecursionError)


def fetch(url):
    try:
        with urlopen(Request(url, headers={"Cache-Control": "no-cache"}), timeout=15) as response:
            if response.geturl() != url:
                return "", "页面重定向"
            return response.read().decode("utf-8"), None
    except HTTPError as exc:
        exc.close()
        return "", f"HTTP {exc.code}"
    except (OSError, ValueError, HTTPException):
        return "", "网络或解码失败"


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def lookup(state, index):
    # Nuxt encodes references as integers. Negative values are not list indices.
    if type(index) is not int or not 0 <= index < len(state):
        raise ValueError
    return state[index]


def state_and_page(html, url, title):
    html = re.sub(r"<!--.*?-->", "", html, flags=re.S)
    data, = re.findall(r'<script\b[^>]*\bid="__NUXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    state = json.loads(data, object_pairs_hook=unique)
    page = re.sub(r"<(script|style)\b[^>]*>.*?</\1>", "", html, flags=re.S | re.I)
    if (not isinstance(state, list) or lookup(state, state[1]["path"]) != url[len(BASE):]
            or re.findall(r"<title>(.*?)</title>", page, re.S) != [title + " - 上汽通用五菱SGMW官网"]):
        raise ValueError
    return state, page


def card_prices(page, name):
    cards = re.findall(r'<div class="car-name"[^>]*>([^<]+)</div>\s*<div class="car-price"[^>]*>([^<]+)</div>', page)
    ranges = []
    for model, price in cards:
        if model == name:
            match = re.fullmatch("￥" + NUMBER + "-" + NUMBER + "万", price)
            if not match:
                raise ValueError
            ranges.append([int(Decimal(v) * 10000) for v in match.groups()])
    return ranges


def visible(html):
    return unescape(re.sub(r"<[^>]+>", "", html)).strip()


def read_table(series, rows, legend):
    """Resolve names from the same table as the values. Check power and range separately."""
    if LEGENDS[series] not in re.sub(r"\s+", "", legend):
        raise ValueError
    width = len(TRIMS[series])

    def row(label):
        values, = [values for key, values in rows if key == label]
        if not isinstance(values, list) or len(values) != width:
            raise ValueError
        return [v.strip() for v in values]

    mini = series == "miniev"
    names = row("款型名称" if mini else "车型")
    ranges = row("CLTC工况续航里程（km）" if mini else "CLTC续航里程（km）")
    prices = row(PRICES[series])
    bodies = row("车身形式" if mini else "车身结构")
    if mini:
        charges = row("直流快充时间（SOC 30%-80%，常温）")
    else:
        power = row("燃料形式")
    features = {key: row(label) for key, label in FEATURES[series].items()}
    trims = {}
    for i, name in enumerate(names):
        price = re.fullmatch(NUMBER + "万", prices[i])
        body = re.fullmatch(r"\d门([1-9])座(?:SUV)?", bodies[i])
        if not price or not body or not name.startswith(ranges[i] + "km "):
            raise ValueError
        item = dict(price=dict(label=PRICES[series], yuan=int(Decimal(price[1]) * 10000)),
                    cltc_km=int(ranges[i]), seats=int(body[1]))
        if mini:
            item["dc_30_80_min"] = int(re.fullmatch(r"([1-9]\d*)min", charges[i])[1])
        else:
            name = {"插电式混合动力": "插混 ", "纯电动": "纯电 "}[power[i]] + name
        for key, values in features.items():
            if mini and values[i] == "O":
                raise ValueError
            item[key] = MARKS[values[i]]
        trims[name] = item
    return {key: trims[key] for key in TRIMS[series]}


def detail(html, series, car_id):
    name = MODELS[series]
    state, page = state_and_page(html, URLS[car_id], name)
    header, = [o for o in state if isinstance(o, dict) and {"marketNaming", "minPrice", "maxPrice"} <= o.keys()]
    prices = [lookup(state, header[k]) for k in ("minPrice", "maxPrice")]
    if (lookup(state, header["marketNaming"]) != name or name + "参数配置" not in page
            or (series == "xingguangs" and card_prices(page, name) != [prices])):
        raise ValueError
    table, = re.findall(r'<table class="config-table"[^>]*>(.*?)</table>', page, re.S)
    legend, = re.findall(r'<div class="remark-content"[^>]*>(.*?)</div>', page, re.S)
    rows = []
    for line in re.findall(r"<tr\b[^>]*>(.*?)</tr>", table, re.S):
        cells = [visible(cell) for cell in re.findall(r"<td\b[^>]*>(.*?)</td>", line, re.S)]
        if cells:
            rows.append((cells[0], cells[1:]))
    return prices, read_table(series, rows, visible(legend))


def directory(html, series):
    state, page = state_and_page(html, CATALOG, "五菱银标")
    name = MODELS[series]
    prices, trims, flags = None, None, {}
    for car_id, kind in IDS[series].items():
        car, = [o for o in state if isinstance(o, dict) and "marketNaming" in o
                and lookup(state, o["id"]) == car_id]
        meta = {key: lookup(state, car[key]) for key in ("marketNaming", "brandType", "dynamicType",
                "isOnSale", "enableStatus", "isDelete", "minPrice", "maxPrice", "vehicleConfigDetails")}
        config = meta["vehicleConfigDetails"]
        if (meta["brandType"] != "银标" or meta["marketNaming"] != name
                or meta["dynamicType"] != {"纯电": "纯电动力", "插混": "混合动力"}[kind]
                or meta["enableStatus"] != 1 or meta["isDelete"] != 0
                or type(meta["isOnSale"]) is not int or meta["isOnSale"] not in (0, 1)
                or lookup(state, config["vehicleId"]) != car_id):
            raise ValueError
        flags[kind] = meta["isOnSale"]
        groups = json.loads(lookup(state, config["configDetails"]), object_pairs_hook=unique)
        rows = [(r["name"], r["value"]) for group in groups for r in group["value"]]
        current = read_table(series, rows, lookup(state, config["remark"]))
        pair = [meta["minPrice"], meta["maxPrice"]]
        if trims is not None and (trims != current or prices != pair):
            raise ValueError
        prices, trims = pair, current
    if card_prices(page, name) != [prices] * len(IDS[series]):
        raise ValueError
    return prices, trims, flags


def price_range(trims, prices):
    values = [obj["price"]["yuan"] for obj in trims.values()]
    table = [min(values), max(values)]
    return dict(directory_yuan=prices, table_yuan=table, status="consistent" if prices == table else "conflict")


def valid_report(data):
    """Accept complete, comparable reads only. This does not certify a dealer order."""
    try:
        series = data["series"]
        trims, catalog = data["trims"], data["catalog"]
        flags = catalog["isOnSale"]
        prices = data["price_range"]["directory_yuan"]
        if (data["status"] != "ok" or data["source"] != SOURCES[series]
                or datetime.fromisoformat(data["checked_at"]).utcoffset() != timedelta(hours=8)
                or catalog["source"] != CATALOG or catalog["status"] != "ok"
                or set(flags) != set(IDS[series].values())
                or any(type(v) is not int or v not in (0, 1) for v in flags.values())
                or data["pages"] != {kind: dict(source=URLS[i], status="ok") for i, kind in IDS[series].items()}
                or set(trims) != set(TRIMS[series]) or data["order"]["status"] != "unverified"
                or data["order"]["source"] != CATALOG or not data["order"]["reason"]
                or len(prices) != 2 or not all(type(v) is int and v > 0 for v in prices)
                or prices[1] < prices[0] or data["price_range"] != price_range(trims, prices)):
            return False
        for key, item in trims.items():
            price = item["price"]
            if (price["label"] != PRICES[series] or type(price["yuan"]) is not int or price["yuan"] <= 0
                    or type(item["seats"]) is not int or item["seats"] <= 0
                    or type(item["cltc_km"]) is not int or item["cltc_km"] != int(re.search(r"(\d+)km", key)[1])
                    or any(item[k] not in MARKS.values() for k in FEATURES[series])):
                return False
            if series == "miniev" and (type(item["dc_30_80_min"]) is not int or item["dc_30_80_min"] <= 0):
                return False
        return True
    except ERRORS:
        return False


def check_config(series):
    pages = {kind: dict(source=URLS[i], status="unverified") for i, kind in IDS[series].items()}
    catalog = dict(source=CATALOG, status="unverified")
    data = dict(series=series, source=SOURCES[series], status="unverified", trims={}, pages=pages, catalog=catalog,
                order=dict(source=CATALOG, status="unverified",
                           reason="只核公开目录和配置。试驾入口及在售标记不能证明可接新单或停售。成交、当期权益和交付待核。"))
    tables = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        requests = {k: pool.submit(fetch, URLS[k] if k else CATALOG) for k in [*IDS[series], None]}
        for car_id, job in requests.items():
            report = pages[IDS[series][car_id]] if car_id else catalog
            html, error = job.result()
            if error:
                report["reason"] = error
                continue
            try:
                if car_id:
                    tables.append(detail(html, series, car_id))
                else:
                    prices, trims, flags = directory(html, series)
                    catalog["isOnSale"] = flags
                    tables.append((prices, trims))
                report["status"] = "ok"
            except ERRORS:
                report["reason"] = "页面、表头、图例或配置字段未核实"
    data["checked_at"] = datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")
    if len(tables) != 1 + len(pages):
        data["reason"] = "本轮未完整读取详情与银标目录，逐款结论待核。"
    elif any(table != tables[0] for table in tables):
        data["reason"] = "目录和详情中的具名配置或价格不一致，不能合并。"
    else:
        prices, trims = tables[0]
        data.update(status="ok", trims=trims, price_range=price_range(trims, prices))
        if not valid_report(data):
            data.update(status="unverified", trims={}, reason="价格、在售标记或配置待核")
            data.pop("price_range")
    return data


def check_launch():
    """Check a specific past offer, separately from current configuration and price."""
    html, error = fetch(LAUNCH)
    now = datetime.now(timezone(timedelta(hours=8)))
    result = dict(source=LAUNCH, checked_at=now.isoformat(timespec="seconds"), status="unverified")
    if error:
        return dict(result, reason=error)
    clean = re.sub(r"<!--.*?-->|<(script|style)\b[^>]*>.*?</\1>", "", html, flags=re.S | re.I)
    text = re.sub(r"\s+", "", visible(clean))
    try:
        if not all(label in text for label in ("五菱星光S2025款", "限时先享置换补贴价",
                            "即日起至2025年9月30日，1000元下订", "超值焕新礼：不限品牌10000元置换补贴",
                            "超足金融礼：24期0息", "置换补贴价=上市指导价-厂家置换补贴10000元",
                            "活动有效期：2025年8月15日-9月30日")):
            raise ValueError
        pair, = re.findall("纯电510km旗舰型" + NUMBER + "万元（上市指导价" + NUMBER + "万元）", text)
        net, base = [int(Decimal(value) * 10000) for value in pair]
        if base - net != 10000 or now.date().isoformat() <= "2025-09-30":
            raise ValueError
    except ERRORS:
        return dict(result, reason="未核实上市原文的版型、有效期或置换金额，不作现价。")
    return dict(result, status="ok", expired=True, through="2025-09-30", trim="纯电 510km 旗舰型",
                launch_yuan=base, trade_in_yuan=10000, after_trade_in_yuan=net, zero_interest_periods=24,
                scope="仅限已结束的上市活动。置换价已含补贴，不重复扣。现行优惠、金融资格及订单另查。")


def estimate(data, budget):
    mini = data["series"] == "miniev"
    feature, option = ("black_roof", "黑顶") if mini else ("highway_assist", "高速领航辅助")
    rows, limits, option_gaps = {}, {}, {}
    for name, item in data["trims"].items():
        balance = budget - item["price"]["yuan"]
        rows[name] = (f"还可净加 {balance} 元" if balance > 0 else "刚好够" if balance == 0
                      else f"至少需净优惠 {-balance} 元")
        if balance >= 0:
            limits.setdefault(balance, []).append(name)
        elif item[feature] == "选装":
            option_gaps[name] = (f"{name}选装{option}是否收费待核。即使不另收费，仍至少需净优惠 {-balance} 元。"
                                 f"若订单确认另收 X 元，则至少需净优惠（{-balance}＋X）元。")
    prices = data["price_range"]
    def span(values):
        return f"{values[0]:,} 至 {values[1]:,} 元"

    price_note = ""
    if prices["status"] == "conflict":
        where = "目录" if mini else "页头和目录"
        price_note = (f"{where}为 {span(prices['directory_yuan'])}，逐版表为 {span(prices['table_yuan'])}。"
                      "区间不一致，按具名表初筛，成交价待核。")
    scope = (f"{option}按逐款标记，选装费用待核。可选不能证明收费或免费。"
             "只有订单确认净收费时才把它加进预算。净加价等于余量仍够。"
             "不能用价格区间差额倒推选装费。接单、权益、实际开通和交付另核。")
    scope += ("倒车雷达与影像分开，直流快充按常温 30% 至 80%，CLTC 不代表实际续航。" if mini else
              "说明两动力在售标记和页头价差异，核插混新单。定速不是自适应，版名“领航”不代表高速领航辅助。")
    if price_note:
        scope += "每轮说明价格差异，见 price_note。"
    sale_note = ""
    if not mini:
        flags = data["catalog"]["isOnSale"]
        sale_note = f"目录在售标记为插混 {flags['插混']}、纯电 {flags['纯电']}，不能据此判断当地能否接新单。"
        scope += sale_note
    boundaries = [
        f"{'、'.join(names)}按表价最多可净加 {amount} 元，"
        f"加 {amount} 元刚好 {budget} 元，加 {amount + 1} 元才超 1 元。"
        for amount, names in sorted(limits.items())]
    return dict(budget_yuan=budget, by_trim=rows, option_gaps=option_gaps,
                price_note=price_note, sale_note=sale_note, scope=scope,
                budget_limits=boundaries)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--series", required=True, choices=tuple(SOURCES))
    parser.add_argument("--budget", type=int, help="裸车预算上限，元")
    parser.add_argument("--launch", action="store_true", help="另核星光 S 2025 款已到期的上市置换和金融原文")
    args = parser.parse_args(argv)
    if args.budget is not None and args.budget <= 0:
        parser.error("预算须为正整数元")
    if args.launch and args.series != "xingguangs":
        parser.error("--launch 仅用于星光 S 2025 款")
    data = check_config(args.series)
    if args.launch:
        data["archive"] = check_launch()
    if args.budget and data["status"] == "ok":
        data["estimate"] = estimate(data, args.budget)
    print(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    return 0 if data["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
