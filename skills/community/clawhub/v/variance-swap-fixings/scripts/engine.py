#!/usr/bin/env python3
"""方差互换定盘结算核验。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "方差互换定盘结算核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核验，不构成最终审计结论或结算指令。"
CENT = D("0.01")
DETAIL = D("0.000000000001")


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", raw):
        raise ValueError("须用普通十进制，整数最多 30 位，小数最多 18 位")
    return D(raw)


def number(value, key, *, positive=False, money=False, signed=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.adjusted() >= 30 or not -18 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 超出十进制范围")
        n = value
    else:
        n = token(str(value))
    if positive and n <= 0:
        raise ValueError(f"{key} 须为正")
    if not signed and n < 0:
        raise ValueError(f"{key} 不得为负")
    if money and n != n.quantize(CENT, rounding=ROUND_HALF_UP):
        raise ValueError(f"{key} 必须精确到分")
    return n or D(0)


def plain(n, unit=None):
    if unit is not None:
        n = n.quantize(unit, rounding=ROUND_HALF_UP)
    s = format(n or D(0), "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"缺少字段或存在多余字段，必填 {required}")


def check_date(s):
    if not isinstance(s, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", s):
        raise ValueError("定盘日期须为 YYYY-MM-DD")
    date.fromisoformat(s)
    return s


def observations(data):
    dates, rows = data["expected_dates"], data["fixings"]
    if not isinstance(dates, list) or not isinstance(rows, list) or len(dates) != len(rows) or len(rows) < 2:
        raise ValueError("日期清单与定盘须等长，且至少两项")
    previous = ""
    for expected, row in zip(dates, rows):
        if check_date(expected) <= previous:
            raise ValueError("应定盘日期重复或乱序")
        fields(row, "date close")
        if check_date(row["date"]) != expected:
            raise ValueError(f"{expected} 定盘缺失、重复或乱序")
        previous = expected
        yield expected, number(row["close"], "close", positive=True)


def calculate(data):
    fields(data, "expected_dates fixings annualizer strike cap notional reported_settlement", "tolerance")
    with localcontext(Context(prec=160, rounding=ROUND_HALF_UP)):
        annualizer = number(data["annualizer"], "annualizer", positive=True)
        strike = number(data["strike"], "strike")
        cap = number(data["cap"], "cap")
        notional = number(data["notional"], "notional", positive=True)
        reported = number(data["reported_settlement"], "reported_settlement", money=True, signed=True)
        tolerance = number(data.get("tolerance", 0), "tolerance", money=True)
        total = D(0)
        previous = None
        details = []
        for day, close in observations(data):
            item = dict(date=day, close=plain(close), log_return=None, squared_return=None)
            if previous is not None:
                change = (close / previous).ln()
                square = change * change
                total += square
                item.update(log_return=plain(change, DETAIL), squared_return=plain(square, DETAIL))
            details.append(item)
            previous = close

        count = len(details) - 1
        raw = total * annualizer / D(count)
        realized = min(raw, cap)
        settlement = ((realized - strike) * notional).quantize(CENT, rounding=ROUND_HALF_UP)
        difference = reported - settlement
        alerts = []
        if raw > cap:
            alerts.append(dict(level="WARNING", code="CAP_APPLIED", message="年化方差超过上限，已封顶。"))
        if abs(difference) > tolerance:
            alerts.append(dict(level="CRITICAL", code="SETTLEMENT_CONFLICT", message="结算差额绝对值超过容差。"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, fixings=details,
                    annualizer=plain(annualizer), strike=plain(strike), cap=plain(cap),
                    notional=plain(notional), tolerance=plain(tolerance), return_count=count,
                    sum_squared_returns=plain(total, DETAIL), uncapped_variance=plain(raw, DETAIL),
                    realized_variance=plain(realized, DETAIL), calculated_settlement=plain(settlement),
                    reported_settlement=plain(reported), difference=plain(difference), alerts=alerts)


def render_markdown(r):
    lines = [
        f"# {r['title']}", "", r["disclaimer"], "", f"参数及阈值均为{r['policy']}。",
        "", "## 结算核对", "",
        f"应结 {r['calculated_settlement']}，报送 {r['reported_settlement']}，"
        f"差额（报送减应结）{r['difference']}，容差 {r['tolerance']}。", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 方差计算", "",
              f"年化因子 {r['annualizer']}，方差执行价 {r['strike']}，"
              f"上限 {r['cap']}，名义本金 {r['notional']}。",
              f"收益期数 {r['return_count']}，平方和 {r['sum_squared_returns']}，"
              f"封顶前年化方差 {r['uncapped_variance']}，结算方差 {r['realized_variance']}。",
              "", "|定盘日期|收盘价|对数收益|收益平方|", "|---|---:|---:|---:|"]
    for row in r["fixings"]:
        lines.append(f"|{row['date']}|{row['close']}|{row['log_return'] or '—'}|{row['squared_return'] or '—'}|")
    return "\n".join(lines)


def build_demo_data():
    dates = ["2026-04-13", "2026-04-14", "2026-04-15"]
    return dict(expected_dates=dates, fixings=[dict(date=d, close=c) for d, c in zip(dates, [100, 101, 97])],
                annualizer=252, strike="0.04", cap="0.09", notional=1000000,
                reported_settlement="50001", tolerance="0.01")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(raw):
    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="结算冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
