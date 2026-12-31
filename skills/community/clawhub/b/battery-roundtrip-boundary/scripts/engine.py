"""储能同荷电状态往返效率核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "储能同荷电状态往返效率核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不构成最终审计结论。"
FLOWS = ("import_kwh", "export_kwh", "aux_kwh")
ZERO = D("0")
ONE = D("1")
HUNDRED = D("100")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要非负十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError("十进制数无效")
        token = format(value, "f")
    else:
        token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", token):
        raise ValueError("数值格式或位数无效")
    n = D(token)
    if n < ZERO:
        raise ValueError("数值不能为负")
    return n or ZERO


def numeric_token(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=numeric_token, parse_float=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(required))


def display(value, unit="0.000000"):
    rounded = value.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def calculate(data):
    with localcontext() as ctx:
        # 36 digits per reading plus 5 for aggregation and 36 for crossing weights.
        ctx.prec = 200
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, ("initial_kwh", "intervals"), ("min_efficiency_pct",))
    initial = previous = number(data["initial_kwh"])
    minimum = number(data["min_efficiency_pct"]) if "min_efficiency_pct" in data else None
    if minimum is not None and minimum > HUNDRED:
        raise ValueError("效率下限不能超过 100%")
    rows = data["intervals"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError("intervals 需要 1 至 10000 个区间")

    seen = set()
    last_end = boundary = None
    total = dict.fromkeys(FLOWS, ZERO)
    matched = dict.fromkeys(FLOWS, ZERO)
    weight = ONE
    for row in rows:
        fields(row, ("id", "start", "end", "stored_kwh", *FLOWS))
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
            raise ValueError("区间 ID 格式无效")
        if key in seen:
            raise ValueError("区间 ID 重复")
        seen.add(key)
        start, end = number(row["start"]), number(row["end"])
        if start >= end or (last_end is not None and start != last_end):
            raise ValueError("区间必须连续且严格递增")
        last_end = end
        stored = number(row["stored_kwh"])
        flow = {k: number(row[k]) for k in FLOWS}
        if boundary is None and previous > initial >= stored:
            # Keep a common denominator until output, including for policy comparisons.
            part = previous - initial
            weight = previous - stored
            matched = {k: total[k] * weight + flow[k] * part for k in FLOWS}
            boundary = dict(id=key, fraction=display(part / weight, "0.000000000001"),
                            time=display(start + (end - start) * part / weight, "0.000000000001"))
        for k in FLOWS:
            total[k] += flow[k]
        previous = stored

    tail = {k: total[k] * weight - matched[k] for k in FLOWS}
    alerts = []

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, message=message))

    denominator = matched["import_kwh"] + matched["aux_kwh"]
    delivered = matched["export_kwh"]
    efficiency = None
    if boundary is None:
        alert("OPEN_CYCLE", "未观察到充电后回到初始储能量，全部区间未匹配。")
    if not (denominator if boundary else total["import_kwh"] + total["aux_kwh"]):
        alert("ZERO_INPUT", "核算范围内输入为零，无法计算效率。")
    elif boundary:
        efficiency = display(delivered * HUNDRED / denominator)
        if delivered > denominator:
            alert("ENERGY_CONFLICT", "闭环输出超过输入，请复核计量边界。")
        if minimum is not None and delivered * HUNDRED < minimum * denominator:
            alert("BELOW_MINIMUM", "效率低于拟议下限。")
    if boundary and any(tail.values()):
        alert("UNMATCHED_TAIL", "未匹配尾段电量已单列。", "WARNING")

    def amounts(values):
        return {k: display(v / weight) for k, v in values.items()}

    return dict(policy=POLICY, disclaimer=NOTICE, initial_kwh=display(initial, "0.000000000001"),
                min_efficiency_pct=display(minimum, "0.000000000001") if minimum is not None else None,
                boundary=boundary, matched=amounts(matched), tail=amounts(tail),
                input_kwh=display(denominator / weight), efficiency_pct=efficiency, alerts=alerts)


def demo():
    return dict(initial_kwh=50, min_efficiency_pct=90, intervals=[
        dict(id="A", start=0, end=60, stored_kwh=90, import_kwh=44, export_kwh=0, aux_kwh=1),
        dict(id="B", start=60, end=120, stored_kwh=30, import_kwh=0, export_kwh=57, aux_kwh="1.5")
    ])


def markdown(report):
    def percent(value):
        return value + "%" if value is not None else "—"

    b = report["boundary"]
    point = (f"区间 `{b['id']}`，计入比例 {b['fraction']}，回归时刻 {b['time']} 分钟。"
             if b else "未闭环。")
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"效率下限（{report['policy']}）为 {percent(report['min_efficiency_pct'])}。",
             "", "## 首次回归", "", f"初始储能量 {report['initial_kwh']} kWh。{point}",
             "", "|范围（kWh）|购入|交付|独立辅耗|", "|---|---:|---:|---:|"]
    for key, label in (("matched", "闭环"), ("tail", "未匹配")):
        lines.append(f"|{label}|" + "|".join(report[key][k] for k in FLOWS) + "|")
    lines += ["", f"闭环输入 {report['input_kwh']} kWh，往返效率 **{percent(report['efficiency_pct'])}**。",
              "", "## 提示", ""]
    lines.extend(f"- **{a['level']}** `{a['code']}` {a['message']}" for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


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
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
