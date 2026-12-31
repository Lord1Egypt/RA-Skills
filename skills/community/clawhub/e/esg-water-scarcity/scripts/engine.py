#!/usr/bin/env python3
"""流域缺水加权耗水足迹核算。"""
import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "流域缺水加权耗水足迹核算"
NOTICE = "本工具仅辅助核算，不构成最终审计结论。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
ZERO = Decimal("0")
METRICS = ("withdrawal", "credited", "excluded", "transfer", "remaining",
           "depletion", "weighted_transfer", "weighted_remaining", "weighted_total")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("需填十进制数")
    if isinstance(value, Decimal):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError("十进制数格式错误")
        token = format(value, "f")
    else:
        token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅允许普通十进制数，整数最多30位，小数最多12位")
    n = Decimal(token)
    if n < ZERO:
        raise ValueError("数量、因子和上限不能为负")
    return n or ZERO


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(token):
    if "e" in token or "E" in token:
        raise ValueError("不支持科学计数法")
    return number(token)


def load_json(raw):
    return json.loads(raw, parse_float=parse_number, parse_int=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}")


def basin(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", value):
        raise ValueError("流域代码格式错误")
    return value


def month(value):
    if (not isinstance(value, str) or value.startswith("0000")
            or not re.fullmatch(r"[0-9]{4}-(?:0[1-9]|1[0-2])", value)):
        raise ValueError("月份须为有效 YYYY-MM")
    return value


def display(n):
    rounded = n.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") or "0"


def exact(n):
    return format(n, "f") if n != n.to_integral_value() else format(n, ".0f")


def summarize(rows):
    return {k: sum((row[k] for row in rows), ZERO) for k in METRICS}


def present(row):
    return {k: display(row[k]) for k in METRICS}


def calculate(data):
    # 两个最多 42 位有效数字的乘积，加总后仍留有进位空间。
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        return compute(data)


def compute(data):
    fields(data, "factors records", "limit")
    if not isinstance(data["factors"], dict) or not data["factors"]:
        raise ValueError("factors 须为非空对象")
    factors = {basin(k): number(v) for k, v in data["factors"].items()}
    limit = number(data["limit"]) if "limit" in data else None
    if not isinstance(data["records"], list) or not data["records"]:
        raise ValueError("records 须为非空数组")
    seen = set()
    previous = ""
    rows, groups, alerts = [], {}, []
    for record in data["records"]:
        fields(record, "basin month withdrawal returns transfer")
        source, period = basin(record["basin"]), month(record["month"])
        key = (source, period)
        if key in seen or period < previous:
            raise ValueError(f"{source} {period} 流域月份重复或月份倒序")
        seen.add(key)
        previous = period
        if source not in factors:
            raise ValueError(f"{source} 缺少缺水因子")
        factor = factors[source]
        withdrawal = number(record["withdrawal"])
        transfer = number(record["transfer"])
        credited = excluded = ZERO
        if not isinstance(record["returns"], list):
            raise ValueError("returns 须为数组")
        destinations = set()
        for item in record["returns"]:
            fields(item, "basin month amount")
            dest = (basin(item["basin"]), month(item["month"]))
            if dest[1] < period or dest in destinations:
                raise ValueError(f"{source} {period} 回流水早于取水或回流目标月份重复")
            destinations.add(dest)
            amount = number(item["amount"])
            if dest == key:
                credited += amount
            else:
                excluded += amount
        if credited + excluded + transfer > withdrawal:
            raise ValueError(f"{source} {period} 回流与调出合计超过取水量")
        if excluded:
            alerts.append(dict(level="WARNING", code="EXCLUDED_RETURN",
                               message=f"{source} {period} 异域或跨月回流未抵扣"))
        depletion = withdrawal - credited
        remaining = depletion - transfer
        row = dict(basin=source, month=period, factor=exact(factor),
                   withdrawal=withdrawal, credited=credited, excluded=excluded,
                   transfer=transfer, remaining=remaining, depletion=depletion,
                   weighted_transfer=transfer * factor, weighted_remaining=remaining * factor,
                   weighted_total=depletion * factor)
        rows.append(row)
        groups.setdefault(source, []).append(row)

    totals = summarize(rows)
    if limit is not None and totals["weighted_total"] > limit:
        alerts.append(dict(level="CRITICAL", code="LIMIT_EXCEEDED",
                           message="加权总量超过拟议上限"))
    contributions = {key: summarize(group) for key, group in groups.items()}
    order = sorted(groups, key=lambda k: (-contributions[k]["weighted_total"], k))
    ranking = [dict(rank=i, basin=k, **present(contributions[k]))
               for i, k in enumerate(order, 1)]
    monthly = [dict(month=r["month"], basin=r["basin"], factor=r["factor"], **present(r))
               for r in rows]
    return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY,
                limit=None if limit is None else exact(limit), alerts=alerts,
                monthly=monthly, ranking=ranking, totals=present(totals))


def demo():
    return dict(factors={"A": "2.5", "B": "0.8"}, limit=2000, records=[
        dict(basin="A", month="2026-01", withdrawal=1200, transfer=150,
             returns=[dict(basin="A", month="2026-01", amount=400)]),
        dict(basin="B", month="2026-01", withdrawal=600, transfer=40,
             returns=[dict(basin="B", month="2026-02", amount=100)])])


def markdown(report):
    limit = report["limit"] if report["limit"] is not None else "未设置"
    lines = [f"# {TITLE}", "", NOTICE, "", f"加权总量上限 {limit}（{POLICY}）。",
             "水量单位为 m³，加权量单位为 m³ 当量。按舍入前数值排名和判定。", "",
             "## 提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} {a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    labels = "取水|抵扣|未抵扣回流|调出|剩余耗水|源地耗减|加权调出|加权剩余|加权合计"
    for title, header, keys, rows in (
        ("流域贡献排名", "排名|流域", ("rank", "basin"), report["ranking"]),
        ("逐月明细", "月份|流域|因子", ("month", "basin", "factor"), report["monthly"]),
        ("总计", "范围", ("scope",), [dict(scope="全部", **report["totals"])]),
    ):
        columns = keys + METRICS
        lines.extend(["", f"## {title}", "", f"|{header}|{labels}|", "|" + "---|" * len(columns)])
        for row in rows:
            lines.append("|" + "|".join(str(row[k]) for k in columns) + "|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
