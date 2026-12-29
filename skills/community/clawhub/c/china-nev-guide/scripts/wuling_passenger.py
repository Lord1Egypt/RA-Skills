"""Recheck SGMW passenger columns, keeping identical trim names separate."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import re
from unicodedata import normalize

from family_seats import add_named_option, declared_seats, named_report, require, seat_scope, tables
from screen_verified_trims import seat_predicate, seat_filter_label
from wuling_config import BASE, CATALOG, ERRORS, fetch, lookup, state_and_page, unique, visible


MODELS = {16: "五菱扬光", 334: "五菱扬光L", 331: "五菱扬光Pro", 278: "五菱宏光增程版"}
URLS = {key: f"{BASE}/carDetail?id={key}" for key in MODELS}
PRICE = "官方指导价（元）"
BUCKETS = ("eligible", "pending", "excluded")


BRAKE_ROWS = ("前盘后鼓式制动", "前盘后盘式制动")


def valid_brakes(key, value):
    if value is None:
        return True
    if not isinstance(value, dict):
        return False
    if key == 278:
        return set(value) == {"制动系统"} and value["制动系统"] in ("前盘后鼓", "前盘后盘")
    return (set(value) == set(BRAKE_ROWS)
            and all(s in ("标配", "选装", "无", "待核") for s in value.values())
            and list(value.values()).count("标配") == 1)


def brake_columns(key, body, row, count):
    """Align alternative braking systems by source column without inferring a standard from an option."""
    try:
        if key == 278:
            values = row("制动系统")
            require(len(values) == count)
            cells = [{"制动系统": v} for v in values]
        else:
            note = re.sub(r"\s+", "", visible(body)).replace("—", "-")
            marker = "表中各符号的意义分别如下："
            require(note.count(marker) == 1)
            legend = note.split(marker, 1)[1].split("以上配置", 1)[0].rstrip("，。")
            require(legend in ("●-装备，○-选装，--不配备", "●-装备，○-选装"))
            marks = {"●": "标配", "○": "选装", "-": "无" if "--不配备" in legend else "待核"}
            pair = [row(label) for label in BRAKE_ROWS]
            require(all(len(values) == count for values in pair))
            cells = [{label: marks.get(mark.replace("—", "-")) for label, mark in zip(BRAKE_ROWS, column)}
                     for column in zip(*pair)]
        return [cell if valid_brakes(key, cell) else None for cell in cells]
    except ERRORS:
        # An optional row must not erase independently confirmed price and seat cells.
        return [None] * count


def package_info(col, label, note, budget=None):
    """Resolve only a single named bundle, never a standalone price for an item."""
    name, amount = re.fullmatch(r"([\u3400-\u9fffA-Za-z0-9]+选装包)（([1-9]\d{0,5})元）", label).groups()
    km, version = re.fullmatch(r"(\d+km)\s+(.+)", col["trim"]).groups()
    prefix = f"{km} {col['seats']}座{version} {name}：包含"
    require(note.startswith(prefix))
    contents = note.removeprefix(prefix).split("+")
    require(contents and len(set(contents)) == len(contents))
    require(all(re.fullmatch(r"[\u3400-\u9fffA-Za-z0-9]+", item)
                and not re.search(r"另|不含|不含有|不包括|不配|仅限|除外|除去|另购|可选|需|收费|条件|加价|选装", item)
                for item in contents))
    require("后盘式制动" in contents and col["brakes"]["前盘后盘式制动"] == "选装")
    result = dict(label=label, note=note, includes=contents, price_yuan=int(amount))
    if budget is not None:
        total = col["yuan"] + int(amount)
        # A package footnote establishes inclusion, never the separate order terms.
        result.update(total_yuan=total, balance_yuan=budget - total, standalone_availability="待核",
                      standalone_price_yuan=None, bundle_required="待核")
    return result


def feature_names(text):
    """Match literal equipment names and explicit acronyms, never a substring of another feature."""
    value = re.sub(r"\s+", "", normalize("NFKC", text)).casefold()
    names = {value}
    # The same feature can be listed as 名称(缩写) in the table and 缩写名称 in the note.
    match = re.fullmatch(r"(.+)\(([a-z][a-z0-9]+)\)|([a-z][a-z0-9]+)([\u3400-\u9fff]+)", value)
    if match:
        names.update(filter(None, match.groups()))
    return names


def attach_package(columns, body, fields, grid, row, remark):
    """Require matching directory and rendered text, a single eligible mark and unambiguous trim."""
    try:
        label, = [k for k, _ in fields if "选装包" in k]
        marks = row(label)
        require(len(marks) == len(columns) and marks.count("○") == 1 and set(marks) <= {"", "○", "—", "-"})
        index = marks.index("○")
        marked = columns[index]
        require(sum((c["trim"], c["seats"]) == (marked["trim"], marked["seats"]) for c in columns) == 1)
        text, = re.findall(r'<div class="remark-content"[^>]*>(.*?)</div>', body, re.S)
        require(isinstance(remark, str) and visible(text) == remark.strip())
        note, legend = remark.strip().splitlines()
        require(legend.startswith("注：表中各符号的意义分别如下："))
        package = package_info(marked, label, note)
        included = set().union(*(feature_names(item) for item in package["includes"]))
        # A named footnote cannot override a conflicting mark, even when only one
        # source has the feature row. Keep the independent base price and brakes.
        for field in {k for k, _ in fields} | {r[0] for r in grid}:
            if included.intersection(feature_names(field)):
                values = row(field)
                require(len(values) == len(columns) and values[index] in ("○", "●"))
        marked["package"] = package
    except ERRORS:
        return


def read_model(key, page, state):
    """Compare every used row, in order, with this vehicle's directory matrix."""
    name = MODELS[key]
    detail_state, body = state_and_page(page, URLS[key], name)
    car, = [c for c in state if isinstance(c, dict) and "marketNaming" in c
            and lookup(state, c.get("id")) == key]
    meta = {k: lookup(state, car[k]) for k in ("marketNaming", "enableStatus", "isDelete",
            "isOnSale", "dynamicType", "minPrice", "maxPrice", "vehicleConfigDetails")}
    require(meta["marketNaming"] == name and meta["enableStatus"] == 1 and meta["isDelete"] == 0
            and type(meta["isOnSale"]) is int and meta["isOnSale"] in (0, 1))
    config = meta["vehicleConfigDetails"]
    require(lookup(state, config["vehicleId"]) == key)
    groups = json.loads(lookup(state, config["configDetails"]), object_pairs_hook=unique)
    fields = [(r["name"], r["value"]) for group in groups for r in group["value"]]
    header, = [c for c in detail_state if isinstance(c, dict)
               and {"marketNaming", "minPrice", "maxPrice"} <= c.keys()]
    require(lookup(detail_state, header["marketNaming"]) == name)
    html, = re.findall(r'<table class="config-table"[^>]*>(.*?)</table>', body, re.S)
    require(not re.search(r"<td\b[^>]*\b(?:colspan|rowspan)\b", html, re.I))
    grid, = tables("<table>" + html + "</table>")

    def row(label):
        visible, = [r[1:] for r in grid if r[0] == label]
        expected, = [values for field, values in fields if field == label]
        require(visible and isinstance(expected, list) and visible == [v.strip() for v in expected])
        return visible

    names, prices = row("车型"), row(PRICE)
    seat_field = "乘员数（人）" if key == 278 else "乘员数(人)"
    seats = row(seat_field)
    # The range extender has one empty trailing placeholder in BOTH header rows.
    # Do not delete blanks inside a row or pad a shorter passenger row.
    if key == 278 and names[-1] == prices[-1] == "" and len(names) == len(seats) + 1:
        names, prices = names[:-1], prices[:-1]
    require(meta["dynamicType"] == ("混合动力" if key == 278 else "纯电动力"))
    if key == 278:
        require(row("动力形式") == ["增程式插电混动动力"] * len(names)
                and all(n.startswith("增程式混动 ") for n in names))
    if key == 331:
        require(row("燃料形式") == ["纯电动"] * len(names))
    ranges = row("CLTC纯电续航里程（km）" if key in (278, 331) else "续航里程（km）")
    brakes = brake_columns(key, body, row, len(names))
    columns = []
    for index, (trim, price, capacity, km) in enumerate(zip(names, prices, seats, ranges, strict=True), 1):
        require(re.fullmatch(r"[1-9][0-9]{4,5}", price) and re.fullmatch(r"[1-9]", capacity))
        require(re.findall(r"([0-9]+)km", trim.lower()) == [km] and km.isdecimal())
        require(declared_seats(trim) <= {capacity})
        columns.append(dict(column=index, trim=trim, seats=int(capacity), yuan=int(price),
                            brakes=brakes[index - 1], package=None))
    require(columns)
    if key == 16 and "remark" in config:
        try:
            remark = lookup(state, config["remark"])
        except ERRORS:
            remark = None
        attach_package(columns, body, fields, grid, row, remark)
    limits = ("minPrice", "maxPrice")
    directory = [meta[k] for k in limits]
    detail = [lookup(detail_state, header[k]) for k in limits]
    amounts = [c["yuan"] for c in columns]
    reasons = []
    if meta["isOnSale"] != 1:
        reasons.append("目录在售标志非1，接单待核")
    if directory != detail or directory != [min(amounts), max(amounts)]:
        reasons.append(f"目录{directory}、详情{detail}、参数表{[min(amounts), max(amounts)]}价格范围不一致")
    return dict(power="增程" if key == 278 else "纯电", seat_field=seat_field,
                reasons=reasons, columns=columns)


