#!/usr/bin/env python3
"""在建资产借款费用资本化辅助测算。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "在建资产借款费用资本化"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须人工复核，不构成最终审计结论。"
ZERO = D("0")
YEAR = D("365")
HUNDRED = D("100")


def number(value, key, rate=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.adjusted() >= 30 or value.as_tuple().exponent < -12:
            raise ValueError(f"{key} 格式或精度无效")
        token = format(value, "f")
    else:
        token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{key} 格式或精度无效")
    n = D(token)
    if n < ZERO or (rate and n > HUNDRED):
        raise ValueError(f"{key} 超出范围")
    return n if n else ZERO


def money(value):
    return format(value.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def fields(obj, required, dates=""):
    if not isinstance(obj, dict):
        raise ValueError("记录必须为对象")
    for key in dates.split():
        if obj.get(key) in (None, ""):
            raise ValueError(f"MISSING_DATE 缺少日期 {key}")
    if set(obj) != set(required.split() + dates.split()):
        raise ValueError(f"字段缺失或多余，应提供 {required} {dates}")


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return D(date.fromisoformat(value).toordinal())


def records(data, key, seen):
    rows = data[key]
    if not isinstance(rows, list) or len(rows) > 10000:
        raise ValueError(f"{key} 须为至多 10000 条的数组")
    for row in rows:
        if key == "spends":
            fields(row, "id amount", "date")
        else:
            fields(row, "id", "start end")
        label = row["id"]
        if not isinstance(label, str) or not re.fullmatch(r"[\w.-]{1,64}", label):
            raise ValueError("记录 ID 无效")
        if label in seen:
            raise ValueError("记录 ID 重复")
        seen.add(label)
        yield row


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "spends suspensions specific_debt net_interest general_rate_pct incurred_costs",
           "period_start period_end")
    start, end = day(data["period_start"]), day(data["period_end"])
    if start > end:
        raise ValueError("核算期倒置")
    total = end - start + D(1)
    debt = number(data["specific_debt"], "specific_debt")
    net = number(data["net_interest"], "net_interest")
    rate = number(data["general_rate_pct"], "general_rate_pct", True)
    incurred = number(data["incurred_costs"], "incurred_costs")
    if not debt and net:
        raise ValueError("无专门借款时净利息须为零")

    alerts, pauses, seen = [], [], set()
    previous = start
    for row in records(data, "suspensions", seen):
        left, right = day(row["start"]), day(row["end"])
        if not previous <= left <= right <= end:
            raise ValueError("暂停区间越界、倒置或未按开始日排序")
        previous = left
        if pauses and left <= pauses[-1][1]:
            alerts.append(dict(level="CRITICAL", code="OVERLAPPING_PAUSES",
                               message=f"暂停记录 {row['id']} 与前序区间重叠，已去重试算。"))
            pauses[-1] = (pauses[-1][0], max(right, pauses[-1][1]))
        else:
            pauses.append((left, right))
    suspended = sum((b - a + D(1) for a, b in pauses), ZERO)
    active = total - suspended

    # 每笔新增超额仅从支付当日开始计权。游标累计此前已结束的暂停天数。
    details = []
    previous = start
    cursor = 0
    elapsed_pauses = weighted = ZERO
    for row in records(data, "spends", seen):
        when = day(row["date"])
        if not previous <= when <= end:
            raise ValueError("支出越界或未按日期排序")
        previous = when
        amount = number(row["amount"], "amount")
        if not amount:
            raise ValueError("支出须为正")
        while cursor < len(pauses) and pauses[cursor][1] < when:
            a, b = pauses[cursor]
            elapsed_pauses += b - a + D(1)
            cursor += 1
        before = elapsed_pauses
        if cursor < len(pauses):
            before += max(ZERO, when - pauses[cursor][0])
        days = active - (when - start - before)
        used = min(debt, amount)
        debt -= used
        excess = amount - used
        weight = excess * days
        weighted += weight
        details.append(dict(id=row["id"], date=row["date"], amount=money(amount),
                            excess=money(excess), eligible_days=int(days), excess_days=money(weight)))

    # 用共同分母比较未舍入金额，避免两项分别取整或循环小数影响封顶。
    basis = YEAR * HUNDRED
    denominator = total * basis
    specific = net * active * basis
    general = weighted * rate * total
    gross = specific + general
    ceiling = incurred * denominator
    if gross > ceiling:
        alerts.append(dict(level="WARNING", code="COST_CAP",
                           message="未舍入合计超过实际发生额，已按发生额封顶。"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                period_start=data["period_start"], period_end=data["period_end"],
                period_days=int(total), suspended_days=int(suspended), eligible_days=int(active),
                details=details, excess_days=money(weighted),
                specific_interest=money(specific / denominator),
                general_interest=money(general / denominator),
                uncapped=money(gross / denominator), incurred_costs=money(incurred),
                capitalized=money(min(gross, ceiling) / denominator), alerts=alerts)


def render_markdown(r):
    lines = [f"# {r['title']}", "", r["disclaimer"], f"参数口径为{r['policy']}。金额单位为元。",
             "", "## 核算结果", "",
             f"{r['period_start']} 至 {r['period_end']} 共 {r['period_days']} 天，"
             f"暂停 {r['suspended_days']} 天，有效 {r['eligible_days']} 天。",
             f"专门借款利息 {r['specific_interest']}，一般借款利息 {r['general_interest']}，"
             f"合计 {r['uncapped']}，实际发生 {r['incurred_costs']}，**资本化 {r['capitalized']}**。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 支出权重", "", "|编号|日期|支出|新增超额|有效天数|元·天|",
              "|---|---|---:|---:|---:|---:|"]
    lines.extend("|" + "|".join(map(str, item.values())) + "|" for item in r["details"])
    return "\n".join(lines + ["", f"超额权重合计 {r['excess_days']} 元·天。"])


def build_demo_data():
    return dict(period_start="2026-04-01", period_end="2026-04-30",
                specific_debt="500000", net_interest="1500", general_rate_pct="4.5",
                incurred_costs="1800",
                spends=[dict(id="A", date="2026-04-01", amount="400000"),
                        dict(id="B", date="2026-04-09", amount="600000")],
                suspensions=[dict(id="P", start="2026-04-08", end="2026-04-11"),
                             dict(id="Q", start="2026-04-11", end="2026-04-12")])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(token):
    if "e" in token.lower() or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法或非有限值")
    return number(token, "JSON 数值")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=parse_number,
            parse_float=parse_number, parse_constant=parse_number, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
