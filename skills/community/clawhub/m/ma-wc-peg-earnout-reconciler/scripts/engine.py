#!/usr/bin/env python3
"""并购交割价款与年度对赌核验。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "并购交易（M&A）营运资金基准（WC Peg）、净债务调整与对赌（Earn-Out）里程碑结算核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供并购财务辅助核验，不构成法律意见、会计签认或最终审计结论。"
ZERO = D("0.00")
BRIDGE = ("ev cash debt unfunded_pension deferred_revenue_haircut unpaid_taxes "
          "seller_expenses closing_wc peg band buyer_price seller_price tolerance")
MODES = ("dollar_for_dollar", "deadband", "tipping")


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names.split()):
        raise ValueError(f"对象字段须恰为 {names}")


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,2})?", raw):
        raise ValueError("仅接受整数部分最多18位、小数最多2位的普通十进制数")
    return D(raw)


def amount(value, key, signed=False):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 数值类型错误")
    n = token(str(value))
    if n < 0 and not signed:
        raise ValueError(f"{key} 不可为负")
    return money(n)


def money(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP) if n else ZERO


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)


def closing(obj, alerts):
    fields(obj, BRIDGE + " wc_mode")
    b = {k: amount(obj[k], k, k in ("closing_wc", "peg", "buyer_price", "seller_price"))
         for k in BRIDGE.split()}
    mode, band = obj["wc_mode"], b["band"]
    if mode not in MODES or (mode == "dollar_for_dollar" and band):
        raise ValueError("wc_mode 无效或逐元调整时 band 非零")
    gap = b["closing_wc"] - b["peg"]
    adjustment = gap
    if abs(gap) <= band:
        adjustment = ZERO
    elif mode == "deadband":
        adjustment = gap - band.copy_sign(gap)
    debt = b["debt"] + b["unfunded_pension"] + b["deferred_revenue_haircut"] + b["unpaid_taxes"]
    net = debt - b["cash"]
    price = b["ev"] - net - b["seller_expenses"] + adjustment
    b.update(wc_mode=mode, wc_gap=gap, wc_adjustment=adjustment,
             indebtedness=debt, net_debt=net, closing_price=price)
    for key, label, diff in (
        ("statement_variance", "买卖双方", b["buyer_price"] - b["seller_price"]),
        ("buyer_variance", "买方与核算价", b["buyer_price"] - price),
        ("seller_variance", "卖方与核算价", b["seller_price"] - price),
    ):
        b[key] = abs(diff)
        if b[key] > b["tolerance"]:
            alerts.append(dict(level="CRITICAL", code=key.upper(),
                               message=f"{label}差额 {b[key]} 超出容差 {b['tolerance']}"))
    return b


def curve(obj):
    if not isinstance(obj, dict) or obj.get("kind") not in ("cliff", "linear"):
        raise ValueError("kind 须为 cliff 或 linear")
    keys = "threshold max_payout"
    if obj["kind"] == "linear":
        keys += " target max target_payout"
    fields(obj, "kind catch_up " + keys)
    if type(obj["catch_up"]) is not bool:
        raise ValueError("catch_up 须为布尔值")
    p = {k: amount(obj[k], k) for k in keys.split()}
    if not p["max_payout"]:
        raise ValueError("max_payout 须为正")
    if obj["kind"] == "linear" and not (
        p["threshold"] < p["target"] < p["max"]
        and ZERO < p["target_payout"] <= p["max_payout"]
    ):
        raise ValueError("线性区间或奖励金额顺序错误")
    return dict(kind=obj["kind"], catch_up=obj["catch_up"], **p)


def award(p, actual, years):
    low = p["threshold"] * years
    cap = p["max_payout"] * years
    if actual < low:
        return ZERO
    if p["kind"] == "cliff" or actual >= p["max"] * years:
        return cap
    mid, pay = p["target"] * years, p["target_payout"] * years
    if actual <= mid:
        return money((actual - low) * pay / (mid - low))
    return money(pay + (actual - mid) * (cap - pay) / (p["max"] * years - mid))


def waterfall(rows, p, alerts):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
        raise ValueError("years 须有 1 至 100 条记录")
    seen = set()
    result = []
    previous = None
    actual_total = gross_total = offset_total = balance = ZERO
    for index, row in enumerate(rows, 1):
        fields(row, "id year actual holdback")
        ident = row["id"]
        if not isinstance(ident, str) or not re.fullmatch(r"[-A-Za-z0-9_.一-鿿]{1,64}", ident):
            raise ValueError("id 格式无效")
        if ident in seen:
            raise ValueError("id 重复")
        seen.add(ident)
        year = amount(row["year"], "year")
        if not (1 <= year <= 9999 and year == year.to_integral_value()):
            raise ValueError("year 须为 1 至 9999 的整数")
        if previous is not None and year != previous + D(1):
            raise ValueError("year 须逐年连续递增")
        previous = year
        actual = amount(row["actual"], "actual", signed=True)
        holdback = amount(row["holdback"], "holdback")
        actual_total += actual
        annual = award(p, actual, D(1))
        cumulative = award(p, actual_total, D(index))
        # 追补只增加已赚取的毛额，历史抵扣不会重新获得奖励。
        extra = max(ZERO, cumulative - gross_total - annual) if p["catch_up"] else ZERO
        gross = annual + extra
        balance += holdback
        offset = min(balance, gross)
        balance -= offset
        gross_total += gross
        offset_total += offset
        result.append(dict(id=ident, year=int(year), actual=actual, holdback=holdback,
                           actual_total=actual_total, annual=annual, cumulative=cumulative,
                           catch_up=extra, gross=gross, offset=offset, net=gross-offset,
                           remaining=balance))
    if balance:
        alerts.append(dict(level="WARNING", code="OPEN_HOLDBACK",
                           message=f"期末仍有 {balance} 待抵扣"))
    return result, dict(gross=gross_total, offset=offset_total,
                        net=gross_total-offset_total, remaining=balance)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        fields(data, "closing plan years")
        alerts = []
        bridge = closing(data["closing"], alerts)
        plan = curve(data["plan"])
        years, totals = waterfall(data["years"], plan, alerts)
        return dict(policy=POLICY, disclaimer=NOTICE, closing=bridge, plan=plan,
                    years=years, totals=totals, alerts=alerts)


def build_demo_data():
    return dict(
        closing=dict(ev=50000000, cash=3000000, debt=7000000, unfunded_pension=500000,
                     deferred_revenue_haircut=300000, unpaid_taxes=200000,
                     seller_expenses=800000, closing_wc=4600000, peg=5000000,
                     wc_mode="deadband", band=100000, buyer_price=43900000,
                     seller_price=44000000, tolerance=5000),
        plan=dict(kind="linear", catch_up=True, threshold=800000, target=1000000,
                  max=1200000, target_payout=500000, max_payout=800000),
        years=[dict(id="A", year=1, actual=700000, holdback=50000),
               dict(id="B", year=2, actual=1300000, holdback=0),
               dict(id="C", year=3, actual=1000000, holdback=600000)])


def render_markdown(r):
    b, p, t = r["closing"], r["plan"], r["totals"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"全部政策参数均为{r['policy']}。",
             "", "## 核验提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 交割价款", "",
              f"交割营运资金 {b['closing_wc']}，基准 {b['peg']}，偏差 {b['wc_gap']}，"
              f"按 {b['wc_mode']} 和带宽 {b['band']} 调整 {b['wc_adjustment']}。",
              "", f"债务 {b['debt']}，养老金缺口 {b['unfunded_pension']}，"
              f"递延收入折减 {b['deferred_revenue_haircut']}，未缴税 {b['unpaid_taxes']}，"
              f"合计 {b['indebtedness']}，扣除现金 {b['cash']} 后净债务 {b['net_debt']}。",
              "", f"企业价值 {b['ev']} − 净债务 {b['net_debt']} − 卖方费用 {b['seller_expenses']} "
              f"+ 营运资金调整 ({b['wc_adjustment']}) = **{b['closing_price']}**。",
              "", f"买方 {b['buyer_price']}（与核算价相差 {b['buyer_variance']}），"
              f"卖方 {b['seller_price']}（与核算价相差 {b['seller_variance']}），"
              f"双方相差 {b['statement_variance']}，容差 {b['tolerance']}。",
              "", "## 年度对赌", "",
              f"曲线 {p['kind']}，门槛 {p['threshold']}，年度上限 {p['max_payout']}，"
              f"累计追补{'开启' if p['catch_up'] else '关闭'}。"]
    if p["kind"] == "linear":
        lines.append(f"目标 {p['target']} 对应奖励 {p['target_payout']}，封顶指标 {p['max']}。")
    columns = ("year", "actual", "holdback", "actual_total", "annual", "cumulative",
               "catch_up", "gross", "offset", "net", "remaining")
    lines += ["", "|编号|年度|业绩|新增扣留|累计业绩|年度奖励|累计应得参考|追补|毛额|抵扣|净付|待抵|",
              "|" + "---|" * (1 + len(columns))]
    for row in r["years"]:
        cells = "|".join(str(row[key]) for key in columns)
        lines.append(f"|`{row['id']}`|{cells}|")
    lines += ["", f"累计毛额 {t['gross']}，抵扣 {t['offset']}，净付 **{t['net']}**，待抵 {t['remaining']}。"]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏模拟")
    source.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="存在严重差异时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = decode(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=str, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
