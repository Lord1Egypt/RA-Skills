#!/usr/bin/env python3
"""锁箱交易价值流失扣款核算。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "锁箱交易价值流失扣款核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助核算工具，不构成最终审计结论或付款指令。"
ZERO = D("0")
CENT = D("0.01")


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象须且仅含字段 {names}")


def label(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff.-]{1,64}", value):
        raise ValueError("编号或类别格式无效")
    return value


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def number(value, key, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", value):
        raise ValueError(f"{key} 格式无效")
    n = D(value)
    places = 18 if key == "daily_ticker" else 2
    if (not n.is_finite() or n < ZERO or (positive and not n)
            or n.adjusted() >= 30 or not -places <= n.as_tuple().exponent <= 0):
        raise ValueError(f"{key} 符号或精度无效")
    return n or ZERO


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded, "f") if rounded else "0.00"


def calculate(data):
    with localcontext() as ctx:
        # 两个最多 30 位整数部分的因子、7 位天数及最多 20 位小数。
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "locked_price daily_ticker lock_date close_date transfers permitted_baskets")
    price = number(data["locked_price"], "locked_price", positive=True)
    rate = number(data["daily_ticker"], "daily_ticker")
    start, end = day(data["lock_date"]), day(data["close_date"])
    if start > end:
        raise ValueError("交割日早于锁箱日")
    days = D((end - start).days)
    ticker = price * rate * days
    rolled = price + ticker
    limits = data["permitted_baskets"]
    if not isinstance(limits, dict) or not isinstance(data["transfers"], list):
        raise ValueError("permitted_baskets 须为对象，transfers 须为数组")
    initial = {label(k): number(v, "额度") for k, v in limits.items()}
    remaining = initial.copy()
    seen = set()
    rows, alerts = [], []
    previous = start
    gross = covered = ZERO
    for item in data["transfers"]:
        fields(item, "id date category amount")
        ident, category = label(item["id"]), label(item["category"])
        if ident in seen:
            raise ValueError(f"转移编号重复 {ident}")
        seen.add(ident)
        when = day(item["date"])
        if not start < when <= end or when < previous:
            raise ValueError(f"转移 {ident} 超出期间或日期倒序")
        previous = when
        amount = number(item["amount"], "amount", positive=True)
        available = remaining.get(category, ZERO)
        used = min(available, amount)
        remaining[category] = available - used
        leakage = amount - used
        gross += amount
        covered += used
        rows.append(dict(id=ident, date=item["date"], category=category,
                         amount=money(amount), covered=money(used), leakage=money(leakage),
                         remaining=money(remaining[category])))
        if leakage:
            alerts.append(dict(level="CRITICAL", code="UNCOVERED_LEAKAGE",
                               message=f"转移 {ident} 未覆盖 {money(leakage)} 元"))
    deduction = gross - covered
    proceeds = rolled - deduction
    if proceeds < ZERO:
        alerts.append(dict(level="CRITICAL", code="NEGATIVE_PROCEEDS",
                           message="扣款超过滚存价，请复核差额。"))
    baskets = {k: dict(limit=money(initial.get(k, ZERO)), remaining=money(v))
               for k, v in remaining.items()}
    # 负净额恰逢半分时，分别舍入的两端可能相差一分。
    adjustment = D(money(proceeds)) + deduction - D(money(rolled))
    return dict(skill_id="581_ma_locked_box_leakage", policy=POLICY, disclaimer=NOTICE,
                lock_date=start.isoformat(), close_date=end.isoformat(), elapsed_days=int(days),
                locked_price=money(price), daily_ticker=format(rate.normalize(), "f"),
                ticker=money(ticker), rolled_price=money(rolled), total_transfers=money(gross),
                total_covered=money(covered), deduction=money(deduction),
                rounding_adjustment=money(adjustment), seller_proceeds=money(proceeds),
                baskets=baskets, transfers=rows, alerts=alerts)


def build_demo_data():
    return dict(locked_price="5000000", daily_ticker="0.0001",
                lock_date="2024-02-28", close_date="2024-03-01",
                permitted_baskets={"服务费": "10000"},
                transfers=[dict(id="T1", date="2024-02-29", category="服务费", amount="8000"),
                           dict(id="T2", date="2024-03-01", category="服务费", amount="3000")])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"日率、期间、额度与预警规则均为{r['policy']}。金额单位为元。",
             "", "## 交割对账", "",
             f"锁箱日 {r['lock_date']}，交割日 {r['close_date']}，共 {r['elapsed_days']} 天。",
             f"锁定价 {r['locked_price']}，日率 {r['daily_ticker']}，单利增值 {r['ticker']}。",
             f"转移合计 {r['total_transfers']}，额度覆盖 {r['total_covered']}。",
             f"滚存价 {r['rolled_price']} − 扣款 {r['deduction']} + 舍入调整 {r['rounding_adjustment']}"
             f" = **卖方净额 {r['seller_proceeds']}**。", "", "## 转移明细", "",
             "|编号|日期|类别|金额|覆盖|扣款|该类余额|", "|---|---|---|---:|---:|---:|---:|"]
    for t in r["transfers"]:
        lines.append("|{id}|{date}|{category}|{amount}|{covered}|{leakage}|{remaining}|".format(**t))
    lines += ["", "## 分类额度", "", "|类别|初始额度|余额|", "|---|---:|---:|"]
    for key, b in r["baskets"].items():
        lines.append(f"|{key}|{b['limit']}|{b['remaining']}|")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(token):
    if "e" in token or "E" in token or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法和非有限数")
    return D(token)


def load_json(raw):
    return json.loads(raw, parse_float=decimal_token, parse_int=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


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
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
