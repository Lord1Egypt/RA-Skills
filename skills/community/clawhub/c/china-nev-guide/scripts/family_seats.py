"""Recheck seating and bare-car prices for a bounded, cross-brand shortlist."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
import re
from unicodedata import normalize
from urllib.parse import urlsplit

from screen_verified_trims import screen, seat_filter_label
from wuling_config import BASE, CATALOG, fetch, lookup, state_and_page, unique, visible

JAC = "https://passengercar.jac.com.cn/jhX8Ej/"
JAC_MODELS = "https://passengercar.jac.com.cn/model/"
SGMW = {328: "星光L", 329: "星光730", 265: "五菱宏光纯电版"}
BRANDS = {**dict.fromkeys(SGMW.values(), "五菱"), "江淮X8 E家": "江淮"}
URLS = {i: f"{BASE}/carDetail?id={i}" for i in SGMW}
ERRORS = (ValueError, TypeError, IndexError, KeyError, AttributeError, RecursionError)


def require(condition):
    if not condition:
        raise ValueError("车型、价格、列头或座位依据不符")


def tables(page):
    for table in re.findall(r"<table\b[^>]*>(.*?)</table>", page, re.S):
        rows = []
        for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", table, re.S):
            cells = [visible(c) for c in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", row, re.S)]
            if cells:
                rows.append(cells)
        yield rows


def wan(text):
    require(re.fullmatch(r"[1-9]\d?(?:\.\d{1,4})?", text))
    return int(Decimal(text) * 10000)


def declared_seats(text):
    """Recognize explicit layouts, including spaced and full-width labels, not seat features."""
    text = re.sub(r"\s+", "", normalize("NFKC", text)).translate(
        str.maketrans("一二三四五六七八九两", "1234567892"))
    groups = re.findall(r"([0-9十]+(?:[/、或和及][0-9十]+)*)座(?!椅)", text)
    return {n for group in groups for n in re.split(r"[/、或和及]", group)}


def extra_layout_terms(note, labels):
    """A comma can start a new charge, or continue an optional accessory's price."""
    affected = set()
    for sentence in re.split(r"[;。\n]", normalize("NFKC", note)):
        sentence = re.sub(r"^\s*\d+、", "", sentence)
        sentence = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", sentence)
        layouts, named, accessory = set(), set(), False
        for clause in re.split(r",|但是|但|然而", sentence):
            seats = declared_seats(clause)
            models = {label for label in labels if label[6:].removesuffix("版") in clause}
            if seats or models:
                accessory = False
                layouts, named = seats or layouts, models or named
            money = re.search(r"\d\s*万?元|另收|另付|加收|加价|另购|收费|免费|基础上增加|附加费|额外费用|差价|"
                              r"费用另计|价格另计", clause)
            required = re.search(r"强制|必须|必选|必装|[需须](?:搭配|加装|选购|购买|另|加价|加收|额外)|"
                                 r"座位(?:附加|额外)?费|座位(?:价格|差价)另计", clause)
            optional = re.search(r"自愿|可另选|可选装|可选配", clause)
            if optional:
                # Selecting the requested layout itself is not an unrelated extra.
                accessory = (not declared_seats(clause[optional.end():])
                             and (not money or optional.start() < money.start()))
            if layouts and (required or (money and not accessory)):
                affected.update((label, seat) for label in named or labels for seat in layouts)
    return affected


def grid_layout_terms(equipment, names, listed):
    """Join fee rows by the table header. A shortened row cannot prove column identity."""
    affected = set()
    for row in equipment:
        if len(row) < 2:
            continue
        label, cells = row[0], row[1:]
        aligned = len(cells) == len(names)
        for index, cell in enumerate(cells):
            if cell in ("无", "—", "-"):
                continue
            if aligned and names[index] not in listed:
                continue
            columns = [names[index]] if aligned else listed
            # Unit may belong to the row header, e.g. "六座差额（元）" and "2,000".
            value = normalize("NFKC", cell).strip()
            if "元" in label and re.fullmatch(r"[+＋]?[\d,]+(?:\.\d+)?", value):
                value += "元"
            affected.update(extra_layout_terms(label + " " + value, columns))
    return affected


