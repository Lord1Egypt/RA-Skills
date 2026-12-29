#!/usr/bin/env python3
"""铁路整列阶梯运价择优。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "铁路整列阶梯运价择优"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须人工复核，不作为最终审计或结算依据。"


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象须且仅须包含 {keys}")


def records(items, keys):
    if not isinstance(items, list) or not items:
        raise ValueError("算例及运价行均须为非空数组")
    seen = set()
    for item in items:
        fields(item, keys)
        key = item["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[\w-]{1,64}", key):
            raise ValueError("id 仅限 1 至 64 个字母、数字、下划线或短横线")
        if key in seen:
            raise ValueError("id 重复")
        seen.add(key)
        yield item


def plain_token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,60}(?:\.[0-9]{1,30})?", raw):
        raise ValueError("仅接受普通十进制数，整数部分最多 60 位，小数部分最多 30 位")
    return raw


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -30 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 60:
            raise ValueError(f"{key} 超出数值范围")
        n = value
    else:
        n = D(plain_token(str(value)))
    if n < 0 or (not n and key in ("actual", "minimum")):
        raise ValueError(f"{key} 车数须为正，单价及费用须非负")
    return n if n else D("0")


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def price_case(case):
    actual = number(case["actual"], "actual")
    alerts = []
    result = dict(id=case["id"], actual=plain(actual), candidates=[], excluded=[],
                  cheapest_ids=[], alerts=alerts)

    def critical(code, message):
        alerts.append(dict(level="CRITICAL", code=code, message=message))

    if actual != actual.to_integral_value():
        critical("FRACTIONAL_COUNT", "实际车数含小数")
    rows = []
    for row in records(case["rows"], "id minimum rate fee allow_higher"):
        minimum = number(row["minimum"], "minimum")
        rate = number(row["rate"], "rate")
        fee = number(row["fee"], "fee")
        if type(row["allow_higher"]) is not bool:
            raise ValueError("allow_higher 须为布尔值")
        if minimum != minimum.to_integral_value():
            critical("FRACTIONAL_COUNT", f"行 {row['id']} 的最低车数含小数")
        rows.append((row, minimum, rate, fee))
    if alerts:
        return result

    prices = []
    for row, minimum, rate, fee in rows:
        if actual < minimum and not row["allow_higher"]:
            result["excluded"].append(row["id"])
            continue
        billed = max(actual, minimum)
        total = billed * rate + fee
        prices.append((row["id"], total))
        result["candidates"].append(dict(
            id=row["id"], minimum=plain(minimum), allow_higher=row["allow_higher"],
            rate=plain(rate), fee=plain(fee), billed=plain(billed),
            phantom=plain(billed - actual), exact_total=plain(total),
            total=format(total.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")))
    if not prices:
        critical("NO_ELIGIBLE_ROW", "未达到任何起计门槛且各行均禁止补足")
    else:
        best = min(amount for _, amount in prices)
        result["cheapest_ids"] = [key for key, amount in prices if amount == best]
    return result


def calculate(data):
    fields(data, "cases")
    with localcontext() as ctx:
        # Two 60+30 digit operands, plus one carry digit for the fixed fee.
        ctx.prec = 182
        ctx.rounding = ROUND_HALF_UP
        cases = [price_case(case) for case in records(data["cases"], "id actual rows")]
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, cases=cases)


def build_demo_data():
    rows = [
        dict(id="A", minimum=40, rate=1200, fee=200, allow_higher=False),
        dict(id="B", minimum=50, rate=1100, fee=300, allow_higher=True),
        dict(id="C", minimum=60, rate=900, fee=100, allow_higher=False),
    ]
    return dict(cases=[dict(id="演示甲", actual=48, rows=rows),
                       dict(id="演示乙", actual="48.5", rows=rows)])


def render_markdown(report):
    # Valid IDs and fixed alert text contain neither backticks nor table separators.
    def literal(text):
        return f"`{text}`"

    lines = [f"# {TITLE}", "", f"门槛与补足规则为{POLICY}。{NOTICE}"]
    for case in report["cases"]:
        lines += ["", f"## 算例 {literal(case['id'])}（实际 {case['actual']} 车）", ""]
        for a in case["alerts"]:
            lines.append(f"- **{a['level']}** {a['code']} {literal(a['message'])}，暂停报价。")
        if case["excluded"]:
            excluded = "、".join(map(literal, case["excluded"]))
            lines.append(f"未达门槛且禁止补足的行有 {excluded}。")
        if case["candidates"]:
            winners = "、".join(map(literal, case["cheapest_ids"]))
            lines += [f"最低价行（按未舍入金额）为 {winners}。", "",
                      "|行|最低车数|允许补足|单价（元/车）|固定费（元）|计费车数|虚计车数|精确总价（元）|总价（元）|",
                      "|---|---:|---|---:|---:|---:|---:|---:|---:|"]
            for r in case["candidates"]:
                allowed = "是" if r["allow_higher"] else "否"
                lines.append(f"|{literal(r['id'])}|{r['minimum']}|{allowed}|{r['rate']}|{r['fee']}|"
                             f"{r['billed']}|{r['phantom']}|{r['exact_total']}|{r['total']}|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(raw):
    return D(plain_token(raw))


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=decimal_token,
                      parse_int=decimal_token, parse_constant=decimal_token,
                      object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_data(args.input))
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for c in report["cases"] for a in c["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())

