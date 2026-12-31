#!/usr/bin/env python3
"""会员保级顺延积分核验。"""

import argparse
import json
import re
import sys
from bisect import bisect_right
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "会员保级顺延积分核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本辅助工具仅供复核，不构成最终审计结论或会员权益认定。"
ZERO = D("0")


def units(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("积分须为十进制数")
    raw = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,39})(?:\.[0-9]{1,12})?", raw):
        raise ValueError("积分格式无效，整数最多40位，小数最多12位")
    amount = D(raw)
    if amount < ZERO:
        raise ValueError("积分不能为负")
    return amount or ZERO


def parse_fraction(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return units(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def read_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=parse_fraction,
                      parse_constant=parse_fraction, object_pairs_hook=unique_object)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def read_tiers(rows):
    ids = set()
    tiers = []
    for row in rows:
        fields(row, "id threshold carry_cap")
        name = row["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿-]{1,40}", name):
            raise ValueError("等级 ID 格式无效")
        if name in ids:
            raise ValueError("等级 ID 重复")
        ids.add(name)
        threshold = units(row["threshold"])
        if tiers and threshold <= tiers[-1][0]:
            raise ValueError("门槛须严格递增且不重复")
        tiers.append((threshold, name, units(row["carry_cap"])))
    return tiers


def exact(value):
    raw = format(value, "f")
    return raw.rstrip("0").rstrip(".") if "." in raw else raw


def display(value):
    return exact(value.quantize(D("0.01"), rounding=ROUND_HALF_UP))


def calculate(data):
    # 两个40位整数相加最多41位，另保留12位小数。
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return reconcile(data)


def reconcile(data):
    fields(data, "tiers opening_carry years")
    for key in ("tiers", "years"):
        if not isinstance(data[key], list) or not data[key]:
            raise ValueError(f"{key} 须为非空数组")
    tiers = read_tiers(data["tiers"])
    thresholds = [tier[0] for tier in tiers]
    opening = units(data["opening_carry"])
    previous = None
    results, alerts = [], []
    for row in data["years"]:
        fields(row, "year earned", "reported_carry reported_expired")
        year = row["year"]
        if type(year) is not int or not 1000 <= year <= 9999:
            raise ValueError("年度须为四位整数")
        if previous is not None and D(year) - D(previous) != D("1"):
            raise ValueError("年度须连续递增，不得缺年或重复")
        previous = year
        earned = units(row["earned"])
        available = opening + earned
        index = bisect_right(thresholds, available)
        threshold, tier, cap = tiers[index - 1] if index else (ZERO, None, ZERO)
        used_old = min(opening, threshold)
        used_new = threshold - used_old
        unused = earned - used_new
        carry = min(unused, cap)
        expired_old = opening - used_old
        expired_new = unused - carry
        expired = expired_old + expired_new
        amounts = dict(opening_carry=opening, earned=earned, available=available,
                       threshold=threshold, carry_cap=cap, used_opening=used_old,
                       used_fresh=used_new, expired_opening=expired_old,
                       expired_fresh=expired_new, expired=expired, carry=carry)
        result = dict(year=year, tier_id=tier)
        result.update({key: display(value) for key, value in amounts.items()})
        results.append(result)
        if expired:
            alerts.append(dict(year=year, level="WARNING", code="UNITS_EXPIRED",
                               message=f"年末失效积分（精确值）{exact(expired)}"))
        for key, label in (("carry", "顺延"), ("expired", "失效")):
            field = "reported_" + key
            if field in row:
                reported = units(row[field])
                result[field] = display(reported)
                if reported != amounts[key]:
                    alerts.append(dict(year=year, level="CRITICAL", code=key.upper() + "_CONFLICT",
                                       message=f"{label}积分账面 {exact(reported)}，核算 {exact(amounts[key])}"))
        opening = carry
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, years=results, alerts=alerts)


def build_demo_data():
    return dict(opening_carry=20,
                tiers=[dict(id="银级", threshold=100, carry_cap=30),
                       dict(id="金级", threshold=200, carry_cap=60)],
                years=[dict(year=2024, earned=105, reported_carry=25),
                       dict(year=2025, earned=250, reported_carry=75, reported_expired=0),
                       dict(year=2026, earned=40)])


def render_markdown(report):
    lines = [f"# {report['title']}", "", report["disclaimer"], "",
             f"门槛及顺延上限均为{report['policy']}。表内积分独立四舍五入至两位，核验使用原值。",
             "", "## 年度明细", "",
             "|年度|等级|期初|新赚|可用|门槛|上限|扣期初|扣新赚|期初失效|新赚失效|总失效|顺延|账面顺延|账面失效|",
             "|" + "---|" * 15]
    columns = ("opening_carry earned available threshold carry_cap used_opening used_fresh "
               "expired_opening expired_fresh expired carry reported_carry reported_expired").split()
    for row in report["years"]:
        tier = f"`{row['tier_id']}`" if row["tier_id"] else "未达档"
        cells = [str(row["year"]), tier] + [row.get(k, "—") for k in columns]
        lines.append("|" + "|".join(cells) + "|")
    lines += ["", "## 核验提示", ""]
    for alert in report["alerts"]:
        lines.append("- {year} **{level}** {code}　{message}".format(**alert))
    if not report["alerts"]:
        lines.append("无预警。")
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
    parser.add_argument("--strict-exit", action="store_true", help="账面冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else read_input(args.input))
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
