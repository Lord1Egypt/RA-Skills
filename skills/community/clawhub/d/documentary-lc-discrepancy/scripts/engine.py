#!/usr/bin/env python3
"""信用证交单不符点筛查。"""
import argparse
import json
import re
import sys
from bisect import bisect_left
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "信用证交单不符点筛查"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助筛查，不构成最终审计或银行决定，须由专业人员复核。"
ZERO = D("0")
HUNDRED = D("100")
UNITS = {"amount": D("0.01"), "quantity": D("0.000001")}
LABELS = {"amount": "金额", "quantity": "数量"}
# 固定 Unicode 15.1 的空格（Zs）和格式字符（Cf），避免依赖运行时字符数据库。
EDGE_SPACES = " \u00a0\u1680\u202f\u205f\u3000" + "".join(map(chr, range(0x2000, 0x200B)))
INVISIBLE_ID_CHARS = re.compile(
    r"[\u00ad\u0600-\u0605\u061c\u06dd\u070f\u0890-\u0891\u08e2\u180e"
    r"\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u206f\ufeff\ufff9-\ufffb"
    r"\U000110bd\U000110cd\U00013430-\U0001343f\U0001bca0-\U0001bca3"
    r"\U0001d173-\U0001d17a\U000e0001\U000e0020-\U000e007f"
    # 另禁用变体选择符、填充符等不可见字符。
    r"\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u2800\u3164"
    r"\ufe00-\ufe0f\uffa0\U000e0100-\U000e01ef]"
)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象必须且仅含 {names}")


def rows(items, required=True):
    if not isinstance(items, list) or (required and not items):
        raise ValueError("数组类型或长度无效")
    return items


def clean(value):
    if (not isinstance(value, str) or not value or value != value.strip(EDGE_SPACES)
            or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                   or 0xD800 <= ord(c) <= 0xDFFF for c in value)):
        raise ValueError("文本为空、首尾有空白或含非法字符")
    return value


def check_id(value, seen, label):
    ident = clean(value)
    if INVISIBLE_ID_CHARS.search(ident):
        raise ValueError(f"{label} ID 含不可见字符")
    if ident in seen:
        raise ValueError(f"{label} ID 重复")
    seen.add(ident)
    return ident


def decimal_token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,6})?", raw):
        raise ValueError("须用普通十进制数，整数最多24位，小数最多6位")
    return D(raw)


