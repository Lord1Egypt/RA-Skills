"""Check trim-specific price and seat evidence supplied by the current lookup.

The caller must check each manufacturer and its column headers, supply known
official_hosts separately from the excerpts, and issue a fresh lookup_id for
each turn. This offline filter cannot authenticate a website or confirm stock.
"""
import json
import re
import sys
from decimal import Decimal
from urllib.parse import urlsplit


# Accept only the original label and one isolated cell. Matching the whole
# excerpt prevents interpreting a range, a second column or a footnote as a
# single price. The source column is carried separately in the trim field.
PRICE = re.compile(
    r"(?P<label>(?:全国)?建议零售价|统一零售价|统一指导价|上市指导价|官方指导价|厂商指导价|市场指导价|"
    r"指导价|零售价|上市价格|上市价|裸车价|(?:官方)?订单列价|厂商定价|参数表价格|组合选装价|选装价)"
    r"\s*(?:[/／]\s*(?P<header_unit>万元|万|元)|[（(]\s*(?P<paren_unit>万元|万|元)\s*[）)])?"
    r"\s*[:：]?\s*[¥￥]?\s*"
    r"(?P<amount>(?:[0-9]{1,3}(?:[,，][0-9]{3})+|[0-9]+)(?:\.[0-9]+)?)"
    r"\s*(?P<unit>万元|万|元)?\s*(?P<starting>起)?"
)
OPTIONS = {"组合选装价", "选装价"}
SEAT_COUNT = re.compile(
    r"(?:座位数|核定载人数|核定载客人数|额定载客人数|乘员数)"
    r"\s*(?:[（(]\s*[人个座位]\s*[）)]|[/／]\s*[人个座位])?\s*[:：]?\s*"
    r"(?P<capacity>[1-9][0-9]?)\s*[座人个位]?"
    r"|(?:车身结构\s*[:：]?\s*(?:[1-9]\s*门\s*)?|[1-9]\s*门\s*)"
    r"(?P<body>[1-9][0-9]?)\s*座\s*(?:轿车|掀背车|两厢车|三厢车|客车|SUV|MPV)?",
    re.IGNORECASE,
)


def confirmed_price_label(excerpt, value, *, starting=False):
    match = PRICE.fullmatch(excerpt.strip())
    if not match or bool(match["starting"]) != starting:
        return None
    scales = {1 if unit == "元" else 10_000 for unit in
              (match["header_unit"], match["paren_unit"], match["unit"]) if unit}
    if len(scales) > 1:
        return None
    raw = match["amount"].replace(",", "").replace("，", "")
    if len(raw) > 22:
        return None
    if Decimal(raw) * next(iter(scales), 1) == value:
        return match["label"]
    return None


def confirmed_seats(excerpt, value):
    match = SEAT_COUNT.fullmatch(excerpt.strip())
    return bool(match and int(match["capacity"] or match["body"]) == value)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def official_url(url, hosts):
    if not (text(url) and isinstance(hosts, list) and hosts and all(map(text, hosts))):
        return False
    if re.search(r"[\s\\\x00-\x1f]", url):
        return False
    try:
        parsed = urlsplit(url)
        return (parsed.scheme == "https" and parsed.username is None
                and parsed.port in (None, 443) and parsed.hostname is not None
                and re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", parsed.hostname) is not None
                and parsed.hostname in {host.lower() for host in hosts})
    except ValueError:
        return False


def current_evidence(row, item, *, minimum=1):
    if (not isinstance(item, dict) or item.get("kind") != "current_official_body"
            or item.get("status", "ok") != "ok"):
        return False
    for field in ("model", "trim", "lookup_id"):
        if not text(row.get(field)) or row[field] != item.get(field):
            return False
    # Never silently drop a discriminator that appeared in only one source.
    for field in ("brand", "year_model", "power", "region", "trim_id", "column"):
        if field in row or field in item:
            key, observed = row.get(field), item.get(field)
            if not (text(key) or type(key) is int) or type(key) is not type(observed) or key != observed:
                return False
    return (official_url(item.get("url"), row.get("official_hosts"))
            and text(item.get("excerpt"))
            and type(item.get("value")) is int and item["value"] >= minimum)


def options_total(row):
    """A bundle counts once. Separate charges must be for the same selectable set."""
    if "required_options" not in row and "combination" not in row:
        return 0
    options = row.get("required_options")
    if not isinstance(options, list) or not options:
        return None
    names = set()
    total = 0
    for item in options:
        if not current_evidence(row, item, minimum=0) or not text(item.get("option")):
            return None
        label = confirmed_price_label(item["excerpt"], item["value"])
        if label not in OPTIONS or (label == "组合选装价" and len(options) > 1):
            return None
        name = item["option"].strip()
        if name in names:
            return None
        names.add(name)
        total += item["value"]
    if len(options) > 1 or any("combination" in obj for obj in (row, *options)):
        for obj in (row, *options):
            combo = obj.get("combination")
            if (not isinstance(combo, list) or not all(map(text, combo))
                    or len(combo) != len(names) or set(combo) != names):
                return None
    return total


