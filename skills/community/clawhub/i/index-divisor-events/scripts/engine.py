#!/usr/bin/env python3
"""指数成分调整除数连续性辅助复核。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "指数成分调整除数连续性"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或指数发布依据。"
ZERO = D("0")
BP = D("10000")


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("须用普通十进制，整数部分最多24位，小数最多12位")
    value = D(raw)
    return value if value else ZERO


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("JSON 对象键重复")
        obj[key] = value
    return obj


def parse_json(source):
    return json.loads(source, parse_float=token, parse_int=token,
                      parse_constant=token, object_pairs_hook=unique_object)


def number(obj, key, *, allow_zero=False):
    raw = obj[key]
    if isinstance(raw, bool) or not isinstance(raw, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(raw, D):
        if not raw.is_finite() or not -12 <= raw.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 精度或格式无效")
        raw = format(raw, "f")
    value = token(str(raw))
    if value < ZERO or (not value and not allow_zero):
        raise ValueError(f"{key} 超出允许范围")
    return value


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def basket(rows, replacement=False):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError("每个篮子须有1至10000条记录")
    seen = set()
    reference = opening = ZERO
    for row in rows:
        fields(row, "id shares float_factor reference_price" + (" opening_price" if replacement else ""))
        code = row["id"]
        if not isinstance(code, str) or not re.fullmatch(r"[A-Za-z0-9_.\u4e00-\u9fff-]{1,64}", code):
            raise ValueError("成分 id 格式无效")
        if code in seen:
            raise ValueError("同一篮子内成分 id 重复")
        seen.add(code)
        shares = number(row, "shares")
        factor = number(row, "float_factor")
        if shares != shares.to_integral_value() or factor > D("1"):
            raise ValueError("股数须为正整数，流通因子须在 (0,1] 内")
        units = shares * factor
        reference += units * number(row, "reference_price")
        if replacement:
            opening += units * number(row, "opening_price")
    return reference, opening


def display(value):
    # 极小非零值保留有效数字，避免将有效除数显示为零。
    scale = value.adjusted() - 11 if value and value.adjusted() < -12 else -12
    rounded = value.quantize(D("1").scaleb(scale), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def calculate(data):
    with localcontext() as ctx:
        # 限定输入位数后，交叉乘积可精确表示，除法只用于最终展示。
        ctx.prec = 320
        ctx.rounding = ROUND_HALF_UP
        fields(data, "old_divisor old_basket replacement_basket",
               "proposed_divisor warn_bps critical_bps")
        divisor = number(data, "old_divisor")
        old, _ = basket(data["old_basket"])
        ref, opening = basket(data["replacement_basket"], True)
        warn = number(data, "warn_bps", allow_zero=True) if "warn_bps" in data else D("1")
        critical = number(data, "critical_bps") if "critical_bps" in data else D("5")
        if warn >= critical:
            raise ValueError("warn_bps 必须小于 critical_bps")
        level = old / divisor
        if min(old, ref, opening, level) <= ZERO:
            raise ValueError("市值和指数点位须为正")
        # ref / level 等价于 ref * divisor / old，避免循环小数回代。
        numerator = ref * divisor
        result = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                      warn_bps=display(warn), critical_bps=display(critical),
                      old_divisor=display(divisor), old_float_value=display(old),
                      old_level=display(level), replacement_reference_value=display(ref),
                      new_divisor=display(numerator / old), reference_level=display(level),
                      opening_float_value=display(opening),
                      opening_level=display(opening * old / numerator),
                      market_points=display((opening - ref) * old / numerator),
                      market_bps=display((opening - ref) * BP / ref),
                      proposed_divisor=None, proposed_gap_bps=None, alerts=[])
        if "proposed_divisor" in data:
            proposed = number(data, "proposed_divisor")
            denominator = old * proposed
            gap = (numerator - denominator) * BP
            result.update(proposed_divisor=display(proposed),
                          proposed_gap_bps=display(gap / denominator))
            if abs(gap) > warn * denominator:
                severity = "CRITICAL" if abs(gap) > critical * denominator else "WARN"
                result["alerts"].append(dict(level=severity, code="DIVISOR_GAP",
                                             message="待核除数造成的参考点位偏差超过拟议阈值"))
        return result


def build_demo_data():
    return dict(old_divisor="1000", proposed_divisor="1100",
                old_basket=[dict(id="A", shares=100000, float_factor="0.5", reference_price=20),
                            dict(id="B", shares=50000, float_factor="0.8", reference_price=25)],
                replacement_basket=[
                    dict(id="A", shares=100000, float_factor="0.5", reference_price=20, opening_price="20.4"),
                    dict(id="C", shares=80000, float_factor="0.75", reference_price=25, opening_price="24.5")])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"偏差阈值（{r['policy']}）预警 {r['warn_bps']} bp，严重 {r['critical_bps']} bp。",
             "", "## 除数与点位", "", "|阶段|流通市值|除数|指数点位|", "|---|---:|---:|---:|",
             f"|调整前|{r['old_float_value']}|{r['old_divisor']}|{r['old_level']}|",
             f"|换篮参考|{r['replacement_reference_value']}|{r['new_divisor']}|{r['reference_level']}|",
             f"|换篮开盘|{r['opening_float_value']}|{r['new_divisor']}|{r['opening_level']}|",
             "", f"开盘市场变动 {r['market_points']} 点（{r['market_bps']} bp）。",
             "", "## 连续性复核", ""]
    if r["proposed_divisor"] is None:
        lines.append("未提供待核除数，未进行偏差检查。")
    else:
        lines.append(f"待核除数 {r['proposed_divisor']}，参考点位偏差 {r['proposed_gap_bps']} bp。")
        lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
        if not r["alerts"]:
            lines.append("偏差未超过预警阈值。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "命令参数无效，请使用 --help 查看用法。\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏示例")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重偏差返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = parse_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("输入无效，请检查文件、UTF-8 编码、嵌套深度和数值。", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
