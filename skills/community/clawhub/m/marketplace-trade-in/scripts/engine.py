#!/usr/bin/env python3
"""以旧换新残值保底结算。"""

import argparse
import json
import re
import sys
import unicodedata
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "以旧换新残值保底结算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或付款指令。"
ZERO = Decimal("0")
ONE = Decimal("1")
CENT = Decimal("0.01")
AMOUNTS = ("resale", "refurbishment", "floor", "provisional_credit")
TOTALS = ("payable", "provisional_credit", "top_up", "recovery")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,32}(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅接受普通十进制数，整数部分最多 32 位，小数最多 12 位")
    return Decimal(token)


def parse_json(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{field} 必须为十进制数")
    n = value if isinstance(value, Decimal) else decimal_token(str(value))
    if not n.is_finite() or n.adjusted() >= 32 or not -12 <= n.as_tuple().exponent <= 0:
        raise ValueError(f"{field} 超出数值规格")
    if field != "upside_share" and (n < ZERO or n.as_tuple().exponent < -2):
        raise ValueError(f"{field} 应为非负金额，最多两位小数")
    return n if n else ZERO


def money(n):
    result = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(result if result else ZERO, ".2f")


def label(value):
    if (not isinstance(value, str) or not value or value.strip() != value
            or any(unicodedata.category(c) in {"Cc", "Cf", "Cs", "Zl", "Zp"} for c in value)):
        raise ValueError("编号和等级必须为非空文本，禁止首尾空白、控制符、格式字符、代理码及行段分隔符")
    return value


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys):
        raise ValueError("对象字段必须恰为 " + ", ".join(keys))


def calculate(data):
    fields(data, ("known_grades", "items"))
    for key in ("known_grades", "items"):
        if not isinstance(data[key], list) or not data[key]:
            raise ValueError(f"{key} 必须为非空数组")
    grades = {label(g) for g in data["known_grades"]}
    if len(grades) != len(data["known_grades"]):
        raise ValueError("known_grades 等级重复")

    rows, alerts, seen = [], [], set()
    totals = dict.fromkeys(TOTALS, ZERO)
    # 32 位整数金额、两位分和至多 12 位有效分成小数，另留汇总余量。
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        for item in data["items"]:
            fields(item, ("id", "grade", *AMOUNTS, "upside_share"))
            ident, grade = label(item["id"]), label(item["grade"])
            if ident in seen:
                raise ValueError("物品 id 重复")
            seen.add(ident)
            amounts = {k: number(item[k], k) for k in AMOUNTS}
            share = number(item["upside_share"], "upside_share")
            net = amounts["resale"] - amounts["refurbishment"]
            excess = max(ZERO, net - amounts["floor"])
            row = dict(id=ident, grade=grade, **{k: money(v) for k, v in amounts.items()},
                       upside_share=format(share.normalize(), "f"),
                       net=money(net), excess=money(excess), payable=None,
                       top_up=None, recovery=None)
            rows.append(row)
            errors = []
            if grade not in grades:
                errors.append(("UNKNOWN_GRADE", "等级不在清单内"))
            if not ZERO <= share <= ONE:
                errors.append(("INVALID_SHARE", "供应商分成比例超出 [0, 1]"))
            if errors:
                for code, message in errors:
                    alerts.append(dict(id=ident, level="CRITICAL", code=code, message=message))
                continue

            payable = (amounts["floor"] + excess * share).quantize(CENT, rounding=ROUND_HALF_UP)
            difference = payable - amounts["provisional_credit"]
            settled = dict(payable=payable, provisional_credit=amounts["provisional_credit"],
                           top_up=max(ZERO, difference), recovery=max(ZERO, -difference))
            for k, value in settled.items():
                row[k] = money(value)
                totals[k] += value
            if net < ZERO:
                alerts.append(dict(id=ident, level="WARNING", code="NEGATIVE_NET",
                                   message="翻新费超过转售收入，仍按保底结算"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    known_grades=data["known_grades"], items=rows,
                    totals={k: money(v) for k, v in totals.items()}, alerts=alerts)


def demo():
    def item(ident, grade, resale, credit, share):
        return dict(id=ident, grade=grade, resale=resale, refurbishment=80,
                    floor=500, upside_share=share, provisional_credit=credit)

    return dict(known_grades=["A", "B"], items=[
        item("T-01", "A", 980, 550, "0.4"),
        item("T-02", "B", 60, 560, "0.2"),
        item("T-03", "待定", 720, 480, "0.3"),
        item("T-04", "A", 900, 500, "1.01"),
    ])


def cell(value):
    if value is None:
        return "暂停"
    return re.sub(r"([!-/:-@\[-\x60{-~])", r"\\\1", value)


def render_markdown(report):
    t = report["totals"]
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"等级、保底及分成均为{report['policy']}。金额单位为元。",
             "已列等级：" + "、".join(map(cell, report["known_grades"])), "",
             "## 结算汇总（仅含未暂停件）", "",
             f"应付 {t['payable']}，暂抵 {t['provisional_credit']}，"
             f"补付 {t['top_up']}，追回 {t['recovery']}。", "",
             "## 逐件明细", "",
             "|编号|等级|转售收入|翻新费|保底|暂抵|分成比例|净额|正超额|应付|补付|追回|",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    columns = ("id", "grade", *AMOUNTS, "upside_share", "net", "excess",
               "payable", "top_up", "recovery")
    for row in report["items"]:
        lines.append("|" + "|".join(cell(row[k]) if k in ("id", "grade")
                                   else row[k] or "暂停" for k in columns) + "|")
    lines.extend(["", "## 风险提示", ""])
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {cell(alert['id'])} "
                     f"{alert['code']}：{alert['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