def jac_options(names, equipment, note):
    """Join the option package and its equipment marks to named header columns."""
    fields = {"全景天窗": "全景天窗（电动开启+防夹功能）",
              "感应电动尾门": "电动尾门（带记忆+感应）", "副驾电动座椅": "副驾座椅电动4向调节"}
    if not all(f"“{symbol}”表示{meaning}配置" in note
               for symbol, meaning in (("●", "标准"), ("○", "选装"), ("—", "无此"))):
        return None
    columns = {}
    for field in ["选装包", *fields.values()]:
        matches = [row[1:] for row in equipment if row and row[0] == field]
        if len(matches) != 1 or len(matches[0]) != len(names):
            return None
        columns[field] = dict(zip(names, matches[0], strict=True))
    result = {}
    for name in names:
        package = columns["选装包"][name]
        marks = {key: columns[row][name] for key, row in fields.items()}
        if package not in ("无", *fields) or set(marks.values()) - {"●", "○", "—"}:
            continue
        # Never infer that a feature is standard from another trim's optional package.
        if name.startswith("5/6/7座") and set(k for k, v in marks.items() if v == "○") != (
                set() if package == "无" else {package}):
            continue
        result[name] = {"选装包": package, **marks}
    return result


def jac_trims(page, directory):
    def clean(html):
        html = re.sub(r"<!--.*?-->", "", html, flags=re.S)
        return re.sub(r"<(script|style)\b[^>]*>.*?</\1>", "", html, flags=re.S | re.I)
    page, directory = clean(page), clean(directory)
    require("<title>江淮X8 E家 - 江淮汽车官网</title>" in page
            and "<title>全部车型 - 江淮汽车官网</title>" in directory)
    _, spec = page.split("江淮X8 E家产品参数配置表")
    header, equipment = tables(spec)
    title, names, prices = header
    require(title == ["车型(5/6/7座）", "1.5T+DHT"] and prices[0] == "价格（万元）")
    by_trim = unique(list(zip(names, prices[1:], strict=True)))
    # The note supplies a charge for a specific seat choice, not a discount
    # on all variants. Never extend a five-seat baseline to 6/7-only columns.
    notes = [c for row in equipment for c in row if "表上价格为5座价格" in c]
    note, = notes
    fee_clause, = re.finditer(r"(?:^|；)2、对应配置可选6座/7座，表上价格为5座价格，6座/7座价格在5座基础上增加([1-9]\d*)元；(?=3、|$)", note)
    cards = [b for b in directory.split('<div class="item">')
             if "<h6>江淮X8 E家</h6>" in b and 'href="/jhX8Ej/"' in b]
    card, = cards
    matrix = next(tables(card), [])
    require(matrix and matrix[0] == ["配置", "售价"])
    listed = unique(matrix[1:])
    require(set(listed) == {"5/6/7座" + n + "版" for n in ("家享", "家兴", "家和", "家悦")})
    options = jac_options(names, equipment, note) or {}
    other_terms = [note[:fee_clause.start()], note[fee_clause.end():]]
    other_terms.extend(r[0] for r in equipment if len(r) == 1 and r[0] != note)
    unresolved = extra_layout_terms("；".join(other_terms), listed)
    unresolved.update(grid_layout_terms(equipment, names, listed))
    rows = []
    for label, floor in listed.items():
        base = wan(by_trim[label])
        price, = re.findall(r"^([\d.]+)万元\s*起$", floor)
        require(wan(price) == base)
        for seats in (6, 7):
            fee = None if (label, str(seats)) in unresolved else int(fee_clause[1])
            rows.append(dict(trim=f"{label[6:]} {seats}座", power="插混", seats=seats,
                             column=label, base=base, fee=fee, equipment=options.get(label),
                             label="参数表价格", seat_field="座位数", seat_cell=str(seats)))
    return rows


