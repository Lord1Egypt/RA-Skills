#!/usr/bin/env python3
"""组合行业配置选股归因，单期算术收益。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "组合行业配置选股归因"
ZERO = D("0")
ONE = D("1")
WARN = D("0.05")
CRITICAL = D("0.10")
FIELDS = ("portfolio_weight", "benchmark_weight", "portfolio_return", "benchmark_return")
EFFECTS = ("allocation", "selection", "interaction")


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,18})?", raw):
        raise ValueError("仅接受普通十进制数，整数最多24位，小数最多18位")
    return D(raw)


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=token,
                      parse_float=token, parse_constant=token, object_pairs_hook=unique_object)


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须是十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -18 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 24:
            raise ValueError(f"{field} 数值无效")
        n = value
    else:
        n = token(str(value))
    if field.endswith("_weight"):
        if not ZERO <= n <= ONE:
            raise ValueError(f"{field} 权重超出 [0,1]")
    elif n < -ONE:
        raise ValueError(f"{field} 简单收益率不能低于 -1")
    return n if n else ZERO


def validate(data):
    if not isinstance(data, dict) or set(data) != {"sectors"}:
        raise ValueError("顶层仅需 sectors")
    rows = data["sectors"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError("sectors 须为含 1 至 10000 项的数组")
    seen = set()
    parsed = []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != {"id", *FIELDS}:
            raise ValueError(f"第 {i} 行字段缺失或多余")
        key = row["id"]
        if (not isinstance(key, str) or not 1 <= len(key) <= 64 or key != key.strip()
                or not key.isprintable()):
            raise ValueError(f"第 {i} 行行业 ID 无效")
        if key in seen:
            raise ValueError(f"第 {i} 行行业 ID 重复")
        seen.add(key)
        parsed.append((key, *(number(row[f], f) for f in FIELDS)))
    for col, label in ((1, "组合"), (2, "基准")):
        if sum((r[col] for r in parsed), ZERO) != ONE:
            raise ValueError(f"{label}权重合计必须精确等于 1")
    return parsed


def display(value):
    rounded = value.quantize(D("0.000000000000000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def calculate(data):
    # 24 位整数，三因子乘积最多 54 位小数，另留累加位。
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        rows = validate(data)
        portfolio = sum((p * rp for _, p, b, rp, rb in rows), ZERO)
        benchmark = sum((b * rb for _, p, b, rp, rb in rows), ZERO)
        active = portfolio - benchmark
        totals = dict.fromkeys(EFFECTS, ZERO)
        sectors = []
        alerts = []
        for key, p, b, rp, rb in rows:
            gap = p - b
            spread = rp - rb
            effects = dict(allocation=gap * (rb - benchmark),
                           selection=b * spread, interaction=gap * spread)
            for name, value in effects.items():
                totals[name] += value
            sectors.append(dict(id=key, weight_gap=display(gap), return_gap=display(spread),
                                **{k: display(v) for k, v in effects.items()}))
            if abs(gap) >= WARN:
                alerts.append(dict(id=key, level="CRITICAL" if abs(gap) >= CRITICAL else "WARNING",
                                   weight_gap=display(gap)))
        total = sum(totals.values(), ZERO)
        if total != active:
            raise ValueError("三项效应合计与主动收益冲突")
        return dict(policy="拟议 / PENDING_POLICY_PARAM",
                    warning_gap=display(WARN), critical_gap=display(CRITICAL),
                    disclaimer="仅作归因辅助工具，不构成最终审计结论或投资建议。",
                    portfolio_return=display(portfolio), benchmark_return=display(benchmark),
                    active_return=display(active), effects_total=display(total),
                    residual=display(active - total), **{k: display(v) for k, v in totals.items()},
                    sectors=sectors, alerts=alerts)


def build_demo_data():
    return {"sectors": [
        dict(id=key, **dict(zip(FIELDS, values)))
        for key, *values in [
            ("行业甲", "0.50", "0.40", "0.08", "0.06"),
            ("行业乙", "0.28", "0.35", "-0.03", "-0.01"),
            ("行业丙", "0.22", "0.25", "0.04", "0.05"),
        ]
    ]}


def escape_id(key):
    return re.sub(r"([\\|\x60*_{}\[\]()<>!&#~$])", r"\\\1", key)


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"行业权重差绝对值阈值（{r['policy']}）达到 {r['warning_gap']} 预警，"
             f"达到 {r['critical_gap']} 严重。所有数值均为小数比率。", "",
             "## 收益核对", "",
             f"组合收益 {r['portfolio_return']}，基准收益 {r['benchmark_return']}，"
             f"主动收益 {r['active_return']}。",
             f"效应合计 {r['effects_total']}，舍入前核对差额 {r['residual']}。", "",
             "|行业|权重差|收益差|配置|选股|交互|", "|---|---:|---:|---:|---:|---:|"]
    for s in r["sectors"]:
        lines.append(f"|{escape_id(s['id'])}|{s['weight_gap']}|{s['return_gap']}|"
                     f"{s['allocation']}|{s['selection']}|{s['interaction']}|")
    lines.extend([f"|合计|—|—|{r['allocation']}|{r['selection']}|{r['interaction']}|",
                  "", "## 偏离提示", ""])
    lines.extend(f"- **{a['level']}** {escape_id(a['id'])} 权重差 {a['weight_gap']}"
                 for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    source.add_argument("--demo", action="store_true", help="脱敏示例")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重偏离时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_json(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
