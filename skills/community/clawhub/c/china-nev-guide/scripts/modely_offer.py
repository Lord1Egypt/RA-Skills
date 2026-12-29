"""Check Tesla China's Model Y configurator against its current public promotions."""

import argparse
from calendar import monthrange
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from html import unescape
from http.client import HTTPException
import json
import re
from urllib.error import HTTPError
from urllib.request import Request, urlopen


DESIGN = "https://www.tesla.cn/modely/design"
PROMO = "https://www.tesla.cn/campaign/sales-promo-overview"
FIVE = ("Model Y 后轮驱动版", "Model Y 长续航后轮驱动版", "Model Y 长续航全轮驱动版")
L = "Model Y L"
PERFORMANCE = "Model Y Performance 高性能全轮驱动版"
NAMES = FIVE + (L, PERFORMANCE)
MONEY = r"[¥￥]([1-9]\d{0,2}(?:,\d{3})+|[1-9]\d*)"
DATE = r"(\d{4}年\d{1,2}月\d{1,2}日)"
FORMAT_ERRORS = (KeyError, AttributeError, TypeError, ValueError, IndexError, RecursionError)


def now_cn():
    return datetime.now(timezone(timedelta(hours=8)))


def read(url):
    # Retry only an empty response or interrupted transport, never a conflicting document.
    for _ in range(2):
        try:
            with urlopen(Request(url, headers={"Cache-Control": "no-cache"}), timeout=15) as response:
                if response.geturl() != url:
                    return "", "页面重定向"
                body = response.read().decode("utf-8")
                if body.strip():
                    return body, None
                reason = "正文为空"
        except HTTPError as exc:
            exc.close()
            return "", f"HTTP {exc.code}"
        except ValueError:
            return "", "正文无法解码"
        except (OSError, HTTPException):
            reason = "网络或传输失败"
    return "", reason


def plain(fragment):
    return re.sub(r"\s+", "", unescape(re.sub(r"<[^>]+>", "", fragment)))


def one(pattern, text):
    match, = re.finditer(pattern, text, re.S | re.I)
    return match


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def field(html, key):
    # Decode only published data. Never execute the page's JavaScript.
    start = one(f'"{key}"' + r"\s*:\s*", html).end()
    return json.JSONDecoder(object_pairs_hook=unique).raw_decode(html, start)[0]


def component_table(data, columns):
    """Recover only the cell boundaries and footnote of a matching Model Y table."""
    expected = ["适用车型*"] if columns == 1 else ["ModelY适用车型*", "金融特惠方案"]
    if (data["number_of_columns"] != columns or type(data["number_of_columns"]) is not int
            or [plain(c["header"]) for c in data["headers"]] != expected or not data["rows"]):
        raise ValueError
    rows = []
    for row in data["rows"]:
        cells = row["cells"]
        if len(cells) != columns:
            raise ValueError
        if any(re.search(r"<!--|</?(?:table|tr|td|h\d|script|style)\b", c["text"], re.I) for c in cells):
            raise ValueError
        rows.append("<tr>" + "".join("<td>" + c["text"] + "</td>" for c in cells) + "</tr>")
    footer = data["footnote"]["footer"]
    if not plain(footer) or re.search(r"<!--|</?(?:table|tr|td|h\d|script|style)\b", footer, re.I):
        raise ValueError
    return "<table>" + "".join(rows) + "</table>" + footer


