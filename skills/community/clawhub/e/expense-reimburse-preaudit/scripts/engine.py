#!/usr/bin/env python3
"""行政事业单位与企业报销凭证五维内控预审与超标高风险拦截引擎。"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import date
from decimal import Decimal, DecimalException, ROUND_HALF_UP
from pathlib import Path

SKILL_ID = "09_expense_reimburse_preaudit"
SKILL_VERSION = "1.0.0"
TITLE = "行政事业单位与企业报销凭证五维内控预审与超标高风险拦截引擎"
NOTICE = "仅供辅助筛查，非财务终审或记账批准，不输出制度合法性审查结论。拦截项须人工复核。"
STATUS = "拟议 PENDING_POLICY_PARAM"
CATEGORIES = {
    "travel": ("内控差旅", "itinerary"),
    "procurement": ("财经采购", "acceptance"),
    "party": ("党建", "activity_plan"),
    "union": ("工会", "roster"),
    "canteen": ("食堂", "menu"),
}
DOCS = {"approval": "审批单", "receipt": "收据", "itinerary": "行程单",
        "acceptance": "验收单", "activity_plan": "活动方案", "roster": "签收表", "menu": "菜单"}
ITEMS = {"lodging": "住宿", "meal": "伙食", "transport": "交通"}
LEVELS = ("PASS", "WARN", "CRITICAL")
# 拟议演练参数，按城市档、职级、费用项组织。
DEFAULTS = {
    "threshold": "1000", "max_age_days": 90,
    "caps": {
        "A": {"R1": {"lodging": "400", "meal": "100", "transport": "80"},
              "R2": {"lodging": "500", "meal": "120", "transport": "90"}},
        "B": {"R1": {"lodging": "300", "meal": "80", "transport": "60"},
              "R2": {"lodging": "380", "meal": "90", "transport": "70"}},
    },
}


def fields(obj, name, required, optional=()):
    if not isinstance(obj, dict):
        raise ValueError(f"{name} 应为对象")
    missing = set(required) - obj.keys()
    if missing:
        raise ValueError(f"{name} 缺少字段 {', '.join(sorted(missing))}")
    if obj.keys() - set(required) - set(optional):
        raise ValueError(f"{name} 存在未知或不适用字段")


def choice(value, options, name):
    if not isinstance(value, str) or value not in options:
        raise ValueError(f"{name} 不在允许范围内")
    return value


def token(value, name):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Z][A-Z0-9-]{0,31}", value):
        raise ValueError(f"{name} 应为大写字母开头的脱敏代号")
    return value


def day(value, name):
    try:
        if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            return date.fromisoformat(value)
    except ValueError:
        pass
    raise ValueError(f"{name} 应为有效日期 YYYY-MM-DD")


def count(value, name, minimum=1):
    if type(value) is not int or not minimum <= value <= 999999:
        raise ValueError(f"{name} 应为 {minimum} 至 999999 的整数")
    return value


def money(value, name):
    if isinstance(value, (str, int, Decimal)) and re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,6})?", str(value)):
        amount = Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if amount > 0:
            return amount
    raise ValueError(f"{name} 应为舍入后大于零的金额（整数最多12位，小数最多6位）")


def policy(raw):
    fields(raw, "policy", (), DEFAULTS)
    config = {**DEFAULTS, **raw}
    caps = {}
    fields(config["caps"], "caps", DEFAULTS["caps"])
    for tier, ranks in config["caps"].items():
        fields(ranks, tier, DEFAULTS["caps"][tier])
        caps[tier] = {}
        for rank, items in ranks.items():
            fields(items, rank, ITEMS)
            caps[tier][rank] = {k: str(money(items[k], k)) for k in ITEMS}
    return {"status": STATUS, "threshold": str(money(config["threshold"], "threshold")),
            "max_age_days": count(config["max_age_days"], "max_age_days", 0), "caps": caps}


def build_demo_data():
    rows = []
    for code, category, amount, number in [
        ("V-A", "travel", "400", "0100"), ("V-B", "procurement", "320", "0200"),
        ("V-C", "party", "230", "0201"), ("V-D", "union", "600", "0300"),
        ("V-E", "canteen", "180", "0400"), ("V-F", "travel", "185.25", "0500"),
    ]:
        rows.append({"id": code, "matter": code, "category": category, "amount": amount,
                     "invoice_no": number, "invoice_amount": amount, "invoice_date": "2026-03-10",
                     "attachments": ["approval", "receipt", CATEGORIES[category][1]]})
    rows[0].update(tier="A", rank="R1", item="lodging", units=1)
    rows[-1].update(tier="B", rank="R1", item="meal", units=2)
    rows[-2]["attachments"].remove("menu")
    return {"as_of": "2026-03-20", "vouchers": rows}


def flag(row, rule, detail, level="CRITICAL"):
    row["findings"].append({"rule_id": rule, "level": level, "detail": detail})
    row["level"] = max(row["level"], level, key=LEVELS.index)
    row["blocked"] = row["level"] == "CRITICAL"


def check_voucher(v, as_of, config):
    base = ("id", "matter", "category", "amount", "invoice_no", "invoice_amount",
            "invoice_date", "attachments")
    travel = ("tier", "rank", "item", "units")
    fields(v, "voucher", base, travel)
    category = choice(v["category"], CATEGORIES, "category")
    fields(v, "voucher", base + travel if category == "travel" else base)
    amount = money(v["amount"], "amount")
    billed = money(v["invoice_amount"], "invoice_amount")
    number = v["invoice_no"]
    if not isinstance(number, str) or not re.fullmatch(r"[0-9]{1,20}", number):
        raise ValueError("invoice_no 应为 1 至 20 位数字字符串")
    issued = day(v["invoice_date"], "invoice_date")
    age = (as_of - issued).days
    row = {"id": token(v["id"], "id"), "matter": token(v["matter"], "matter"),
           "category": category, "amount": str(amount), "invoice_no": number,
           "invoice_amount": str(billed), "invoice_date": issued.isoformat(), "age_days": age,
           "travel": None, "level": "PASS", "blocked": False, "findings": []}
    docs = v["attachments"]
    if not isinstance(docs, list):
        raise ValueError("attachments 应为数组")
    for doc in docs:
        choice(doc, DOCS, "attachments")
    if len(set(docs)) != len(docs):
        raise ValueError("attachments 重复")
    for doc in ("approval", "receipt", CATEGORIES[category][1]):
        if doc not in docs:
            flag(row, "DOC_" + doc.upper(), "缺少" + DOCS[doc],
                 "CRITICAL" if doc == "approval" else "WARN")
    if amount != billed:
        flag(row, "INV_AMOUNT", f"票面 {billed} 与申报 {amount} 不符")
    if age < 0:
        flag(row, "INV_FUTURE", "开票日晚于预审日")
    elif age > config["max_age_days"]:
        flag(row, "INV_EXPIRED", f"票龄 {age} 天超过拟议期限")
    if issued.year < as_of.year:
        flag(row, "INV_YEAR", "跨年票据，请复核归属期", "WARN")
    if category == "travel":
        tier = choice(v["tier"], config["caps"], "tier")
        rank = choice(v["rank"], config["caps"][tier], "rank")
        item = choice(v["item"], ITEMS, "item")
        units = count(v["units"], "units")
        rate = Decimal(config["caps"][tier][rank][item])
        limit = rate * units
        excess = max(amount - limit, Decimal("0.00"))
        row["travel"] = {"tier": tier, "rank": rank, "item": item, "units": units,
                         "rate": str(rate), "limit": str(limit), "excess": str(excess)}
        if excess:
            flag(row, "TRAVEL_" + item.upper(), f"{ITEMS[item]}超过拟议限额 {excess} 元")
    return row


def check_batch(rows, threshold):
    invoices = defaultdict(list)
    matters = defaultdict(list)
    for row in rows:
        number = row["invoice_no"]
        invoices[(len(number), int(number))].append(row)
        if Decimal(row["amount"]) < threshold:
            matters[row["matter"]].append(row)

    for (width, num), group in invoices.items():
        neighbors = [str(n).zfill(width) for n in (num - 1, num + 1) if (width, n) in invoices]
        for row in group:
            if len(group) > 1:
                flag(row, "INV_DUP", f"同一票号出现 {len(group)} 次")
            if neighbors:
                flag(row, "INV_SEQ", "相邻票号 " + "、".join(neighbors), "WARN")
    for group in matters.values():
        total = sum(Decimal(r["amount"]) for r in group)
        if len(group) >= 2 and total >= threshold:
            for row in group:
                flag(row, "SPLIT", f"同事项 {len(group)} 笔低于门槛，合计 {total} 元，疑似拆分")


def run_audit(data):
    fields(data, "input", ("as_of", "vouchers"), ("policy",))
    as_of = day(data["as_of"], "as_of")
    config = policy(data.get("policy", {}))
    if not isinstance(data["vouchers"], list) or not data["vouchers"]:
        raise ValueError("vouchers 应为非空数组")
    rows = []
    seen = set()
    for i, voucher in enumerate(data["vouchers"]):
        try:
            row = check_voucher(voucher, as_of, config)
            if row["id"] in seen:
                raise ValueError("id 重复")
            seen.add(row["id"])
            rows.append(row)
        except ValueError as exc:
            raise ValueError(f"vouchers[{i}] {exc}") from exc
    check_batch(rows, Decimal(config["threshold"]))
    counts = {level: sum(r["level"] == level for r in rows) for level in LEVELS}
    excess = sum((Decimal(r["travel"]["excess"]) for r in rows if r["travel"]), Decimal("0.00"))
    return {"skill_id": SKILL_ID, "version": SKILL_VERSION, "as_of": as_of.isoformat(),
            "disclaimer": NOTICE, "policy": config, "summary": {
                "counts": counts, "level": next(k for k in reversed(LEVELS) if counts[k]),
                "blocked": bool(counts["CRITICAL"]), "travel_excess": str(excess)},
            "vouchers": rows}


def render_markdown(report):
    s, p = report["summary"], report["policy"]
    counts = s["counts"]
    lines = [f"# {TITLE}", "", f"> {NOTICE}", "",
             f"预审日 {report['as_of']} ｜ **{s['level']}** ｜ 通过 {counts['PASS']} 单 ｜ "
             f"提示 {counts['WARN']} 单 ｜ 拦截 {counts['CRITICAL']} 单 ｜ 差旅超额 {s['travel_excess']} 元",
             "", f"## 拟议规则与参数（{p['status']}）", "",
             f"审批门槛 {p['threshold']} 元，票龄上限 {p['max_age_days']} 天。金额单位为元。",
             "", "## 逐单预审", "", "| 单据 | 事项 | 类别 | 票号 | 申报 / 票面 | 差旅标准 × 数量 / 超额 | 处理 |",
             "|---|---|---|---|---:|---|---|"]
    issues = []
    for r in report["vouchers"]:
        t = r["travel"]
        calc = (f"{t['tier']}/{t['rank']} {ITEMS[t['item']]} {t['rate']} × {t['units']} "
                f"= {t['limit']} / {t['excess']}") if t else "—"
        action = "拦截" if r["blocked"] else "转人工审批"
        lines.append(f"| {r['id']} | {r['matter']} | {CATEGORIES[r['category']][0]} | {r['invoice_no']} "
                     f"| {r['amount']} / {r['invoice_amount']} | {calc} | {r['level']} {action} |")
        for f in r["findings"]:
            issues.append(f"- {r['id']} [{f['level']}] `{f['rule_id']}` {f['detail']}")
    return "\n".join(lines + ["", "## 规则命中记录", ""] + (issues or ["无异常。"]))


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON 字段重复")
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError("JSON 不允许非有限数值")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演练")
    source.add_argument("--input", type=Path, help="输入 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="有拦截时返回 2")
    try:
        args = parser.parse_args(argv)
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=Decimal,
            parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = run_audit(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入错误：{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and report["summary"]["blocked"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
