#!/usr/bin/env python3
"""回购换券折扣覆盖核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "回购换券折扣覆盖核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，须人工复核，不构成最终审计结论。"
ZERO, ONE, HUNDRED = D("0"), D("1"), D("100")


def token(raw):
    if "e" in raw.lower() or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("须用普通十进制数，整数最多30位，小数最多12位")
    return D(raw) or ZERO


def number(row, key):
    value = row[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = value if isinstance(value, D) else token(str(value))
    if (not n.is_finite() or n.adjusted() >= 30 or n.as_tuple().exponent < -12
            or n < ZERO or (key == "haircut_pct" and n > HUNDRED)):
        raise ValueError(f"{key} 超出允许范围")
    return n or ZERO


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象须恰含字段 {names}")


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        # 30 integer + 12 fractional digits per input, up to 1000 positions.
        # Even a 10^-40 lot and its corresponding count fit exactly.
        ctx.prec = 180
        ctx.rounding = ROUND_HALF_UP
        return compute(data)


def compute(data):
    fields(data, "holdings incoming required_cover")
    required = number(data, "required_cover")
    holdings = data["holdings"]
    if not isinstance(holdings, list) or len(holdings) > 1000:
        raise ValueError("holdings 须为最多1000项的数组")
    seen, rows, alerts = set(), [], []

    def security(row, quantities):
        fields(row, "id dirty_price haircut_pct " + quantities)
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
            raise ValueError("券标识无效")
        if key in seen:
            raise ValueError("券标识重复")
        seen.add(key)
        price = number(row, "dirty_price")
        cut = number(row, "haircut_pct")
        return key, price * (HUNDRED - cut) / (HUNDRED * HUNDRED)

    def flag(code, message):
        alerts.append(dict(level="CRITICAL", code=code, message=message))

    remaining = ZERO
    for row in holdings:
        key, rate = security(row, "units release_units")
        balance = number(row, "units") - number(row, "release_units")
        cover = None
        if balance < ZERO:
            flag("NEGATIVE_HOLDING", f"{key} 释放后持仓为负")
        else:
            value = balance * rate
            remaining += value
            cover = money(value)
        rows.append(dict(id=key, remaining_units=plain(balance), cover=cover))

    incoming = data["incoming"]
    key, rate = security(incoming, "lot_units")
    size = number(incoming, "lot_units")
    if not size:
        raise ValueError("lot_units 须为正")
    lot = size * rate
    report = dict(policy=POLICY, disclaimer=NOTICE, required_cover=money(required),
                  holdings=rows, incoming_id=key, lot_cover=money(lot),
                  remaining_cover=None, shortfall=None, minimum_lots=None,
                  incoming_units=None, checks=[], alerts=alerts)
    negative = bool(alerts)
    if not lot:
        flag("ZERO_LOT_VALUE", f"{key} 每手折后价值为零")
    if negative:
        return report
    gap = max(ZERO, required - remaining)
    report.update(remaining_cover=money(remaining), shortfall=money(gap))
    if gap and not lot:
        return report

    # Test the integral quotient, then its successor only if still short.
    lower = gap // lot if gap else ZERO
    count = lower if remaining + lower * lot >= required else lower + ONE
    for n in ([count - ONE, count] if count else [ZERO]):
        total = remaining + n * lot
        report["checks"].append(dict(lots=plain(n), cover=money(total),
                                     meets_required=total >= required))
    report.update(minimum_lots=plain(count), incoming_units=plain(count * size))
    return report


def demo():
    return dict(required_cover="900000", holdings=[
        dict(id="A", units=1000000, release_units=200000, dirty_price="101.25", haircut_pct=5),
        dict(id="B", units=100000, release_units=0, dirty_price=100, haircut_pct=10)],
        incoming=dict(id="C", lot_units=10000, dirty_price=100, haircut_pct=100))


def markdown(r):
    def show(v):
        return "无法核算" if v is None else v

    lines = [f"# {TITLE}", "", f"覆盖要求与折扣率均为{r['policy']}。{r['disclaimer']}",
             "", "## 释放后持仓", "", "|券标识|剩余面值|折后覆盖额（元）|",
             "|---|---:|---:|"]
    for row in r["holdings"]:
        lines.append(f"|{row['id']}|{row['remaining_units']}|{show(row['cover'])}|")
    lines += ["", "## 补券核算", "",
              f"要求 {r['required_cover']} 元，剩余 {show(r['remaining_cover'])} 元，"
              f"缺口 {show(r['shortfall'])} 元。",
              "", f"换入 {r['incoming_id']} 每手覆盖 {r['lot_cover']} 元，"
              f"最少手数 {show(r['minimum_lots'])}，换入面值 {show(r['incoming_units'])}。",
              "", "金额展示到分，是否达标按未舍入值判断。", ""]
    for check in r["checks"]:
        state = "达标" if check["meets_required"] else "不足"
        lines.append(f"- {check['lots']} 手，合计 {check['cover']} 元，{state}")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(
                encoding="utf-8-sig")
            data = json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                              object_pairs_hook=unique)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    if sys.stdin is not None:
        sys.stdin.reconfigure(encoding="utf-8-sig")
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