def campaign_html(html):
    """Read public Tesla JSON components in page order, never combine two copies."""
    fragments, seen = [], set()
    heading = ""

    def extract(match):
        nonlocal heading
        if (match[1] or "").lower() != "script" or "react-data-tesla" not in match[2]:
            return ""
        attrs = unique([(k.lower(), v) for k, _, v in
                        re.findall(r"""(?:^|\s)([\w-]+)\s*=\s*(["'])(.*?)\2""", match[2], re.S)])
        name = attrs.get("data-info", "")
        rich = re.fullmatch(r"react-data-tesla-rich-text-\d+", name)
        table_id = re.fullmatch(r"react-data-tesla_simple_table_(\d+)_\d+", name)
        if not (rich or table_id) or attrs.get("type") != "application/json" or "src" in attrs:
            return ""
        if name in seen:
            raise ValueError
        seen.add(name)
        data = json.loads(match[3], object_pairs_hook=unique)["data"]
        if rich:
            fragment = data["text"]
            if re.search(r"<!--|</?(?:table|script|style)\b", fragment, re.I):
                raise ValueError
            for title in re.findall(r"<h[234]\b[^>]*>(.*?)</h[234]>", fragment, re.I | re.S):
                heading = plain(title)
            fragments.append(fragment)
        elif heading == "ModelY金融特惠方案" or re.fullmatch("ModelY限时尾款立减：" + MONEY, heading):
            if "element_id" in data and data["element_id"] != "tesla-simple-table-" + table_id[1]:
                raise ValueError
            fragments.append(component_table(data, 2 if heading == "ModelY金融特惠方案" else 1))
        return ""

    body = re.sub(r"<!--.*?-->|<(script|style)\b([^>]*)>(.*?)</\1\s*>", extract, html, flags=re.S | re.I)
    if not fragments:
        return body
    if re.search(r"Model3,ModelY限时(?:金融特惠方案|尾款立减)", plain(body)):
        raise ValueError
    return "\n".join(fragments)


def read_trims(lex):
    if lex["market"] != "CN" or lex["product"] != "my" or lex["active"] is not True:
        raise ValueError
    options = lex["options"]
    trims = {}
    for code, item in lex["sku"]["trims"].items():
        trim = options[code]
        name, price = trim["name"], trim["price"]
        if (trim["group"] != "TRIM" or trim["code"] != code or "configurator" not in trim["context"]
                or name not in NAMES or name in trims or type(price) is not int or price <= 0):
            raise ValueError
        base, = [p for p in trim["pricing"] if p["type"] == "base_plus_trim"]
        if base["context"] != "CNY" or base["value"] != price:
            raise ValueError
        config, = item["configurator"]
        codes = config["base_options"]
        if [k for k in codes if options[k].get("group") == "TRIM"] != [code]:
            raise ValueError
        seat, = [options[k] for k in codes if options[k].get("group") == "REAR_SEATS"]
        seats = {"五座版": 5, "六座版": 6}[seat["name"]]
        if (seats == 6) != (name == L):
            raise ValueError
        trims[name] = dict(seats=seats, price_yuan=price)
    if set(trims) != set(NAMES):
        raise ValueError
    return {name: trims[name] for name in NAMES}


def section(html, title):
    parts = re.split(r"<h2\b[^>]*>(.*?)</h2>", html, flags=re.I | re.S)
    block, = [body for label, body in zip(parts[1::2], parts[2::2])
              if plain(label) == "Model3,ModelY" + title]
    return block


def window(block, today):
    intro = plain(re.split(r"<h[34]\b", block, maxsplit=1, flags=re.I)[0])
    dates = one("活动条件：" + DATE + "（含）至" + DATE + r"（含）期间(?P<action>[^。]{0,100})按订单中条款和条件于"
                r"((?:\d{4}年)?\d{1,2}月\d{1,2}日)（含）前提车", intro)
    action = dates["action"]
    # Some offers specify the order action separately in the participation instructions.
    vehicle = r"(?:指定版本|下方列明的对应版本的Model3或ModelY车型)，并"
    if not (re.fullmatch("下单" + vehicle, action)
            or (re.fullmatch(vehicle, action) and "参与方式：在官网定制车或现车购买页面下单，" in intro)):
        raise ValueError
    start, end = [datetime.strptime(d, "%Y年%m月%d日").date() for d in dates.groups()[:2]]
    due = dates[4] if "年" in dates[4] else f"{end.year}年{dates[4]}"
    delivery = datetime.strptime(due, "%Y年%m月%d日").date()
    if not start <= today <= min(end, delivery):
        raise ValueError
    return dict(order_start=start.isoformat(), order_end=end.isoformat(),
                delivery_by=delivery.isoformat(), inclusive=True)


