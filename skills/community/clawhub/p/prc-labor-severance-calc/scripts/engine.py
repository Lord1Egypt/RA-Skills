#!/usr/bin/env python3
"""离职经济补偿与年休假辅助核算。"""

import argparse
import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "中国劳动法离职经济补偿金（N / N+1 / 2N）、社平三倍封顶与未休年假折算合规核算器"
NOTICE = ("仅供人力资源与法务辅助测算，不构成正式法律意见、仲裁裁决或最终审计结论。"
          "税务试算仅含补偿或赔偿本金，适用资格及其他款项归类须另核。")
REQUIRED = set("id hire_date termination_date mode average_wage minimum_wage "
               "local_monthly local_annual career_years leave_wage leave_taken".split())
ZERO = D("0")


def amount(value):
    return format(value.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def number(value, key, *, positive=False, integer=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    pattern = r"-?[0-9]{1,12}" + ("" if integer else r"(?:\.[0-9]{1,2})?")
    if not re.fullmatch(pattern, str(value)):
        raise ValueError(f"{key} 格式或精度无效")
    n = D(value)
    if n < ZERO or (positive and not n):
        raise ValueError(f"{key} 超出范围")
    return abs(n)


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def boundary(start, years, months=0):
    # 返回满期后的首日。目标月缺少同号日时，工作至该月末即满期。
    rollover, index = divmod(start.month - 1 + months, 12)
    first = date(start.year + years + rollover, index + 1, 1)
    try:
        return first.replace(day=start.day)
    except ValueError:
        return (first + timedelta(days=31)).replace(day=1)


def tenure(start, end):
    stop = end + timedelta(days=1)
    years = stop.year - start.year
    if boundary(start, years) > stop:
        years -= 1
    anniversary = boundary(start, years)
    n = D(years)
    if stop > anniversary:
        n += D("1") if stop >= boundary(start, years, 6) else D("0.5")
    return n, D((stop - anniversary).days), years


def compute(row):
    if not isinstance(row, dict) or not REQUIRED <= row.keys() <= REQUIRED | {"prior_wage", "offer"}:
        raise ValueError("案例字段缺失或多余")
    key = row["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Z][A-Z0-9-]{0,31}", key):
        raise ValueError("匿名编号无效")
    mode = row["mode"]
    if mode not in ("N", "N+1", "2N") or ("prior_wage" in row) != (mode == "N+1"):
        raise ValueError("模式无效或上月工资与模式不匹配")
    start, end = day(row["hire_date"]), day(row["termination_date"])
    if not date(2008, 1, 1) <= start <= end or end.year > 9997:
        raise ValueError("日期逆序或超出支持范围")
    raw, residual, full_years = tenure(start, end)
    career = number(row["career_years"], "career_years", integer=True)
    if career > D("80") or career < full_years:
        raise ValueError("累计完整工龄与任职时间冲突或超限")

    def wage(field):
        return number(row[field], field, positive=True)

    avg = wage("average_wage")
    minimum = wage("minimum_wage")
    cap = wage("local_monthly") * D("3")
    if minimum > cap:
        raise ValueError("最低工资超过月工资上限")
    capped = avg > cap
    n = min(raw, D("12")) if capped else raw
    base = min(max(avg, minimum), cap)
    principal = D(amount(base * n * (D("2") if mode == "2N" else D("1"))))
    notice = wage("prior_wage") if mode == "N+1" else ZERO

    annual = (D("15") if career >= D("20") else D("10") if career >= D("10")
              else D("5") if career >= D("1") else ZERO)
    taken = number(row["leave_taken"], "leave_taken", integer=True)
    if taken > annual:
        raise ValueError("已休法定年假超过全年额度")
    days = D((end - max(start, end.replace(month=1, day=1))).days + 1)
    accrued = days * annual // D("365")
    unused = max(ZERO, accrued - taken)
    extra = D(amount(wage("leave_wage") * unused * D("2") / D("21.75")))
    total = principal + notice + extra
    limit = wage("local_annual") * D("3")
    exempt = min(principal, limit)
    offer = number(row["offer"], "offer") if "offer" in row else None
    alerts = []

    def warn(code, message):
        alerts.append(dict(level="WARNING", code=code, message=message))

    if capped:
        warn("HIGH_WAGE", "超过三倍月社平，适用工资和年限双上限。")
    if avg < minimum:
        warn("WAGE_FLOOR", "补偿基数已调至当地最低工资。")
    if principal > limit:
        warn("TAX_EXCESS", "本金超过试算免税限额，请复核计税。")
    if offer is not None and offer < total:
        alerts.append(dict(level="CRITICAL", code="LOW_OFFER",
                           message=f"方案低于测算应付额 {amount(total - offer)} 元，存在少付风险。"))
    return dict(id=key, mode=mode, hire_date=start.isoformat(), termination_date=end.isoformat(),
                service_days=int(D((end - start).days) + D("1")), residual_days=int(residual),
                raw_n=format(raw, ".1f"), n=format(n, ".1f"), capped=capped,
                wage_cap=amount(cap), wage_base=amount(base), principal=amount(principal),
                notice=amount(notice), annual_days=int(annual), calendar_days=int(days),
                accrued_days=int(accrued), leave_taken=int(taken), unused_days=int(unused),
                leave_extra=amount(extra), total=amount(total), tax_limit=amount(limit),
                exempt=amount(exempt), taxable_excess=amount(principal - exempt),
                offer=None if offer is None else amount(offer), alerts=alerts)


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"cases"}:
        raise ValueError("顶层仅允许 cases")
    rows = data["cases"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("须有 1 至 1000 个案例")
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        results = []
        seen = set()
        for i, row in enumerate(rows, 1):
            try:
                result = compute(row)
                if result["id"] in seen:
                    raise ValueError("匿名编号重复")
            except ValueError as exc:
                raise ValueError(f"第 {i} 项，{exc}") from exc
            seen.add(result["id"])
            results.append(result)
        return dict(title=TITLE, policy="当地最低工资、月社平与年社平均为拟议 / PENDING_POLICY_PARAM",
                    disclaimer=NOTICE, cases=results)


def build_demo_data():
    row = dict(id="A", mode="N", hire_date="2024-01-01", termination_date="2025-06-30",
               career_years=3, average_wage=8700, minimum_wage=2200, local_monthly=8000,
               local_annual=96000, leave_wage=8700, leave_taken=1, offer=18200)
    return dict(cases=[row, dict(row, id="B", mode="N+1", hire_date="2010-03-01",
                                 career_years=16, average_wage=26000, prior_wage=27000,
                                 leave_wage=24000, offer=300000),
                       dict(row, id="C", mode="2N", offer=35600)])


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "", report["policy"] + "。金额单位为元。"]
    for r in report["cases"]:
        lines.extend(["", "## {id} · {mode}".format(**r), "",
                      "{hire_date} 至 {termination_date}，共 {service_days} 天，整年后余 {residual_days} 天。".format(**r),
                      "原始 N 为 {raw_n}，计付 N 为 {n}，月上限 {wage_cap}，月基数 {wage_base}。".format(**r),
                      "", "|补偿或赔偿本金|代通知金|年假补付|应付合计|方案总额|", "|---:|---:|---:|---:|---:|",
                      "|{principal}|{notice}|{leave_extra}|**{total}**|".format(**r) + (r["offer"] or "未提供") + "|",
                      "", "全年 {annual_days} 天，本年在职 {calendar_days} 天，折算 {accrued_days} 天，"
                      "已休 {leave_taken} 天，待付 {unused_days} 天。".format(**r),
                      "", "免税限额 {tax_limit}，试算免税 {exempt}，超额 {taxable_excess}。".format(**r), ""])
        if not r["alerts"]:
            lines.append("无预警。")
        for a in r["alerts"]:
            lines.append("- **{level}** {code}　{message}".format(**a))
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def numeric_token(token):
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,2})?", token):
        raise ValueError("JSON 数字格式无效")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令行参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="运行脱敏示例")
    group.add_argument("--input", type=Path, help="读取 UTF-8 JSON")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=numeric_token,
            parse_float=numeric_token, parse_constant=numeric_token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for r in report["cases"] for a in r["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
