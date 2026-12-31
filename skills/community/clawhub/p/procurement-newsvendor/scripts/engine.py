#!/usr/bin/env python3
"""单季采购缺货滞销平衡。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "单季采购缺货滞销平衡"
POLICY = "利润预警阈值为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作采购辅助测算，不构成最终审计结论或采购审批。"
ZERO = D("0")
ONE = D("1")
NUMBER = re.compile(r"-?[0-9]{1,48}(?:\.[0-9]{1,48})?")


def token(raw):
    if "e" in raw or "E" in raw or not NUMBER.fullmatch(raw):
        raise ValueError("仅接受普通十进制数，整数与小数部分各限 48 位")
    return D(raw)


def number(value, key, count=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -48 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 48:
            raise ValueError(f"{key} 数值超出范围")
        n = value
    else:
        n = token(str(value))
    if n < ZERO or (count and n != n.to_integral_value()):
        raise ValueError(f"{key} 必须是非负" + ("整数" if count else "数"))
    return ZERO if not n else n


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象须且仅须包含 {keys}")


def distribution(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("scenarios 必须为非空数组")
    seen = set()
    points = []
    total = ZERO
    for row in rows:
        fields(row, "id demand probability")
        name = row["id"]
        if (not isinstance(name, str) or not name or name != name.strip()
                or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                       or 0xD800 <= ord(c) <= 0xDFFF for c in name)):
            raise ValueError("场景 id 无效")
        if name in seen:
            raise ValueError("场景 id 重复")
        seen.add(name)
        demand = number(row["demand"], "demand", count=True)
        weight = number(row["probability"], "probability")
        if weight > ONE:
            raise ValueError("概率不能超过 1")
        total += weight
        points.append((demand, weight))
    if total != ONE:
        raise ValueError("概率之和必须精确等于 1")
    return sorted(points)


def fixed(n, unit="0.01"):
    rounded = n.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else rounded.copy_abs(), "f")


def evaluate(q, points, p, c, v, b):
    sales = salvage = shortage = ZERO
    for demand, weight in points:
        sold = min(q, demand)
        sales += weight * sold * p
        salvage += weight * (q - sold) * v
        shortage += weight * (demand - sold) * b
    purchase = q * c
    profit = sales + salvage - purchase - shortage
    return profit, dict(quantity=fixed(q, "1"), sales=fixed(sales), salvage=fixed(salvage),
                        purchase=fixed(purchase), shortage=fixed(shortage), profit=fixed(profit))


def calculate(data):
    with localcontext() as ctx:
        # Up to 49 quantity digits, 48 price digits and 96 fractional product digits.
        ctx.prec = 220
        ctx.rounding = ROUND_HALF_UP
        fields(data, "p c v b pack_size scenarios")
        p, c, v, b = (number(data[k], k) for k in ("p", "c", "v", "b"))
        pack = number(data["pack_size"], "pack_size", count=True)
        if not p > c > v or not pack:
            raise ValueError("须满足 p > c > v 且包装量为正整数")
        points = distribution(data["scenarios"])
        numerator, denominator = p - c + b, p - v + b
        cumulative = ZERO
        for demand, weight in points:
            cumulative += weight
            if cumulative * denominator >= numerator:
                break

        lower = demand // pack * pack
        quantities = [lower] if lower == demand else [lower, lower + pack]
        results = [evaluate(q, points, p, c, v, b) for q in quantities]
        # max keeps the first (smaller) quantity on exact ties.
        profit, best = max(results, key=lambda item: item[0])
        alerts = []
        if profit < ZERO:
            alerts.append(dict(level="CRITICAL", code="LOSS", message="最优整包方案仍有期望亏损"))
        elif profit == ZERO:
            alerts.append(dict(level="WARNING", code="BREAK_EVEN", message="最优整包方案期望保本"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    critical_fraction=fixed(numerator / denominator, "0.00000000"),
                    demand_quantile=fixed(demand, "1"), pack_size=fixed(pack, "1"),
                    candidates=[row for _, row in results],
                    recommended_quantity=best["quantity"], expected_profit=best["profit"],
                    alerts=alerts)


def demo():
    return dict(p=10, c=8, v=2, b=4, pack_size=10, scenarios=[
        dict(id="低需求", demand=3, probability="0.4"),
        dict(id="高需求", demand=8, probability="0.6")])


def markdown(r):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "", "## 采购建议", "",
             f"临界比例 {r['critical_fraction']}，需求分位数 {r['demand_quantile']} 件，"
             f"每包 {r['pack_size']} 件。",
             f"建议采购 **{r['recommended_quantity']} 件**，期望利润 **{r['expected_profit']} 元**。",
             "", "## 整包方案期望值（元）", "",
             "|采购件数|销售收入|残值收入|采购成本|缺货费|利润|", "|---:|---:|---:|---:|---:|---:|"]
    for row in r["candidates"]:
        lines.append("|" + "|".join(row.values()) + "|")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令行参数无效，请使用 --help 查看用法。\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException, json.JSONDecodeError):
        print("[ERROR] 无法读取或解析输入文件", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
