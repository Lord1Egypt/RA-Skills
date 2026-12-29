#!/usr/bin/env python3
"""诉讼律师费基准额核减复核。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "诉讼律师费基准额核减复核"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须由人工复核，不构成最终审计结论或法律意见。"
ZERO = Decimal("0")
CENT = Decimal("0.01")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须是十进制数")
    raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,6})?", raw):
        raise ValueError(f"{key} 需普通十进制，整数最多30位，小数最多6位")
    n = Decimal(raw)
    if n < ZERO:
        raise ValueError(f"{key} 不得为负")
    return n or ZERO


def plain(n):
    return format(n.normalize(), "f") if n else "0"


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded, "f") if rounded else "0.00"


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象必须且只能包含 {names}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", value):
        raise ValueError("id 和 role 仅允许1至64位汉字、英文字母、数字、下划线或短横线")
    return value


def calculate(data):
    with localcontext() as ctx:
        # Three 36-digit factors and at most 10000 entries.
        ctx.prec = 120
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "rates entries multiplier expenses award")
    rates = data["rates"]
    entries = data["entries"]
    if not isinstance(rates, dict) or not 1 <= len(rates) <= 10000:
        raise ValueError("rates 需含1至10000个角色")
    rates = {identifier(k): number(v, "rate") for k, v in rates.items()}
    if not isinstance(entries, list) or not 1 <= len(entries) <= 10000:
        raise ValueError("entries 需含1至10000条明细")
    multiplier = number(data["multiplier"], "multiplier")
    expenses = number(data["expenses"], "expenses")
    award = number(data["award"], "award")
    if award != award.quantize(CENT) or expenses != expenses.quantize(CENT):
        raise ValueError("award 和 expenses 必须为整分")

    seen = set()
    alerts = []
    rows = []
    base = total_hours = ZERO
    for entry in entries:
        fields(entry, "id role hours excluded_hours")
        key = identifier(entry["id"])
        role = identifier(entry["role"])
        if key in seen:
            raise ValueError(f"重复明细 id {key}")
        seen.add(key)
        if role not in rates:
            raise ValueError(f"未提供角色 {role} 的核准费率")
        hours = number(entry["hours"], "hours")
        excluded = number(entry["excluded_hours"], "excluded_hours")
        allowed = max(ZERO, hours - excluded)
        excess = max(ZERO, excluded - hours)
        if excess:
            alerts.append(dict(level="CRITICAL", code="EXCESS_EXCLUSION",
                               message=f"明细 {key} 核减超出 {plain(excess)} 小时，按剩余零小时暂算。"))
        labor = allowed * rates[role]
        base += labor
        total_hours += allowed
        rows.append(dict(id=key, role=role, hours=plain(hours),
                         excluded_hours=plain(excluded), excess_hours=plain(excess),
                         allowed_hours=plain(allowed), rate=plain(rates[role]),
                         labor=money(labor)))

    adjusted = base * multiplier
    expected = (adjusted + expenses).quantize(CENT, rounding=ROUND_HALF_UP)
    difference = award - expected
    if difference:
        alerts.append(dict(level="CRITICAL", code="AWARD_MISMATCH",
                           message=f"裁定额与复核额不符，差额 {money(difference)} 元。"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, entries=rows,
                allowed_hours=plain(total_hours), lodestar=money(base),
                multiplier=plain(multiplier), adjusted_labor=money(adjusted),
                expenses=money(expenses), expected_award=money(expected),
                award=money(award), difference=money(difference), alerts=alerts)


def build_demo_data():
    return dict(rates={"主办": "600", "助理": "240"}, entries=[
        dict(id="A", role="主办", hours="12.5", excluded_hours="1.5"),
        dict(id="B", role="助理", hours="5", excluded_hours="1"),
        dict(id="C", role="助理", hours="2", excluded_hours="3")],
        multiplier="1.25", expenses="320", award="9800")


def render_markdown(r):
    lines = [f"# {r['title']}", "", r["disclaimer"], "",
             f"核准费率、倍率及差额判定口径均为{r['policy']}。金额单位为元。", "",
             "## 工时核减", "",
             "|明细|角色|申报小时|申报核减|超额小时|剩余小时|元/小时|基准额|",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    for row in r["entries"]:
        lines.append("|{id}|{role}|{hours}|{excluded_hours}|{excess_hours}|"
                     "{allowed_hours}|{rate}|{labor}|".format(**row))
    lines += ["", "## 裁定核对", "",
              "剩余 {allowed_hours} 小时，基准额 {lodestar}，人工费按 {multiplier} 倍调整后为 "
              "{adjusted_labor}，另加费用 {expenses}。".format(**r), "",
              "复核额 **{expected_award}**，裁定额 {award}，差额（裁定减复核）"
              "**{difference}**。".format(**r), "",
              "按未舍入明细合计后计算，显示金额四舍五入至分。", "", "## 复核提示", ""]
    lines.extend("- **{level}** {code}　{message}".format(**a) for a in r["alerts"])
    if not r["alerts"]:
        lines.append("未发现超额核减或裁定差额。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def numeric_token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("不支持科学计数法")
    return number(raw, "JSON 数值")


def load_json(source):
    return json.loads(source, parse_float=numeric_token, parse_int=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="存在严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