def seat_predicate(seats, min_seats, allowed_seats):
    if sum(x is not None for x in (seats, min_seats, allowed_seats)) != 1:
        raise ValueError("choose exactly one of seats, min_seats or allowed_seats")
    if allowed_seats is not None:
        if (not isinstance(allowed_seats, (list, tuple, set, frozenset)) or not allowed_seats
                or any(type(n) is not int or n < 1 for n in allowed_seats)
                or len(set(allowed_seats)) != len(allowed_seats)):
            raise ValueError("allowed_seats must contain distinct positive integers")
        layouts = set(allowed_seats)
        return lambda n: n in layouts
    target = min_seats if seats is None else seats
    if type(target) is not int or target <= 0:
        raise ValueError("seat count must be a positive integer")
    if min_seats is not None:
        return lambda n: n >= target
    return lambda n: n == target


def seat_filter_label(seats=None, min_seats=None, allowed_seats=None, *, budget=None):
    """Echo the exact CLI semantics so a broad filter cannot pass as a fixed set."""
    seat_predicate(seats, min_seats, allowed_seats)
    if allowed_seats is not None:
        return "仅接受" + "、".join(f"{n}座" for n in sorted(allowed_seats)) + "，其他座位数全部排除。"
    if seats is not None:
        return f"仅接受正好{seats}座。"
    return (f"至少{min_seats}座，无人数上限。若用户列出了接受的座位数，"
            "本次筛选条件不符，先用 --allowed-seats 传入完整集合重查。")


def screen(rows, budget, seats=None, *, min_seats=None, allowed_seats=None):
    """Filter a bare-car budget. seats means exact layout, min_seats means capacity."""
    if type(budget) is not int or budget <= 0:
        raise ValueError("budget must be a positive integer")
    accepts = seat_predicate(seats, min_seats, allowed_seats)
    result = {"eligible": [], "pending": [], "excluded": []}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("each trim must be an object")
        # Do not carry forward derived amounts from a prior calculation.
        candidate = {k: v for k, v in row.items() if k not in (
            "configured_price", "price_label", "starting_price", "minimum_budget_overage",
            "budget_remaining", "reasons")}
        conflicts, missing = [], []
        price, capacity = row.get("price"), row.get("seats")
        total = None
        if current_evidence(row, price):
            value = price["value"]
            label = confirmed_price_label(price["excerpt"], value)
            starting = confirmed_price_label(price["excerpt"], value, starting=True)
            if label and label not in OPTIONS:
                candidate["price_label"] = label
                extra = options_total(row)
                if extra is None:
                    missing.append("必选组合及净加价待核")
                    if value > budget:
                        conflicts.append("基础车价已超预算")
                else:
                    total = value + extra
                    if "required_options" in row:
                        candidate["configured_price"] = total
                    if total > budget:
                        conflicts.append("含必选项的车价超预算" if "required_options" in row else "车价超预算")
            elif starting and starting not in OPTIONS:
                candidate["starting_price"] = value
                if value > budget:
                    candidate["minimum_budget_overage"] = value - budget
                    conflicts.append("该版起价已超预算")
                else:
                    missing.append("起价不能确认该版实际车价")
            else:
                missing.append("同一版型的单一整车价格待核")
        else:
            missing.append("缺本轮同版型的车价依据")

        if not current_evidence(row, capacity) or not confirmed_seats(capacity["excerpt"], capacity["value"]):
            missing.append("本轮同版型的核定座位数待核")
        elif not accepts(capacity["value"]):
            conflicts.append("核定座位数不符合要求")

        bucket = "excluded" if conflicts else "pending" if missing else "eligible"
        if conflicts or missing:
            candidate["reasons"] = conflicts + missing
        if total is not None and bucket != "pending":
            candidate["budget_remaining"] = budget - total
        result[bucket].append(candidate)
    return result


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python screen_verified_trims.py INPUT.json")
    with open(sys.argv[1], encoding="utf-8-sig") as source:
        data = json.load(source)
    print(json.dumps(screen(data["trims"], data["budget"], data.get("seats"),
                            min_seats=data.get("min_seats"), allowed_seats=data.get("allowed_seats")),
                     ensure_ascii=True, indent=2))
