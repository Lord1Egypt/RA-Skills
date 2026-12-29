#!/usr/bin/env python3
"""跨境数字服务纳税登记门槛监测。"""
import argparse
import json
import re
import sys
from bisect import bisect_right
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "跨境数字服务纳税登记门槛监测"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作离线辅助筛查，非最终审计或纳税登记结论，须由专业人员复核。"
ZERO = D("0")
CENT = D("0.01")
ONE = D("1")


class CurrencyConflict(ValueError):
    """交易和匹配统计期的币种代码均合法，但不一致。"""


def fields(obj, required):
    if not isinstance(obj, dict) or set(obj) != set(required.split()):
        raise ValueError(f"字段须严格为 {required}")


def choice(value, options):
    if not isinstance(value, str) or value not in options.split():
        raise ValueError(f"取值须为 {options} 之一")
    return value


def identifier(value, pattern=r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}"):
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError("标识或币种格式无效")
    return value


def currency_code(value):
    """规则和交易共用同一格式校验，只有合法代码才参与冲突判定。"""
    return identifier(value, r"[A-Z]{3}")


def day(value):
    identifier(value, r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
    return date.fromisoformat(value)


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,8})?", raw):
        raise ValueError("仅接受普通十进制数，整数最多24位，小数最多8位")
    return D(raw)


def number(value, count=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值类型错误")
    n = token(str(value)) if not isinstance(value, D) else value
    if (not n.is_finite() or n < ZERO or n.adjusted() >= 24
            or not -8 <= n.as_tuple().exponent <= 0):
        raise ValueError("数值越界")
    if count and n != n.to_integral_value():
        raise ValueError("笔数必须为整数")
    result = n.copy_abs().quantize(ONE if count else CENT, rounding=ROUND_HALF_UP)
    if n and not result:
        raise ValueError("正金额舍入后不能为零")
    return result


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)


def make_test(spec, count):
    if spec is None:
        return None
    fields(spec, "limit inclusive")
    limit = number(spec["limit"], count)
    if not limit or type(spec["inclusive"]) is not bool:
        raise ValueError("门槛须为正且 inclusive 须为布尔值")
    return dict(limit=limit, inclusive=spec["inclusive"], met=False,
                headroom=limit, first_crossing=None)


def period(rule):
    fields(rule, "jurisdiction tax currency start end customers include_collected "
           "combine turnover transactions evidence_complete")
    jurisdiction = identifier(rule["jurisdiction"])
    start, end = day(rule["start"]), day(rule["end"])
    if start > end:
        raise ValueError("统计期倒置")
    if any(type(rule[k]) is not bool for k in ("include_collected", "evidence_complete")):
        raise ValueError("平台及证据开关须为布尔值")
    amount = make_test(rule["turnover"], False)
    count = make_test(rule["transactions"], True)
    if amount is None and count is None:
        raise ValueError("至少设置一项门槛")
    return dict(jurisdiction=jurisdiction, tax=choice(rule["tax"], "VAT GST SALES_TAX"),
                currency=currency_code(rule["currency"]), start=start, end=end,
                customers=choice(rule["customers"], "B2B B2C BOTH"),
                include_collected=rule["include_collected"], combine=choice(rule["combine"], "ANY ALL"),
                evidence_complete=rule["evidence_complete"], turnover=amount, transactions=count,
                total=D("0.00"), count=ZERO, first_crossing=None, level="OK")


def classify(p, customer, marketplace):
    if p is None:
        return "NO_RULE"
    if customer == "UNKNOWN" or marketplace == "UNKNOWN":
        p["evidence_complete"] = False
        return "UNKNOWN"
    if p["customers"] not in ("BOTH", customer):
        return "EXCLUDED_CUSTOMER"
    if marketplace == "COLLECTED" and not p["include_collected"]:
        return "EXCLUDED_PLATFORM"
    return "INCLUDED"


def accumulate(p, amount, when, sale_id):
    p["total"] += amount
    p["count"] += ONE
    event = dict(date=when, id=sale_id)
    results = []
    for key, actual in (("turnover", p["total"]), ("transactions", p["count"])):
        test = p[key]
        if test is None:
            continue
        limit = test["limit"]
        test["headroom"] = max(limit - actual, ZERO.quantize(limit))
        test["met"] = actual >= limit if test["inclusive"] else actual > limit
        if test["met"] and test["first_crossing"] is None:
            test["first_crossing"] = event
        results.append(test["met"])
    crossed = any(results) if p["combine"] == "ANY" else all(results)
    if crossed and p["first_crossing"] is None:
        p["first_crossing"] = event


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return screen(data)


