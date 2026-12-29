#!/usr/bin/env python3
"""基金申赎摆动定价核算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "基金申赎摆动定价核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不构成最终审计结论或结算指令。"
FIELDS = ("base_nav", "opening_units", "subscription_units", "redemption_units",
          "trigger", "swing_factor")
ZERO, ONE = D("0"), D("1")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("须使用十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", token):
        raise ValueError("只接受普通十进制，整数最多 24 位，小数最多 12 位")
    n = D(token)
    if n < ZERO:
        raise ValueError("数值不能为负")
    return n or ZERO


def raw_number(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(text):
    return json.loads(text, parse_int=raw_number, parse_float=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


def plain(n):
    return format(n.normalize(), "f") if n else "0"


def rounded(n, scale="0.01"):
    result = n.quantize(D(scale), rounding=ROUND_HALF_UP)
    return format(result.copy_abs() if not result else result, "f")


def price(row, seen):
    if not isinstance(row, dict) or set(row) != {*FIELDS, "id"}:
        raise ValueError("记录须包含且仅包含 id 和六个核算字段")
    key = row["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
        raise ValueError("id 须为 1 至 64 位英文字母、数字、下划线或连字符")
    if key in seen:
        raise ValueError("id 重复")
    seen.add(key)
    values = {field: number(row[field]) for field in FIELDS}
    base, opening, sub, red, trigger, factor = values.values()
    if not base or trigger > ONE or factor >= ONE:
        raise ValueError("净值须为正，触发比例不得超过 1，摆动因子须小于 1")
    net = sub - red
    alerts = []
    result = dict(id=key, inputs={k: plain(v) for k, v in values.items()},
                  net_units=plain(net), alerts=alerts, settlement=None)
    if not opening:
        alerts.append(dict(level="CRITICAL", code="ZERO_OPENING", message="期初份额为零"))
    if red > opening:
        alerts.append(dict(level="CRITICAL", code="EXCESS_REDEMPTION", message="赎回超过期初份额"))
    if alerts:
        return result

    # 比较精确乘积，避免展示比例舍入改变触发结果。
    triggered = abs(net) > opening * trigger
    adjustment = (factor if net > ZERO else -factor) if triggered else ZERO
    nav = base * (ONE + adjustment)
    incoming, outgoing = rounded(sub * nav), rounded(red * nav)
    baseline = D(rounded(sub * base)) - D(rounded(red * base))
    cash_transfer = D(incoming) - D(outgoing) - baseline
    result["settlement"] = dict(
        net_ratio=rounded(net / opening, "0.000000000001"),
        triggered=triggered, applied_factor=plain(adjustment), swung_nav=plain(nav),
        subscription_amount=incoming, redemption_amount=outgoing,
        transfer_to_fund=rounded(net * (nav - base)),
        cash_transfer=rounded(cash_transfer))
    return result


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"cases"}:
        raise ValueError("根对象仅允许 cases 字段")
    rows = data["cases"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("cases 须为非空数组")
    seen = set()
    with localcontext() as ctx:
        # 三个最多 36 位的因子相乘，另为进位和比例舍入预留空间。
        ctx.prec = 120
        ctx.rounding = ROUND_HALF_UP
        return dict(policy=POLICY, disclaimer=NOTICE,
                    cases=[price(row, seen) for row in rows])


def demo():
    def case(key, opening, sub, red):
        return dict(id=key, base_nav="1.25", opening_units=opening,
                    subscription_units=sub, redemption_units=red,
                    trigger="0.05", swing_factor="0.01")
    return {"cases": [case("A", 100000, 6000, 1000), case("B", 100000, 9000, 1000),
                      case("C", 100000, 1000, 9000), case("D", 0, 500, 0),
                      case("E", 1000, 200, 1100)]}


def markdown(report):
    lines = [f"# {TITLE}", "", f"触发比例和摆动因子均为{report['policy']}。",
             report["disclaimer"], "", "比例用小数表示，金额单位为元。"]
    for row in report["cases"]:
        v, s = row["inputs"], row["settlement"]
        lines += ["", f"## `{row['id']}`", "",
                  f"基准净值 {v['base_nav']}，期初 {v['opening_units']} 份，"
                  f"申购 {v['subscription_units']} 份，赎回 {v['redemption_units']} 份，"
                  f"净申购 {row['net_units']} 份。",
                  f"触发比例 {v['trigger']}，摆动因子 {v['swing_factor']}。", ""]
        if s is None:
            lines.extend(f"- **{a['level']}** `{a['code']}` {a['message']}，暂停结算。"
                         for a in row["alerts"])
            continue
        state = "已触发" if s["triggered"] else "未触发"
        lines += [f"净申购比例 {s['net_ratio']}，{state}，实际因子 {s['applied_factor']}。",
                  "", "|结算净值|申购款|赎回款|理论转入基金|按分结算转入基金|",
                  "|---:|---:|---:|---:|---:|",
                  f"|{s['swung_nav']}|{s['subscription_amount']}|{s['redemption_amount']}|"
                  f"{s['transfer_to_fund']}|{s['cash_transfer']}|"]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(row["alerts"] for row in report["cases"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