def activity_terms(block, note):
    # The shared conditions and Model Y's own footnote apply. A sibling table
    # cannot confirm (or negate) this offer.
    intro = plain(re.split(r"<h[34]\b", block, maxsplit=1, flags=re.I)[0])
    if re.search(r"暂停|中止|终止|已结束|已失效|不再适用|不适用|不参与|不享受|不支持|不可享|仅限|只限|取消活动", intro + note):
        raise ValueError
    return intro + note


def table(block, title):
    header = one(r"<h4\b[^>]*>\s*Model\s+Y\s+" + title + r"\s*</h4>", block)
    chunk = re.split(r"<h[234]\b", block[header.end():], maxsplit=1, flags=re.I)[0]
    content = one(r"<table\b[^>]*>(.*?)</table>", chunk)[1]
    rows = []
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", content, re.I | re.S):
        cols = re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.I | re.S)
        if not cols:
            continue
        lines = [plain(line) for line in re.split(r"<br\s*/?>", cols[0], flags=re.I)]
        # Do not infer a current trim from a dated variant, a prefix, or a neighbouring row.
        names = [name for name in NAMES if plain(name) in lines]
        if any(lines.count(plain(name)) > 1 for name in names):
            raise ValueError
        if names:
            rows.append((names, [plain(c) for c in cols[1:]]))
    return header, rows, plain(chunk)


def plan(text):
    terms = re.fullmatch(r"[①③]?首付" + MONEY + r"起，可申请(\d+至\d+年)0息方案[②④]?首付" + MONEY
                         + r"起，可申请(\d+年)0息弹性方案，尾款金额" + MONEY, text)
    if not terms or terms[1] != terms[3]:
        raise ValueError
    return dict(min_down_yuan=int(terms[1].replace(",", "")), zero_interest=terms[2],
                flexible_zero_interest=terms[4], flexible_balloon_yuan=int(terms[5].replace(",", "")))


def design_loans(design):
    """Read the two current configurator rows by title. These do not prove eligibility."""
    loan = field(design, "financeProductDisclaimer")["loan"]
    titles = {"five_seat": "ModelY后轮驱动版、长续航后轮驱动版/全轮驱动版：", "model_y_l": "ModelYL："}
    offers = {}
    for key, title in titles.items():
        item, = [row for row in loan if plain(row["title"]) == title]
        offers[key] = plan(plain("".join(item["details"])))
    return offers


def vehicle_scope(note):
    # Reject two different or repeated eligibility notes in the same table.
    if note.count("包括全新车") != 1 or note.count("试驾车") != 1:
        raise ValueError
    suffix = r"(?:或任何其他未明确纳入本活动的车辆)?。"
    if re.search(r"(?<!不)包括全新车、准新车和展车。不包括试驾车、认证二手车等已上牌车辆" + suffix, note):
        return "全新车、准新车和展车，不含试驾车及认证二手车等已上牌车辆。"
    if re.search(r"(?<!不)包括全新车、准新车、展车和试驾车。不包括认证二手车" + suffix, note):
        return "全新车、准新车、展车和试驾车，不含认证二手车。"
    raise ValueError


def finance(block, design, checked_at):
    _, rows, note = table(block, "金融特惠方案")
    scope = vehicle_scope(note)
    terms = activity_terms(block, note)
    if ("不含试驾车" not in scope or "符合申请资质的客户" not in terms or "实际审核结果为准" not in terms):
        raise ValueError
    offers = {}
    for names, (details,) in rows:
        key = {FIVE: "five_seat", (L,): "model_y_l"}[tuple(names)]
        if key in offers:
            raise ValueError
        offers[key] = dict(trims=names, **plan(details))
    for key, parsed in design_loans(design).items():
        if any(offers[key][k] != value for k, value in parsed.items()):
            raise ValueError
    return dict(status="ok", **window(block, checked_at.date()), **offers, not_listed=[PERFORMANCE],
                scope=scope + "符合资质可申请，按金融机构实际审核结果执行。")


