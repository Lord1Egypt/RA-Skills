#!/usr/bin/env python3
"""弃置义务折现与重估，单期辅助测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "弃置义务折现与重估"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或入账依据。"
FIELDS = ("cost", "rate", "years", "revised_cost", "revised_rate", "revised_years")
AMOUNTS = ("opening_pv", "unwind", "before_revision", "revised_pv", "adjustment")
ZERO = D("0")
ONE = D("1")
CENT = D("0.01")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    raw = format(value, "f") if isinstance(value, D) and value.is_finite() and -12 <= value.as_tuple().exponent <= 0 else str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:[.][0-9]{1,12})?", raw):
        raise ValueError(f"{key} 限整数部分30位、小数部分12位，禁用指数")
    n = D(raw)
    if key.endswith("cost") and n < ZERO:
        raise ValueError(f"{key} 不能为负")
    if key.endswith("years") and (n != n.to_integral_value() or n.copy_abs() > D("200")):
        raise ValueError(f"{key} 必须为 -200 至 200 的整数")
    return n if n else ZERO


def numeric_token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("禁用科学计数法")
    return number(raw, "JSON")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"),
                      parse_int=numeric_token, parse_float=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(numerator, denominator):
    rounded = (numerator / denominator).quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded.copy_abs() if not rounded else rounded, "f")


def measure(cost, rate, years, revised_cost, revised_rate, revised_years):
    with localcontext() as ctx:
        # Each power needs at most 43 digits per year. Keep products exact,
        # including the common denominator for near-cancelling revisions.
        ctx.prec = 43 * (int(years) + int(revised_years) + 3)
        ctx.rounding = ROUND_HALF_UP
        factor = ONE + rate
        original = factor ** years
        revised = (ONE + revised_rate) ** revised_years
        carried = cost * factor
        delta = revised_cost * original - carried * revised
        return dict(opening_pv=money(cost, original),
                    unwind=money(cost * rate, original),
                    before_revision=money(carried, original),
                    revised_pv=money(revised_cost, revised),
                    adjustment=money(delta, original * revised))


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"assets"}:
        raise ValueError("根对象仅接受 assets")
    assets = data["assets"]
    if not isinstance(assets, list) or not 1 <= len(assets) <= 1000:
        raise ValueError("assets 必须含 1 至 1000 条记录")
    rows, alerts, seen = [], [], set()
    for index, item in enumerate(assets, 1):
        if not isinstance(item, dict) or set(item) != {"id", *FIELDS}:
            raise ValueError(f"第 {index} 条记录字段缺失或多余")
        name = item["id"]
        if (not isinstance(name, str) or not re.fullmatch(r"[\w.-]{1,64}", name)
                or name in seen):
            raise ValueError(f"第 {index} 条 id 无效或重复")
        seen.add(name)
        values = {k: number(item[k], k) for k in FIELDS}
        row = dict(id=name, **{k: plain(v) for k, v in values.items()})
        rows.append(row)
        blocked = False
        for key in ("years", "revised_years", "rate", "revised_rate"):
            horizon = key.endswith("years")
            if values[key] <= (ZERO if horizon else -ONE):
                alerts.append(dict(id=name, level="CRITICAL", field=key,
                                   code="EXPIRED_HORIZON" if horizon else "INVALID_RATE"))
                blocked = True
        row.update(dict.fromkeys(AMOUNTS) if blocked else measure(**values))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, rows=rows, alerts=alerts)


def build_demo_data():
    return {"assets": [
        dict(id="拆除-A", cost=121000, rate="0.10", years=2,
             revised_cost=126000, revised_rate="0.05", revised_years=1),
        dict(id="复原-B", cost=80000, rate="0.04", years=1,
             revised_cost=85000, revised_rate=-1, revised_years=0)
    ]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"参数状态为{POLICY}。金额单位为元，年利率用小数表示。",
             "", "## 一年变动明细", "",
             "|编号|期初现值|利息展开|重估前余额|重估现值|重估调整|",
             "|---|---:|---:|---:|---:|---:|"]
    for row in report["rows"]:
        amounts = "|".join(row[key] or "—" for key in AMOUNTS)
        lines.append(f"|`{row['id']}`|{amounts}|")
    lines.extend(["", "## 风险提示", ""])
    if not report["alerts"]:
        lines.append("无预警。")
    for alert in report["alerts"]:
        reason = "期限已到或逾期" if alert["code"] == "EXPIRED_HORIZON" else "年利率不大于 -1"
        lines.append(f"- **CRITICAL** `{alert['id']}` `{alert['field']}` "
                     f"{alert['code']}，{reason}，该项暂停测算。")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_input(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())

