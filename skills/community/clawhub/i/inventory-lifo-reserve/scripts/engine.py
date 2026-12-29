#!/usr/bin/env python3
"""后进先出存货层清算分析。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "后进先出存货层清算分析"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助工具，须经人工复核，不构成最终审计结论。"
ZERO = D("0")
DEMO = {
    "current_year": 2026, "current_cost": "12.50", "ending_units": 85,
    "review_limit": 50,
    "opening_layers": [
        {"year": 2023, "units": 100, "unit_cost": 8},
        {"year": 2024, "units": 30, "unit_cost": 11},
        {"year": 2025, "units": 20, "unit_cost": 13}
    ]
}


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, D, int)):
        raise ValueError(f"{key} 须为十进制数")
    token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{key} 限普通十进制，整数最多30位，小数最多12位")
    return D(token) or ZERO


def parse_token(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    number(token, "JSON 数值")
    # 保留原始词法，避免小数转为指数表示后被误拒。
    return token


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_float=parse_token, parse_int=parse_token,
                      parse_constant=parse_token, object_pairs_hook=unique_object)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"对象字段错误，必填 {required}，可选 {optional or '无'}")


def year(value):
    n = number(value, "年份")
    if not D("1000") <= n <= D("9999") or n != n.to_integral_value():
        raise ValueError("年份须为四位整数值")
    return plain(n)


def nonnegative(value, key):
    n = number(value, key)
    if n < ZERO:
        raise ValueError(f"{key} 不得为负")
    return n


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    rounded = n.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(rounded or ZERO, ".2f")


def calculate(data):
    # 两个至多42位有效数字相乘，四位年份限制累计层数。
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        return analyze(data)


def analyze(data):
    fields(data, "current_year current_cost ending_units opening_layers", "review_limit")
    current = year(data["current_year"])
    cost = nonnegative(data["current_cost"], "current_cost")
    ending = number(data["ending_units"], "ending_units")
    limit = nonnegative(data["review_limit"], "review_limit") if "review_limit" in data else None
    rows = data["opening_layers"]
    if not isinstance(rows, list):
        raise ValueError("opening_layers 须为数组")
    alerts = []
    report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, current_year=current,
                  current_cost=plain(cost), ending_units=plain(ending),
                  review_limit=plain(limit) if limit is not None else None,
                  alerts=alerts, layers=[], summary=None)

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    if ending < ZERO:
        alert("CRITICAL", "NEGATIVE_UNITS", "期末数量为负")
    opening = {}
    previous = ""
    for row in rows:
        fields(row, "year units unit_cost")
        vintage = year(row["year"])
        units = number(row["units"], "units")
        price = nonnegative(row["unit_cost"], "unit_cost")
        if vintage >= current:
            raise ValueError("期初年份须早于本期")
        if vintage < previous:
            raise ValueError("期初年份须按升序排列")
        if units < ZERO:
            alert("CRITICAL", "NEGATIVE_UNITS", f"{vintage} 年期初数量为负")
        if vintage in opening:
            alert("CRITICAL", "DUPLICATE_YEAR", f"{vintage} 年重复")
            continue
        previous = vintage
        opening[vintage] = (units, price)
    if alerts:
        return report

    total = sum((q for q, _ in opening.values()), ZERO)
    growth = max(ZERO, ending - total)
    remaining = max(ZERO, total - ending)
    if growth:
        opening[current] = (ZERO, cost)
    if remaining:
        alert("WARNING", "LIQUIDATION", "库存净减少，请复核清算对成本的影响")
    released = closing = ZERO
    for vintage, (units, price) in reversed(opening.items()):
        added = growth if vintage == current else ZERO
        taken = min(units, remaining)
        remaining -= taken
        balance = units + added - taken
        carrying = taken * price
        replacement = taken * cost
        gap = replacement - carrying
        released += carrying
        closing += balance * price
        report["layers"].append(dict(
            year=vintage, unit_cost=plain(price), opening_units=plain(units),
            added_units=plain(added), released_units=plain(taken), ending_units=plain(balance),
            released_cost=money(carrying), replacement_cost=money(replacement),
            difference=money(gap), ending_cost=money(balance * price)))
        if limit is not None and abs(gap) > limit:
            alert("CRITICAL", "REVIEW_LIMIT", f"{vintage} 年清算价差绝对值超过拟议复核阈值")
    replacement = (total - ending + growth) * cost
    report["summary"] = dict(
        opening_units=plain(total), added_units=plain(growth),
        released_units=plain(total - ending + growth), released_cost=money(released),
        replacement_cost=money(replacement), difference=money(replacement - released),
        ending_cost=money(closing), ending_replacement_cost=money(ending * cost),
        ending_reserve=money(ending * cost - closing))
    return report


def markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"复核阈值（{POLICY}）为 {r['review_limit'] or '未设置'}。",
             f"本期 {r['current_year']} 年，当前单位成本 {r['current_cost']}，期末数量 {r['ending_units']}。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    s = r["summary"]
    if s is None:
        return "\n".join(lines + ["", "数量或年份冲突，暂停测算。"])
    lines += ["", "## 分层清算（价差为重置成本减释放账面成本）", "",
              "|年份|单位成本|期初量|新增量|释放量|期末量|释放账面成本|释放重置成本|价差|期末账面成本|",
              "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    lines.extend("|" + "|".join(row.values()) + "|" for row in r["layers"])
    lines += ["", "## 汇总", "",
              f"期初 {s['opening_units']}，新增 {s['added_units']}，释放 {s['released_units']}。",
              f"释放账面成本 {s['released_cost']}，重置成本 {s['replacement_cost']}，价差 {s['difference']}。",
              f"期末账面成本 {s['ending_cost']}，重置成本 {s['ending_replacement_cost']}，"
              f"期末储备估算 {s['ending_reserve']}。"]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help 查看用法。\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = DEMO if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("[ERROR] 无法读取输入或数据超出处理范围", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
