"""电网谐波畸变分量核算。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "电网谐波畸变分量核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不能替代测量复核或最终审计。"
HUNDRED = D("100")
STEP = D("0.000001")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", value):
        raise ValueError(f"{key} 仅允许普通十进制，整数最多30位，小数最多18位")
    n = D(value)
    if not n.is_finite() or n < 0 or n.adjusted() >= 30 or n.as_tuple().exponent < -18:
        raise ValueError(f"{key} 超出非负十进制范围")
    return n.copy_abs()


def parse_token(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return number(token, "JSON 数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=parse_token, parse_float=parse_token,
                      parse_constant=parse_token, object_pairs_hook=unique_object)


def fields(obj, required):
    if not isinstance(obj, dict) or obj.keys() != set(required.split()):
        raise ValueError(f"字段必须且只能为 {required}")


def exact(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def rounded(n):
    return format(n.quantize(STEP, rounding=ROUND_HALF_UP), "f")


def calculate(data):
    # 每个输入最多48位，限值与分母乘积的平方最多192位。
    with localcontext(Context(prec=256, rounding=ROUND_HALF_UP)):
        return _calculate(data)


def _calculate(data):
    fields(data, "fundamental_rms demand_reference harmonics thd_limit_pct tdd_limit_pct")
    fundamental = number(data["fundamental_rms"], "fundamental_rms")
    demand = number(data["demand_reference"], "demand_reference")
    if not fundamental or not demand:
        raise ValueError("基波与需量参考值均须为正")
    if not isinstance(data["harmonics"], list):
        raise ValueError("harmonics 必须为数组")

    readings = {}
    for row in data["harmonics"]:
        fields(row, "order rms")
        order = number(row["order"], "order")
        if order < 2 or order != order.to_integral_value():
            raise ValueError("谐波次数须为不小于2的整数")
        if order in readings:
            raise ValueError("谐波次数重复")
        rms = number(row["rms"], "rms")
        readings[order] = (rms, rms * rms)

    total = sum((square for _, square in readings.values()), D(0))
    root = total.sqrt()
    ranking = []
    for order in sorted(readings, key=lambda k: (-readings[k][1], k)):
        rms, square = readings[order]
        share = square * HUNDRED / total if total else D(0)
        ranking.append(dict(order=int(order), rms=exact(rms), rms_squared=exact(square),
                            share_pct=rounded(share)))

    alerts = []
    report = dict(policy=POLICY, disclaimer=NOTICE, fundamental_rms=exact(fundamental),
                  demand_reference=exact(demand), sum_squared=exact(total),
                  harmonic_rms=rounded(root), ranking=ranking, alerts=alerts)
    for metric, base in (("thd", fundamental), ("tdd", demand)):
        key = metric + "_limit_pct"
        limit = number(data[key], key)
        report[key] = exact(limit)
        report[metric + "_pct"] = rounded(root * HUNDRED / base)
        # 非负两侧平方，避免开方、除法和展示舍入影响临界值。
        bound = base * limit
        if total * HUNDRED * HUNDRED > bound * bound:
            alerts.append(dict(level="CRITICAL", code=metric.upper() + "_EXCEEDED",
                               message=f"{metric.upper()} 未舍入值严格超过拟议限值 {exact(limit)}%"))
    return report


def build_demo_data():
    return dict(fundamental_rms=100, demand_reference=125,
                harmonics=[dict(order=5, rms=3), dict(order=7, rms=4)],
                thd_limit_pct="4.5", tdd_limit_pct=4)


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"限值均为{r['policy']}。",
             "", "## 核算结果", "",
             f"基波有效值 {r['fundamental_rms']}，需量参考值 {r['demand_reference']}。",
             f"谐波平方和 {r['sum_squared']}，合成谐波有效值 {r['harmonic_rms']}。",
             "", "|指标|结果 (%)|拟议限值 (%)|", "|---|---:|---:|",
             f"|THD|{r['thd_pct']}|{r['thd_limit_pct']}|",
             f"|TDD|{r['tdd_pct']}|{r['tdd_limit_pct']}|", "", "## 超限提示", ""]
    if not r["alerts"]:
        lines.append("两项均未超过拟议限值。")
    for alert in r["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']}　{alert['message']}")
    lines += ["", "## 分量贡献排序", "", "|次数|有效值|平方值|平方占比 (%)|",
              "|---:|---:|---:|---:|"]
    for row in r["ranking"]:
        lines.append(f"|{row['order']}|{row['rms']}|{row['rms_squared']}|{row['share_pct']}|")
    if not r["ranking"]:
        lines += ["", "空谱按零核算。"]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="超限时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
