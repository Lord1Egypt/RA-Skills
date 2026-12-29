#!/usr/bin/env python3
"""循环授信未用额度费复核。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "循环授信未用额度费复核"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助工具，须人工复核，不构成最终审计结论。"
ZERO = D("0")
BASES = (D("360"), D("365"), D("366"))
# 统一分母，先累加精确分子，避免循环小数在半分边界造成误差。
COMMON = D("360") * D("365") * D("366")
DENOM = COMMON * D("100")
BALANCES = {"limit", "drawn", "lc_reserve", "lc_eligible", "day_basis"}
PARAMS = BALANCES | {"annual_rate_pct"}


def plain_token(token):
    if not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("仅接受普通十进制数")
    return token


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    # 保留数字原文及类型，拒绝把 JSON 数字当作字符串 ID。
    def parse_number(token):
        return D(plain_token(token))

    return json.loads(raw, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    n = value if isinstance(value, D) else D(plain_token(str(value)))
    if not n.is_finite():
        raise ValueError(f"{key} 须为有限数")
    if n < ZERO:
        raise ValueError(f"{key} 不得为负")
    if key == "day_basis":
        if n not in BASES:
            raise ValueError("day_basis 限 360、365、366")
        return n.to_integral_value()
    rate = key == "annual_rate_pct"
    if n.adjusted() >= 24 or n.as_tuple().exponent < (-8 if rate else -2):
        raise ValueError(f"{key} 位数或精度超限")
    if rate and n > D("100"):
        raise ValueError("annual_rate_pct 不得大于 100")
    return n or ZERO


def as_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def snapshots(data):
    if not isinstance(data, dict) or data.keys() != {"start", "end", "changes"}:
        raise ValueError("仅需 start、end、changes")
    start, end = as_date(data["start"]), as_date(data["end"])
    rows = data["changes"]
    if start >= end or not isinstance(rows, list) or not rows:
        raise ValueError("日期范围无效或变更表为空")
    seen = set()
    state = {"annual_rate_pct": None}
    points = []
    for row in rows:
        if (not isinstance(row, dict) or not {"id", "date"} <= row.keys()
                or row.keys() - PARAMS - {"id", "date"} or not PARAMS.intersection(row)):
            raise ValueError("变更字段缺失或多余")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key) or key in seen:
            raise ValueError("变更 ID 无效或重复")
        seen.add(key)
        when = as_date(row["date"])
        if not points and (when != start or not BALANCES <= row.keys()):
            raise ValueError("首行须为起始日并给出完整余额、资格及日基数")
        if when >= end or (points and when <= points[-1][0]):
            raise ValueError("生效日须在期内严格递增")
        for field in sorted(PARAMS.intersection(row)):
            value = row[field]
            if field == "lc_eligible":
                if type(value) is not bool:
                    raise ValueError("lc_eligible 须为布尔值")
            elif field != "annual_rate_pct" or value is not None:
                value = number(value, field)
            state[field] = value
        points.append((when, key, state.copy()))
    return points, end


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def quarter_bounds(day, stop):
    quarter = (day.month - 1) // 3 + 1
    label = f"{day.year:04d}-Q{quarter}"
    if quarter == 4:
        boundary = date(day.year + 1, 1, 1) if day.year < 9999 else date.max
    else:
        boundary = date(day.year, quarter * 3 + 1, 1)
    return label, min(stop, boundary)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        points, end = snapshots(data)
        intervals, alerts = [], []
        numerators = {}
        incomplete = set()
        for index, (start, key, state) in enumerate(points):
            stop = points[index + 1][0] if index + 1 < len(points) else end
            reserve = state["lc_reserve"] if state["lc_eligible"] else ZERO
            net = state["limit"] - state["drawn"] - reserve
            unused = max(ZERO, net)
            rate, basis = state["annual_rate_pct"], state["day_basis"]
            while start < stop:
                quarter, until = quarter_bounds(start, stop)
                days = D((until - start).days)
                span = dict(id=key, start=start.isoformat(), end=until.isoformat())
                numerators.setdefault(quarter, ZERO)
                if net < ZERO:
                    alerts.append(dict(**span, level="CRITICAL", code="OVERDRAW",
                                       message=f"占用超出额度 {money(-net)} 元"))
                daily = fee = None
                if rate is None:
                    incomplete.add(quarter)
                    alerts.append(dict(**span, level="CRITICAL", code="MISSING_RATE",
                                       message="缺少年费率，费用待核"))
                else:
                    per_day = unused * rate * (COMMON / basis)
                    numerators[quarter] += per_day * days
                    daily = money(per_day / DENOM)
                    fee = money(per_day * days / DENOM)
                intervals.append(dict(
                    **span, quarter=quarter, days=int(days), limit=money(state["limit"]),
                    drawn=money(state["drawn"]), lc_reserve=money(state["lc_reserve"]),
                    lc_eligible=state["lc_eligible"], deducted_lc=money(reserve),
                    unused=money(unused), overdraw=money(max(ZERO, -net)),
                    annual_rate_pct=None if rate is None else format(rate.normalize(), "f"),
                    day_basis=int(basis), daily_fee=daily, fee=fee))
                start = until

        quarters = []
        total = ZERO
        for quarter, numerator in numerators.items():
            subtotal = money(numerator / DENOM)
            total += D(subtotal)
            quarters.append(dict(quarter=quarter, known_fee=subtotal,
                                 fee=None if quarter in incomplete else subtotal))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, intervals=intervals,
                    quarters=quarters, known_fee=money(total),
                    total_fee=None if incomplete else money(total), alerts=alerts)


def build_demo_data():
    return dict(start="2026-03-28", end="2026-04-08", changes=[
        dict(id="A", date="2026-03-28", limit=5000000, drawn=2400000,
             lc_reserve=600000, lc_eligible=True, day_basis=360, annual_rate_pct="0.36"),
        dict(id="B", date="2026-04-02", drawn=4600000),
        dict(id="C", date="2026-04-03", drawn=3000000, annual_rate_pct=None),
        dict(id="D", date="2026-04-05", annual_rate_pct="0.45")])


def render_markdown(report):
    def show(value):
        return "待核" if value is None else str(value)

    lines = [f"# {TITLE}", "", NOTICE, f"计费参数及阈值均为{POLICY}。金额单位为元，含首不含尾。",
             "", f"已知费用合计 **{report['known_fee']}**，完整合计 **{show(report['total_fee'])}**。",
             "", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} {a['id']} "
                     f"[{a['start']}, {a['end']}) {a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 季度汇总", "", "|季度|已知费用|完整费用|", "|---|---:|---:|"]
    for q in report["quarters"]:
        lines.append(f"|{q['quarter']}|{q['known_fee']}|{show(q['fee'])}|")
    lines += ["", "## 分段计费", "", "日费与段费独立展示，季度按未舍入费用汇总。", "",
              "|变更|起日|止日|天数|额度|提款余额|信用证预留|合格|抵扣|未用|超额|年费率 %|日基数|日费|段费|",
              "|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in report["intervals"]:
        cells = [r["id"], r["start"], r["end"], r["days"], r["limit"], r["drawn"],
                 r["lc_reserve"], "是" if r["lc_eligible"] else "否", r["deducted_lc"],
                 r["unused"], r["overdraw"], r["annual_rate_pct"], r["day_basis"],
                 r["daily_fee"], r["fee"]]
        lines.append("|" + "|".join(map(show, cells)) + "|")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