def check_seat_terms(label, value, count, standard=None):
    """Reject unpriced mandatory packages and conflicting default capacity disclosures."""
    key, cell = (re.sub(r"\s+", "", normalize("NFKC", str(x))) for x in (label, value))
    text = key + cell
    require(not re.search(
        r"(?:需|须|要|务必|强制|应当)(?:另行|额外|另外|同时|再|另)?"
        r"(?:增购|购入|购买|加购|订购|选购|加装|选装|选配|支付|付费|补价|补差|搭配|捆绑|绑定)"
        r"|另(?:行)?(?:收费|加收|付费)|必选|差价|加价|补款|增配费|座位费|座椅费", text))
    if re.search(r"(?:可选|选装|选配|○)", key + cell) and "●" not in text and "标配" not in text:
        return
    if capacity_field(key):
        n = cell.translate(str.maketrans("一二三四五六七八九两", "1234567892"))
        require(re.fullmatch(rf"{count}[人位座个]?", n))
    layout = re.search(r"(?:座椅|座位|座席|乘员)(?:布局|排列|排布|布置)", key)
    explicit = re.match(r"^[1-9](?:[+\-][1-9])+(?:[人座]|[一二三四五六七八九]座|$)", key)
    if not layout and not explicit:
        return
    if cell in ("—", "-", "无", "×"):
        return
    found = re.findall(r"(?<![\d+\-])[1-9](?:[+\-][1-9])+(?![\d+\-])", text)
    require(len(found) == 1)
    row_counts = tuple(map(int, re.split(r"[+\-]", found[0])))
    require(sum(row_counts) == count and (standard is None or row_counts == standard))
    require(not declared_seats(text) or declared_seats(text) == {str(count)})


def capacity_field(label):
    """A whole-vehicle seat count, not a row count or seat accessory."""
    key = re.sub(r"\s+", "", normalize("NFKC", label))
    return bool(re.fullmatch(r"(?:核定|额定|最大|整车)?(?:座位数|座椅数|乘员数|载客人数|乘坐人数|乘员人数)"
                             r"(?:量)?(?:\([人座个]\)|/[人座个])?", key))


def capacity_values(cell):
    text = re.sub(r"\s+", "", normalize("NFKC", cell)).translate(
        str.maketrans("一二三四五六七八九两", "1234567892"))
    require(re.fullmatch(r"[1-9][人座个]?(?:[,/、或][1-9][人座个]?)*", text))
    return set(re.findall("[1-9]", text))