def check(budget, seats=None, *, min_seats=None, allowed_seats=None):
    if type(budget) is not int or budget < 1:
        raise ValueError("预算须为正整数元")
    accepts = seat_predicate(seats, min_seats, allowed_seats)
    urls = [CATALOG, *URLS.values()]
    with ThreadPoolExecutor(max_workers=5) as pool:
        pages = dict(zip(urls, pool.map(fetch, urls)))
    checked = datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")
    listing, error = pages[CATALOG]
    if not error:
        try:
            state, _ = state_and_page(listing, CATALOG, "五菱银标")
        except ERRORS:
            error = "目录待核"
    models = {}
    counts = dict.fromkeys(BUCKETS, 0)
    for key, name in MODELS.items():
        page, failure = pages[URLS[key]]
        item = models[name] = dict(source=URLS[key], status="unverified")
        if error or failure:
            item["reason"] = error or failure
            continue
        try:
            data = read_model(key, page, state)
        except ERRORS:
            item["reason"] = "车型、能源、价格或乘员列待核"
            continue
        columns = data.pop("columns")
        item.update(data, status="pending" if data["reasons"] else "ok")
        for bucket in BUCKETS:
            item[bucket] = []
        for col in columns:
            if not accepts(col["seats"]) or col["yuan"] > budget:
                bucket = "excluded"
                col["reasons"] = (["座位不符"] if not accepts(col["seats"]) else []) + (
                    ["超预算"] if col["yuan"] > budget else [])
            elif item["reasons"] or "营运" in col["trim"]:
                bucket = "pending"
                if "营运" in col["trim"]:
                    col["reasons"] = ["营运版用途及购买条件待核"]
            else:
                bucket = "eligible"
                col["balance"] = budget - col["yuan"]
            if col["package"]:
                bundle = col["package"]
                col["package"] = package_info(col, bundle["label"], bundle["note"], budget)
            item[bucket].append(col)
            counts[bucket] += 1
        item["counts"] = {b: len(item[b]) for b in BUCKETS}
    failed = sum(item["status"] == "unverified" for item in models.values())
    coaches = ((item["power"], bucket) for item in models.values() for bucket in ("eligible", "pending")
               for row in item.get(bucket, ()) if "客车" in row["trim"])
    scope = seat_scope(coaches, "列", "family_seats.py")
    return dict(status="unverified" if failed else "ok", checked_at=checked, directory=CATALOG,
                seat_scope=seat_filter_label(seats, min_seats, allowed_seats),
                filters=dict(budget=budget, seats=seats, min_seats=min_seats, allowed_seats=allowed_seats),
                scope=f"客车与乘用车候选分列。本表版型名含“客车”的列中，{scope}"
                      "counts 覆盖所列车系全部用途，不用乘员数推断用途。"
                      f"status=ok表示表格读取成功。按{PRICE}初筛，列号从首个版型算1，"
                      "同名必须带车系、列号和人数。pending不计入符合，非停售判断。"
                      "eligible 只代表基础版。按 seat_scope 核对布局。同名列分别对账，不能因同名断言同价。问配置时对照本列 brakes 和 package。"
                      "package 是具名整包表价，total_yuan 为整包试算，balance_yuan 为选后余额，负数表示超出。仅证实整包包含。能否单选、单价、是否必须整包均待核。"
                      "净加价等于选前余额仍在预算内，只有超过余额才超限。空值或待核不作判断。车辆用途、当地接单、选装净价及成交另核。",
                unverified_models=failed, counts=counts, models=models)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=int, required=True)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--min-seats", type=int)
    choice.add_argument("--seats", type=int)
    choice.add_argument("--allowed-seats", nargs="+", type=int)
    add_named_option(parser)
    args = vars(parser.parse_args())
    only = args.pop("only")
    try:
        report = check(**args)
        if only:
            report = named_report(report, only, passenger=True)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, separators=(",", ":")))
    return int(report["status"] != "ok")


if __name__ == "__main__":
    raise SystemExit(main())
