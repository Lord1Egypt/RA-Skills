#!/usr/bin/env python3
"""航班双舱票价保护座位测算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "航班双舱票价保护座位测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须人工复核，不构成最终审计结论或放舱指令。"
ZERO = D("0")
ONE = D("1")


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,40}(?:\.[0-9]{1,40})?", raw):
        raise ValueError("仅支持普通十进制，整数和小数部分各最多 40 位")
    return D(raw)


def number(value, key, *, count=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为数值")
    try:
        n = token(str(value)) if not isinstance(value, D) else token(format_checked(value))
    except ValueError as exc:
        raise ValueError(f"{key} 数值格式无效") from exc
    if n < ZERO or (count and n != n.to_integral_value()):
        raise ValueError(f"{key} 必须非负，座位和需求须为整数")
    return n if n else ZERO


def format_checked(n):
    # Decimal 的默认字符串会把极小的普通小数改写为指数形式。
    if not n.is_finite() or not -40 <= n.as_tuple().exponent <= 0 or n.adjusted() >= 40:
        raise ValueError("数值超出范围")
    return format(n, "f")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象须且仅须包含 {keys}")


def records(rows, key):
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{key} 须为非空数组")
    return rows


def plain(n):
    return format(n.normalize(), "f")


def scenario(row, seen):
    fields(row, "id high_fare low_fare capacity masses")
    label = row["id"]
    if not isinstance(label, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", label):
        raise ValueError("id 仅限 1 至 64 位英文字母、数字、下划线或短横线")
    if label in seen:
        raise ValueError("场景 id 重复")
    seen.add(label)
    high = number(row["high_fare"], "high_fare")
    low = number(row["low_fare"], "low_fare")
    capacity = number(row["capacity"], "capacity", count=True)
    if not high or high < low:
        raise ValueError("高票价须为正且不低于低票价")
    if capacity > D("10000"):
        raise ValueError("逐座报告最多支持 10000 座")

    masses = {}
    for point in records(row["masses"], "masses"):
        fields(point, "demand mass")
        demand = number(point["demand"], "demand", count=True)
        mass = number(point["mass"], "mass")
        if demand in masses or mass > ONE:
            raise ValueError("需求点须唯一，单点概率须在 0 至 1 之间")
        masses[demand] = mass

    total = sum(masses.values(), ZERO)
    result = dict(id=label, high_fare=plain(high), low_fare=plain(low),
                  capacity=int(capacity), mass_total=plain(total), seats=[],
                  protected_seats=None, low_fare_limit=None, alerts=[])
    if total != ONE:
        result["alerts"].append(dict(level="CRITICAL", code="NON_UNIT_MASS",
                                     message="概率合计不等于 1，暂停测算。"))
        return result

    # 第 k 座的尾概率由上一座扣去恰好 k-1 人的概率，超容量需求仍在尾部。
    tail = total
    protected = ZERO
    seat = ONE
    while seat <= capacity:
        tail -= masses.get(seat - ONE, ZERO)
        marginal = high * tail
        protect = marginal > low
        if protect:
            protected += ONE
        result["seats"].append(dict(
            seat=int(seat), tail=plain(tail), marginal_exact=plain(marginal),
            marginal_value=format(marginal.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f"),
            protect=protect))
        seat += ONE
    result.update(protected_seats=int(protected), low_fare_limit=int(capacity - protected))
    return result


def calculate(data):
    fields(data, "scenarios")
    with localcontext() as ctx:
        # 最多 40 位整数、40 位小数的票价乘以最多 40 位小数的尾概率。
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        seen = set()
        results = [scenario(row, seen) for row in records(data["scenarios"], "scenarios")]
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, scenarios=results)


def demo():
    return {"scenarios": [
        dict(id="A", high_fare=800, low_fare=400, capacity=4,
             masses=[dict(demand=0, mass="0.2"), dict(demand=2, mass="0.3"),
                     dict(demand=3, mass="0.5")]),
        dict(id="B", high_fare=900, low_fare=360, capacity=5,
             masses=[dict(demand=1, mass="0.4"), dict(demand=5, mass="0.5")])
    ]}


def markdown(report):
    lines = [f"# {TITLE}", "", f"保护阈值为{POLICY}。{NOTICE}", "",
             "仅在未舍入边际价值严格高于低票价时保护该座。"]
    for r in report["scenarios"]:
        lines.extend(["", f"## 场景 `{r['id']}`", "",
                      f"高票价 {r['high_fare']} 元，低票价 {r['low_fare']} 元，"
                      f"容量 {r['capacity']} 座，概率合计 {r['mass_total']}。", ""])
        if r["alerts"]:
            for a in r["alerts"]:
                lines.append(f"- **{a['level']}** `{a['code']}` {a['message']}")
            continue
        lines.extend([f"保护 **{r['protected_seats']}** 座，低票价销售上限 **{r['low_fare_limit']}** 座。",
                      "", "|座序|尾概率|边际价值原值（元）|舍入值（元）|保护|",
                      "|---:|---:|---:|---:|:---:|"])
        for s in r["seats"]:
            lines.append(f"|{s['seat']}|{s['tail']}|{s['marginal_exact']}|"
                         f"{s['marginal_value']}|{'是' if s['protect'] else '否'}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    critical = any(a["level"] == "CRITICAL" for r in report["scenarios"] for a in r["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
