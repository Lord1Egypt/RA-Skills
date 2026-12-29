#!/usr/bin/env python3
"""同线路零担、整车与快递运费核对。"""

import argparse
import json
import re
import sys
from bisect import bisect_right
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "物流零担/整车（LTL/FTL）泡重（体积重）与实重计费核对、附加费及多点运费审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助核对，结果不构成最终审计结论。"
ZERO = D("0")
ONE = D("1")
CENT = D("0.01")
FEES = ("liftgate", "residential", "remote_area", "oversize", "multi_stop")


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段须严格匹配 {names}")


def rows(items, limit=1000):
    if not isinstance(items, list) or not 1 <= len(items) <= limit:
        raise ValueError(f"需要 1 至 {limit} 条记录")
    return items


def literal(token, key="JSON"):
    # 保留零的小数位，待字段精度校验通过后再归零。
    if not re.fullmatch(r"-?[0-9]{1,10}(?:\.[0-9]{1,6})?", token):
        raise ValueError(f"{key} 格式错误")
    return D(token)


def number(value, key, *, positive=False, places=6):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    n = literal(value, key) if isinstance(value, str) else D(value)
    if (not n.is_finite() or not ZERO <= n <= D("1000000000")
            or not -places <= n.as_tuple().exponent <= 0 or (positive and not n)):
        raise ValueError(f"{key} 数值或精度越界")
    return n if n else ZERO


def money(n):
    return n.quantize(CENT, rounding=ROUND_HALF_UP)


def ceil_ratio(n, d):
    whole, remainder = divmod(n, d)
    return whole + ONE if remainder else whole


def table(items, start, value, step=None):
    bounds, rates = [], []
    for item in rows(items, 100):
        fields(item, f"{start} {value}")
        low = number(item[start], start)
        rate = number(item[value], value, positive=step is not None)
        if (not bounds and low) or (bounds and low <= bounds[-1]):
            raise ValueError(f"{start} 须从零严格递增")
        if step is not None and (low % step or (rates and rate > rates[-1])):
            raise ValueError("重量档须对齐步长，单价不得递增")
        bounds.append(low)
        rates.append(rate)
    return bounds, rates


class Tariff:
    def __init__(self, data):
        self.divisor = number(data["dim_divisor"], "dim_divisor", positive=True)
        self.step = number(data["step_kg"], "step_kg", positive=True)
        self.ftl = money(number(data["ftl_base"], "ftl_base", positive=True, places=2))
        self.bounds, self.rates = table(data["breaks"], "from_kg", "per_kg", self.step)
        index = number(data["fuel_index"], "fuel_index")
        lows, percentages = table(data["fuel_bands"], "from_index", "pct")
        self.pct = percentages[bisect_right(lows, index) - 1]
        prices = data["approved_fees"]
        if not isinstance(prices, dict) or not prices.keys() <= set(FEES):
            raise ValueError("附加费审批表无效")
        self.fees = {k: number(v, k, places=2) for k, v in prices.items()}

    def freight(self, base):
        return base + money(base * self.pct / D("100"))

    def quote(self, kg):
        i = bisect_right(self.bounds, kg) - 1
        direct = money(kg * self.rates[i])
        best, paid, rate = direct, kg, self.rates[i]
        for lower, price in zip(self.bounds[i+1:], self.rates[i+1:]):
            candidate = money(lower * price)
            if candidate < best:
                best, paid, rate = candidate, lower, price
        return best, paid, rate, direct - best

    def compare(self, kg, extras):
        # 档内直算价单调，跨档前已可买到后档底价，故最优价也单调。
        target = self.freight(self.ftl)
        lo = ZERO
        hi = max(ceil_ratio(self.bounds[-1], self.step),
                 ceil_ratio(self.ftl, self.rates[-1] * self.step))
        while hi - lo > ONE:
            mid = (lo + hi) // D("2")
            if self.freight(self.quote(mid * self.step)[0]) >= target:
                hi = mid
            else:
                lo = mid
        ltl = self.freight(self.quote(kg)[0])
        return dict(load_kg=kg, shared_fees=extras, ltl_total=ltl + extras,
                    ftl_total=target + extras, breakeven_kg=hi * self.step,
                    cheaper="LTL" if ltl < target else "FTL" if ltl > target else "TIE")


