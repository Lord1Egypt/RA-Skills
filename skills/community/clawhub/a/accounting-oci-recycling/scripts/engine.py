#!/usr/bin/env python3
"""现金流套保储备重分类核算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "现金流套保储备重分类核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，不构成最终审计结论或入账依据。"
ZERO, ONE, CENT = D("0"), D("1"), D("0.01")
AMOUNTS = ("hedge_change", "hedged_change", "opening_gross")
RATIOS = ("earnings_fraction", "basis_fraction")
FIELDS = {"id", *AMOUNTS, *RATIOS}


def numeric_token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", raw):
        raise ValueError("仅接受普通十进制数，整数最多 30 位，小数最多 18 位")
    return D(raw)


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -18 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{field} 精度或格式无效")
        value = format(value, "f")
    n = numeric_token(str(value))
    if field in RATIOS and not ZERO <= n <= ONE:
        raise ValueError(f"{field} 须在 0 至 1 之间")
    return n if n else ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=numeric_token, parse_float=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded if rounded else ZERO, ".2f")


def fraction(n):
    return format(n.normalize(), "f")


def reconcile(row, alerts):
    key = row["id"]
    hedge, item, opening = (number(row[k], k) for k in AMOUNTS)
    earnings, basis = (number(row[k], k) for k in RATIOS)
    effective = ZERO
    if hedge < ZERO < item or item < ZERO < hedge:
        effective = min(abs(hedge), abs(item)).copy_sign(hedge)
    residual = hedge - effective
    result = dict(id=key, hedge_change=money(hedge), hedged_change=money(item),
                  opening_gross=money(opening), effective=money(effective),
                  ineffective=money(residual), gross_movement=money(effective - opening),
                  earnings_fraction=fraction(earnings), basis_fraction=fraction(basis))
    if residual:
        alerts.append(dict(id=key, level="WARNING", code="INEFFECTIVE",
                           message="存在未抵销的套保工具变动，请复核无效部分。"))
    if earnings + basis > ONE:
        alerts.append(dict(id=key, level="CRITICAL", code="OVER_RELEASE",
                           message="释放比例合计超过 1，已拒绝该笔分配。"))
        result.update(to_earnings=None, to_basis=None, closing=None)
    else:
        profit = effective * earnings
        asset = effective * basis
        result.update(to_earnings=money(profit), to_basis=money(asset),
                      closing=money(effective - profit - asset))
    return result


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"hedges"}:
        raise ValueError("顶层仅允许 hedges 字段")
    rows = data["hedges"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("hedges 须为含 1 至 1000 条记录的数组")
    seen, results, alerts = set(), [], []
    with localcontext() as ctx:
        # 30 integer digits, 36 fractional digits after multiplication, plus carry.
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        for index, row in enumerate(rows, 1):
            if not isinstance(row, dict) or set(row) != FIELDS:
                raise ValueError(f"第 {index} 条字段缺失或多余")
            key = row["id"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
                raise ValueError(f"第 {index} 条 id 格式无效")
            if key in seen:
                raise ValueError(f"第 {index} 条 id 重复")
            seen.add(key)
            results.append(reconcile(row, alerts))
    return dict(policy=POLICY, disclaimer=NOTICE, results=results, alerts=alerts)


def build_demo_data():
    return {"hedges": [
        dict(id="A", hedge_change=800, hedged_change=-900, opening_gross=300,
             earnings_fraction="0.25", basis_fraction="0.5"),
        dict(id="B", hedge_change=-750, hedged_change=600, opening_gross=-400,
             earnings_fraction="0.4", basis_fraction="0.1"),
        dict(id="C", hedge_change=500, hedged_change=-500, opening_gross=0,
             earnings_fraction="0.7", basis_fraction="0.4"),
    ]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"复核规则为{report['policy']}。金额单位沿用输入，转出额按储备方向列示。",
             "", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** `{a['id']}` {a['code']} {a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 累计抵销与储备变动", "",
              "|编号|工具变动|项目变动|无效部分|期初毛储备|本期毛变动|累计有效额|",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for r in report["results"]:
        lines.append("|`{id}`|{hedge_change}|{hedged_change}|{ineffective}|"
                     "{opening_gross}|{gross_movement}|{effective}|".format(**r))
    lines += ["", "## 储备分配", "",
              "|编号|损益比例|基础调整比例|转入损益|转入资产基础|期末余额|",
              "|---|---:|---:|---:|---:|---:|"]
    for r in report["results"]:
        amounts = "|".join(r[k] or "拒绝分配" for k in ("to_earnings", "to_basis", "closing"))
        lines.append(f"|`{r['id']}`|{r['earnings_fraction']}|{r['basis_fraction']}|{amounts}|")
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
    parser.add_argument("--strict-exit", action="store_true", help="存在严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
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
