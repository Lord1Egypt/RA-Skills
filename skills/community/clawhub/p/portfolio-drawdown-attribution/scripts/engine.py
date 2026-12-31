#!/usr/bin/env python3
"""组合回撤区间损益归因。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "组合回撤区间损益归因"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助分析，不构成最终审计结论或投资建议。"
ZERO = D("0")
HUNDRED = D("100")
UNIT = D("0.000001")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要十进制数")
    token = str(value)
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError("只接受普通十进制数，整数最多 30 位，小数最多 12 位")
    return D(token) or ZERO


def raw_number(token):
    number(token)
    return token  # Preserve the spelling of very small fixed-point inputs.


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(text):
    return json.loads(text, parse_int=raw_number, parse_float=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    date.fromisoformat(value)
    return value


def amount(value):
    text = format(value or ZERO, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def percent(loss, peak):
    return (loss * HUNDRED / peak).quantize(UNIT, rounding=ROUND_HALF_UP) or ZERO


def calculate(data):
    with localcontext() as ctx:
        # 42 digits per input plus two list lengths (at most 19 digits each).
        # Cross-products of two such totals fit exactly.
        ctx.prec = 180
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "opening_date opening_nav days", "warn_pct critical_pct")
    opening = day(data["opening_date"])
    nav = number(data["opening_nav"])
    warn = number(data.get("warn_pct", "5"))
    critical = number(data.get("critical_pct", "10"))
    if not ZERO < warn < critical < HUNDRED:
        raise ValueError("须满足 0 < warn_pct < critical_pct < 100")
    if nav <= ZERO or not isinstance(data["days"], list) or not data["days"]:
        raise ValueError("期初净值须为正，days 须为非空数组")

    dates = [opening]
    navs = [nav]
    changes = [{}]
    high = peak = trough = 0
    best_loss = ZERO
    path = [dict(date=opening, nav=amount(nav), peak_date=opening, drawdown_pct="0")]
    for i, row in enumerate(data["days"], 1):
        fields(row, "date pnl", "external_flow")
        current = day(row["date"])
        if current <= dates[-1]:
            raise ValueError("日期重复或未严格递增")
        if number(row.get("external_flow", "0")) != ZERO:
            raise ValueError("不支持外部资金流")
        if not isinstance(row["pnl"], dict) or not row["pnl"]:
            raise ValueError("pnl 须为非空对象")
        entries = {}
        for key, value in row["pnl"].items():
            if not isinstance(key, str) or not re.fullmatch(r"[\w.-]{1,80}", key):
                raise ValueError("工具标识须为 1 至 80 个字母、数字、下划线、点或短横线")
            entries[key] = number(value)
        changes.append(entries)
        nav += sum(entries.values(), ZERO)
        if nav <= ZERO:
            raise ValueError(f"{current} 净值须为正")
        dates.append(current)
        navs.append(nav)
        if nav > navs[high]:
            high = i
        loss = navs[high] - nav
        if loss * navs[peak] > best_loss * navs[high]:
            peak, trough, best_loss = high, i, loss
        path.append(dict(date=current, nav=amount(nav), peak_date=dates[high],
                         drawdown_pct=amount(percent(loss, navs[high]))))

    base = navs[peak]
    totals = {}
    for entries in changes[peak + 1:trough + 1]:
        for key, pnl in entries.items():
            totals[key] = totals.get(key, ZERO) - pnl
    total = sum(totals.values(), ZERO)
    if total != best_loss:
        raise ValueError("区间损失与工具合计冲突")
    parts = []
    displayed = ZERO
    for key, loss in sorted(totals.items()):
        contribution = percent(loss, base)
        displayed += contribution
        parts.append(dict(id=key, pnl=amount(-loss), loss=amount(loss),
                          contribution_pct=amount(contribution)))
    maximum = percent(best_loss, base)
    scaled = best_loss * HUNDRED
    status = "OK"
    if scaled >= critical * base:
        status = "CRITICAL"
    elif scaled >= warn * base:
        status = "WARN"
    return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY, status=status,
                warn_pct=amount(warn), critical_pct=amount(critical), path=path,
                peak_date=dates[peak], peak_nav=amount(base), trough_date=dates[trough],
                trough_nav=amount(navs[trough]), loss=amount(best_loss),
                max_drawdown_pct=amount(maximum), instruments=parts,
                total_loss=amount(total), contribution_sum_pct=amount(displayed),
                rounding_gap_pct=amount(maximum - displayed))


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"**{r['status']}**　阈值（{r['policy']}）预警 {r['warn_pct']}%，严重 {r['critical_pct']}%。",
             "", "## 最大回撤", "",
             f"峰值 {r['peak_date']}（{r['peak_nav']}），谷值 {r['trough_date']}（{r['trough_nav']}）。",
             f"区间损失 {r['loss']}，最大回撤 **{r['max_drawdown_pct']}%**。",
             "", "## 工具归因（不含峰日，含谷日）", "",
             "|工具|累计损益|损失|贡献（百分点）|", "|---|---:|---:|---:|"]
    for item in r["instruments"]:
        lines.append(f"|`{item['id']}`|{item['pnl']}|{item['loss']}|{item['contribution_pct']}|")
    lines += ["", f"损失合计 {r['total_loss']}，贡献合计 {r['contribution_sum_pct']} 个百分点，"
              f"舍入差 {r['rounding_gap_pct']} 个百分点。", "", "## 净值路径", "",
              "|日期|净值|运行峰日|回撤率|", "|---|---:|---|---:|"]
    lines.extend(f"|{p['date']}|{p['nav']}|{p['peak_date']}|{p['drawdown_pct']}%|"
                 for p in r["path"])
    return "\n".join(lines)


def demo():
    return dict(opening_date="2026-01-01", opening_nav="980",
                days=[dict(date="2026-01-02", pnl={"A": "20"}),
                      dict(date="2026-01-03", pnl={"A": "-60", "B": "10"}),
                      dict(date="2026-01-04", pnl={"A": "-80", "B": "10"}),
                      dict(date="2026-01-05", pnl={"B": "40"})])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
