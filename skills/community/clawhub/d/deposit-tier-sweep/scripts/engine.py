#!/usr/bin/env python3
"""多账户阶梯存款调拨优化。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "多账户阶梯存款调拨优化"
ZERO = Decimal("0")
CENT = Decimal("0.01")


def token(raw):
    if "e" in raw or "E" in raw or raw in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法及非有限数")
    return Decimal(raw)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:[.][0-9]+)?", value):
        raise ValueError(f"{key} 格式无效")
    n = Decimal(value)
    rate = key == "daily_rate"
    if (not n.is_finite() or n < ZERO or n.as_tuple().exponent < (-18 if rate else -2)
            or (n > Decimal("1") if rate else n.adjusted() >= 30)):
        raise ValueError(f"{key} 超出范围或小数位过多")
    return n if n else ZERO


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象须且仅须包含 {keys}")


def rows(value, key):
    if not isinstance(value, list) or not value:
        raise ValueError(f"{key} 须为非空数组")
    return value


def validate(data):
    fields(data, "available_cash accounts")
    cash = number(data["available_cash"], "available_cash")
    floors = {}
    tiers = []
    for account in rows(data["accounts"], "accounts"):
        fields(account, "id floor bands")
        aid = account["id"]
        if not isinstance(aid, str) or not re.fullmatch(r"[\w.-]+", aid):
            raise ValueError("账户标识格式无效")
        if aid in floors:
            raise ValueError("账户标识重复")
        floor = floors[aid] = number(account["floor"], "floor")
        end = ZERO
        previous = Decimal("1")
        for band in rows(account["bands"], "bands"):
            fields(band, "lower upper daily_rate")
            low = number(band["lower"], "lower")
            high = number(band["upper"], "upper")
            rate = number(band["daily_rate"], "daily_rate")
            if low != end or high <= low:
                raise ValueError(f"{aid} 档位须从零开始，连续递增且不重叠")
            if rate > previous:
                raise ValueError(f"{aid} 边际日利率不得上升")
            tiers.append((rate, aid, low, high))
            end, previous = high, rate
        if floor > end:
            raise ValueError(f"{aid} 保底超过上限")
    if sum(floors.values(), ZERO) > cash:
        raise ValueError("现金不足以覆盖全部保底")
    return cash, floors, tiers


def money(value):
    return format(value.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def plain(value):
    s = format(value, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def calculate(data):
    with localcontext() as ctx:
        # 30 integer digits + 20 fractional digits in products, plus aggregation room.
        ctx.prec = 80
        cash, floors, tiers = validate(data)
        remaining = cash - sum(floors.values(), ZERO)
        balances = floors.copy()
        interest = dict.fromkeys(floors, ZERO)
        details = {aid: [] for aid in floors}
        # Non-increasing rates ensure that each account is visited in band order.
        for rate, aid, low, high in sorted(tiers, key=lambda t: (-t[0], t[1], t[2])):
            reserved = max(ZERO, min(high, floors[aid]) - low)
            extra = min(remaining, high - low - reserved)
            remaining -= extra
            balances[aid] += extra
            earned = (reserved + extra) * rate
            interest[aid] += earned
            details[aid].append(dict(lower=money(low), upper=money(high), daily_rate=plain(rate),
                                     reserved=money(reserved), added=money(extra),
                                     daily_interest=money(earned)))

        accounts = [dict(id=aid, floor=money(floors[aid]), balance=money(balances[aid]),
                         daily_interest=money(interest[aid]), bands=details[aid])
                    for aid in sorted(floors)]
        alerts = []
        if remaining:
            alerts.append(dict(level="CRITICAL", code="EXCESS_CASH",
                               message="现金超过全部账户上限，超额部分未配置、未计息。"))
        return dict(title=TITLE, policy="保底、档位及日利率均为拟议 / PENDING_POLICY_PARAM",
                    disclaimer="仅供辅助测算，不构成最终审计结论或调拨指令。",
                    available_cash=money(cash), allocated=money(cash - remaining),
                    excess_cash=money(remaining), daily_interest=money(sum(interest.values(), ZERO)),
                    accounts=accounts, alerts=alerts)


def build_demo_data():
    return dict(available_cash=155000, accounts=[
        dict(id="A", floor=25000, bands=[
            dict(lower=0, upper=20000, daily_rate="0.00012"),
            dict(lower=20000, upper=80000, daily_rate="0.00006")]),
        dict(id="B", floor=10000, bands=[
            dict(lower=0, upper=70000, daily_rate="0.00009")])])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["policy"], "", r["disclaimer"], "",
             f"可用现金 {r['available_cash']} 元，已配置 {r['allocated']} 元，"
             f"超额现金 {r['excess_cash']} 元，预计日息 {r['daily_interest']} 元。",
             "", "## 风险提示", ""]
    for alert in r["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']} {alert['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    for a in r["accounts"]:
        lines += ["", f"## 账户 `{a['id']}`", "",
                  f"保底 {a['floor']} 元，目标余额 {a['balance']} 元，日息 {a['daily_interest']} 元。",
                  "", "|下界（元）|上界（元）|日利率（小数）|保底占用（元）|追加（元）|日息（元）|",
                  "|---:|---:|---:|---:|---:|---:|"]
        for b in a["bands"]:
            lines.append(f"|{b['lower']}|{b['upper']}|{b['daily_rate']}|"
                         f"{b['reserved']}|{b['added']}|{b['daily_interest']}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="发生严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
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