def reward_time(value):
    # The month names in the configurator are English, regardless of system locale.
    day, month, rest = value.split("-", 2)
    number = "jan feb mar apr may jun jul aug sep oct nov dec".split().index(month) + 1
    return datetime.strptime(f"{day}-{number}-{rest}", "%d-%m-%Y %H:%M:%S")


def reward_scope(groups, conditions, checked_at):
    flags = {"used_order", "is_b2b", "order_not_for_sale", "is_enterprise"}
    allowed = flags | {"order_sale_type", "order_placed_date", "order_option_codes",
                       "model", "license_status", "version_date"}
    for group in groups:
        if len(group) != 1 and (len(group) != 2 or any(c["key"] != "version_date" for c in group)):
            raise ValueError
    keys = [key for key, _, _ in conditions]
    if set(keys) - allowed or any(keys.count(k) > 1 for k in allowed - {"order_placed_date", "version_date"}):
        raise ValueError
    if any((op, v) != ("EQUAL_TO", "false") for key, op, v in conditions if key in flags):
        raise ValueError
    versions = unique([(op, datetime.fromisoformat(v.replace("Z", "+00:00")))
                       for k, op, v in conditions if k == "version_date"])
    if versions and (set(versions) != {"GREATER_THAN_OR_EQUAL_TO", "LESS_THAN"}
                     or not versions["GREATER_THAN_OR_EQUAL_TO"] <= checked_at < versions["LESS_THAN"]):
        raise ValueError


def check_rewards(lex, names, start, checked_at, amount, exclude_registered):
    excluded, = [code.lower() for code, data in lex["options"].items()
                 if data.get("group") == "TRIM" and data["name"] == PERFORMANCE]
    included = {code.lower() for code, data in lex["options"].items()
                if data.get("group") == "TRIM" and data["name"] in names}
    intervals = {}
    for rule in lex["rewards"]["b2c"]:
        conditions = [(c["key"], c["comparator"], c["value"]) for group in rule["condition_sets"] for c in group]
        rewards = [r["outcome"] for r in rule["outcome_sets"]
                   if r.get("outcome_description") == "限时尾款立减" and r.get("outcome_unit") == "cny"]
        # Historical grants for earlier orders do not establish new-order eligibility.
        bounds = unique([(op, v) for k, op, v in conditions if k == "order_placed_date"])
        if not rewards or "GREATER_THAN_OR_EQUAL_TO" not in bounds:
            continue
        first = reward_time(bounds.pop("GREATER_THAN_OR_EQUAL_TO"))
        stop = reward_time(bounds.pop("LESS_THAN")) if "LESS_THAN" in bounds else None
        if bounds or (stop is not None and stop <= first):
            raise ValueError
        if first.date() > checked_at.date() or (stop is not None and stop <= start):
            continue
        reward_scope(rule["condition_sets"], conditions, checked_at)
        (cmp, channel), = [(op, v) for k, op, v in conditions if k == "order_sale_type"] or [("EQUAL_TO", "order")]
        if (cmp != "EQUAL_TO" or channel not in ("order", "inventory")
                or ("model", "CONTAINS_ANY", "my") not in conditions):
            raise ValueError
        license_checks = [(op, v) for k, op, v in conditions if k == "license_status"]
        restrict = channel == "inventory" and stop is None and exclude_registered
        if license_checks != ([("NOT_EQUAL_TO", "true")] if restrict else []):
            raise ValueError
        (op, codes), = [(op, v) for k, op, v in conditions if k == "order_option_codes"]
        removed = set(codes.lower().split(","))
        if not ((op == "DOES_NOT_CONTAIN_ALL" and removed == {excluded})
                or (op == "DOES_NOT_CONTAIN_ANY" and excluded in removed and not removed & included)):
            raise ValueError
        segment = intervals.setdefault(channel, {})
        if first in segment or len(rewards) != 1 or str(rewards[0]) != str(amount):
            raise ValueError
        segment[first] = stop
    # Tesla can split inventory eligibility mid-campaign. Require a continuous
    # chain from the advertised start with no gap, overlap or different amount.
    if "order" not in intervals:
        raise ValueError
    for segment in intervals.values():
        cursor = start
        while cursor is not None:
            cursor = segment.pop(cursor)
        if segment:
            raise ValueError


