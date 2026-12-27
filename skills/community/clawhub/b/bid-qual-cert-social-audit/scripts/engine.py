#!/usr/bin/env python3
"""投标团队材料交叉核验。"""

import argparse
import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "投标项目团队资质证书、近三月社保证明连续性与人员业绩时间窗口交叉核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核验，不构成最终审计或资格认定。请复核原件及招标文件。"
WARNING_DAYS = D("30")


def fields(obj, required):
    if not isinstance(obj, dict) or set(obj) != set(required.split()):
        raise ValueError(f"对象字段必须恰为 {required}")


def rows(obj, key):
    items = obj[key]
    if not isinstance(items, list):
        raise ValueError(f"{key} 必须是数组")
    return items


def token(value):
    if (not isinstance(value, str) or not re.fullmatch("[A-Z][A-Z0-9_-]{0,31}", value)
            or value in ("NAN", "INF", "INFINITY")):
        raise ValueError("代号无效，请使用大写脱敏代号")
    return value


def register(seen, value, label):
    if value in seen:
        raise ValueError(f"{label} 重复 {value}")
    seen.add(value)
    return value


def count(value, low, high):
    if type(value) not in (int, D) or not D(low) <= D(value) <= D(high) or D(value) % 1:
        raise ValueError(f"数量必须是 {low} 至 {high} 的整数")
    return abs(D(value)).quantize(D("1"), rounding=ROUND_HALF_UP)


def money(value):
    if (isinstance(value, bool) or not isinstance(value, (str, int, D))
            or not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{1,2})?", str(value))):
        raise ValueError("金额须为普通十进制，整数最多十五位，小数最多两位")
    amount = D(value)
    if amount < 0:
        raise ValueError("金额不能为负")
    return abs(amount).quantize(D("0.01"), rounding=ROUND_HALF_UP)


