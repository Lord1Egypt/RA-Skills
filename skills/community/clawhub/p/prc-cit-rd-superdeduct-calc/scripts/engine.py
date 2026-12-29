#!/usr/bin/env python3
"""企业所得税年度辅助测算。全部政策参数均为拟议 / PENDING_POLICY_PARAM。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "中国企业所得税研发费用加计扣除（10%/100% 红线）、小微优惠断崖与亏损弥补核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供企业所得税辅助测算，不用于正式申报，不构成最终审计结论。"
ZERO = D("0.00")
LIMIT = D("3000000.00")
RATES = {"standard": D("25"), "high_tech": D("15"), "small": D("5")}
LABELS = {"standard": "一般", "high_tech": "高新", "small": "小型微利"}
FIRST = ("personnel", "inputs", "depreciation", "amortization", "design_trial")
EXPENSES = {"entertainment": "业务招待费", "advertising": "广告费", "welfare": "福利费"}


def money(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP) or ZERO


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象须且仅须包含 {keys}")


def amount(value, key):
    if (isinstance(value, bool) or not isinstance(value, (str, int, D))
            or not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,2})?", str(value))):
        raise ValueError(f"{key} 须为十进制数，整数最多18位，小数最多2位")
    n = D(value)
    if n < ZERO and key != "book_profit":
        raise ValueError(f"{key} 不可为负")
    return money(n)


def integer(value, key):
    if type(value) is not int or not D("0") <= D(value) <= D("999999999"):
        raise ValueError(f"{key} 须为非负整数，最多9位")
    return D(value)


def year(value):
    n = integer(value, "year")
    if not D("1000") <= n <= D("9999"):
        raise ValueError("年份须为四位")
    return n


def research(rd, alert):
    fields(rd, " ".join(FIRST) + " other entrusted_domestic rate_pct")
    rate = integer(rd["rate_pct"], "rate_pct")
    if rate not in (D("100"), D("120")):
        raise ValueError("rate_pct 仅支持 100 或 120")
    items = {k: amount(rd[k], k) for k in (*FIRST, "other", "entrusted_domestic")}
    subtotal = sum((items[k] for k in FIRST), ZERO)
    cap = subtotal * D("10") / D("90")
    other = money(min(items["other"], cap))
    if items["other"] > cap:
        alert("WARN", "OTHER_CAP", "其他相关费用超过前五项合计的 10/90，已限额。")
    entrusted = money(items["entrusted_domestic"] * D("0.80"))
    base = subtotal + other + entrusted
    return dict(items=items, first_five=subtotal, other_cap=money(cap),
                other_eligible=other, entrusted_eligible=entrusted, base=base,
                rate_pct=rate, extra=money(base * rate / D("100")))


def adjustments(data, alert):
    fields(data, "revenue wages entertainment advertising welfare")
    a = {k: amount(v, k) for k, v in data.items()}
    caps = {"entertainment": min(a["entertainment"] * D("0.60"), a["revenue"] * D("0.005")),
            "advertising": a["revenue"] * D("0.15"), "welfare": a["wages"] * D("0.14")}
    rows = {}
    for key, cap in caps.items():
        allowed = money(min(a[key], cap))
        excess = a[key] - allowed
        rows[key] = dict(actual=a[key], cap=money(cap), allowed=allowed, addback=excess)
        if excess:
            alert("WARN", key.upper() + "_ADDBACK", f"{EXPENSES[key]}本年调增 {excess} 元。")
    return dict(revenue=a["revenue"], wages=a["wages"], rows=rows,
                total=sum((row["addback"] for row in rows.values()), ZERO))


def carry(losses, current, income, alert):
    if not isinstance(losses, list):
        raise ValueError("losses 须为数组")
    seen = set()
    rows = []
    previous = ZERO
    remaining = max(ZERO, income)
    for loss in losses:
        fields(loss, "id year years balance")
        ident = loss["id"]
        if not isinstance(ident, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9-]{0,31}", ident) or ident in seen:
            raise ValueError("亏损编号无效或重复")
        seen.add(ident)
        start = year(loss["year"])
        term = integer(loss["years"], "years")
        balance = amount(loss["balance"], "balance")
        if not previous < start < current or term not in (D("5"), D("10")) or not balance:
            raise ValueError("亏损须按以前年度严格递增，期限为5或10年，余额须为正")
        previous = start
        last = start + term
        used = min(remaining, balance) if current <= last else ZERO
        remaining -= used
        expired = balance - used if current >= last else ZERO
        if expired:
            alert("WARN", "LOSS_EXPIRED", f"{start} 年亏损截至本年末失效 {expired} 元。")
        rows.append(dict(id=ident, year=start, years=term, last_year=last, balance=balance,
                         used=used, expired=expired, closing=balance - used - expired))
    return dict(rows=rows, used=max(ZERO, income) - remaining,
                expired=sum((r["expired"] for r in rows), ZERO),
                closing=sum((r["closing"] for r in rows), ZERO),
                new_loss=max(ZERO, -income), taxable=remaining)


def tiers(data, taxable, alert):
    staff = integer(data["headcount"], "headcount")
    assets = amount(data["assets"], "assets")
    high = data["high_tech"]
    industry = data["small_industry_ok"]
    if type(high) is not bool or type(industry) is not bool:
        raise ValueError("high_tech 和 small_industry_ok 须为布尔值")
    qualifies = industry and staff <= D("300") and assets <= D("50000000")
    eligible = dict(standard=True, high_tech=high, small=qualifies and taxable <= LIMIT)
    selected = min((k for k in eligible if eligible[k]), key=RATES.get)
    options = {k: dict(eligible=eligible[k], rate_pct=v,
                       tax=money(taxable * v / D("100")) if eligible[k] else None)
               for k, v in RATES.items()}
    due = options[selected]["tax"]
    cliff = None
    if qualifies:
        fallback = RATES["high_tech" if high else "standard"]
        at_limit = money(LIMIT * RATES["small"] / D("100"))
        above = money((LIMIT + D("1")) * fallback / D("100"))
        cliff = dict(limit=LIMIT, at_limit=at_limit, plus_one=above, jump=above - at_limit)
        if taxable > LIMIT:
            alert("CRITICAL", "SMALL_CLIFF", f"所得超过300万元，全部所得按 {fallback}% 测算。")
        elif taxable == LIMIT:
            alert("WARN", "AT_LIMIT", "所得恰为300万元，再增加1元将失去小微优惠。")
    return dict(headcount=staff, assets=assets, small_industry_ok=industry, options=options,
                selected=selected, due=due, cliff=cliff)


def calculate(data):
    fields(data, "year book_profit headcount assets high_tech small_industry_ok rd expenses losses")
    alerts = []

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        current = year(data["year"])
        profit = amount(data["book_profit"], "book_profit")
        rd = research(data["rd"], alert)
        adj = adjustments(data["expenses"], alert)
        income = profit + adj["total"] - rd["extra"]
        losses = carry(data["losses"], current, income, alert)
        tax = tiers(data, losses["taxable"], alert)
        return dict(policy=POLICY, disclaimer=NOTICE, year=current, book_profit=profit,
                    rd=rd, adjustments=adj, before_losses=income, losses=losses,
                    tax=tax, alerts=alerts)


def build_demo_data():
    return dict(year=2026, book_profit=4180001, headcount=120, assets=20000000,
                high_tech=False, small_industry_ok=True,
                rd=dict(personnel=500000, inputs=200000, depreciation=100000,
                        amortization=50000, design_trial=50000, other=120000,
                        entrusted_domestic=100000, rate_pct=100),
                expenses=dict(revenue=10000000, wages=2000000, entertainment=25000,
                              advertising=200000, welfare=180000),
                losses=[dict(id="L1", year=2021, years=5, balance=110000)])


def render_markdown(r):
    rd, adj, losses, tax = (r[k] for k in ("rd", "adjustments", "losses", "tax"))
    lines = [f"# {TITLE}", "", f"{r['year']} 年度 · 元 · 所有政策参数均为{POLICY}", NOTICE,
             "", "## 年度测算", "",
             f"账面利润 {r['book_profit']} ＋ 调增 {adj['total']} − 加计扣除 {rd['extra']}"
             f" ＝ 弥补前所得 {r['before_losses']}。",
             f"弥补 {losses['used']}，应纳税所得额 {losses['taxable']}，"
             f"选用{LABELS[tax['selected']]}，**应纳税额 {tax['due']} 元**。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 税率比较", "", "|方案|税率|税额|", "|---|---:|---:|"]
    for k, row in tax["options"].items():
        value = row["tax"] if row["eligible"] else "不适用"
        lines.append(f"|{LABELS[k]}|{row['rate_pct']}%|{value}|")
    c = tax["cliff"]
    if c:
        lines += ["", f"所得 {c['limit']} 元时税额 {c['at_limit']}，多赚 1 元时税额 "
                  f"{c['plus_one']}，增加 {c['jump']}。"]
    lines += ["", "## 研发费用", "",
              "，".join(f"{label} {rd['items'][k]}" for k, label in zip(FIRST, (
                  "人员", "直接投入", "折旧", "无形资产摊销", "设计试验"))),
              f"前五项 {rd['first_five']}，其他 {rd['items']['other']}，限额 {rd['other_cap']}，"
              f"计入 {rd['other_eligible']}。境内委托 {rd['items']['entrusted_domestic']}，"
              f"按 80% 计入 {rd['entrusted_eligible']}。基数 {rd['base']}，加计比例 {rd['rate_pct']}%。",
              "", "## 纳税调整", "", f"收入 {adj['revenue']}，工资 {adj['wages']}。",
              "", "|项目|发生额|限额|准扣|调增|", "|---|---:|---:|---:|---:|"]
    for k, a in adj["rows"].items():
        lines.append(f"|{EXPENSES[k]}|{a['actual']}|{a['cap']}|{a['allowed']}|{a['addback']}|")
    lines += ["", "## 亏损弥补", "", f"历史失效 {losses['expired']}，历史结转 {losses['closing']}，"
              f"本年新增亏损 {losses['new_loss']}。", "",
              "|编号|年度|末年|余额|弥补|失效|结转|", "|---|---:|---:|---:|---:|---:|---:|"]
    for row in losses["rows"]:
        lines.append("|" + "|".join(str(row[k]) for k in (
            "id", "year", "last_year", "balance", "used", "expired", "closing")) + "|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(token):
    if "e" in token.lower() or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("不接受科学计数或非有限数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="读取 UTF-8 JSON")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="出现严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_token,
            parse_constant=decimal_token, object_pairs_hook=unique_object)
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, default=lambda n: format(n, "f"), indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