def discount(block, lex, checked_at):
    dates = window(block, checked_at.date())
    header, rows, note = table(block, "限时尾款立减：" + MONEY)
    amount = int(header[1].replace(",", ""))
    scope = vehicle_scope(note)
    terms = activity_terms(block, note)
    if (rows != [(list(FIVE) + [L], [])] or terms.count("计入订单总价") != 1
            or not re.search(r"(?:。|「限时尾款立减」金额会直接体现并)计入订单总价(?:。|$|ModelY)", terms)):
        raise ValueError
    check_rewards(lex, rows[0][0], datetime.fromisoformat(dates["order_start"]),
                  checked_at, amount, "不含试驾车" in scope)
    return dict(status="ok", **dates, amount_yuan=amount, trims=rows[0][0], not_listed=[PERFORMANCE],
                scope=scope + "立减计入订单总价，不重复扣减，交付前仍须符合条件。")


def check_offer():
    with ThreadPoolExecutor(max_workers=2) as pool:
        (design, design_error), (html, promo_error) = pool.map(read, (DESIGN, PROMO))
    now = now_cn()
    result = dict(status="unverified", source=DESIGN, checked_at=now.isoformat(timespec="seconds"), trims={})
    promo = result["promo"] = dict(source=PROMO, status="unverified")
    if promo_error:
        promo["reason"] = f"活动页读取失败（{promo_error}），本轮须另核官网活动原文。"
    if design_error:
        result["reason"] = f"选配页读取失败（{design_error}），座位、车价和活动适用性待核。"
        return result
    try:
        lex = field(design, "DSServices")["Lexicon.my"]
        result["trims"] = read_trims(lex)
    except FORMAT_ERRORS:
        result["reason"] = "本轮选配页、座位或版型价格未核实，活动适用性待核。"
        return result
    # Only a transport failure permits a single-source comparison. Never fall back
    # when a readable campaign is expired, malformed or contradicts the design.
    if promo_error:
        try:
            loans = design_loans(design)
            six = loans["model_y_l"]
            result["design_only"] = dict(
                source=DESIGN, status="unverified", **loans,
                scope="仅为本轮选配页列示，活动是否有效、期限和资格均待另核。",
                comparison=(
                    f"六座 Model Y L 首付 {six['min_down_yuan']:,} 元起。"
                    f"六座 {six['flexible_zero_interest']}弹性零息列尾款 {six['flexible_balloon_yuan']:,} 元，"
                    f"六座常规 {six['zero_interest']}零息未列这笔尾款，末期金额须看书面还款表。"
                    f"五座三款的 {loans['five_seat']['min_down_yuan']:,} 元是首付。" + PAYMENT_SCOPE))
        except FORMAT_ERRORS:
            pass
    try:
        html = campaign_html(html)
    except FORMAT_ERRORS:
        html = ""
    for key, title, parser, data in (("finance", "限时金融特惠方案", finance, design),
                                     ("discount", "限时尾款立减", discount, lex)):
        try:
            promo[key] = parser(section(html, title), data, now)
        except FORMAT_ERRORS:
            promo[key] = dict(status="unverified", reason=f"{title}页面、当期条件或跨页一致性待核。")
    if all(promo[key]["status"] == "ok" for key in ("finance", "discount")):
        result["status"] = promo["status"] = "ok"
    else:
        result["reason"] = promo.get("reason", "活动条件未全部核实，不能确认适用。")
    return result


PAYMENT_SCOPE = ("立减计入总价须本轮核实，不能拿来抵首付。没有同一订单和贷款方书面方案时，"
                 "不推算优惠后成交价、融资基数、贷款本金、净放款或月供，也不能断言立减会改变贷款金额。"
                 "立减与贷款能否同享须另核订单及批复。")