def number(value, key, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 数值类型无效")
    n = decimal_token(str(value))
    unit = UNITS.get(key, D("0.000001"))
    if n < ZERO or (positive and not n) or n != n.quantize(unit, rounding=ROUND_HALF_UP):
        raise ValueError(f"{key} 范围或精度无效")
    return n or ZERO


def fmt(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def day(s):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", clean(s)):
        raise ValueError("日期格式须为 YYYY-MM-DD")
    return date.fromisoformat(s)


def calendar_review(data, alert):
    cal = data["calendar"]
    fields(cal, "start end open_days")
    start, end = day(cal["start"]), day(cal["end"])
    opened = [day(v) for v in rows(cal["open_days"])]
    if opened != sorted(set(opened)) or not start <= opened[0] <= opened[-1] <= end:
        raise ValueError("营业日须在日历区间内严格递增")

    def align(d):
        i = bisect_left(opened, d)
        if not start <= d <= end or i == len(opened):
            raise ValueError("日历未覆盖日期或缺少后续营业日")
        return opened[i]

    ship, latest, present, expiry = (day(data[k]) for k in
                                       ("shipment", "latest_shipment", "presentation", "expiry"))
    if ship > present or latest > expiry:
        raise ValueError("装运晚于交单或最迟装运晚于原到期日")
    days = number(data["presentation_days"], "presentation_days")
    if days != days.to_integral_value() or days > D((date.max - ship).days):
        raise ValueError("交单天数须为可表示的非负整数")
    due = ship + timedelta(days=int(days))
    ship_open, latest_open, received, due_open, expires = map(
        align, (ship, latest, present, due, expiry))
    if ship_open != ship:
        alert("SHIPMENT_CLOSED", "装运日银行休业，核实单据日期", ship_open, ship, warning=True)
    if received != present:
        alert("PRESENTATION_CLOSED", "休业日交单，按下一营业日模拟受理", received, present, warning=True)
    if ship > latest:
        alert("LATE_SHIPMENT", "超过最迟装运日", latest, ship)
    if received > due_open:
        alert("LATE_PRESENTATION", "超过交单期限", due_open, received)
    if received > expires:
        alert("EXPIRED", "超过到期日", expires, received)
    return dict(shipment=str(ship), shipment_open=str(ship_open), latest_shipment=str(latest),
                latest_shipment_open=str(latest_open), presentation=str(present),
                received=str(received), presentation_days=fmt(days), due=str(due),
                due_open=str(due_open), expiry=str(expiry), expiry_open=str(expires),
                deadline=str(min(due_open, expires)))


def pair(row):
    return {k: number(row[k], k, True) for k in UNITS}


def limits(data, alert):
    fields(data["credit"], "amount quantity")
    fields(data["drawing"], "amount quantity")
    fields(data["tolerance_pct"], "amount quantity")
    base, draw = pair(data["credit"]), pair(data["drawing"])
    used = dict.fromkeys(UNITS, ZERO)
    seen = set()
    for row in rows(data["prior"], False):
        fields(row, "id amount quantity")
        check_id(row["id"], seen, "历史支用")
        for k, v in pair(row).items():
            used[k] += v

    result = {}
    for k, unit in UNITS.items():
        pct = number(data["tolerance_pct"][k], "tolerance_pct")
        if pct > HUNDRED:
            raise ValueError("容差百分数超过100")
        delta = base[k] * pct / HUNDRED
        low = (base[k] - delta).quantize(unit, rounding=ROUND_HALF_UP)
        high = (base[k] + delta).quantize(unit, rounding=ROUND_HALF_UP)
        total = used[k] + draw[k]
        if total > high:
            alert(k.upper() + "_OVER", LABELS[k] + "累计超限", fmt(high), fmt(total))
        elif data["final"] and total < low:
            alert(k.upper() + "_UNDER", LABELS[k] + "最终累计不足", fmt(low), fmt(total))
        result[k] = dict(credit=fmt(base[k]), tolerance_pct=fmt(pct), lower=fmt(low),
                         upper=fmt(high), prior=fmt(used[k]), drawing=fmt(draw[k]),
                         total=fmt(total), balance=fmt(high - total))
    return result


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return review(data)


def review(data):
    fields(data, "calendar shipment latest_shipment presentation presentation_days expiry "
           "currency credit tolerance_pct prior drawing final expected_fields documents")
    if type(data["final"]) is not bool:
        raise ValueError("final 须为布尔值")
    currency = clean(data["currency"])
    if not re.fullmatch("[A-Z]{3}", currency):
        raise ValueError("币种须为三位大写字母")
    alerts = []

    def alert(code, message, expected, actual, *, warning=False, doc_id=None, field=None):
        alerts.append(dict(level="WARNING" if warning else "CRITICAL", code=code,
                           message=message, expected=str(expected),
                           actual=None if actual is None else str(actual),
                           doc_id=doc_id, field=field))

    dates = calendar_review(data, alert)
    totals = limits(data, alert)
    refs = data["expected_fields"]
    if not isinstance(refs, dict) or not refs:
        raise ValueError("expected_fields 须为非空对象")
    for key, value in refs.items():
        if clean(key) in ("amount", "quantity", "currency"):
            raise ValueError("自定义字段与内置字段冲突")
        clean(value)
    seen = set()
    for doc in rows(data["documents"]):
        fields(doc, "id currency amount quantity fields")
        ident = check_id(doc["id"], seen, "单据")
        values = doc["fields"]
        if not isinstance(values, dict) or not values.keys() <= refs.keys():
            raise ValueError("单据字段须为基准字段的子集")
        if not re.fullmatch("[A-Z]{3}", clean(doc["currency"])):
            raise ValueError("单据币种无效")
        expected = dict(currency=currency, **{k: totals[k]["drawing"] for k in UNITS})
        actual = dict(currency=doc["currency"], **{k: fmt(v) for k, v in pair(doc).items()})
        for key in sorted(refs):
            expected[key] = refs[key]
            actual[key] = clean(values[key]) if key in values else None
        for key, value in expected.items():
            if value != actual[key]:
                alert("DOC_MISMATCH", "单据缺项或不一致", value, actual[key],
                      doc_id=ident, field=key)
    pending = totals["amount"]["drawing"] if any(a["level"] == "CRITICAL" for a in alerts) else "0"
    return dict(policy=POLICY, disclaimer=NOTICE, currency=currency, final=data["final"],
                dates=dates, limits=totals, alerts=alerts, pending_amount=pending)


def build_demo_data():
    return dict(calendar=dict(start="2026-06-01", end="2026-06-09",
                              open_days=["2026-06-01", "2026-06-02", "2026-06-03",
                                         "2026-06-04", "2026-06-05", "2026-06-08", "2026-06-09"]),
                shipment="2026-06-02", latest_shipment="2026-06-03", presentation="2026-06-07",
                presentation_days=4, expiry="2026-06-08", currency="USD",
                credit=dict(amount=50000, quantity=100), tolerance_pct=dict(amount=2, quantity=0),
                prior=[dict(id="U1", amount=20000, quantity=40)],
                drawing=dict(amount=31500, quantity=60), final=True,
                expected_fields=dict(goods="组件甲", batch="A"),
                documents=[dict(id="发票", currency="USD", amount=31500, quantity=60,
                                fields=dict(goods="组件甲", batch="A")),
                           dict(id="汇票", currency="USD", amount=31000, quantity=60,
                                fields=dict(goods="组件甲", batch="B"))])


def escape(s):
    return re.sub(r"([\\|*_\x60<>&\[\]~])", r"\\\1", str(s))


def markdown_value(value):
    return "未提供" if value is None else escape(json.dumps(value, ensure_ascii=False))


def render_markdown(r):
    d = r["dates"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"全部规则和阈值均为{POLICY}。",
             "", "## 日期核对", "", "|事项|原日期|当日或下一营业日|", "|---|---|---|"]
    for label, key, aligned in (("装运", "shipment", "shipment_open"),
                                ("最迟装运（不顺延）", "latest_shipment", "latest_shipment_open"),
                                ("交单", "presentation", "received"), ("交单期满", "due", "due_open"),
                                ("到期", "expiry", "expiry_open")):
        lines.append(f"|{label}|{d[key]}|{d[aligned]}|")
    lines += ["", f"交单期 {d['presentation_days']} 自然日，模拟截止日 {d['deadline']}。",
              "", "## 支用核对", "", "最终支用" if r["final"] else "分批支用", "",
              "|项目|证载|容差%|下限|上限|已用|本次|累计|上限余额|", "|---|" + "---:|" * 8]
    for key, row in r["limits"].items():
        lines.append("|" + LABELS[key] + "|" + "|".join(row.values()) + "|")
    lines += ["", f"## 待处理金额 {r['currency']} {r['pending_amount']}", ""]
    for a in r["alerts"]:
        doc = ""
        if a["doc_id"] is not None:
            doc = f"单据 ID {markdown_value(a['doc_id'])}，字段 {markdown_value(a['field'])}，"
        lines.append(f"- **{a['level']}** {a['code']} {doc}{a['message']}，"
                     f"参考 {markdown_value(a['expected'])}，实际 {markdown_value(a['actual'])}。")
    return "\n".join(lines if r["alerts"] else lines + ["未发现不符点。"])


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