def screen(data):
    fields(data, "rules sales")
    if not all(isinstance(data[k], list) for k in data) or not (data["rules"] or data["sales"]):
        raise ValueError("rules 和 sales 须为数组且不可同时为空")
    periods, sales, index = [], [], {}
    for rule in data["rules"]:
        p = period(rule)
        starts, windows = index.setdefault(p["jurisdiction"], ([], []))
        if windows and p["start"] <= windows[-1]["end"]:
            raise ValueError("同辖区统计期重叠或乱序")
        starts.append(p["start"])
        windows.append(p)
        periods.append(p)

    seen, missing = set(), set()
    previous = date.min
    for sale in data["sales"]:
        fields(sale, "id date jurisdiction currency amount customer marketplace")
        sid = identifier(sale["id"])
        when = day(sale["date"])
        if sid in seen or when < previous:
            raise ValueError("交易 ID 重复或日期乱序")
        seen.add(sid)
        previous = when
        j = identifier(sale["jurisdiction"])
        currency = currency_code(sale["currency"])
        amount = number(sale["amount"])
        customer = choice(sale["customer"], "B2B B2C UNKNOWN")
        market = choice(sale["marketplace"], "DIRECT COLLECTED NOT_COLLECTED UNKNOWN")
        starts, windows = index.get(j, ([], []))
        pos = bisect_right(starts, when) - 1
        p = windows[pos] if pos >= 0 and when <= windows[pos]["end"] else None
        if p is not None and currency != p["currency"]:
            raise CurrencyConflict("交易与统计期币种冲突")
        status = classify(p, customer, market)
        if status == "NO_RULE":
            missing.add(j)
        elif status == "INCLUDED":
            accumulate(p, amount, when, sid)
        sales.append(dict(sale, amount=amount, status=status))

    level = "OK"
    for p in periods:
        if not p["evidence_complete"]:
            missing.add(p["jurisdiction"])
            p["level"] = "WARNING"
        if p["first_crossing"]:
            p["level"] = level = "CRITICAL"
    if missing and level == "OK":
        level = "WARNING"
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, level=level,
                incomplete_jurisdictions=sorted(missing), periods=periods, sales=sales)


def event_text(event):
    return f"{event['date']} / {event['id']}" if event else "未触发"


def render_markdown(report):
    missing = "、".join(report["incomplete_jurisdictions"]) or "无"
    lines = [f"# {TITLE}", "", f"全部规则与门槛均为{POLICY}。{NOTICE}", "",
             f"总体 **{report['level']}**　证据不全辖区：{missing}", "",
             "仅统计已确认计入的交易。余量为到门槛的非负差额，严格大于时相等仍未触发。"]
    for p in report["periods"]:
        platform = "计入" if p["include_collected"] else "排除"
        evidence = "完整" if p["evidence_complete"] else "不全"
        lines.extend(["", f"## {p['jurisdiction']} · {p['tax']} · {p['currency']} · {p['level']}",
                      "", f"{p['start']} 至 {p['end']}（含首尾），客户 {p['customers']}，"
                      f"平台代征{platform}，证据{evidence}。",
                      "", f"组合 {p['combine']} 首次触发：{event_text(p['first_crossing'])}",
                      "", "|指标|累计|门槛|余量|首次触发日期 / ID|", "|---|---:|---:|---:|---|"])
        for label, key, actual in (("销售额", "turnover", p["total"]), ("笔数", "transactions", p["count"])):
            t = p[key]
            if t is None:
                lines.append(f"|{label}|{actual}|未启用|—|—|")
            else:
                op = "≥" if t["inclusive"] else ">"
                lines.append(f"|{label}|{actual}|{op} {t['limit']}|{t['headroom']}|"
                             f"{event_text(t['first_crossing'])}|")
    lines.extend(["", "## 交易分类", "", "|日期|ID|辖区|币种|金额|客户|平台|分类|",
                  "|---|---|---|---|---:|---|---|---|"])
    for s in report["sales"]:
        lines.append("|" + "|".join(str(s[k]) for k in
                     "date id jurisdiction currency amount customer marketplace status".split()) + "|")
    return "\n".join(lines)


def build_demo_data():
    base = dict(jurisdiction="A", tax="GST", currency="XXX", start="2026-01-01", end="2026-12-31",
                customers="B2C", include_collected=False, combine="ANY", evidence_complete=True,
                turnover=dict(limit="10000", inclusive=True), transactions=dict(limit=2, inclusive=False))
    sale = dict(id="S1", date="2026-02-01", jurisdiction="A", currency="XXX",
                amount="6500", customer="B2C", marketplace="DIRECT")
    return dict(rules=[base, dict(base, jurisdiction="B", tax="VAT"),
                       dict(base, jurisdiction="C", tax="SALES_TAX")],
                sales=[sale, dict(sale, id="S2", marketplace="COLLECTED"),
                       dict(sale, id="S3", date="2026-03-01", amount="3500"),
                       dict(sale, id="S4", date="2026-03-02", jurisdiction="B", customer="UNKNOWN"),
                       dict(sale, id="S5", date="2026-03-03", jurisdiction="C")])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="触发组合门槛或期内币种冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except CurrencyConflict as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=str, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