def sgmw_trims(car_id, page, state):
    name = SGMW[car_id]
    _, body = state_and_page(page, URLS[car_id], name)
    car, = [c for c in state if isinstance(c, dict) and "marketNaming" in c
            and lookup(state, c["id"]) == car_id]
    require(lookup(state, car["marketNaming"]) == name and lookup(state, car["isOnSale"]) == 1
            and lookup(state, car["enableStatus"]) == 1 and lookup(state, car["isDelete"]) == 0)
    detail = lookup(state, car["vehicleConfigDetails"])
    require(lookup(state, detail["vehicleId"]) == car_id)
    groups = json.loads(lookup(state, detail["configDetails"]), object_pairs_hook=unique)
    fields = [(r["name"], r["value"]) for group in groups for r in group["value"]]
    html, = re.findall(r'<table class="config-table"[^>]*>(.*?)</table>', body, re.S)
    grid, = tables("<table>" + html + "</table>")

    def row(key):
        actual, = [r[1:] for r in grid if r[0] == key]
        expected, = [v for k, v in fields if k == key]
        require(actual and actual == expected)
        return actual

    names = row("车型" if car_id == 265 else "车型配置")
    require(len(names) == len(set(names)) and all(names))
    seat_key = "乘员数（人）" if car_id == 265 else "车身结构"
    price_key = "官方指导价（元）" if car_id == 265 else "上市指导价"
    columns = [names, row(price_key), row(seat_key)]
    if car_id == 328:
        columns.extend([row("座位数（个）"), row("能源类型")])
    if car_id == 265:
        columns.append(row("动力形式"))
    # Extra capacity fields may appear on either page after a catalogue change.
    # Require both pages and the primary body/capacity cell to agree column by column.
    keys = {key for key, _ in fields} | {r[0] for r in grid}
    counts = [row(key) for key in keys if capacity_field(key) and key != seat_key]
    require(all(len(values) == len(names) for values in counts))
    result = []
    for index, (trim, amount, chair, *extras) in enumerate(zip(*columns, strict=True)):
        if car_id == 329 and trim.startswith("1.5T "):
            continue  # shared table also includes petrol variants
        if car_id == 265:
            require(extras == ["纯电动"] and trim.startswith("纯电版 ") and re.fullmatch(r"[1-9]\d{4,5}", amount))
            require(re.fullmatch(r"[1-9](?:，[1-9])*", chair))
            seats = int(chair) if chair.isdecimal() else None
            power, price = "纯电", int(amount)
        else:
            require(amount.endswith("万元"))
            price = wan(amount[:-2])
            n, = re.findall(r"^5门([1-9])座(?:SUV|MPV)$", chair)
            seats = int(n)
            if car_id == 328:
                require(extras == [n, "插电式混合动力"] and "六座" in trim and seats == 6)
                power = "插混"
            else:
                power = trim.split()[0]
                require(power in ("插混", "纯电"))
        possible = {str(seats)} if seats is not None else capacity_values(chair)
        require(declared_seats(trim) <= possible)
        require(all(capacity_values(values[index]) == possible for values in counts))
        result.append(dict(trim=trim, power=power, seats=seats, column=trim, base=price,
                           label=price_key, seat_field=seat_key, seat_cell=chair))
    require(result)
    return result


def check_family():
    urls = (CATALOG, *URLS.values(), JAC, JAC_MODELS)
    with ThreadPoolExecutor(max_workers=4) as pool:
        pages = dict(zip(urls, pool.map(fetch, urls)))
    checked = datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")
    models = {}
    for key, name in [*SGMW.items(), (None, "江淮X8 E家")]:
        source, catalog = (URLS[key], CATALOG) if key else (JAC, JAC_MODELS)
        item = models[name] = dict(source=source, directory=catalog, status="unverified")
        error = pages[source][1] or pages[catalog][1]
        if error:
            item["reason"] = error
            continue
        try:
            detail, listing = pages[source][0], pages[catalog][0]
            if key:
                state, _ = state_and_page(listing, catalog, "五菱银标")
                item["trims"] = sgmw_trims(key, detail, state)
            else:
                item["trims"] = jac_trims(detail, listing)
            item["brand"] = BRANDS[name]
            item["status"] = "ok"
        except ERRORS:
            item["reason"] = "目录、车型、版型、座位、价格或脚注待核"
    status = "ok" if all(x["status"] == "ok" for x in models.values()) else "unverified"
    return dict(status=status, source=CATALOG, checked_at=checked, models=models)


