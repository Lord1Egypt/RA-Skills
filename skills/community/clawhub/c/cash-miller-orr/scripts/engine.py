#!/usr/bin/env python3
"""随机现金余额调拨边界。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "随机现金余额调拨边界"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或实际调拨指令。"
ZERO, TWO, THREE, FOUR = map(D, ("0", "2", "3", "4"))
CENT = D("0.01")
GRID = D("0.000000000000000001")
NUMBER = r"-?(?:0|[1-9][0-9]{0,35})(?:\.[0-9]{1,18})?"


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(NUMBER, raw):
        raise ValueError("须使用普通十进制，整数最多36位、小数最多18位")
    return D(raw)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -18 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 36:
            raise ValueError(f"{key} 数值无效")
        n = value
    else:
        n = token(str(value))
    if n < ZERO or (key == "r" and n == ZERO):
        raise ValueError("日利率须为正，其他数值须非负")
    return n if n else ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_json(raw):
    return json.loads(raw, parse_int=token, parse_float=token,
                      parse_constant=token, object_pairs_hook=unique_object)


def band_width(fee, variance, rate):
    """二分求 3d，保留带宽以避免 d 为循环小数时回乘产生误差。"""
    # 对 x = 3d，有 4r x³ = 81FV。最大 x < 10^31。
    rhs = D("81") * fee * variance
    if not rhs:
        return ZERO
    factor = FOUR * rate
    lo, hi = ZERO, D("1e49")
    for _ in range(164):
        mid = (lo + hi) // TWO
        x = mid * GRID
        lhs = factor * x * x * x
        if lhs == rhs:
            return x
        if lhs < rhs:
            lo = mid
        else:
            hi = mid
        if hi - lo == D("1"):
            # 所有比较点与半分舍入点均在网格上，开区间内取中点等价。
            return (lo + hi) * GRID / TWO
    raise ArithmeticError("二分未收敛")


def money(value):
    return format(value.quantize(CENT, rounding=ROUND_HALF_UP).copy_abs(), "f")


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"cases"}:
        raise ValueError("根对象仅接受 cases")
    cases = data["cases"]
    if not isinstance(cases, list) or not 1 <= len(cases) <= 1000:
        raise ValueError("cases 须含 1 至 1000 条记录")
    seen, results = set(), []
    # 交叉乘积最多 54 + 3×49 位，保留充分精度。
    with localcontext(Context(prec=220, rounding=ROUND_HALF_UP)):
        for row in cases:
            if not isinstance(row, dict) or set(row) != {"id", "V", "F", "r", "L", "B"}:
                raise ValueError("每条须且仅含 id、V、F、r、L、B")
            key = row["id"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
                raise ValueError("id 须为 1 至 64 位英文字母、数字、下划线或短横线")
            if key in seen:
                raise ValueError("id 重复")
            seen.add(key)
            v, f, r, floor, balance = (number(row[k], k) for k in ("V", "F", "r", "L", "B"))
            width = band_width(f, v, r)
            d = width / THREE
            target, ceiling = floor + d, floor + width
            if balance < floor:
                action, amount = "IN", target - balance
            elif balance > ceiling:
                action, amount = "OUT", balance - target
            else:
                action, amount = "HOLD", ZERO
            level = "CRITICAL" if action != "HOLD" else ("WARNING" if not d else "OK")
            results.append(dict(id=key, floor=money(floor), balance=money(balance),
                                d=money(d), target=money(target), ceiling=money(ceiling),
                                action=action, amount=money(amount), level=level))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results)


def build_demo_data():
    params = dict(V=20000000, F=10, r="0.00015", L=50000)
    return {"cases": [dict(params, id="base", B=65000), dict(params, id="low", B=48000),
                      dict(params, id="high", B=85000), dict(params, id="flat", V=0, B=50000)]}


def render_markdown(report):
    actions = {"IN": "调入", "OUT": "调出", "HOLD": "不调拨"}
    lines = [f"# {TITLE}", "", f"边界参数：{POLICY}。{NOTICE}", "",
             "金额单位为元。按舍入前数值判断，零带宽且未越界时提示 WARNING。", "",
             "|场景|余额|下限|间距 d|回归点|上限|建议|调拨额|级别|",
             "|---|---:|---:|---:|---:|---:|---|---:|---|"]
    for row in report["results"]:
        lines.append("|\x60{id}\x60|{balance}|{floor}|{d}|{target}|{ceiling}|{label}|{amount}|{level}|"
                     .format(**row, label=actions[row["action"]]))
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 路径")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="越界时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(x["level"] == "CRITICAL" for x in report["results"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
