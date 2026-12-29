"""Check one BYD product against the two public order feeds, once per invocation."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import hashlib
from http.client import HTTPException
import json
import re
from unicodedata import normalize
from urllib.parse import parse_qs
from urllib.request import Request, urlopen


BASE = "https://cms-api.byd.com/car/byd/cn/"


def fetch(url):
    request = Request(url, headers={"Cache-Control": "no-cache"})
    try:
        with urlopen(request, timeout=15) as response:
            if response.geturl() != url:
                raise ValueError("官方接口发生重定向")
            payload = json.load(response)
        if (not isinstance(payload, dict) or type(payload.get("code")) is not int
                or payload["code"] != 0 or payload.get("isSuccess") is not True):
            raise ValueError("接口未确认成功")
        data, error = payload.get("data"), None
    except (OSError, HTTPException, ValueError) as exc:
        data, error = None, f"本轮请求或解析失败（{type(exc).__name__}）"
    return {"source": url, "checked_at": datetime.now().astimezone().isoformat(timespec="seconds")}, data, error


def evidence(source, value):
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return dict(source, status="ok", value=value, sha256=hashlib.sha256(encoded).hexdigest())


def unknown(source, reason):
    return dict(source, status="unverified", reason=reason)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def lines(value):
    if not isinstance(value, list) or not value or not all(map(text, value)):
        raise ValueError("权益正文缺失")
    return [line.strip() for line in value]


def terms(item, goods_id):
    rights = item["carRights"]
    if str(rights["goodsId"]) != goods_id or not text(rights["title"]):
        raise ValueError("权益商品不符")
    cards = rights["cards"]
    if not isinstance(cards, list) or not cards or not all(text(card["title"]) for card in cards):
        raise ValueError("权益卡缺失")
    return {"title": rights["title"], "content": lines(rights["content"]),
            "cards": [{"title": card["title"], "content": lines(card["content"])} for card in cards]}


def trims(rows, goods_id):
    if not isinstance(rows, list) or not rows:
        raise ValueError("未读到版型")
    by_id = {}
    for row in rows:
        key = str(row["attrId"])
        if (str(row["goodId"]) != goods_id or row["type"] != "车型" or not text(row["name"])
                or not key.isdecimal() or key in by_id):
            raise ValueError("版型身份不一致")
        by_id[key] = row
    return [(dict(attrId=key, name=row["name"]), row) for key, row in sorted(by_id.items())]


def price(row):
    amount = row["price"]
    if type(amount) not in (int, float) or not amount > 0 or not float(amount).is_integer():
        raise ValueError("无有效元价")
    labels = {key: row[key] for key in ("priceRemark", "priceRemarkView")}
    expected = {str(int(amount)), f"{int(amount):,}"}
    if any(not text(label) or label.strip().removesuffix("起") not in expected
           for label in labels.values()):
        raise ValueError("价格与展示字段不一致")
    return dict(labels, yuan=int(amount), starting_price=any("起" in label for label in labels.values()))


def stock(row):
    flag = row["no_stock"]
    if type(flag) is not int or flag not in (0, 1):
        raise ValueError("缺少有效供货标记")
    return {"no_stock": flag}


def check_order(goods_id, expected_model):
    return _read_order(goods_id, expected_model)


def check_catalog_order(goods_id, expected_model, *, title, detail_link):
    """Catalog only. The caller verified title and both order and configuration IDs on the detail page."""
    return _read_order(goods_id, expected_model, (title, detail_link))


def _catalog_alias(item, trial_name, title, detail_link):
    """Require independent matches on the same item, never a fuzzy name comparison."""
    page = item["detailPage"]["_path"]
    driver = item["testDriver"]["_path"]
    if (not text(title) or title == trial_name or item["name"] != title or item["car_type"] != trial_name
            or not text(page) or not re.fullmatch(r"/cn/(?:dynasty|ocean)-home/models/[\w-]+/[\w-]+", page)
            or detail_link != "https://www.byd.com" + page or not text(driver)
            or not driver.startswith("/cn/test-driver?") or "#" in driver):
        raise ValueError
    names = parse_qs(driver.partition("?")[2], keep_blank_values=True, errors="strict").get("car_name")
    if names != [trial_name]:
        raise ValueError
    return dict(title=title, trial_name=trial_name, detail_path=page)


def _read_order(goods_id, expected_model, catalog=None):
    goods_id = str(goods_id)
    if not re.fullmatch("[1-9][0-9]*", goods_id) or not text(expected_model):
        raise ValueError("需要正整数商品编号和官网商品全称")
    urls = [f"{BASE}{method}?goodsId={goods_id}"
            for method in ("getGoodsInfoById", "getFinanceGoodsAttrListByPid")]
    with ThreadPoolExecutor(max_workers=2) as pool:
        (info, data, info_error), (listing, rows, list_error) = pool.map(fetch, urls)

    # The trim feed only identifies the parent by ID. Never infer its full name from trim names.
    try:
        items = data["goodsinfoList"]["items"]
        if not isinstance(items, list) or len(items) != 1:
            raise ValueError
        item = items[0]
        if str(item["id"]) != goods_id:
            raise ValueError
        alias = None
        if item["name"] != expected_model:
            if catalog is None:
                raise ValueError
            alias = _catalog_alias(item, expected_model, *catalog)
    except (KeyError, TypeError, ValueError):
        reason = info_error or "商品为空、不唯一或编号及车型全称不匹配"
        return {"model": unknown(info, reason), "terms": unknown(info, reason),
                "price": unknown(listing, list_error or "车型身份待核"),
                "stock": unknown(listing, list_error or "车型身份待核")}

    result = {"model": evidence(info, {"goodsId": goods_id, "name": item["name"]})}
    if alias:
        result["model"]["alias_check"] = alias
    try:
        result["terms"] = evidence(info, terms(item, goods_id))
    except (KeyError, TypeError, ValueError):
        result["terms"] = unknown(info, "权益商品编号、权益卡或细则待核")
    try:
        matched = trims(rows, goods_id)
    except (KeyError, TypeError, ValueError):
        reason = list_error or "版型为空、重复或商品不匹配"
        return dict(result, price=unknown(listing, reason), stock=unknown(listing, reason))
    for field, read in (("price", price), ("stock", stock)):
        try:
            result[field] = evidence(listing, [dict(identity, **read(row)) for identity, row in matched])
        except (KeyError, TypeError, ValueError, OverflowError):
            result[field] = unknown(listing, "版型字段缺失或冲突")
    return result


def invoice_exceptions(terms):
    """Recognize an explicit named exception, never assume a lack of exceptions."""
    rows = terms.get("content") if isinstance(terms, dict) else None
    found = set()
    if isinstance(rows, list):
        for row in rows:
            if isinstance(row, str):
                line = re.sub(r"\s+", "", normalize("NFKC", row))
                found.update(re.findall(r"除([\u4e00-\u9fff]{1,16}礼)外,?其[他它]权益[^。;!?]{0,80}开票", line))
    return found


def waiting_rule(terms):
    """Expose only an explicit, internally consistent noncommercial delivery rule."""
    excluded = invoice_exceptions(terms)
    if not excluded:
        return None
    compact = lambda value: re.sub(r"\s+", "", normalize("NFKC", value))
    clauses = [compact(line) for line in terms["content"] if "锁单" in compact(line)]
    if len(clauses) != 1:
        return None
    clause, = clauses
    names = [name for name in excluded if name in clause]
    if len(names) != 1:
        return None
    name, = names
    cards = [compact(line) for card in terms["cards"] for line in card["content"]
             if (compact(card["title"]) == name or compact(line).startswith(name + ":"))
             and "锁单" in compact(line)]
    if len(cards) != 1:
        return None
    card, = cards
    limits = re.findall(r"交车日期-锁单日期-([1-9][0-9]{0,2})天", clause)
    delay = re.findall(r"自锁单之日起,超过([1-9][0-9]{0,2})天未交车,每延期[1一]天交付,赠送[1一]天免费闪充权益", card)
    if (len(limits) != 1 or limits != delay
            or not re.search(r"\((?:不含营运车|限非营运车主)\)$", card)
            or not re.search(r"锁单日期:以(?:销服系统的)?订单创建日期为准", clause)
            or not re.search(r"如订单创建日期在上市日之前,?则统一按照上市日期计算", clause)):
        return None
    stamp = r"([0-9]{4}年[0-9]{1,2}月[0-9]{1,2}日)\(含\)"
    periods = re.findall(r"(?:权益|适用)对象:在" + stamp + "~" + stamp +
                         r"期间交车的用户\((?:不含营运车|非营运)\)", clause)
    if len(periods) != 1:
        return None
    try:
        start, end = (datetime.strptime(s, "%Y年%m月%d日").date() for s in periods[0])
    except ValueError:
        return None
    if start > end:
        return None
    return dict(benefit=name, delivery_inclusive=[start.isoformat(), end.isoformat()],
                threshold_days=int(limits[0]), use="非营运",
                guidance="只在询问等待补偿时说明。先按交车窗口和用途判断，不套用开票条件。即使超窗也说明普通下订或口述等待天数不能代替系统锁单。"
                         "锁单按订单创建日与上市日取较晚者。满足条件才按系统交车日减锁单日再减门槛天数，正数每一天对应一天免费闪充。")


def budget_check(rows, budget):
    """Use the qualifier of each order row, including ties across trims."""
    if type(budget) is not int or budget < 0:
        raise ValueError("裸车预算须为非负整数元")
    checked = []
    for row in rows:
        amount, minimum = row["yuan"], row["starting_price"]
        if type(amount) is not int or amount <= 0 or type(minimum) is not bool:
            raise ValueError("金额或起价标记缺失")
        delta = budget - amount
        if delta < 0:
            balance = ("至少" if minimum else "") + f"差 {-delta:,} 元"
        elif delta > 0:
            balance = ("最多" if minimum else "") + f"余 {delta:,} 元"
        else:
            balance = "刚到起价" if minimum else "刚好达到列价"
        label = f"{amount:,} 元" + ("起" if minimum else "")
        checked.append(dict(attrId=row["attrId"], name=row["name"], label=label, balance=balance,
                            line=f"{row['name']} {label}，{balance}。"))
    return dict(budget_yuan=budget, rows=checked,
                guidance="首句、表格和结尾沿用同一行的 line。比较时逐款列出价格和差额，普通版也要写。"
                         "同金额不合并起价和列价。只问预算或库存不附加无关权益。")


def wait_estimate(rule, deliveries, *, locked=None, launch=None, use=None):
    """Calculate on stated calendar dates. A missing launch date yields only an upper bound."""
    start, end = rule["delivery_inclusive"]
    rows = []
    for day in deliveries:
        row = dict(delivery=day.isoformat(), locked=locked.isoformat() if locked else None,
                   launch=launch.isoformat() if launch else None, use=use)
        rows.append(row)
        if (locked and locked > day) or (launch and launch > day):
            row.update(status="date_conflict", note="交车早于锁单或上市，先核原始日期")
        elif not start <= row["delivery"] <= end:
            row.update(status="outside_window", note="交车不在本期窗口内，不用等待天数推算赠送")
        elif use is None:
            row.update(status="use_unverified", note="核实是否非营运")
        elif use != rule["use"]:
            row.update(status="excluded_use", note="用途不符合本期条款")
        elif not locked:
            row.update(status="lock_unverified", note="须核系统订单创建日期，不能用普通下订日代替")
        else:
            basis = max(locked, launch) if launch else locked
            days = (day - basis).days
            extra = max(0, days - rule["threshold_days"])
            if launch:
                row.update(status="calculated", start=basis.isoformat(), elapsed_days=days,
                           extra_days=extra, note="按所给系统建单与上市日期取较晚日试算，兑现以订单核验为准")
            else:
                row.update(status="launch_unverified", upper_days=extra, assumed_elapsed_days=days,
                           note="只有上市不晚于系统建单时才按建单日起算。若上市更晚，改从上市日起算。此处是上限，不能承诺兑现")
    return rows


def calendar_date(value):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise argparse.ArgumentTypeError("日期用 YYYY-MM-DD，不从月份补造日期")
    return datetime.strptime(value, "%Y-%m-%d").date()


class Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.error(f"{option_string} 不能重复")
        setattr(namespace, self.dest, values)


class OrderParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def parse_order(argv=None):
    # Replayed commands must not print help or exit the reviewing process.
    parser = OrderParser(description=__doc__, allow_abbrev=False, add_help=argv is None)
    parser.add_argument("goods_id", help="官网商品编号")
    parser.add_argument("expected_model", help="官网商品全称，包含年款与代际")
    parser.add_argument("--budget", type=int, action=Once, help="裸车预算，单位元。逐行比较起价或列价")
    parser.add_argument("--delivery", type=calendar_date, action="append", help="系统交车日期，可重复比较")
    parser.add_argument("--locked", type=calendar_date, action=Once, help="系统订单创建日期，不用普通下订日")
    parser.add_argument("--launch", type=calendar_date, action=Once, help="同版已核上市日期，未核则省略")
    parser.add_argument("--use", choices=("非营运", "营运"), action=Once, help="已确认的车辆用途")
    args = parser.parse_args(argv)
    if args.budget is not None and args.budget < 0:
        parser.error("裸车预算须为非负整数元")
    if not args.delivery and (args.locked or args.launch or args.use):
        parser.error("试算等待补偿须给出具体交车日期")
    return args


def main():
    try:
        args = parse_order()
        result = check_order(args.goods_id, args.expected_model)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    # Keep derived advice outside the hashed manufacturer values.
    result["price"]["scope"] = ("逐条列价只用于比较整车。分行不能证明可选、不可选、标配或能否后装。"
                              "同价不证明免费，价差不证明单项净加价。需同版配置器和书面订单另核。")
    if args.budget is not None and result["price"]["status"] == "ok":
        result["price"]["budget_check"] = budget_check(result["price"]["value"], args.budget)
    result["stock"]["scope"] = ("0 仅表示该行未标缺货，1 仅表示有缺货信号。仅凭标记不能判断当地有无现车、能否接单或厂家是否承诺交期。"
                               "未核实时只说本轮未核到具体交期，向门店核对同版型车色的库存与书面交车日。")
    rule = waiting_rule(result["terms"].get("value"))
    if rule:
        result["terms"]["wait_check"] = rule
        if args.delivery:
            result["terms"]["wait_estimate"] = wait_estimate(
                rule, args.delivery, locked=args.locked, launch=args.launch, use=args.use)
    excluded = invoice_exceptions(result["terms"].get("value"))
    if excluded:
        result["terms"]["invoice_check"] = dict(
            excluded=sorted(excluded), guidance="这些礼遇不套用统一开票窗口。只在相关时按各自原文核对交付、锁单等条件。")
    # Keep complete order evidence when a client limits the number of output lines.
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0 if all(field["status"] == "ok" for field in result.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
