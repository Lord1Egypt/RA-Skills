#!/usr/bin/env python3
"""单服务台长尾等待成本，M/G/1 稳态辅助测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "单服务台长尾等待成本"
POLICY = "未确认的业务限值均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不作为最终审计结论。"
ZERO, ONE, TWO = D("0"), D("1"), D("2")
METRICS = {
    "wait_hours": "平均排队等待（小时）",
    "queue_length": "平均排队人数",
    "cost_per_hour": "等待成本（元/小时）",
    "constant_wait_hours": "定长服务等待（小时）",
    "constant_cost_per_hour": "定长服务成本（元/小时）",
    "variance_premium_per_hour": "方差溢价（元/小时）",
}


def numeric_token(token):
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]{1,60}(?:\.[0-9]{1,60})?", token):
        raise ValueError("仅接受普通十进制数，整数和小数部分各最多 60 位")
    return token


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须是十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.adjusted() >= 60 or value.as_tuple().exponent < -60:
            raise ValueError(f"{field} 超出数值范围")
        n = value
    else:
        n = D(numeric_token(str(value)))
    if n < ZERO:
        raise ValueError(f"{field} 不能为负数")
    return n or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_json(text):
    # Preserve number type separately from quoted IDs.
    def parse_number(token):
        numeric_token(token)
        return D(token)

    return json.loads(text, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段须恰为 {names}")


def rows(obj, key):
    items = obj[key]
    if not isinstance(items, list) or not items:
        raise ValueError(f"{key} 必须为非空数组")
    return items


def plain(n):
    if not n:
        return "0"
    value = format(n, "f")
    return value.rstrip("0").rstrip(".") if "." in value else value


def analyze(case, seen):
    fields(case, "id arrivals_per_hour cost_per_customer_hour service")
    key = case["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", key):
        raise ValueError("场景 ID 格式无效")
    if key in seen:
        raise ValueError("场景 ID 重复")
    seen.add(key)
    rate = number(case["arrivals_per_hour"], "arrivals_per_hour")
    price = number(case["cost_per_customer_hour"], "cost_per_customer_hour")
    mass = m = s = ZERO
    for item in rows(case, "service"):
        fields(item, "hours probability")
        hours = number(item["hours"], "hours")
        p = number(item["probability"], "probability")
        if p > ONE:
            raise ValueError("单项概率不能超过 1")
        mass += p
        m += p * hours
        s += p * hours * hours
    if mass != ONE:
        raise ValueError("概率总和必须精确等于 1")

    u = rate * m
    variance = s - m * m
    result = dict(id=key, m=plain(m), s=plain(s), variance=plain(variance),
                  utilization=plain(u), status="OK")
    if u >= ONE:
        result.update(status="CRITICAL")
        result.update(dict.fromkeys(METRICS))
        return result

    denominator = TWO * (ONE - u)

    def ratio(numerator, unit="0.00000001"):
        return plain((numerator / denominator).quantize(D(unit), rounding=ROUND_HALF_UP))

    queue = rate * rate * s
    factor = rate * rate * price
    result.update(wait_hours=ratio(rate * s), queue_length=ratio(queue),
                  cost_per_hour=ratio(queue * price, "0.01"),
                  constant_wait_hours=ratio(rate * m * m),
                  constant_cost_per_hour=ratio(factor * m * m, "0.01"),
                  variance_premium_per_hour=ratio(factor * variance, "0.01"))
    return result


def calculate(data):
    fields(data, "scenarios")
    seen = set()
    with localcontext() as ctx:
        # At most seven factors with 60 integer and 60 fractional digits.
        ctx.prec = 1200
        ctx.rounding = ROUND_HALF_UP
        results = [analyze(case, seen) for case in rows(data, "scenarios")]
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results)


def demo():
    service = [dict(hours="0.1", probability="0.9"), dict(hours="1.1", probability="0.1")]
    return dict(scenarios=[dict(id=key, arrivals_per_hour=rate, cost_per_customer_hour=40,
                                service=service)
                           for key, rate in (("常态", 3), ("满载", 5), ("超载", 6))])


def markdown(report):
    lines = [f"# {TITLE}", "", POLICY, NOTICE, "", "利用率达到或超过 1 时无稳态等待估计。"]
    for r in report["results"]:
        lines += ["", f"## `{r['id']}` · {r['status']}", "",
                  f"平均服务时长 {r['m']} 小时，二阶原点矩 {r['s']} 小时²，"
                  f"方差 {r['variance']} 小时²，利用率 {r['utilization']}。"]
        if r["status"] == "OK":
            lines += ["", "|指标|数值|", "|---|---:|"]
            lines.extend(f"|{label}|{r[k]}|" for k, label in METRICS.items())
        else:
            lines += ["", "**无稳态，停止计算等待及成本。**"]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 路径")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="无稳态时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else read_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else markdown(report))
    critical = any(r["status"] == "CRITICAL" for r in report["results"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
