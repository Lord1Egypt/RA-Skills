#!/usr/bin/env python3
"""未决赔款先验融合准备金，按分组计算并核对终值。"""

import argparse
import json
import re
import sys
from decimal import (MAX_EMAX, MAX_PREC, MIN_EMIN, Decimal as D, DecimalException,
                     ROUND_HALF_UP, localcontext)
from pathlib import Path

TITLE = "未决赔款先验融合准备金"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或准备金确认意见。"
ZERO = D("0")
ONE = D("1")
REQUIRED = {"id", "earned_premium", "expected_loss_ratio", "reported_fraction",
            "reported_losses", "paid_losses"}
AMOUNTS = ("earned_premium", "reported_losses", "paid_losses", "prior_ultimate",
           "ibnr", "reported_unpaid", "total_unpaid", "implied_ultimate", "difference")


def raw_number(token):
    if "e" in token.lower() or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止指数和非有限数")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_input(text):
    return json.loads(text, parse_float=raw_number, parse_int=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


def number(row, key, ratio=False):
    value = row[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError(f"{key} 格式错误")
    n = D(value)
    if not n.is_finite() or n < ZERO or (key == "reported_fraction" and n > ONE):
        raise ValueError(f"{key} 超出范围")
    if not ratio and n != money(n):
        raise ValueError(f"{key} 金额须为整分")
    return n if n else ZERO


def money(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def cohort(row, seen):
    if not isinstance(row, dict) or not REQUIRED <= row.keys() <= REQUIRED | {"unpaid_limit"}:
        raise ValueError("分组字段缺失或多余")
    key = row["id"]
    if (not isinstance(key, str) or not key or key != key.strip()
            or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                   or 0xD800 <= ord(c) <= 0xDFFF for c in key)):
        raise ValueError("分组 id 无效")
    if key in seen:
        raise ValueError("分组 id 重复")
    seen.add(key)

    premium = number(row, "earned_premium")
    ratio = number(row, "expected_loss_ratio", True)
    fraction = number(row, "reported_fraction", True)
    reported = number(row, "reported_losses")
    paid = number(row, "paid_losses")
    if paid > reported:
        raise ValueError("已付赔款超过已报赔款")
    limit = number(row, "unpaid_limit") if "unpaid_limit" in row else None

    # 保留先验乘积的全部精度，仅在列示先验和确认分组 IBNR 时分别舍入。
    prior = premium * ratio
    remaining = ONE - fraction
    ibnr = money(prior * remaining)
    outstanding = reported - paid
    unpaid = outstanding + ibnr
    ultimate = reported + ibnr
    amounts = dict(earned_premium=premium, reported_losses=reported, paid_losses=paid,
                   prior_ultimate=money(prior), ibnr=ibnr, reported_unpaid=outstanding,
                   total_unpaid=unpaid, implied_ultimate=ultimate,
                   difference=ultimate - (paid + unpaid))
    result = dict(id=key, expected_loss_ratio=plain(ratio), reported_fraction=plain(fraction),
                  unreported_fraction=plain(remaining),
                  unpaid_limit=None if limit is None else format(money(limit), "f"))
    result.update({k: format(money(v), "f") for k, v in amounts.items()})
    return result, limit is not None and unpaid > limit


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"cohorts"}:
        raise ValueError("顶层仅允许 cohorts")
    rows = data["cohorts"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("cohorts 须为非空数组")
    results, alerts, seen = [], [], set()
    with localcontext() as ctx:
        ctx.rounding = ROUND_HALF_UP
        # 精度只控制有效位数，超长定点数和乘积还需要独立扩展指数范围。
        ctx.Emax = MAX_EMAX
        ctx.Emin = MIN_EMIN
        # 每行乘积所需位数不超过各输入定点串长度之和，另留进位和汇总空间。
        ctx.prec = 50
        for row in rows:
            if isinstance(row, dict):
                width = sum(len(format(v, "f") if isinstance(v, D) else str(v))
                            for v in row.values() if isinstance(v, (str, int, D)))
                required = width + len(str(len(rows))) + 10
                if required > MAX_PREC:
                    raise ValueError("分组所需精度超过 Decimal 上限")
                ctx.prec = max(ctx.prec, required)
            result, exceeded = cohort(row, seen)
            results.append(result)
            if exceeded:
                alerts.append(dict(id=result["id"], level="CRITICAL", code="UNPAID_LIMIT",
                                   message="未决合计超过拟议限额"))
        totals = {k: format(sum((D(r[k]) for r in results), ZERO), "f") for k in AMOUNTS}
    return dict(policy=POLICY, disclaimer=NOTICE, cohorts=results, totals=totals, alerts=alerts)


def build_demo_data():
    return {"cohorts": [
        dict(id="A", earned_premium=800000, expected_loss_ratio="0.65",
             reported_fraction="0.75", reported_losses=410000, paid_losses=300000),
        dict(id="B", earned_premium=600000, expected_loss_ratio="0.7",
             reported_fraction="0.4", reported_losses=180000, paid_losses=120000,
             unpaid_limit=300000),
    ]}


def label(key):
    return "".join(c if c.isalnum() else f"&#{ord(c)};" for c in key)


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"限额为{POLICY}。金额单位为元，比例用小数表示。",
             "", "## 分组假设与赔款", "",
             "|分组|已赚保费|预期赔付率|已报比例|未报比例|已报赔款|已付赔款|拟议未决限额|",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in report["cohorts"]:
        lines.append(f"|{label(r['id'])}|{r['earned_premium']}|{r['expected_loss_ratio']}|"
                     f"{r['reported_fraction']}|{r['unreported_fraction']}|{r['reported_losses']}|"
                     f"{r['paid_losses']}|{r['unpaid_limit'] or '未设'}|")
    lines += ["", "## 准备金与核对", "", "核对差额为隐含终值减去已付赔款和未决合计。", "",
              "|分组|先验终值|IBNR|已报未付|未决合计|隐含终值|核对差额|",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for r in report["cohorts"] + [report["totals"]]:
        name = label(r["id"]) if "id" in r else "**合计**"
        lines.append(f"|{name}|{r['prior_ultimate']}|{r['ibnr']}|{r['reported_unpaid']}|"
                     f"{r['total_unpaid']}|{r['implied_ultimate']}|{r['difference']}|")
    lines += ["", "## 限额提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']}　{label(a['id'])}　{a['message']}")
    if not report["alerts"]:
        lines.append("无超限提示。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="读取 UTF-8 JSON")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="超限时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_input(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, DecimalException, OSError, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
