"""利率互换重置估值。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from fractions import Fraction
from pathlib import Path

TITLE = "利率互换重置估值"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终估值或审计结论。"
ZERO = D("0")
SIGNS = {"pay_fixed": D("-1"), "receive_fixed": D("1")}


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("须为普通十进制数")
    if not re.fullmatch(r"-?[0-9]{1,36}(?:\.[0-9]{1,24})?", str(value) if not isinstance(value, D)
                        else format(value, "f")):
        raise ValueError("数值格式或位数无效")
    return D(value) or ZERO


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("禁止科学计数法")
    return number(raw)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"须且仅须提供 {names}")


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    date.fromisoformat(value)
    return value


def curve(obj, kind):
    if not isinstance(obj, dict):
        raise ValueError(f"{kind} 须为日期映射")
    result = {}
    for key, value in obj.items():
        n = number(value)
        if kind != "fixings" and (n < ZERO or (kind == "discount" and not n)):
            raise ValueError("折现因子须为正，预测因子不得为负")
        result[day(key)] = n
    return result


def display(value, scale="0.01"):
    if value is None:
        return None
    quantum = D(scale)
    if isinstance(value, Fraction):
        # HALF_UP 只需看下一位。对绝对值做整数截取，避免先近似除法再舍入。
        places = 1 - quantum.as_tuple().exponent
        digits = abs(value.numerator) * 10**places // value.denominator
        value = D(-digits if value < 0 else digits).scaleb(-places)
    rounded = value.quantize(quantum, rounding=ROUND_HALF_UP)
    return format(rounded, "f") if rounded else "0"


def calculate(data):
    with localcontext() as ctx:
        # 四个输入相乘最多 240 位有效数字，另给汇总保留余量。
        ctx.prec = 320
        ctx.rounding = ROUND_HALF_UP
        return _value(data)


def _value(data):
    fields(data, "as_of side fixed_rate fixings projection discount periods")
    as_of = day(data["as_of"])
    side = data["side"]
    if not isinstance(side, str) or side not in SIGNS:
        raise ValueError("方向须为 pay_fixed 或 receive_fixed")
    sign = SIGNS[side]
    fixed_rate = number(data["fixed_rate"])
    fixings = curve(data["fixings"], "fixings")
    projection = curve(data["projection"], "projection")
    discount = curve(data["discount"], "discount")
    if any(key > as_of for key in fixings):
        raise ValueError("定盘日不得晚于估值日")
    periods = data["periods"]
    if not isinstance(periods, list) or not periods:
        raise ValueError("periods 须为非空数组")

    alerts, rows = [], []
    seen = set()
    last_end = last_pay = ""
    fixed_total = ZERO
    float_total = Fraction()

    for period in periods:
        fields(period, "id reset end pay notional accrual")
        pid = period["id"]
        if not isinstance(pid, str) or not re.fullmatch(r"[A-Za-z0-9_\-]{1,64}", pid) or pid in seen:
            raise ValueError("期次 ID 无效或重复")
        seen.add(pid)
        reset, end, pay = (day(period[key]) for key in ("reset", "end", "pay"))
        if not (last_end <= reset < end <= pay and last_pay <= pay):
            raise ValueError("期次重叠或日期顺序无效")
        last_end, last_pay = end, pay
        nominal, accrual = number(period["notional"]), number(period["accrual"])
        if nominal <= ZERO or accrual < ZERO:
            raise ValueError("名义本金须为正，计息比例不得为负")
        if pay < as_of:
            continue

        def alert(code, message):
            alerts.append(dict(level="CRITICAL", id=pid, code=code, message=message))

        if not accrual:
            alert("ZERO_ACCRUAL", "计息比例为零")
        df = discount.get(pay)
        if df is None:
            alert("MISSING_DISCOUNT", f"缺少付款日 {pay} 折现因子")
        rate = numerator = None
        denominator = D("1")
        if reset <= as_of:
            source = "fixing"
            rate = fixings.get(reset)
            if rate is None:
                alert("MISSING_FIXING", f"缺少 {reset} 定盘利率")
            else:
                numerator = rate * accrual
        else:
            source = "projection"
            start_factor, end_factor = projection.get(reset), projection.get(end)
            for key, factor in ((reset, start_factor), (end, end_factor)):
                if factor is None:
                    alert("MISSING_PROJECTION", f"缺少 {key} 预测因子")
                elif not factor:
                    alert("ZERO_PROJECTION", f"{key} 预测因子为零")
            if start_factor and end_factor and accrual:
                # 等价于起点因子除以终点因子减一，先减避免接近一时相消。
                delta = start_factor - end_factor
                numerator, denominator = delta, end_factor
                rate = Fraction(delta) / Fraction(end_factor * accrual)

        fixed = sign * nominal * fixed_rate * accrual if accrual else None
        amount = -sign * nominal * numerator if numerator is not None and accrual else None
        # 分子、分母由 Decimal 精确计算，商保留为分数直至跨期汇总完毕。
        floating = Fraction(amount) / Fraction(denominator) if amount is not None else None
        fixed_pv = fixed * df if fixed is not None and df is not None else None
        floating_pv = floating * Fraction(df) if floating is not None and df is not None else None
        if fixed_pv is not None and floating_pv is not None:
            fixed_total += fixed_pv
            float_total += floating_pv
        rows.append(dict(id=pid, reset=reset, end=end, pay=pay, source=source,
                         floating_rate=display(rate, "0.00000001"), fixed_coupon=display(fixed),
                         floating_coupon=display(floating), fixed_pv=display(fixed_pv),
                         floating_pv=display(floating_pv)))

    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, as_of=as_of, side=side,
                periods=rows, alerts=alerts, fixed_pv=None if alerts else display(fixed_total),
                floating_pv=None if alerts else display(float_total),
                net_pv=None if alerts else display(Fraction(fixed_total) + float_total))


def build_demo_data():
    return dict(as_of="2026-04-15", side="pay_fixed", fixed_rate="0.03",
                fixings={"2026-04-01": "0.032"},
                projection={"2026-07-01": "0.99", "2026-10-01": "0.98"},
                discount={"2026-04-16": "0.9999", "2026-07-02": "0.99", "2026-10-02": "0.97"},
                periods=[dict(id=pid, reset=start, end=end, pay=pay, notional="1000000", accrual="0.25")
                         for pid, start, end, pay in [
                             ("A", "2026-01-01", "2026-04-01", "2026-04-16"),
                             ("B", "2026-04-01", "2026-07-01", "2026-07-02"),
                             ("C", "2026-07-01", "2026-10-01", "2026-10-02")]])


def render_markdown(report):
    direction = "付固定" if report["side"] == "pay_fixed" else "收固定"
    lines = [f"# {TITLE}", "", NOTICE, "", f"估值日 {report['as_of']}，{direction}。参数状态为{POLICY}。",
             "", "## 未结算现金流", "", "|期次|重置日|期末|付款日|来源|浮动利率|固定息|浮动息|固定现值|浮动现值|",
             "|---|---|---|---|---|---:|---:|---:|---:|---:|"]
    for row in report["periods"]:
        source = "定盘" if row["source"] == "fixing" else "预测"
        values = [f"`{row['id']}`", row["reset"], row["end"], row["pay"], source,
                  row["floating_rate"], row["fixed_coupon"], row["floating_coupon"],
                  row["fixed_pv"], row["floating_pv"]]
        lines.append("|" + "|".join(v or "—" for v in values) + "|")
    lines += ["", "## 估值与风险", ""]
    if report["alerts"]:
        lines.append("数据不完整，暂停汇总净现值。")
        lines.extend(f"- **CRITICAL** `{a['id']}` {a['code']} {a['message']}" for a in report["alerts"])
    else:
        lines.append(f"固定腿现值 {report['fixed_pv']}，浮动腿现值 {report['floating_pv']}，"
                     f"净现值 **{report['net_pv']}**。")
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
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())

