#!/usr/bin/env python3
"""承租人期末付款与使用权资产辅助测算。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "商业办公/设备租赁递增租金、免租期分摊与 IFRS 16 / CAS 21 使用权资产摊销核算器"
NOTICE = "仅供辅助核算，不构成注册会计师审计意见或最终审计结论。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
ZERO = D("0.00")
CENT = D("0.01")
LIMIT = D("1000000000000000")


def money(n):
    result = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return result or ZERO


def number(v, key, rate=False, signed=False):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(v, str) and not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,8})?", v):
        raise ValueError(f"{key} 数字格式错误")
    n = D(v)
    if (not n.is_finite() or n.as_tuple().exponent < (-8 if rate else -2)
            or n > (D(100) if rate else LIMIT) or (n <= -100 if signed else n < 0)):
        raise ValueError(f"{key} 超出范围或精度")
    return (n or D(0)) if rate else money(n)


def integer(v, key, high=600):
    if type(v) is not int or not 1 <= v <= high:
        raise ValueError(f"{key} 需要 1 至 {high} 的整数")
    return v


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段错误，必填 {required}，可选 {optional or '无'}")


def events(data, key, required, seen):
    items = data.get(key, [])
    if not isinstance(items, list) or len(items) > 600:
        raise ValueError(f"{key} 需要至多 600 项的数组")
    for item in items:
        fields(item, "id " + required)
        tag = item["id"]
        if (not isinstance(tag, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", tag)
                or tag in seen):
            raise ValueError("事件 ID 无效或重复")
        seen.add(tag)
        yield item


def terms(data):
    fields(data, "months frequency monthly_rent annual_ibr_pct",
           "free_ranges step index_changes deposit direct_cost incentive "
           "asset_new_value short_months low_value expected_liability")
    months = integer(data["months"], "months")
    frequency = data["frequency"]
    if frequency not in ("monthly", "quarterly"):
        raise ValueError("frequency 无效")
    width = 1 if frequency == "monthly" else 3
    if months % width:
        raise ValueError("季付需要完整季度")
    rent = number(data["monthly_rent"], "monthly_rent")
    if not rent:
        raise ValueError("月租须为正")
    interval, increase = 600, D(0)
    if "step" in data:
        step = data["step"]
        fields(step, "every_months pct")
        interval = integer(step["every_months"], "every_months")
        increase = number(step["pct"], "pct", rate=True)
    seen, free = set(), set()
    last = 0
    for item in events(data, "free_ranges", "start end", seen):
        start = integer(item["start"], "start", months)
        last_end = integer(item["end"], "end", months)
        if not last < start <= last_end:
            raise ValueError("免租月份逆序或重叠")
        free.update(range(start, last_end + 1))
        last = last_end
    changes = {}
    last = 1
    for item in events(data, "index_changes", "period pct", seen):
        p = integer(item["period"], "period", months // width)
        if p <= last:
            raise ValueError("指数生效期须从第二期起严格递增")
        changes[p] = number(item["pct"], "pct", rate=True, signed=True)
        last = p
    base = []
    for m in range(1, months + 1):
        if m > 1 and (m - 1) % interval == 0:
            rent = money(rent * (1 + increase / 100))
            if rent > LIMIT:
                raise ValueError("递增租金超限")
        base.append(ZERO if m in free else rent)
    return width, base, changes


def measure(base, width, start, factor, rate):
    """按当前指数重建剩余月租和期末付款，以未取整现值逆推各期余额。"""
    cash = []
    for i in range(start, len(base), width):
        amounts = [money(v * factor) for v in base[i:i + width]]
        if max(amounts) > LIMIT:
            raise ValueError("指数调整后月租超限")
        cash.append(sum(amounts, ZERO))
    pv = [ZERO] * (len(cash) + 1)
    for i in reversed(range(len(cash))):
        pv[i] = (cash[i] + pv[i + 1]) / (1 + rate)
    return cash, pv


def calculate(data):
    with localcontext(Context(prec=64, rounding=ROUND_HALF_UP)):
        return _calculate(data)


def _calculate(data):
    width, base, changes = terms(data)
    ibr = number(data["annual_ibr_pct"], "annual_ibr_pct", rate=True)
    rate = ibr * width / 1200
    deposit, cost, incentive = (number(data.get(k, 0), k)
                                for k in ("deposit", "direct_cost", "incentive"))
    short = integer(data.get("short_months", 12), "short_months")
    low = number(data.get("low_value", 30000), "low_value")
    value = None
    if "asset_new_value" in data:
        value = number(data["asset_new_value"], "asset_new_value")
        if not value:
            raise ValueError("全新价值须为正")
    factor = D(1)
    cash, pv = measure(base, width, 0, factor, rate)
    count = len(cash)
    liability = money(pv[0])
    asset = liability + cost - incentive
    if asset < 0:
        raise ValueError("激励超过初始负债与直接成本之和")
    alerts = []

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    expected = None
    if "expected_liability" in data:
        expected = number(data["expected_liability"], "expected_liability")
        if expected != liability:
            alert("CRITICAL", "LIABILITY_CONFLICT", f"申报初始负债 {expected} 与测算 {liability} 不符")
    if len(base) <= short:
        alert("WARNING", "SHORT_TERM", "租期达到短期筛查条件，请复核豁免资格")
    if value is not None and value <= low:
        alert("WARNING", "LOW_VALUE", "全新价值达到低价值筛查条件，请复核豁免资格")
    report = dict(title=TITLE, disclaimer=NOTICE, policy=POLICY, short_months=short,
                  low_value=low, asset_new_value=value, months=len(base),
                  frequency=data["frequency"], annual_ibr_pct=format(ibr, "f"),
                  deposit=deposit, direct_cost=cost, incentive=incentive,
                  initial_outflow=deposit + cost - incentive, initial_liability=liability,
                  expected_liability=expected, initial_rou=asset, alerts=alerts)
    rows = []
    segment = 0
    basis = asset
    depreciated = ZERO
    failed = False
    for i in range(count):
        adjustment = gain = ZERO
        change = changes.get(i + 1, D(0))
        if change:
            factor *= 1 + change / 100
            cash, pv = measure(base, width, i * width, factor, rate)
            adjustment = money(pv[0]) - liability
            liability += adjustment
            gain = max(ZERO, -(asset + adjustment))
            asset += adjustment + gain
            segment, basis, depreciated = i, asset, ZERO
        j = i - segment
        paid = cash[j]
        # 两端现值分别入账到分，利息吸收相邻余额的取整差。
        principal = liability - money(pv[j + 1])
        interest = paid - principal
        if abs(interest - pv[j] * rate) > CENT or interest < 0:
            failed = True
        liability -= principal
        target = money(basis * (j + 1) / (count - segment))
        depreciation = target - depreciated
        depreciated = target
        asset -= depreciation
        refund = deposit if i + 1 == count else ZERO
        rows.append(dict(period=i + 1, index_pct=format(change, "f"), cash_rent=paid,
                         deposit_refund=refund, net_outflow=paid - refund,
                         remeasurement=adjustment, gain=gain, interest=interest,
                         principal=principal, closing_liability=liability,
                         depreciation=depreciation, closing_rou=asset))
    total = sum((row["cash_rent"] for row in rows), ZERO)
    allocated = deferred = ZERO
    for row in rows:
        target = money(total * row["period"] / count)
        expense = target - allocated
        allocated = target
        variance = expense - row["cash_rent"]
        deferred += variance
        row.update(straight_rent=expense, variance=variance, deferred=deferred)
    audit_debt = report["initial_liability"]
    audit_asset = report["initial_rou"]
    for row in rows:
        audit_debt += row["remeasurement"] + row["interest"] - row["cash_rent"]
        audit_asset += row["remeasurement"] + row["gain"] - row["depreciation"]
        if (audit_debt != row["closing_liability"] or audit_asset != row["closing_rou"]
                or min(audit_debt, audit_asset) < 0):
            failed = True
    if failed or audit_debt or audit_asset or deferred:
        alert("CRITICAL", "NON_CONVERGENCE", "摊销表利息、余额勾稽或期末归零检查失败")
    report.update(total_rent=total, schedule=rows)
    return report


def build_demo_data():
    return dict(months=30, frequency="quarterly", monthly_rent=8000, annual_ibr_pct="4.8",
                free_ranges=[dict(id="F", start=1, end=3)],
                step=dict(every_months=24, pct=5), index_changes=[dict(id="I", period=6, pct=2)],
                deposit=16000, direct_cost=1200, incentive=3000, asset_new_value=28000,
                expected_liability=210000)


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"豁免筛查（{POLICY}）短期上限 {r['short_months']} 个月，低价值上限 {r['low_value']} 元，"
             f"全新价值 {r['asset_new_value'] or '未提供'}。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    freq = "月" if r["frequency"] == "monthly" else "季"
    lines += ["", "## 初始计量（元）", "",
              f"租期 {r['months']} 个月，按{freq}末付款，名义年 IBR {r['annual_ibr_pct']}%。",
              f"押金 {r['deposit']}，直接成本 {r['direct_cost']}，激励 {r['incentive']}，"
              f"初始净流出 {r['initial_outflow']}。",
              f"初始负债 {r['initial_liability']}，初始使用权资产 {r['initial_rou']}，"
              f"现金租金合计 {r['total_rent']}。"]
    for title, labels, keys in (
        ("现金流与全期直线租金对照", "期|指数变动%|租金|退押金|净流出|直线租金|差额|累计递延",
         "period index_pct cash_rent deposit_refund net_outflow straight_rent variance deferred"),
        ("负债与使用权资产", "期|重估调整|重估收益|利息|本金|期末负债|折旧|期末资产",
         "period remeasurement gain interest principal closing_liability depreciation closing_rou"),
    ):
        lines += ["", "## " + title, "", "|" + labels + "|", "|" + "---:|" * 8]
        lines.extend("|" + "|".join(str(row[k]) for k in keys.split()) + "|" for row in r["schedule"])
    return "\n".join(lines)


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def decimal_token(token):
    if not re.fullmatch(r"-?[0-9]{1,16}\.[0-9]{1,8}", token):
        raise ValueError("仅支持普通十进制数字")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="脱敏演示")
    group.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_float=decimal_token, parse_constant=decimal_token)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=lambda n: format(n, "f"))
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