def day(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def span(obj):
    fields(obj, "start end")
    start, end = day(obj["start"]), day(obj["end"])
    if end < start:
        raise ValueError("结束日早于开始日")
    return start, end


def prior_months(opening, remaining):
    cursor = opening.replace(day=1)
    months = []
    while remaining:
        cursor = (cursor - timedelta(days=1)).replace(day=1)
        months.append(cursor.isoformat()[:7])
        remaining -= D(1)
    return months[::-1]


def audit(data):
    with localcontext() as ctx:
        ctx.prec = 40
        ctx.rounding = ROUND_HALF_UP
        return _audit(data)


def _audit(data):
    fields(data, "opening bidder social_months exclusive_pm project window min_amount roles people")
    opening = day(data["opening"])
    bidder = token(data["bidder"])
    months = prior_months(opening, count(data["social_months"], 1, 120))
    first, last = span(data["project"])
    lower, upper = span(data["window"])
    if first < opening or upper > opening:
        raise ValueError("拟投项目不得早于开标，业绩窗口不得晚于开标")
    exclusive = data["exclusive_pm"]
    if type(exclusive) is not bool:
        raise ValueError("exclusive_pm 必须为布尔值")
    minimum = money(data["min_amount"])
    roles = {}
    for row in rows(data, "roles"):
        fields(row, "role required cert min_cases")
        role = token(row["role"])
        if role in roles:
            raise ValueError("岗位重复")
        roles[role] = dict(role=role, required=count(row["required"], 1, 10000),
                           cert=token(row["cert"]), min_cases=count(row["min_cases"], 0, 10000),
                           declared=D(0), qualified=D(0))
    if not roles or (exclusive and "PM" not in roles):
        raise ValueError("须有岗位，启用独占时必须配置 PM")

    alerts = []
    people = []
    ids = {kind: set() for kind in ("人员", "证书", "项目记录", "业绩记录")}

    def flag(subject, code, message, level="CRITICAL"):
        alerts.append(dict(level=level, subject=subject, code=code, message=message))

    for person in rows(data, "people"):
        fields(person, "id role certificate social projects cases")
        pid = register(ids["人员"], token(person["id"]), "人员")
        role = token(person["role"])
        if role not in roles:
            raise ValueError("人员岗位未配置")
        rule = roles[role]
        rule["declared"] += D(1)
        before = len(alerts)
        cert = person["certificate"]
        days = None
        if cert is None:
            flag(pid, "CERT_MISSING", f"缺少 {rule['cert']} 证书")
        else:
            fields(cert, "id kind expiry")
            cid = register(ids["证书"], token(cert["id"]), "证书")
            if token(cert["kind"]) != rule["cert"]:
                flag(pid, "CERT_KIND", f"{cid} 类别 {cert['kind']} 与要求 {rule['cert']} 不符")
            days = D((day(cert["expiry"]) - opening).days)
            if days < 0:
                flag(pid, "CERT_EXPIRED", f"{cid} 开标时已过期 {-days} 天")
            elif days <= WARNING_DAYS:
                flag(pid, "CERT_SOON", f"{cid} 距到期 {days} 天", "WARN")

        payments = {}
        for row in rows(person, "social"):
            fields(row, "month employer")
            month = row["month"]
            if not isinstance(month, str) or day(month + "-01") > opening:
                raise ValueError("社保月份无效或晚于开标月")
            if month in payments:
                raise ValueError("同一人员社保月份重复")
            payments[month] = token(row["employer"])
        for month in months:
            if month not in payments:
                flag(pid, "SOCIAL_MISSING", f"{month} 缺缴费证明")
            elif payments[month] != bidder:
                flag(pid, "EMPLOYER_MISMATCH",
                     f"{month} 缴费主体 {payments[month]} 与 {bidder} 不符，核查派遣或代缴")

        for row in rows(person, "projects"):
            fields(row, "id period")
            rid = register(ids["项目记录"], token(row["id"]), "项目记录")
            start, end = span(row["period"])
            left, right = max(first, start), min(last, end)
            if exclusive and role == "PM" and left <= right:
                flag(pid, "PM_OVERLAP", f"{rid} 与拟投项目重叠 {left} 至 {right}")

        valid = D(0)
        for row in rows(person, "cases"):
            fields(row, "id completed amount")
            rid = register(ids["业绩记录"], token(row["id"]), "业绩记录")
            completed, amount = day(row["completed"]), money(row["amount"])
            if completed > opening:
                raise ValueError("业绩完成日晚于开标日")
            if not lower <= completed <= upper:
                flag(pid, "CASE_WINDOW", f"{rid} 完成日 {completed} 超出窗口", "WARN")
            if amount < minimum:
                flag(pid, "CASE_AMOUNT", f"{rid} 合同额 {amount} 元低于门槛", "WARN")
            if lower <= completed <= upper and amount >= minimum:
                valid += D(1)
        if valid < rule["min_cases"]:
            flag(pid, "CASE_SHORT", f"有效业绩 {valid} 项，要求 {rule['min_cases']} 项")
        qualified = not any(a["level"] == "CRITICAL" for a in alerts[before:])
        if qualified:
            rule["qualified"] += D(1)
        people.append(dict(id=pid, role=role, days_left=days, valid_cases=valid, qualified=qualified))

    for role, rule in roles.items():
        if rule["qualified"] < rule["required"]:
            flag(role, "ROLE_SHORT",
                 f"岗位合格人数 {rule['qualified']}，要求 {rule['required']}，申报 {rule['declared']}")
    return dict(policy=POLICY, disclaimer=NOTICE, opening=data["opening"], bidder=bidder,
                warning_days=WARNING_DAYS, months=months, exclusive_pm=exclusive,
                project=data["project"], window=data["window"], min_amount=minimum,
                roles=list(roles.values()), people=people, alerts=alerts)


def build_demo_data():
    return dict(opening="2026-04-01", bidder="ORG-A", social_months=3, exclusive_pm=True,
                project=dict(start="2026-05-01", end="2026-12-31"),
                window=dict(start="2023-01-01", end="2026-03-31"), min_amount="500000",
                roles=[dict(role="PM", required=1, cert="C1", min_cases=1),
                       dict(role="TECH", required=1, cert="C2", min_cases=0)],
                people=[
                    dict(id="P1", role="PM", certificate=dict(id="Q1", kind="C1", expiry="2026-03-31"),
                         social=[dict(month="2026-01", employer="ORG-A"),
                                 dict(month="2026-03", employer="ORG-B")],
                         projects=[dict(id="J1", period=dict(start="2025-10-01", end="2026-05-01"))],
                         cases=[dict(id="A1", completed="2022-12-31", amount="499999.99")]),
                    dict(id="P2", role="TECH", certificate=dict(id="Q2", kind="C2", expiry="2026-05-01"),
                         social=[dict(month=m, employer="ORG-A")
                                 for m in ("2026-01", "2026-02", "2026-03")],
                         projects=[], cases=[])])


def markdown(r):
    p, w = r["project"], r["window"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"## 核验口径（{r['policy']}）", "",
             f"- 开标日 {r['opening']}，证书临期含 {r['warning_days']} 天以内。",
             f"- 缴费主体 {r['bidder']}，核验月份 {'、'.join(r['months'])}。",
             f"- 拟投项目 {p['start']} 至 {p['end']}，经理独占 {'是' if r['exclusive_pm'] else '否'}。",
             f"- 业绩完成日 {w['start']} 至 {w['end']}，单项至少 {r['min_amount']} 元。",
             "", "## 岗位配置", "", "|岗位|证书|每人最低业绩数|要求人数|申报人数|合格人数|",
             "|---|---|---:|---:|---:|---:|"]
    for row in r["roles"]:
        lines.append("|" + "|".join(str(row[k]) for k in
                     ("role", "cert", "min_cases", "required", "declared", "qualified")) + "|")
    lines += ["", "## 人员核验", "", "|人员|岗位|证书剩余天数|有效业绩数|计入人数|",
              "|---|---|---:|---:|---|"]
    for row in r["people"]:
        days = row["days_left"] if row["days_left"] is not None else "缺证"
        lines.append(f"|{row['id']}|{row['role']}|{days}|{row['valid_cases']}|"
                     f"{'是' if row['qualified'] else '否'}|")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['subject']} · {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_literal(raw):
    if not re.fullmatch(r"-?[0-9]{1,15}(?:\.[0-9]{1,2})?", raw):
        raise ValueError("数值格式或精度无效")
    return D(raw)


def read_json(raw):
    return json.loads(raw, object_pairs_hook=unique_object, parse_int=decimal_literal,
                      parse_float=decimal_literal, parse_constant=decimal_literal)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else read_json(args.input.read_text(encoding="utf-8-sig"))
        report = audit(data)
    except (OSError, UnicodeError, OverflowError, RecursionError, DecimalException):
        print("[ERROR] 文件读取失败或输入超出支持范围", file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"[ERROR] 输入无效，{error}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, default=lambda n: format(n, "f"))
          if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
