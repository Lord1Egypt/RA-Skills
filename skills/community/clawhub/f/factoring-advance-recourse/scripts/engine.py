#!/usr/bin/env python3
"""保理预付款与追索敞口，离线情景测算。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "保理预付款与追索敞口"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助测算工具，须经专业复核，不构成最终审计结论。"
ZERO = D("0.00")
RATES = ("cap_pct", "advance_pct", "annual_fee_pct", "recourse_pct")
TOTALS = ("face", "disputed", "excluded", "eligible", "advance", "holdback",
          "collected", "defaulted", "open_balance", "principal", "fee", "fee_paid",
          "fee_due", "released", "reserve", "reserve_loss", "recourse", "factor_loss")


def money(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def token(raw):
    if "e" in raw.lower() or len(raw) > 32:
        raise ValueError("数值过长或使用科学计数法")
    return D(raw)


def constant(raw):
    raise ValueError("不接受非有限数")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_float=token, parse_int=token,
                      parse_constant=constant, object_pairs_hook=unique)


def number(value, key, rate=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    raw = str(value)
    if len(raw) > 32 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw):
        raise ValueError(f"{key} 数值格式错误")
    n = D(raw)
    limit, places = (D(100), 6) if rate else (D("1000000000000000"), 2)
    if not ZERO <= n <= limit or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 范围为 0 至 {limit}，最多 {places} 位小数")
    return abs(n).normalize() if rate else money(abs(n))


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象须且仅含 {keys}")


def rows(obj, key, empty=False):
    items = obj[key]
    if not isinstance(items, list) or (not items and not empty):
        raise ValueError(f"{key} 数组无效")
    return items


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,64}", value):
        raise ValueError("标识符无效")
    return value


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def originate(f, alerts):
    accounts = {}
    pool = ZERO
    for row in rows(f, "debtors"):
        fields(row, "id face disputed")
        key = identifier(row["id"])
        if key in accounts:
            raise ValueError("同方案债务人重复，请合并余额")
        face = number(row["face"], "face")
        disputed = number(row["disputed"], "disputed")
        if not face or disputed > face:
            raise ValueError("面额须为正且争议额不得超过面额")
        pool += face - disputed
        accounts[key] = dict.fromkeys(TOTALS, ZERO)
        accounts[key].update(id=key, face=face, disputed=disputed)

    cap = money(pool * f["cap_pct"] / 100)
    for a in accounts.values():
        net = a["face"] - a["disputed"]
        eligible = min(net, cap)
        advance = money(eligible * f["advance_pct"] / 100)
        a.update(excluded=net - eligible, eligible=eligible, advance=advance,
                 principal=advance, open_balance=eligible,
                 holdback=eligible - advance, reserve=eligible - advance)
        for key, code in (("disputed", "DISPUTED"), ("excluded", "CAP_EXCESS")):
            if a[key]:
                alerts.append(dict(level="WARNING", facility=f["id"], debtor=a["id"],
                                   code=code, amount=a[key]))
    return accounts, pool, cap


def replay(f, accounts, start, end, alerts):
    last = dict.fromkeys(accounts, start)
    # 累计本金日积数，按累计应计费之差入账，避免切段舍入偏差。
    exposure = dict.fromkeys(accounts, ZERO)
    ledger = []

    def post(a, when, kind, event_id, amount):
        key = a["id"]
        days = (when - last[key]).days
        last[key] = when
        exposure[key] += a["principal"] * D(days)
        fee = money(exposure[key] * f["annual_fee_pct"] / D(36500))
        charge = fee - a["fee"]
        a["fee"] = fee
        a["fee_due"] += charge
        paid = release = recourse = ZERO
        if kind == "collection":
            repaid = min(amount, a["principal"])
            a["principal"] -= repaid
            surplus = amount - repaid
            paid = min(surplus, a["fee_due"])
            release = surplus - paid
            a["fee_due"] -= paid
            a["fee_paid"] += paid
            a["released"] += release
            a["reserve"] -= surplus
            a["collected"] += amount
        elif kind == "default":
            recourse = money(a["principal"] * f["recourse_pct"] / 100)
            a.update(defaulted=amount, recourse=recourse, factor_loss=a["principal"] - recourse,
                     principal=ZERO, reserve_loss=a["reserve"], reserve=ZERO)
            alerts.append(dict(level="CRITICAL", facility=f["id"], debtor=key,
                               code="DEFAULT", amount=amount))
        a["open_balance"] -= amount
        ledger.append(dict(id=event_id, date=when.isoformat(), debtor=key, kind=kind,
                           days=days, amount=amount, charge=charge, fee_paid=paid,
                           released=release, recourse=recourse, principal=a["principal"],
                           reserve=a["reserve"], fee_due=a["fee_due"]))

    previous = start
    seen = set()
    for event in rows(f, "events", empty=True):
        fields(event, "id date debtor kind amount")
        eid = identifier(event["id"])
        key = identifier(event["debtor"])
        when = day(event["date"])
        if eid in seen or key not in accounts or not previous <= when <= end:
            raise ValueError("事件重复、债务人未知或日期越界/倒序")
        seen.add(eid)
        previous = when
        kind = event["kind"]
        amount = number(event["amount"], "amount")
        balance = accounts[key]["open_balance"]
        if kind not in ("collection", "default") or not ZERO < amount <= balance:
            raise ValueError("事件类型无效或金额超出未结余额")
        if kind == "default" and amount != balance:
            raise ValueError("违约须结清全部剩余合格余额")
        post(accounts[key], when, kind, eid, amount)
    for a in accounts.values():
        if a["open_balance"] and last[a["id"]] < end:
            post(a, end, "accrual", None, ZERO)
    return ledger


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        fields(data, "as_of facilities")
        end = day(data["as_of"])
        reports, alerts = [], []
        seen = set()
        for row in rows(data, "facilities"):
            fields(row, "id start debtors events " + " ".join(RATES))
            key = identifier(row["id"])
            start = day(row["start"])
            if key in seen or start > end:
                raise ValueError("方案重复或起始日晚于截止日")
            seen.add(key)
            f = dict(row)
            for k in RATES:
                f[k] = number(row[k], k, rate=True)
            accounts, pool, cap = originate(f, alerts)
            ledger = replay(f, accounts, start, end, alerts)
            totals = {k: sum((a[k] for a in accounts.values()), ZERO) for k in TOTALS}
            reports.append(dict(id=key, start=row["start"], pool=pool, cap=cap,
                                rates={k: format(f[k], "f") for k in RATES},
                                debtors=list(accounts.values()), ledger=ledger, totals=totals))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, as_of=data["as_of"],
                    facilities=reports, alerts=alerts)


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"截至 {report['as_of']}，金额单位为元。规则及参数均为{POLICY}。",
             "", NOTICE, "", "## 风险提示", ""]
    labels = {"CAP_EXCESS": "超集中度剔除", "DISPUTED": "争议剔除", "DEFAULT": "违约余额"}
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['facility']} / {a['debtor']} "
                     f"{labels[a['code']]} {a['amount']}")
    if not report["alerts"]:
        lines.append("无预警。")
    kinds = {"collection": "回款", "default": "违约", "accrual": "计提"}
    for f in report["facilities"]:
        t, r = f["totals"], f["rates"]
        lines += ["", f"## 方案 {f['id']}（{f['start']} 起）", "",
                  f"无争议池 {f['pool']}，单户上限 {r['cap_pct']}%（{f['cap']}），"
                  f"预付 {r['advance_pct']}%，年服务费率 {r['annual_fee_pct']}%，追索 {r['recourse_pct']}%。",
                  "", "|债务人|面额|争议|超限|合格|预付|留存|未偿本金|剩余留存|",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for a in [*f["debtors"], dict(t, id="合计")]:
            lines.append("|" + "|".join(str(a[k]) for k in
                         "id face disputed excluded eligible advance holdback principal reserve".split()) + "|")
        lines += ["", "|日期|事件|债务人|类型|天数|金额|新增费用|扣费|释放|追索|",
                  "|---|---|---|---|---:|---:|---:|---:|---:|---:|"]
        for e in f["ledger"]:
            lines.append(f"|{e['date']}|{e['id'] or '—'}|{e['debtor']}|{kinds[e['kind']]}|"
                         f"{e['days']}|{e['amount']}|{e['charge']}|{e['fee_paid']}|"
                         f"{e['released']}|{e['recourse']}|")
        lines += ["", f"回款 {t['collected']}，违约 {t['defaulted']}，未结 {t['open_balance']}。"
                  f"服务费 {t['fee']}，已扣 {t['fee_paid']}，待付 {t['fee_due']}。",
                  "", f"留存释放 {t['released']}，留存损失 {t['reserve_loss']}，"
                  f"卖方本金追索 {t['recourse']}，保理方本金损失 {t['factor_loss']}。"]
    return "\n".join(lines)


def demo():
    return dict(as_of="2026-04-01", facilities=[
        dict(id="方案甲", start="2026-01-01", cap_pct=60, advance_pct=80,
             annual_fee_pct="3.65", recourse_pct=75,
             debtors=[dict(id="甲", face=75000, disputed=5000),
                      dict(id="乙", face=30000, disputed=0)],
             events=[dict(id="收甲", date="2026-01-31", debtor="甲", kind="collection", amount=60000),
                     dict(id="收乙", date="2026-02-10", debtor="乙", kind="collection", amount=9000),
                     dict(id="违乙", date="2026-03-12", debtor="乙", kind="default", amount=21000)])])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="违约时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == Path("-") else args.input.read_bytes()
            data = loads(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=str, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
