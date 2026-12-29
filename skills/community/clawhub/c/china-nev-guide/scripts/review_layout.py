"""Live check of the first two rows in named seven-seat configurations."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import re

import family_seats as family

SOURCES = {family.SGMW[i]: (family.URLS[i], family.CATALOG, i) for i in (329, 265)}
SOURCES["江淮X8 E家"] = (family.JAC, family.JAC_MODELS, None)
# A seat split, capacity, or count from a second field must be reconciled
# before changing an answer. Accessories and seat adjustment axes are not seats.
LAYOUT_FIELD = re.compile(r"^(?:座椅布局|座位布局|座位排列|座椅排列|"
                          r"(?:第?[一二三四1234]|前|后)排(?:[0-9]|座椅$|座位数|座椅数|乘员数|"
                          r"乘员人数|载客人数|乘坐人数|可坐人数|人数))")
JAC_LEGEND = "“●”表示标准配置，“○”表示选装配置，“—”表示无此配置"


def layout_field(label):
    compact = re.sub(r"\s+", "", family.normalize("NFKC", label))
    return family.capacity_field(compact) or bool(LAYOUT_FIELD.match(compact))


def sgmw_grid(key, page, state):
    """Read the exact same named column from visible cells and the catalogue matrix."""
    _, body = family.state_and_page(page, family.URLS[key], family.SGMW[key])
    html, = re.findall(r'<table class="config-table"[^>]*>(.*?)</table>', body, re.S)
    # The 730 uses one merged section heading between groups, never as a value.
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", html, re.S):
        if re.search(r"<t[dh]\b[^>]*\b(?:rowspan|colspan)\b", row, re.I):
            family.require(re.fullmatch(r'\s*<th class="table-body-head-inner" colspan="\d+"[^>]*>'
                                        r'(?:(?!</?t[hd]).)*</th>\s*', row, re.S))
    grid, = family.tables("<table>" + html + "</table>")
    car, = [c for c in state if isinstance(c, dict) and "marketNaming" in c
            and family.lookup(state, c["id"]) == key]
    detail = family.lookup(state, car["vehicleConfigDetails"])
    config = json.loads(family.lookup(state, detail["configDetails"]), object_pairs_hook=family.unique)
    fields = [r for g in config for r in g["value"]]
    header = "车型配置" if key == 329 else "车型"
    labels = ("座椅布局",) if key == 329 else ("乘员数（人）", "第二排座椅", "第三排座椅")
    names, = [r[1:] for r in grid if r[0] == header]
    for keys in ([r[0] for r in grid], [r["name"] for r in fields]):
        # sgmw_trims already reconciled additional whole-vehicle counts.
        observed = [k for k in keys if layout_field(k) and (k in labels or not family.capacity_field(k))]
        family.require(sorted(observed) == sorted(labels))
    cells = {}
    for label in labels:
        shown, = [r[1:] for r in grid if r[0] == label]
        catalogue, = [r["value"] for r in fields if r["name"] == label]
        family.require(len(shown) == len(names) and shown == catalogue)
        cells[label] = shown
    if "remark" in detail:
        note = family.lookup(state, detail["remark"])
        family.require(not re.search(r"座椅布局|座位排列|第?[一二三四1234]排(?:座椅|座位|乘员|人数|[0-9])",
                                     family.normalize("NFKC", note)))
    return names, cells


def jac_grid(page):
    """The label may span two columns. A shared value is not a named trim cell."""
    page = re.sub(r"<!--.*?-->|<(script|style)\b[^>]*>.*?</\1>", "", page, flags=re.S | re.I)
    _, spec = page.split("江淮X8 E家产品参数配置表")
    header, equipment = family.tables(spec)
    names = header[1]
    note, = [r[0] for r in equipment if len(r) == 1 and "表上价格为5座价格" in r[0]]
    family.require(JAC_LEGEND in note and not re.search(r"第二排|第三排|座椅布局", note))
    rows = [r for r in equipment if layout_field(r[0])]
    second, = [r for r in rows if re.fullmatch(r"第二排[1-9](?:/[1-9])*个座(?:\(六座前后滑动，靠背角度可调\))?", r[0])]
    third, = [r for r in rows if re.fullmatch(r"第三排[1-9]个座", r[0])]
    family.require(len(rows) == 2 and len(second) == len(third) == len(names) + 1)
    for raw in re.findall(r"<tr\b[^>]*>(.*?)</tr>", spec, re.S):
        tags = re.findall(r"<t[dh]\b([^>]*)>(.*?)</t[dh]>", raw, re.S)
        values = [family.visible(cell) for _, cell in tags]
        if values in (names, second, third):
            offset = 0 if values == names else 1
            family.require(all(not re.search(r"\b(?:colspan|rowspan)\b", attrs, re.I)
                               for attrs, _ in tags[offset:]))
    return names, {r[0]: r[1:] for r in (second, third)}


def bench_count(cell):
    """Do not read adjustment axes, armrests or option marks as seat counts."""
    match = re.fullmatch(r"([一二三四1-4])(?:联体|连体|独立)(?:，(?:可折叠|可翻转|带内侧扶手|角度调节|前后滑动))*", cell)
    family.require(match)
    return int(match[1]) if match[1].isdigit() else "一二三四".index(match[1]) + 1


def split_rows(key, cells, total):
    if key == 329:
        value = cells["座椅布局"]
        family.require(re.fullmatch(r"[1-9]-[1-9]-[1-9]", value))
        first, second, third = map(int, value.split("-"))
        family.require(first + second + third == total)
    elif key == 265:
        second, third = bench_count(cells["第二排座椅"]), bench_count(cells["第三排座椅"])
        first = total - second - third
        family.require(first > 0)
    else:
        family.require(all(mark in ("●", "●（5座无）") for mark in cells.values()))
        middle, rear = cells
        choices = [int(n) for n in re.findall("[1-9]", middle.split("个座")[0])]
        third = int(re.fullmatch(r"第三排([1-9])个座", rear)[1])
        family.require(all(total - third - n > 0 for n in choices))
        if len(choices) != 1:
            return None, total - third
        second, = choices
        first = total - second - third
    return [first, second, third], total - third


def third_row_bounds(total, front, people):
    """Keep the driver in front. Only the combined first two rows need be known."""
    family.require(all(type(n) is int for n in (total, front, people))
                   and 2 <= front < total and 1 <= people <= total)
    low = max(0, people - front)
    high = min(total - front, people - 1)
    # Filling the back up to its feasible limit leaves the most vacancies in front.
    occupied = people - high
    example = dict(first_two=occupied, third=high) if occupied < front else None
    return low, high, example


def review_model(name, pages):
    source, directory, key = SOURCES[name]
    result = dict(status="unverified", source=source, directory=directory, rows=[])
    page, detail_error = pages[source]
    listing, catalog_error = pages[directory]
    if detail_error or catalog_error:
        result["reason"] = detail_error or catalog_error
        return result
    try:
        if key is None:
            trims = family.jac_trims(page, listing)
            names, cells = jac_grid(page)
        else:
            state, _ = family.state_and_page(listing, directory, "五菱银标")
            trims = family.sgmw_trims(key, page, state)
            names, cells = sgmw_grid(key, page, state)
        family.require(len(set(names)) == len(names) and all(names))
    except family.ERRORS:
        result["reason"] = "目录、具名列、座位依据或排列字段有缺失或冲突"
        return result
    for trim in trims:
        if trim["seats"] != 7:
            continue
        row = dict(trim=trim["trim"], power=trim["power"], seats=trim["seats"],
                   header=trim["column"], status="unverified")
        result["rows"].append(row)
        try:
            index = names.index(trim["column"])
            evidence = {label: values[index] for label, values in cells.items()}
            row.update(column=index + 1, cells=evidence)
            if key is not None:
                row["capacity_cell"] = {trim["seat_field"]: trim["seat_cell"]}
            layout, front = split_rows(key, evidence, trim["seats"])
            low, high, example = third_row_bounds(trim["seats"], front, 6)
            row.update(status="ok", layout=layout, first_two_seats=front,
                       six_in_first_two=low == 0, third_row_min_for_six=low,
                       third_row_max_for_six=high, front_vacancy_example_for_six=example)
        except family.ERRORS:
            row["reason"] = "本列座椅排列未确认，需核对具体版型"
    if not result["rows"]:
        result["reason"] = "未取得核定七座的同版型依据"
    elif all(row["status"] == "ok" for row in result["rows"]):
        result["status"] = "ok"
    return result


def review():
    urls = dict.fromkeys(url for source, directory, _ in SOURCES.values() for url in (source, directory))
    with ThreadPoolExecutor(max_workers=4) as pool:
        pages = dict(zip(urls, pool.map(family.fetch, urls)))
    when = datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")
    models = {name: review_model(name, pages) for name in SOURCES}
    return dict(checked_at=when, status="ok" if all(m["status"] == "ok" for m in models.values()) else "unverified",
                scope="仅核对本次目录与配置表同名的新能源七座组合。列号从首个版型算 1。"
                      "前两排席位合计按同列核载减第三排人数计算。layout 为空表示未确认每一排人数。"
                      "六人含驾驶员。按容量核算第三排实坐人数上下限。前两排也能留空位时，"
                      "front_vacancy_example_for_six 给出前两排合计和第三排各坐几人的例子。"
                      "不据此推断儿童座椅、乘坐舒适性、当地接单或价格。", models=models)


if __name__ == "__main__":
    report = review()
    print(json.dumps(report, ensure_ascii=False, separators=(",", ":")))
    raise SystemExit(0 if report["status"] == "ok" else 1)