def compare_down(promo, down):
    finance = promo["finance"]
    terms = finance["model_y_l"]
    minimum = terms["min_down_yuan"]
    delta = down - minimum
    comparison = f"差 {-delta:,} 元" if delta < 0 else f"比门槛多 {delta:,} 元" if delta else "刚好达到门槛"
    explanation = (
        f"六座 Model Y L 首付 {minimum:,} 元起，按 {down:,} 元算{comparison}。提车另算税费、保险。"
        f"五座活动款的 {finance['five_seat']['min_down_yuan']:,} 元是首付。"
        f"六座 {terms['flexible_zero_interest']}弹性零息的 {terms['flexible_balloon_yuan']:,} 元是到期尾款。"
        f"常规 {terms['zero_interest']}零息未列这笔尾款，末期看书面还款表。"
        f"符合条件的 {promo['discount']['amount_yuan']:,} 元立减计入订单总价，不重复扣。"
        "车款立减不抵首付，同享和月供待同笔订单与贷款批复。"
    )
    return dict(trim=L, down_yuan=down, min_down_yuan=minimum, shortfall_yuan=max(0, -delta),
                margin_yuan=delta, minimum_met=delta >= 0, explanation=explanation,
                scope="尾款立减和弹性方案到期尾款均不抵首付，实际首付及审批待金融机构确认。")


def date_range(value):
    """Keep a month as a range, never turn it into a promised order day."""
    if not re.fullmatch(r"\d{4}-\d{2}(?:-\d{2})?", value):
        raise ValueError("日期请填 YYYY-MM 或 YYYY-MM-DD")
    if len(value) == 7:
        first = date.fromisoformat(value + "-01")
        return first, first.replace(day=monthrange(first.year, first.month)[1])
    exact = date.fromisoformat(value)
    return exact, exact


def timing_check(promo, order=None, delivery=None):
    ordered = date_range(order) if order else None
    handed = date_range(delivery) if delivery else None

    def classify(interval, low, high):
        if not interval:
            return "unknown"
        if interval[1] < low or interval[0] > high:
            return "outside"
        if low <= interval[0] and interval[1] <= high:
            return "within"
        return "partial"

    def check(item):
        if ordered and handed and ordered[0] > handed[1]:
            return dict(result="conflict", message="提车早于下单，先核对两项日期。")
        if item.get("status") != "ok" or item.get("inclusive") is not True:
            return dict(result="unverified", message="未核到本项活动原文，另查本轮官方活动正文再判。")
        start, end, due = [date.fromisoformat(item[k]) for k in ("order_start", "order_end", "delivery_by")]
        # Respect chronology without treating the possible dates as supplied by the buyer.
        a = classify(ordered, start, min(end, due))
        b = classify(handed, start, due)
        if "outside" in (a, b):
            reason = "、".join(k for k, v in (("下单", a), ("提车", b)) if v == "outside")
            state, note = "excluded", reason + "超出窗口，本期不适用。后续活动另核。"
        elif a == b == "within":
            state, note = "within", "仅日期符合，仍核对具名版本、车辆身份及生效订单。"
        else:
            need = "、".join(k for k, v in (("下单", a), ("提车", b)) if v != "within")
            state, note = "clarify", "请确认" + need + "的具体日期。"
        return dict(order=a, delivery=b, result=state, message=note)

    return dict(order=order, delivery=delivery, finance=check(promo.get("finance", {})),
                discount=check(promo.get("discount", {})))


def financing_step(promo, down, timing):
    """Derive a conditional action, independently of the purchase discount."""
    window = timing["finance"]["result"]
    if window == "conflict":
        return dict(state=window, advice="先更正下单和实际提车日期，暂不按本期方案索取还款表。")
    if window == "excluded":
        return dict(state=window, advice="本期金融不适用，提高首付也不能改变日期。按真实交付日核其他方案，不能只改书面日期。")
    if window == "unverified" or promo.get("status") != "ok":
        return dict(state="unverified", advice=(
            "先读当轮活动原文，未核实不按选配页申请。另核后仍要按日期、车辆和实际首付决定下一步。"
            "首付不足时先问补足后能否申请，不加钱就只核其他方案。不要按不足的原金额索取本方案还款表。"))
    minimum = promo["finance"]["model_y_l"]["min_down_yuan"]
    if down < minimum:
        return dict(state="short", advice=(
            f"原首付不足。日期和车辆符合时，可先问补足至 {minimum:,} 元后能否申请。"
            "预算不能增加时只问有无其他方案以及各自条件。不要按不足的原金额索取本方案还款表。"))
    if window == "clarify":
        return dict(state=window, advice="首付达到列明门槛。先核实影响申请的下单和实际提车日期。")
    return dict(state="verify_order", advice="首付和日期满足列明条件。另核车辆身份、同一订单及审批，再看贷款方逐期书面还款表。")