def shortlist(report, budget, **seats):
    candidates = []
    for model, item in report["models"].items():
        if item["status"] != "ok":
            continue
        for t in item["trims"]:
            identity = dict(model=model, trim=t["trim"], power=t["power"], lookup_id=report["checked_at"])
            meta = dict(identity, url=item["source"], kind="current_official_body")
            proof = dict(identity, official_hosts=[urlsplit(item["source"]).hostname],
                         price=dict(meta, value=t["base"], excerpt=t["label"] + str(t["base"]) + "元"),
                         seats=dict(meta, value=t["seats"], excerpt=t["seat_field"] + t["seat_cell"]))
            if "fee" in t:
                proof["required_options"] = [] if t["fee"] is None else [dict(meta, option=str(t["seats"]) + "座",
                    value=t["fee"], excerpt=f"选装价{t['fee']}元")]
            if "equipment" in t:
                proof["equipment"] = t["equipment"]
            candidates.append(proof)
    result = screen(candidates, budget, **seats)
    for group, rows in result.items():
        compact = []
        for r in rows:
            row = dict(model=r["model"], trim=r["trim"], power=r["power"], seats=r["seats"]["value"],
                       base=r["price"]["value"], basis=r["price_label"])
            if "configured_price" in r:
                row.update(total=r["configured_price"], seat_fee=r["configured_price"] - row["base"])
            if "budget_remaining" in r:
                row["balance"] = r["budget_remaining"]
            if group == "eligible":
                margin = row["balance"]
                row["option_limit"] = (f"净加价≤{margin}元仍在预算内，从{margin + 1}元起超预算（按整元）"
                                       if margin else "刚好到上限，净加价必须为0元或更低")
            if "equipment" in r:
                row["equipment"] = r["equipment"]
            if "reasons" in r:
                row["reasons"] = r["reasons"]
            if r["seats"]["excerpt"].startswith("车身结构"):
                row["body"] = r["seats"]["excerpt"].removeprefix("车身结构")
            if row["seats"] is None:
                row["seat_options"] = r["seats"]["excerpt"]
            compact.append(row)
        result[group] = compact
    return result


def _seat_counts(included):
    by_seats = {}
    for row in included:
        seats = str(row["seats"])
        by_seats[seats] = by_seats.get(seats, 0) + 1
    return by_seats


def eligible_series(rows):
    """Group verified combinations by the canonical series in this reader's catalogue."""
    included = [r for r in rows if r.get("bucket", "eligible") == "eligible"]
    by_brand = {}
    for row in included:
        model = row["model"]
        layouts = by_brand.setdefault(BRANDS[model], {}).setdefault(model, {})
        seat = str(row["seats"])
        layouts[seat] = layouts.get(seat, 0) + 1
    by_seats = _seat_counts(included)
    count = sum(len(models) for models in by_brand.values())
    split = "、".join(f"{n}座{v}组" for n, v in sorted(by_seats.items()))
    summary = f"本表乘用车入围{count}个车系，共{len(included)}组版型与座位组合"
    return dict(series_count=count, combinations=len(included), by_seats=by_seats,
                by_brand=by_brand, summary=summary + (f"（{split}）。" if split else "。"))


def summary_counts(result):
    """Count only verified configurations. One trim offered with two layouts counts twice."""
    included = result["eligible"]
    return dict(eligible=len(included), models=len({r["model"] for r in included}),
                by_seats=_seat_counts(included), pending=len(result["pending"]), excluded=len(result["excluded"]))


def seat_scope(entries, unit, other_reader):
    """Describe only the reported eligible and pending rows, without changing evidence."""
    counts = {}
    for power, bucket in entries:
        counts.setdefault(power, dict(eligible=0, pending=0))[bucket] += 1
    details = "，".join(f"{power}入围{n['eligible']}{unit}、待核{n['pending']}{unit}"
                       for power, n in sorted(counts.items()))
    totals = details or "该范围内暂无可统计的入围或待核项"
    return (f"{totals}。未核页面不能据此排除。只比较点名款时须用 --only 限定名单。首句和结尾均限定类别与范围，勿称全市场或跨类别唯一。按动力和座位分别推荐。核载人数不能证明可少用第三排。没有偏好时不代设偏好。"
            f"追问即使指代不明，也先按最新条件重查前轮涉及的各表。若前轮用过 {other_reader}，本轮也须重跑并保留完整结果。")


