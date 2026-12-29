"""Reopen the Huajing S and both Jetour Shanhai L7 PLUS official price/seat tables."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import re

from family_seats import capacity_field, check_seat_terms, declared_seats, require, tables, wan
from screen_verified_trims import seat_predicate, seat_filter_label
from wuling_config import BASE, ERRORS, card_prices, fetch, lookup, state_and_page, unique, visible

HUA = "华境S"
DIRECTORY = BASE + "/huajing"
DETAIL = BASE + "/cardetail?id=325"
HOME = "https://www.jetour.com.cn/"
ROUTES = HOME + "assets/js/global/api.js"
CONFIG = "https://manager.jetour.com.cn/cmsapi/business/carModelConfig/carModelInfo/"
L7 = {"山海L7 PLUS": ("shanhail7plus", "174"),
      "全新一代捷途山海L7 PLUS": ("xinshanhaiL7Plus", "200")}


def huajing(directory, detail):
    state, page = state_and_page(directory, DIRECTORY, "华境")
    info, body = state_and_page(detail, DETAIL, HUA)
    car, = [c for c in state if isinstance(c, dict) and "marketNaming" in c and lookup(state, c["id"]) == 325]
    header, = [c for c in info if isinstance(c, dict) and {"marketNaming", "minPrice", "maxPrice"} <= c.keys()]
    require([lookup(state, car[k]) for k in ("marketNaming", "vehicleSeries", "brand", "dynamicType",
            "enableStatus", "isDelete", "isOnSale")] == [HUA, HUA, "华境", "混合动力", 1, 0, 1])
    require(lookup(info, header["marketNaming"]) == HUA and HUA + "参数配置" in body)
    config = lookup(state, car["vehicleConfigDetails"])
    require([lookup(state, config[k]) for k in ("vehicleId", "status", "isDelete")] == [325, 1, 0])
    groups = json.loads(lookup(state, config["configDetails"]), object_pairs_hook=unique)
    fields = [(r["name"], r["value"]) for group in groups for r in group["value"]]
    note, = re.findall(r'<div class="remark-content"[^>]*>(.*?)</div>', body, re.S)
    require(visible(note) == lookup(state, config["remark"]).strip() and "● — 装备" in visible(note)
            and not re.search("加价|另付|必选|另收|须搭配", visible(note)))
    check_seat_terms("备注", visible(note), None)
    html, = re.findall(r'<table class="config-table"[^>]*>(.*?)</table>', body, re.S)
    grid, = tables("<table>" + html + "</table>")

    def row(key):
        actual, = [r[1:] for r in grid if r[0] == key and len(r) > 1]
        expected, = [cells for label, cells in fields if label == key]
        require(actual == expected)
        return actual

    labels = ("配置命名", "上市指导价", "座位数（个）", "车身结构", "座椅布局", "能源类型", "CLTC纯电续航里程（km)")
    # Hold any newly introduced count source until it can be aligned to this table.
    keys = {key for key, _ in fields} | {r[0] for r in grid}
    require({k for k in keys if capacity_field(k)} == {"座位数（个）"})
    for key, values in fields:
        if key in labels:
            continue
        if re.search("布局|排列|排布|布置|说明|注释|差价|选装|座位费|座椅费", key):
            require(len(values) == len(row(labels[2])))
            for value, n in zip(values, row(labels[2]), strict=True):
                check_seat_terms(key, value, int(n))
    rows = []
    for name, amount, count, structure, layout, energy, km in zip(*map(row, labels), strict=True):
        require(re.fullmatch("[1-9][0-9]{1,3}", km) and energy == "插电式混合动力" and amount.endswith("万") and name.startswith(km + "km "))
        require(count in ("5", "6") and declared_seats(name) == {count} and structure == f"5门{count}座SUV")
        require(re.fullmatch(r"●[1-3](?:\+[1-3])+", layout) and sum(map(int, layout[1:].split("+"))) == int(count))
        rows.append((name, int(count), wan(amount[:-1])))
    prices = [v for _, _, v in rows]
    span = [min(prices), max(prices)]
    require(card_prices(page, HUA) == [span])
    for data, obj in ((state, car), (info, header)):
        require([lookup(data, obj[k]) for k in ("minPrice", "maxPrice")] == span)
    return rows


def jetour(title, home, page, route, raw):
    code, car_id = L7[title]
    home, page = (re.sub(r"<!--.*?-->", "", doc, flags=re.S) for doc in (home, page))
    require(f'<a href="/vehicles/{code}/">{title}</a>' in home and "<title>" + title + "</title>" in page)
    require(re.findall(r'<input\b[^>]*id="carName"[^>]*value="([^"]*)"', page) == [code])
    require('id="priceTitle"' not in page and 'src="/assets/js/global/api.js"' in page
            and "'GetCarModelConfig': apiHOST + '/cmsapi/business/carModelConfig/carModelInfo/'" in route
            and "apiHOST = '//manager.jetour.com.cn'" in route)
    start, = re.findall(r'<span class="car-price">官方指导价:([\d.]+)万元起</span>', page)
    response = json.loads(raw, object_pairs_hook=unique)
    require(response["success"] is True and response["code"] == 200)
    rows, ids = [], set()
    for i, model in enumerate(response["data"]):
        require(model["carName"] == model["carCode"] == code and model["carId"] == car_id
                and model["seriesName"] == "山海L7 PLUS" and model["sort"] == i)
        require(model["id"] and model["id"] not in ids)
        ids.add(model["id"])
        name, price = model["modelName"], model["carPrice"]
        require(re.fullmatch("[1-9][0-9]{4,5}", price) and "●”表示有此配备" in model["remark"]
                and not re.search("须加|需加|加价|另付|必选|另收|须搭配|需搭配|强制", model["remark"]))
        cells = []
        for group in model["config"]:
            require(group["configId"] == model["id"] and group["nodeId"])
            for cell in group["children"]:
                require(cell["configId"] == model["id"] and cell["nodeId"] == group["nodeId"])
                cells.append((group["name"], cell["name"], cell["value"]))

        def field(section, label):
            (key, value), = [(g, v) for g, k, v in cells if k == label]
            require(key == "■" + section)
            return value

        require([k for _, k, _ in cells if capacity_field(k)] == ["座位数"])
        seat = field("基本参数", "座位数")
        count = {"五座": 5, "手动七座": 7, "电动七座": 7}[seat]
        check_seat_terms("备注", model["remark"], count)
        for _, key, value in cells:
            if key != "座位数":
                check_seat_terms(key, value, count)
        km = field("基本参数", "CLTC纯电续航里程（km）")
        require(re.fullmatch("[1-9][0-9]{1,3}", km) and declared_seats(name) == {str(count)} and name.startswith(km + "km")
                and ("电七座" in name) == (seat == "电动七座"))
        # “电七座” describes the seat actuator. Verify hybrid propulsion separately.
        require(re.fullmatch(r"1\.5(?:TD|L)\+1DHT", model["powerAssembly"])
                and field("动力系统", "燃料形式") == "汽油"
                and re.fullmatch(r"[1-9]\d*(?:\.\d+)?", field("动力系统", "WLTC馈电油耗（L/100km）"))
                and field("电动系统", "家用220V交流充电口（慢充）") == "●"
                and "油电混动" in field("电动系统", "动力模式"))
        rows.append((name, count, int(price)))
    require(min(price for _, _, price in rows) == wan(start))
    return rows


def decision(rows, budget, accepts):
    """Keep eligibility, layout counts and the final wording tied to the same source columns."""
    require(type(budget) is int and budget > 0 and rows)
    counts, included, over, mismatch = {}, [], [], []
    for col, (name, seats, price, balance, label) in enumerate(rows, 1):
        require(isinstance(name, str) and name.strip() and type(seats) is int and seats > 0)
        require(type(price) is int and price > 0 and type(balance) is int and balance == budget - price)
        counts[str(seats)] = counts.get(str(seats), 0) + 1
        if not accepts(seats):
            require(label == "座位不符")
            mismatch.append(col)
        elif balance < 0:
            require(label == "超预算")
            over.append(col)
        else:
            require(label == "入围")
            included.append(col)
    matched = included + over
    lowest = min((rows[i - 1][2] for i in matched), default=None)
    minima = [i for i in matched if rows[i - 1][2] == lowest]

    def describe(i):
        name, _, price, balance, _ = rows[i - 1]
        gap = f"余{balance}元" if balance > 0 else f"超{-balance}元" if balance < 0 else "刚好"
        return f"{name} {price}元（{gap}）"

    if included:
        conclusion = f"本入口已核入围{len(included)}款，" + "、".join(map(describe, included))
    elif minima:
        conclusion = "本入口符合座位要求的版本均超预算，最低为" + "、".join(map(describe, minima))
    else:
        conclusion = "本入口已核表中未见符合座位要求的版本"
    return dict(seat_counts=counts, eligible_columns=included, over_budget_columns=over,
                mismatch_columns=mismatch, lowest_columns=minima, conclusion=conclusion)


def check(budget, *, seats=None, min_seats=None, allowed_seats=None, series="all"):
    require(type(budget) is int and budget > 0 and series in ("all", "huajing", "l7"))
    accepts = seat_predicate(seats, min_seats, allowed_seats)
    sources = {}
    if series != "l7":
        sources[HUA] = [DIRECTORY, DETAIL]
    if series != "huajing":
        for title, (code, _) in L7.items():
            sources[title] = [HOME, HOME + "vehicles/" + code + "/", ROUTES, CONFIG + code]
    urls = dict.fromkeys(url for group in sources.values() for url in group)
    with ThreadPoolExecutor(max_workers=6) as pool:
        pages = dict(zip(urls, pool.map(fetch, urls)))
    verified, pending = {}, {}
    for title, links in sources.items():
        failures = {url: pages[url][1] for url in links if pages[url][1] or not pages[url][0]}
        if failures:
            pending[title] = dict(sources=links, reason="本轮入口未完整读取", unavailable=failures)
            continue
        try:
            docs = [pages[url][0] for url in links]
            rows = huajing(*docs) if title == HUA else jetour(title, *docs)
            # Reviewed schemas both contain 10 named columns. Reject silent truncation.
            require(len(rows) == len({name for name, _, _ in rows}) == 10)
        except ERRORS:
            pending[title] = dict(sources=links, reason="入口、列数、版型、座位、动力或价格未能相互印证")
            continue
        checked = []
        for name, n, price in rows:
            match = accepts(n)
            state = "座位不符" if not match else "入围" if price <= budget else "超预算"
            checked.append([name, n, price, budget-price, state])
        summary = decision(checked, budget, accepts)
        cheapest = summary["lowest_columns"]
        verified[title] = dict(sources=links, power="插混", decision=summary,
            position=("目录配置与详情同列，上市指导价、座位数、车身、布局、能源类型" if title == HUA else
                      "同一 data[i] 的 modelName、carPrice、座位数、动力总成、汽油、馈电油耗和外接充电"),
            lowest_seat_match_yuan=checked[cheapest[0]-1][2] if cheapest else None,
            eligible_count=len(summary['eligible_columns']),
            rows=checked)
    return dict(status="ok" if not pending else "partial" if verified else "unverified",
                checked_at=datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds"),
                seat_scope=seat_filter_label(seats, min_seats, allowed_seats),
                budget_yuan=budget, seats=seats, min_seats=min_seats, allowed_seats=allowed_seats,
                columns=["版型（官网原序）", "座位数", "指导价元", "余额元（负为超出）", "初筛"],
                verified=verified, pending=pending,
                scope="各入口分开使用decision.conclusion，列号从1起，seat_counts是全表布局计数。只比较所列入口。年款、地区接单、实际成交和权益待核。电七座指座椅，非纯电动力。未核入口不能判无。")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=int, required=True)
    parser.add_argument("--series", choices=("all", "huajing", "l7"), default="all")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--seats", type=int)
    group.add_argument("--min-seats", type=int)
    group.add_argument("--allowed-seats", type=int, nargs="+")
    args = parser.parse_args(argv)
    try:
        report = check(**vars(args))
    except ValueError:
        parser.error("预算（元）和座位数须为正整数，指定的布局不能重复")
    print(json.dumps(report, ensure_ascii=False, separators=(",", ":")))
    return 0 if report["verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
