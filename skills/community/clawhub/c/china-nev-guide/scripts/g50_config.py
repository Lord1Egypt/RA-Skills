"""Read the current MAXUS G50 PHEV page, linked files and configuration table."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import hashlib
from http.client import HTTPException
import json
import re
from urllib.request import Request, urlopen

from family_seats import check_seat_terms


BASE = "https://www.saicmaxus.com"
SOURCE = BASE + "/car/g50phev.shtml"
DETAIL = BASE + "/configure?seriesId=82"
API = BASE + "/api/queryCarModel"
MODEL = "G50混动"
# Visual readings in tests/market-samples-2026-12-26.json and
# tests/g50-directory-2026-12-28.json. A URL alone never activates a reading.
# Columns: name, yuan if verified, alternative seven-seat layout, location, comparison-table ID.
SHEETS = {
    "G50混动配置表": (
        BASE + "/uploads/month_202607/files/608bd87d1914ec10bfd5989837d3159e.png",
        "35241685a4430863a1d0f5e69240b52fce78c523723934a0068d0068c808f0ec",
        (("领航版", 139800, True, "主表第1列及配置详情2080", 2080),
         ("旗舰版", 149800, True, "主表第2列及配置详情2081", 2081))),
    "G50混动行政版配置表": (
        BASE + "/uploads/month_202609/files/dd2ea53576dbb698361476a968c3c1ef.pdf",
        "c93079c728b144832c5aade5d0ca0ea8934d6c6842f60e07031f5340b4207522",
        (("行政版", 136800, True, "行政版第1页售价、座椅布局", None),)),
    "G50混动臻享版配置表": (
        BASE + "/uploads/month_202608/files/0bd3bb4b8e2cde5a2b476385b478e4c2.pdf",
        "98fb3e6bb6cfc839148daa25b00a46be155cf25f34adb7127f95a9bdd5c78054",
        (("臻享版", 198900, False, "臻享版第1页厂商指导价、动力、座位数及第3页座椅配置", None),)),
    "G50混动奢享版 配置表": (
        BASE + "/uploads/month_202612/files/75f8c400b5e6fa2b3d2f9ffe99ed009d.pdf",
        "d9b0abc0ba127e0e35d1d273a6344173c8dfe93458a271d7da424d6b2408d9d2",
        (("奢享版", None, False, "第 1 页表头下方第 1、2 行", None),)),
    "G50混动舒适版 配置表": (
        BASE + "/uploads/month_202612/files/5e8b7706c38ec48976c8e2ab3970e941.pdf",
        "415f8e7dec1fd6e9f4c8d62bfba9bc1ad6efe3e503a611bb92fa7e31a70f6046",
        (("舒适版", None, False, "第 1 页表头下方第 1、2 行", None),)),
}
UNPRICED = {
    "奢享版": ("指导价", "166800 万", "单位与数值组合异常，不擅自改为元或推定小数点。"),
    "舒适版": ("车辆指导价", "155800", "表内该栏未标明货币单位，须另查同版原文。"),
}
SOURCES = [SOURCE, *(v[0] for v in SHEETS.values()), DETAIL, API]
ERRORS = (KeyError, TypeError, ValueError, AttributeError, IndexError, RecursionError)
ORDER_NOTE = ("能否直接下单待确认。预约试驾或没找到订购入口都不足以判断接单状态。"
              "请让当地门店按本次版型及座位布局书面确认年款、接单、选装净加价和裸车总价。")


def require(condition):
    if not condition:
        raise ValueError("官网字段缺失或不一致")


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def fetch(url):
    body = b'{"series_id":"82"}' if url == API else None
    headers = {"Cache-Control": "no-cache"}
    if body:
        headers["Content-Type"] = "application/json"
    try:
        with urlopen(Request(url, data=body, headers=headers), timeout=15) as response:
            require(response.geturl() == url and response.status == 200)
            data = response.read(5_000_001)
            require(0 < len(data) <= 5_000_000)
            return data
    except (HTTPException, OSError, ValueError):
        return b""


def directory(raw):
    page = re.sub(r"<!--.*?-->", "", raw.decode(), flags=re.S)
    require("<title>G50混动_" in page and "采用全新插混系统" in page)
    section, = re.findall(r'<div class="module configuration"[^>]*>(.*?)</div>', page, re.S)
    require("<h2>车型配置</h2>" in section and "<h3>G50混动</h3>" in section)
    require(re.findall(r"<b>([^<]*)</b>", section) == ["领航版"])
    price, = re.findall(r"<label>官方指导价</label>\s*<span><em>([\d,]+)</em> 元</span>", section)
    require(price == format(SHEETS["G50混动配置表"][2][0][1], ","))
    links = [(url, text) for _, url, text in re.findall(
        r"""<a\b[^>]*?\shref\s*=\s*(["'])([^"']+)\1[^>]*>(.*?)</a>""", section, re.S)]
    require([u for u, label in links if label.startswith("更多配置详情")] == [DETAIL.removeprefix(BASE)])
    # A changed title or URL affects its own attachment. A new, unrelated file
    # must not remove previously checked columns or authorize fetching a new URL.
    titles = {"".join(label.split()): label for label in SHEETS}
    owners = {spec[0]: label for label, spec in SHEETS.items()}
    matched, pending = set(), {}
    for url, text in links:
        title = "".join(re.sub(r"<[^>]*>", "", text).split())
        if ("配置表" not in title and "/uploads/" not in url
                and not re.search(r"\.(?:pdf|png|jpe?g|xlsx?)(?:[?#]|$)", url, re.I)):
            continue
        label, owner = titles.get(title), owners.get(url)
        if label and owner == label and label not in matched:
            matched.add(label)
        elif label or owner:
            for key in {label, owner} - {None}:
                pending[key] = "配置表名称或链接已变化或重复，须重核此表。"
        else:
            pending["新增附件"] = "目录含未核对的新附件，已核列不代表全部版型。"
    for label in SHEETS:
        if label not in matched:
            pending.setdefault(label, "本轮官网目录未找到对应配置表，旧附件不能沿用。")
    return pending


def seating(layout, alternatives):
    """Keep capacity next to its own row counts, including distinct optional layouts."""
    def describe(counts):
        return "+".join(map(str, counts)) + f"（{sum(counts)}座）"

    text = "标配 " + describe(layout)
    options = [dict(layout=counts, seats=sum(counts)) for counts in alternatives]
    text += "，可选 " + "、".join(map(describe, alternatives)) if options else "，其他布局待核"
    # Preserve the original single option for callers comparing a particular layout.
    first = options[0] if options else {}
    return dict(layout=layout, seats=sum(layout), options=options, seat_text=text,
                optional_layout=first.get("layout"), optional_seats=first.get("seats"),
                option_net_yuan=None)


def priced_row(name, url, position, price, optional, code, budget):
    alternatives = [[2, 3, 2]] if optional else []
    if code is not None:
        # Only the two live columns checked by details() establish this extra option.
        alternatives.append([2, 3])
    return dict(trim=name, power="插混", **seating([2, 2, 3], alternatives),
                price_yuan=price, balance_yuan=budget-price,
                price_label="官方指导价" if code else "厂商指导价" if name == "臻享版" else "售价",
                source=url, position=position)


def unpriced_row(name, url, position):
    label, text, reason = UNPRICED[name]
    return dict(trim=name, power="插混", **seating([2, 2, 3], [[2, 3]]),
                price_label=label, price_text=text, reason=reason,
                price_yuan=None, balance_yuan=None, source=url, position=position)


def full_digest(rows, unpriced):
    """Summarize all checked evidence before restricting the printed selection."""
    attachments = {url: sha for url, sha, _ in SHEETS.values()}
    prices = {row["trim"]: {k: v for k, v in row.items() if k != "balance_yuan"} for row in rows}
    layouts = {row["trim"]: row for row in unpriced}
    raw = json.dumps([SOURCES, attachments, prices, layouts],
                     ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def selected_pending(pending, only):
    """Explain missing requested columns without naming other trims in error messages."""
    owners = {name: key for key, (_, _, cols) in SHEETS.items() for name, *_ in cols}
    selected = {}
    relevant = set()
    for name in only:
        if name not in owners:
            selected[name] = "未核到该完整名称，请确认版型全称。"
        elif owners[name] in pending:
            selected[name] = pending[owners[name]]
            relevant.add(owners[name])
    if "车型页" in pending:
        selected["车型页"] = pending["车型页"]
    elif pending.keys() - relevant:
        selected["目录"] = "部分配置表或目录待核。仅采用本次点名且已核实的列。"
    return selected


def details(pages):
    html = re.sub(r"<!--.*?-->", "", pages[DETAIL].decode(), flags=re.S)
    scripts = re.findall(r'<script\b[^>]*src="(/pc/static/js/(?:chunk-common|configure)\.js\?v=\d+)"', html)
    require(len(scripts) == 2 and len(set(s.split("?")[0] for s in scripts)) == 2)
    common, app = [pages[BASE + s].decode() for s in sorted(scripts)]
    require('"/api/queryCarModel"' in common and ".queryCarModel({series_id:this.seriesId})" in app)
    require("● 标准配置" in app and "○ 可选配置" in app)
    doc = json.loads(pages[API], object_pairs_hook=unique)
    data = doc["data"]
    require(doc["status"] == 1 and data["car_info"]["series_name"] == MODEL)
    require(not re.search("座椅|布局|座位|加价|另付|另收", data["car_info"]["configure_remark"]))
    check_seat_terms("备注", data["car_info"]["configure_remark"], 7)
    columns = SHEETS["G50混动配置表"][2]
    require(data["category"] == {MODEL: [dict(id=x[4], name=x[0]) for x in columns]})
    for model, (name, yuan, _, _, code) in zip(data["list"], columns, strict=True):
        require(model["model_id"] == code and model["series_id"] == 82 and model["model_name"] == name
                and model["model_version"] == MODEL and model["status"] == 1 and model["is_deleted"] == 0
                and model["model_msrp_text"] == "官方指导价" and model["model_msrp"] == str(yuan))
        sections = unique([(g["name"], g["list"]) for g in model["model_configuration"]])
        for group, items in sections.items():
            if group != "座椅布局":
                for item in items:
                    check_seat_terms(item["field"], item["value"], 7, (2, 2, 3))
        engine = unique([(c["field"], c["value"]) for c in sections["基础参数"]])
        require([engine[k] for k in ("发动机排量", "CLTC纯电续航（km）", "馈电油耗（L/100km）", "交流慢充")]
                == ["1.5L", "115", "5.4", "●"])
        require(not any(re.search("座位数|乘员数|座椅布局|能源类型", k) for k in engine))
        seats = unique([(c["field"], c["value"]) for c in sections["座椅布局"]])
        require(seats == {"2+3 五座（檀木黑）": "○", "2+2+3 七座（星空黑）": "●", "2+3+2 七座（檀木黑）": "○"})


def check(budget, only=None):
    require(type(budget) is int and budget > 0)
    if only is None:
        only = []
    require(isinstance(only, (list, tuple)) and all(isinstance(name, str) and name.strip() for name in only))
    only = list(dict.fromkeys(only))
    rows, unpriced = [], []
    with ThreadPoolExecutor(max_workers=6) as pool:
        pages = dict(zip(SOURCES, pool.map(fetch, SOURCES)))
        try:
            pending = directory(pages[SOURCE])
        except ERRORS:
            pending = {"车型页": "车型、配置表目录或主推列已变化或无法核实，重新核对当前附件。"}
        else:
            # Only request the two official JS resources, never execute downloaded code.
            urls = [BASE + x for x in re.findall(
                r'<script\b[^>]*src="(/pc/static/js/(?:chunk-common|configure)\.js\?v=\d+)"',
                pages[DETAIL].decode(errors="replace"))]
            if len(urls) == 2:
                pages.update(zip(urls, pool.map(fetch, urls)))
            for label, (url, expected, columns) in SHEETS.items():
                if label in pending:
                    continue
                if hashlib.sha256(pages[url]).hexdigest() != expected:
                    pending[label] = "附件缺失或内容变化，需重新核对完整原文。"
                    continue
                if label == "G50混动配置表":
                    try:
                        details(pages)
                    except ERRORS:
                        pending[label] = "主表与在线配置详情的版型、动力、座椅或价格未能相互印证。"
                        continue
                for name, price, optional, position, code in columns:
                    if price is None:
                        unpriced.append(unpriced_row(name, url, position))
                        continue
                    rows.append(priced_row(name, url, position, price, optional, code, budget))
    if only:
        pending = selected_pending(pending, only)
    receipt = {} if pending else {"verified_sha256": full_digest(rows, unpriced)}
    if only:
        rows = [row for row in rows if row["trim"] in only]
        unpriced = [row for row in unpriced if row["trim"] in only]
    return dict(status="ok" if not pending else "partial" if rows or unpriced else "unverified",
                checked_at=datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds"),
                source=SOURCE, sources=SOURCES, budget_yuan=budget, only=only, **receipt,
                order_status="unverified", order_note=ORDER_NOTE,
                rows=sorted(rows, key=lambda r: r["price_yuan"]), unpriced=unpriced, pending=pending,
                scope=("只比较 only 所列版型，建议也限于这些版型。" if only else "")
                      + "ok 仅表示目录、附件及对应配置已核对。座位按本行 seat_text 逐项引用，改布局按对应选项的 seats 重新筛选。"
                        "只用 rows 按标配算预算，负数为超额。unpriced 只核到布局，原始价格单位待核，不折算、不判断是否够买。"
                        "可选不等于免费。搭配条件另核，选装后余额须再减全部净加价。")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--budget", type=int, required=True)
    parser.add_argument("--only", action="append", default=[], metavar="版型全称",
                        help="只列点名版型，每款使用一次 --only，须与厂家完整名称一致。")
    args = parser.parse_args(argv)
    if args.budget <= 0:
        parser.error("预算必须为正整数元")
    if any(not name.strip() for name in args.only):
        parser.error("版型全称不能为空")
    report = check(args.budget, args.only)
    print(json.dumps(report, ensure_ascii=False, separators=(",", ":")))
    return 0 if report["status"] == "ok" or report["rows"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