def by_model(result, *, include_body_fields=True, include_fee=True):
    """Only count over-budget rows with a confirmed matching seat layout."""
    groups = {}
    for bucket, rows in result.items():
        for row in rows:
            group = groups.setdefault(row["model"], dict(eligible=[], over_budget=[],
                                                          layout_mismatch=0, unconfirmed=0))
            if bucket == "eligible":
                dest = "eligible"
            elif "核定座位数不符合要求" in row["reasons"]:
                group["layout_mismatch"] += 1
                continue
            elif (bucket == "excluded" and row.get("balance", 0) < 0
                  and row["seats"] is not None
                  and all(reason.endswith("超预算") for reason in row["reasons"])):
                dest = "over_budget"
            else:
                group["unconfirmed"] += 1
                continue
            entry = dict(trim=row["trim"], power=row["power"], seats=row["seats"],
                         yuan=row.get("total", row["base"]), balance=row["balance"])
            if include_fee:
                entry["seat_fee_included_yuan"] = row.get("seat_fee")
            if include_body_fields:
                # A body cell describes this trim only. This reader checks neither
                # the row distribution nor whether the second row has separate seats.
                entry.update(body=row.get("body"), seat_layout=None, independent_second_row=None)
            group[dest].append(entry)
    return groups


def model_key(name):
    compact = re.sub(r"\s+", "", normalize("NFKC", name)).lower()
    return re.sub(r"^五菱(?=星光|扬光|宏光)", "", compact)


def trim_key(name):
    value = re.sub(r"\s+", "", normalize("NFKC", name)).lower().replace("公里", "km")
    return re.sub(r"([一二三四五六七八九])座", lambda m: str("一二三四五六七八九".index(m[1]) + 1) + "座", value)


def named_rows(rows, only, seats):
    """Resolve each name within its own model. Never broaden a missing or ambiguous name."""
    selected, unresolved = [], []
    for index, (model, trim) in enumerate(only, 1):
        key = trim_key(trim)
        candidates = [r for r in rows if model_key(r["model"]) == model_key(model)]
        matches = [r for r in candidates if key and trim_key(r["trim"]) == key]
        if not matches and seats and key and not declared_seats(key):
            # A layout in the request may be expressed separately from the trim.
            matches = [r for r in candidates if r["seats"] == seats
                       and trim_key(r["trim"]).replace(str(seats) + "座", "") == key]
        if not matches or len({(r["model"], r["trim"]) for r in matches}) != 1:
            unresolved.append(index)
            continue
        for row in sorted(matches, key=lambda r: r.get("column", 0)):
            if row not in selected:
                selected.append(row)
    return selected, unresolved


def fee_evidence(row):
    if "seat_fee" in row:
        return f"座位加价{row['seat_fee']}元已计入本行总价"
    if row["model"] == "江淮X8 E家":
        return "座位加价条件待核，不能按基础价入围"
    return "只核到本版列价"


def power_rows(rows):
    """One-based positions in this response, not the original manufacturer columns."""
    choices = {key: [] for key in ("纯电", "插混", "增程")}
    for position, row in enumerate(rows, 1):
        if row["bucket"] == "eligible":
            choices[row["power"]].append(position)
    return choices