def answer_checks(promo, order=None, delivery=None, down=None):
    checks = {
        "payment": PAYMENT_SCOPE + "无论脚本或另读官网，普通方案未列弹性尾款时只答“官网未列这笔尾款，"
                   "末期金额须看书面还款表”。不能承诺免尾款、末期为零或推荐普通方案免付。",
        "dates": "下单只给月份就保留月份。提车截止写明月、日和是否含当天。"
                 "已确定不符合的本期条件，首尾都写本期不适用。下一期另核。"
                 "同时问贷款和立减，明确同享须核同一订单及批复。"
                 "引用只用本轮读到正文的官方页面，不引搜索摘要、未读的计算器或第三方解读。",
    }
    timing = timing_check(promo, order, delivery)
    if order or delivery:
        checks["timing"] = timing
    if down is not None:
        checks["next_step"] = financing_step(promo, down, timing)
    for key in ("finance", "discount"):
        terms = promo.get(key, {})
        if terms.get("status") == "ok" and terms.get("inclusive") is True:
            checks[key] = f"下单 {terms['order_start']} 至 {terms['order_end']}，最晚提车 {terms['delivery_by']}，均含当天。"
    return checks


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--down", type=int, help="可用于 Model Y L 首付的金额（元）")
    parser.add_argument("--order", help="买家下单月或下单日，YYYY-MM 或 YYYY-MM-DD")
    parser.add_argument("--delivery", help="提车月或提车日，YYYY-MM 或 YYYY-MM-DD")
    args = parser.parse_args(argv)
    for value in (args.order, args.delivery):
        if value is not None:
            try:
                date_range(value)
            except ValueError:
                parser.error("日期请按 YYYY-MM 或 YYYY-MM-DD 填写有效月份或日期")
    if args.down is not None and args.down < 0:
        parser.error("--down 须为非负整数")
    result = check_offer()
    result["interpretation"] = (
        "六座问题只判定 Model Y L 的资格。对照活动表逐一匹配版本，不能从车系标题推断全系适用。"
        "若另查活动原文，仍须核对高性能版是否单独列名，未列不得纳入。"
        "下单日与提车日分开，用户只说下单月份就只写月份，不能补成提车那天。"
        "首问即使首付不足，也用一句话分清六座弹性尾款、六座普通方案与五座首付。"
        "首问及追问每轮重查两页。全款不沿用贷款首付。只引用本轮已核正文。"
        "回答立减时说明是否已计入订单，避免重复扣。比较首付时提醒提车还要另算税费、保险等。"
        "若活动页读取失败，另查同轮官方原文，未读到就保留待核。"
    )
    if result["trims"]:
        # This is an inventory of configurator trims, not a list of eligible vehicles.
        result["interpretation"] += f"本轮选配页另有{PERFORMANCE}。"
    if result["promo"].get("discount", {}).get("status") == "ok":
        result["interpretation"] += "本轮立减表未列" + "、".join(result["promo"]["discount"]["not_listed"]) + "。"
    if args.down is not None and result["status"] == "ok":
        result["estimate"] = compare_down(result["promo"], args.down)
    if "design_only" in result:
        result["interpretation"] += (
            "另读本轮活动原文后逐项核对 design_only.comparison，首问也保留六座两种方案的区别。"
            "两页冲突或活动未核实，不作资格判断。")
    result["answer_checks"] = answer_checks(result["promo"], args.order, args.delivery, args.down)
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
