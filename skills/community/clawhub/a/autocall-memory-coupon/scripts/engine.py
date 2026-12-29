#!/usr/bin/env python3
"""自动赎回票据记忆票息核算。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "自动赎回票据记忆票息核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不构成最终审计结论或投资建议。"
ZERO = D("0")
BARRIERS = ("call_barrier", "coupon_barrier", "loss_barrier")


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 须为十进制数")
    raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", raw):
        raise ValueError(f"{field} 格式错误或超出位数限制")
    n = D(raw)
    if n < ZERO:
        raise ValueError(f"{field} 不可为负")
    return n if n else ZERO


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("禁止科学计数法")
    number(raw, "JSON 数字")
    return raw


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("字段或标的 ID 重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_int=token, parse_float=token,
                      parse_constant=token, object_pairs_hook=unique_object)


def fields(obj, expected):
    if not isinstance(obj, dict) or obj.keys() != set(expected):
        raise ValueError("对象字段缺失或多余，应包含 " + ", ".join(expected))


def validate(data):
    fields(data, ("principal", "initial_spots", "fixings", *BARRIERS))
    principal = number(data["principal"], "principal")
    if not principal or principal != money(principal):
        raise ValueError("本金须为正且精确到分")
    barriers = {k: number(data[k], k) for k in BARRIERS}
    if not all(barriers.values()) or barriers["loss_barrier"] > D("1"):
        raise ValueError("障碍须为正，损失障碍不得超过 1")
    spots = data["initial_spots"]
    if not isinstance(spots, dict) or not spots:
        raise ValueError("initial_spots 须为非空对象")
    initial = {}
    for key, value in spots.items():
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
            raise ValueError("标的 ID 格式错误")
        initial[key] = number(value, "initial_spots")
        if not initial[key]:
            raise ValueError("期初价须为正")
    schedule = data["fixings"]
    if not isinstance(schedule, list) or not schedule:
        raise ValueError("fixings 须为非空数组")
    rows = []
    for row in schedule:
        fields(row, ("date", "spots", "coupon_rate"))
        day = row["date"]
        if not isinstance(day, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
            raise ValueError("日期须为 YYYY-MM-DD")
        date.fromisoformat(day)
        if rows and day <= rows[-1][0]:
            raise ValueError("观察日期须严格递增")
        fields(row["spots"], initial)
        prices = {k: number(row["spots"][k], f"{day} {k}") for k in initial}
        rows.append((day, prices, number(row["coupon_rate"], "coupon_rate")))
    return principal, barriers, initial, rows


def money(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def plain(n):
    return format(n.normalize(), "f")


def calculate(data):
    with localcontext() as ctx:
        # 每个输入最多 48 位，交叉乘积最多 96 位。
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        return settle(*validate(data))


def settle(principal, barriers, initial, rows):
    history, alerts = [], []
    balance = paid = ZERO
    for day, prices, rate in rows:
        # 交叉相乘比较原始比率，仅在比率相等时按 ID 字典序决胜。
        keys = iter(initial)
        worst = next(keys)
        for key in keys:
            left = prices[key] * initial[worst]
            right = prices[worst] * initial[key]
            if left < right or (left == right and key < worst):
                worst = key
        spot, base = prices[worst], initial[worst]
        coupon_hit = spot >= barriers["coupon_barrier"] * base
        called = spot >= barriers["call_barrier"] * base
        balance += principal * rate
        payment = money(balance) if coupon_hit else money(ZERO)
        paid += payment
        if coupon_hit:
            balance = ZERO
        history.append(dict(date=day, worst_id=worst,
                            ratio=plain((spot / base).quantize(D("0.000000000000000001"),
                                                               rounding=ROUND_HALF_UP)),
                            coupon_rate=plain(rate), coupon_hit=coupon_hit,
                            coupon_paid=str(payment), unpaid=plain(balance), called=called))
        if called:
            break

    payout = money(principal)
    event = "AUTOCALL" if called else "MATURITY_PAR"
    if not called and spot < barriers["loss_barrier"] * base:
        event = "MATURITY_LOSS"
        payout = money(principal * spot / base)
        alerts.append(dict(level="CRITICAL", code="LOSS_BARRIER_BREACH",
                           message="到期低于损失障碍，按最差比率偿付本金。"))
    if balance:
        alerts.append(dict(level="WARNING", code="UNPAID_COUPON",
                           message="终止时仍有未达支付条件的记忆票息。"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                principal=str(money(principal)), barriers={k: plain(v) for k, v in barriers.items()},
                observations=history, event=event, settlement_date=day,
                principal_paid=str(payout), coupons_paid=str(money(paid)),
                total_paid=str(money(paid + payout)), alerts=alerts)


def build_demo_data():
    return dict(principal=100000, initial_spots={"A": 100, "B": 50},
                call_barrier="1.05", coupon_barrier="0.8", loss_barrier="0.6",
                fixings=[
                    dict(date="2026-03-31", spots={"A": 98, "B": 35}, coupon_rate="0.02"),
                    dict(date="2026-06-30", spots={"A": 80, "B": 52}, coupon_rate="0.015"),
                    dict(date="2026-09-30", spots={"A": 110, "B": 25}, coupon_rate="0.02"),
                ])


def render_markdown(r):
    b = r["barriers"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"本金 {r['principal']}。障碍与期票息率均为{r['policy']}。",
             f"赎回障碍 {b['call_barrier']}，票息障碍 {b['coupon_barrier']}，损失障碍 {b['loss_barrier']}。",
             "", "## 观察明细", "",
             "|日期|最差标的|比率 R（展示）|期票息率|达标付息|支付票息|未付累计|自动赎回|",
             "|---|---|---:|---:|---|---:|---:|---|"]
    for row in r["observations"]:
        hit = "是" if row["coupon_hit"] else "否"
        call = "是" if row["called"] else "否"
        lines.append(f"|{row['date']}|`{row['worst_id']}`|{row['ratio']}|{row['coupon_rate']}|"
                     f"{hit}|{row['coupon_paid']}|{row['unpaid']}|{call}|")
    lines += ["", "## 结算", "", f"{r['settlement_date']} {r['event']}，"
              f"偿还本金 {r['principal_paid']}，累计已付票息 {r['coupons_paid']}，"
              f"全期共付 {r['total_paid']}。", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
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
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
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