def named_report(report, only, passenger=False):
    """Project fresh rows before computing any counts, including conditional power choices."""
    buckets = ("eligible", "pending", "excluded")
    flat = []
    if passenger:
        for model, item in report["models"].items():
            for bucket in buckets:
                for row in item.get(bucket, []):
                    detail = dict(row, model=model, power=item["power"], bucket=bucket, source=item["source"],
                                  model_reasons=item["reasons"])
                    if bucket == "excluded":
                        detail["balance"] = report["filters"]["budget"] - row["yuan"]
                    flat.append(detail)
    else:
        flat = [dict(row, bucket=bucket, source=report["sources"][row["model"]]["source"])
                for bucket in buckets for row in report[bucket]]
    rows, missing = named_rows(flat, only, report["filters"]["seats"])
    if passenger:
        for row in rows:
            row["same_name_columns"] = sorted(r["column"] for r in flat
                                               if (r["model"], r["trim"]) == (row["model"], row["trim"]))
    for row in rows:
        row["fee_evidence"] = fee_evidence(row)
    choices = power_rows(rows)
    counts = {b: sum(row["bucket"] == b for row in rows) for b in buckets}
    by_power = {power: len(indexes) for power, indexes in choices.items() if indexes}
    category = "本表" if passenger else "乘用车"
    limit = "、".join(f"{k}{len(v)}项" for k, v in choices.items())
    status = "已匹配部分" if missing else "点名名单"
    return dict(status="unverified" if missing else "ok", checked_at=report["checked_at"],
                filters=report["filters"], seat_scope=seat_filter_label(**report["filters"]),
                only=only, rows=rows, unresolved=missing,
                counts=counts, eligible_by_power=by_power, eligible_rows_by_power=choices,
                **({} if passenger else dict(eligible_series=eligible_series(rows))),
                scope=f"{category}{status}入围数为{limit}。按动力只取 eligible_rows_by_power 对应的 rows 行，从1开始。"
                      "空数组表示没有已核入围项，待核另列。禁止补入全表、其他续航、同系列或另一个车系。"
                      "只核到本版列价时省略座位费，不写免费、已含或另付。只有本行有 seat_fee 才能写该加价已计入。"
                      "同名列按座位分别说明，未匹配的请求序号见 unresolved，须澄清或重查。"
                      "balance 为裸车预算减车价，元。零为刚好，负数为超出。total 已含 seat_fee，不能重复加。"
                      "只按厂家列价初筛，订单、当地接单和选装条件另核。"
                      "不能用核载人数推断哪排可以不用。同名客车按列号、用途、乘员数及价格分别核对。")


def add_named_option(parser):
    parser.add_argument("--only", nargs=2, action="append", metavar=("车系", "版型"),
                        help="按具名列限定推荐范围，每款重复一次。车系和版型分别加引号，同名客车保留各列。")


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
    report = check_family()
    try:
        result = shortlist(report, **args)
    except ValueError as exc:
        parser.error(str(exc))
    sources = {name: {k:v for k,v in data.items() if k != "trims"} for name,data in report["models"].items()}
    if only:
        selected = named_report(dict(filters=args, sources=sources, checked_at=report["checked_at"], **result), only)
        print(json.dumps(selected, ensure_ascii=False, separators=(",", ":")))
        return int(selected["status"] != "ok")
    entries = ((row["power"], bucket) for bucket in ("eligible", "pending") for row in result[bucket])
    scope = seat_scope(entries, "组", "wuling_passenger.py")
    print(json.dumps(dict(status=report["status"], checked_at=report["checked_at"], filters=args,
        seat_scope=seat_filter_label(**args),
        counts=summary_counts(result), eligible_series=eligible_series(result["eligible"]),
        by_model_version=3, by_model=by_model(result),
        scope=f"仅统计本表乘用车候选，客车另列。{scope}"
              "金额为人民币元。按 eligible_series.summary 报本表入围数，by_brand 按品牌、车系、座位列出组合数。跨表按品牌和车系去重，动力或座位不同仍属同一车系；组合另计。预算内但座位待核的行不放在超预算段。"
              "按 by_model 逐车系核对。seat_fee_included_yuan 仅指本行 yuan 已含的座位费，空值只报本版列价，不能说座位费免费、已含或另付。通用询价不带入某款收费。over_budget 只含所需座位的超预算版型。比较各版分别列余额。重查后车型指代仍不清时只问具体版型，不展开报价或判断能否买到。指导价或参数表初筛，当地接单、选装和成交另核。"
              "车身结构只引本版 body。seat_layout 是座椅排列，independent_second_row 是二排独立座椅。null 表示初筛未核，未问则省略，不能沿用别款。人数、滑动调节、独立扶手均不能证明独立座椅。"
              "选装只用同版 equipment，●标配、○选装、—无此配置，空值待核，净价另查。回答加价条件照录 option_limit。余额为可接受的净加价上限。江淮按目录与参数表同名列取五座基价，按表下注2叠加一次座位费用。另有布局收费条件或未证实同价的多座位列留待核。",
        sources=sources, **result), ensure_ascii=False, separators=(",", ":")))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