def audit(row, card, seen, alerts):
    fields(row, "tracking_id mode length_cm width_cm height_cm gross_kg stops fees billed")
    key, mode = row["tracking_id"], row["mode"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", key):
        raise ValueError("运单号格式错误")
    if mode not in ("LTL", "FTL", "EXPRESS"):
        raise ValueError("运输模式错误")

    def flag(code, detail, level="CRITICAL"):
        alerts.append(dict(tracking_id=key, level=level, code=code, detail=detail))

    duplicate = key in seen
    if duplicate:
        flag("DUPLICATE_TRACKING", "运单重复，后续行不参与拼载")
    seen.add(key)
    length, width, height, gross = (
        number(row[k], k, positive=True) for k in ("length_cm", "width_cm", "height_cm", "gross_kg"))
    volume = length * width * height
    numerator = max(gross * card.divisor, volume)
    kg = ceil_ratio(numerator, card.divisor * card.step) * card.step
    if mode == "FTL":
        base, paid, rate, saved = card.ftl, None, None, money(ZERO)
    else:
        base, paid, rate, saved = card.quote(kg)
        if saved:
            flag("WEIGHT_BREAK", "进档可节省基础运费", "WARNING")
    stops = number(row["stops"], "stops", positive=True, places=0)
    codes = row["fees"]
    if (not isinstance(codes, list) or any(k not in FEES for k in codes)
            or len(set(codes)) != len(codes)):
        raise ValueError("附加费代码须合法且唯一")
    if "multi_stop" in codes and stops == ONE:
        raise ValueError("多点费要求至少两个卸货点")
    fees = {}
    for code in codes:
        if code not in card.fees:
            flag("UNAPPROVED_FEE", f"未经批准的附加费 {code}")
            continue
        units = stops - ONE if code == "multi_stop" else ONE
        fees[code] = money(card.fees[code] * units)
    extras = sum(fees.values(), money(ZERO))
    fuel = card.freight(base) - base
    expected = base + fuel + extras
    billed = money(number(row["billed"], "billed", places=2))
    delta = billed - expected
    if delta > CENT:
        flag("OVERCHARGE", "多收超过 0.01")
    elif delta < ZERO:
        flag("UNDERCHARGE", "账单低于应付", "WARNING")
    result = dict(tracking_id=key, mode=mode, volume_cm3=volume, gross_kg=gross,
                  dim_kg=(volume / card.divisor).quantize(D("0.000001"), rounding=ROUND_HALF_UP),
                  chargeable_kg=kg, priced_kg=paid, per_kg=rate, break_saving=saved,
                  base=base, fuel=fuel, fee_amounts=fees, expected=expected, billed=billed, delta=delta)
    return result, numerator, extras, mode == "LTL" and not duplicate


def calculate(data):
    fields(data, "dim_divisor step_kg breaks fuel_index fuel_bands approved_fees ftl_base invoices")
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        card = Tariff(data)
        seen, alerts, invoices = set(), [], []
        load = fees = ZERO
        for row in rows(data["invoices"]):
            result, mass, extras, include = audit(row, card, seen, alerts)
            invoices.append(result)
            if include:
                load += mass
                fees += extras
        kg = ceil_ratio(load, card.divisor * card.step) * card.step
        return dict(policy=POLICY, disclaimer=NOTICE, dim_divisor=card.divisor,
                    step_kg=card.step, fuel_pct=card.pct, tolerance=CENT, invoices=invoices,
                    comparison=card.compare(kg, fees) if load else None, alerts=alerts)


def fixed(n):
    return format(n, "f")


def markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"参数均为{POLICY}。体积除数 {fixed(r['dim_divisor'])} cm³/kg，"
             f"进位步长 {fixed(r['step_kg'])} kg，燃油 {fixed(r['fuel_pct'])}%，多收容差 {CENT}。",
             "", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** `{a['tracking_id']}` {a['code']}　{a['detail']}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 逐单核对（kg）", "",
              "|运单|模式|实重|泡重|进位重|计价重|进档节省|基础费|燃油费|核准附加费|应付|账单|差额|",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|"]
    for row in r["invoices"]:
        fees = "、".join(f"{k} {fixed(v)}" for k, v in row["fee_amounts"].items())
        cells = [f"`{row['tracking_id']}`", row["mode"]]
        for key in ("gross_kg", "dim_kg", "chargeable_kg", "priced_kg", "break_saving",
                    "base", "fuel", "fee_amounts", "expected", "billed", "delta"):
            if key == "fee_amounts":
                cells.append(fees or "无")
            else:
                cells.append(fixed(row[key]) if row[key] is not None else "—")
        lines.append("|" + "|".join(cells) + "|")
    c = r["comparison"]
    lines += ["", "## 零担拼载与整车", ""]
    if c:
        lines.append(f"拼载 {fixed(c['load_kg'])} kg，零担 {fixed(c['ltl_total'])}，"
                     f"整车 {fixed(c['ftl_total'])}，较低方案 {c['cheaper']}（TIE 表示持平）。"
                     f"整车首次不高于零担的载重为 {fixed(c['breakeven_kg'])} kg。")
    else:
        lines.append("无可拼载零担。")
    return "\n".join(lines)


def demo():
    sample = dict(tracking_id="BOX-A", mode="LTL", length_cm=100, width_cm=80,
                  height_cm=60, gross_kg=72, stops=3, fees=["multi_stop"], billed=244)
    return dict(dim_divisor=5000, step_kg="0.5", ftl_base=660,
                breaks=[dict(from_kg=0, per_kg=3), dict(from_kg=100, per_kg=2)],
                fuel_index=105, fuel_bands=[dict(from_index=0, pct=5), dict(from_index=100, pct=10)],
                approved_fees=dict(multi_stop=12), invoices=[
                    sample, dict(sample, tracking_id="BOX-B", mode="FTL", fees=[], billed=726),
                    dict(sample, fees=["oversize"], billed=260)])


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_int=literal, parse_float=literal, parse_constant=literal)
        report = calculate(data)
    except (ValueError, OSError, RecursionError, DecimalException) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2, default=fixed))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
