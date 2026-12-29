#!/usr/bin/env python3
"""单期集团合并辅助核对。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "集团合并报表关联交易抵销（IC 核对）、未实现内部损益与外币折算差额（CTA）审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助会计核对，不构成注册会计师审计意见或最终审计结论。"
ZERO = D("0.00")
CENT = D("0.01")
HUNDRED = D("100")
PAIRS = {"AR": "AP", "LOAN": "BORROWING", "REVENUE": "COGS",
         "DIVIDEND_INCOME": "DIVIDEND_PAID"}
REVERSE = {v: k for k, v in PAIRS.items()}


def money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP) or ZERO


def number(value, key, kind="money"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    places = 8 if kind in ("pct", "rate") else 2
    raw = str(value)
    if isinstance(value, D) and value.is_finite() and -places <= value.as_tuple().exponent <= 0:
        raw = format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1," + str(places) + "})?", raw):
        raise ValueError(f"{key} 格式错误，整数最多16位，小数最多{places}位")
    n = D(value) or ZERO
    if (kind != "signed" and n < ZERO) or (kind == "pct" and n > HUNDRED) or (
            kind == "rate" and n == ZERO):
        raise ValueError(f"{key} 超出范围")
    return n if places == 8 else money(n)


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"字段须为 {keys}")


def code(value, currency=False):
    pattern = r"[A-Z]{3}" if currency else r"[A-Z][A-Z0-9_]{0,31}"
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError("币种或标识格式错误")
    return value


def rows(data, key, minimum=0):
    items = data[key]
    if not isinstance(items, list) or not minimum <= len(items) <= 10000:
        raise ValueError(f"{key} 需要 {minimum} 至 10000 行")
    seen = set()
    for row in items:
        if not isinstance(row, dict) or "id" not in row or code(row["id"]) in seen:
            raise ValueError(f"{key} 缺少标识或标识重复")
        seen.add(row["id"])
        yield row


def parties(row, entities, left, right):
    a, b = code(row[left]), code(row[right])
    if a == b or a not in entities or b not in entities:
        raise ValueError("双方须为不同的已登记主体")
    return a, b


def translate(data, report, alert):
    base = code(data["currency"], True)
    rates = {}
    for row in rows(data, "rates", 1):
        fields(row, "id closing average")
        rates[code(row["id"], True)] = (number(row["closing"], "closing", "rate"),
                                        number(row["average"], "average", "rate"))
    if rates.get(base) != (D("1"), D("1")):
        raise ValueError("列报币两项汇率须为1")
    parent = code(data["parent"])
    ownership = {}
    total = report["consolidated"]
    for row in rows(data, "entities", 2):
        fields(row, "id currency historical nci_pct assets liabilities equity_base profit reported_cta")
        name = row["id"]
        cur = code(row["currency"], True)
        if cur not in rates:
            raise ValueError("缺少主体汇率")
        close, avg = rates[cur]
        hist = number(row["historical"], "historical", "rate")
        nci = number(row["nci_pct"], "nci_pct", "pct")
        if (cur == base and hist != D("1")) or nci == HUNDRED or (
                name == parent and (cur != base or nci)):
            raise ValueError("历史汇率、母公司币种或少数股权比例无效")
        ownership[name] = nci
        a, l = (number(row[k], k) for k in ("assets", "liabilities"))
        e, p, cta = (number(row[k], k, "signed") for k in ("equity_base", "profit", "reported_cta"))
        assets, liabilities = money(a * close), money(l * close)
        equity, profit = money(e * hist), money(p * avg)
        # Independently translate net equity, so a source imbalance cannot become CTA.
        expected = money((e + p) * close) - equity - profit
        local = a - l - e - p
        gap = assets - liabilities - equity - profit - cta
        report["translations"].append(dict(id=name, currency=cur, assets=assets,
            liabilities=liabilities, equity_base=equity, profit=profit, expected_cta=expected,
            reported_cta=cta, local_variance=local, variance=gap))
        for key, delta in (("assets", assets), ("liabilities", liabilities),
                           ("equity", equity + profit + cta), ("profit", profit), ("cta", cta)):
            total[key] += delta
        for issue, diff in (("LOCAL_IMBALANCE", local), ("CTA_MISMATCH", cta - expected),
                            ("TRANSLATED_IMBALANCE", gap)):
            if diff:
                alert(issue, name, diff)
    if parent not in ownership:
        raise ValueError("母公司未登记")
    return ownership, rates


def reconcile(data, report, ownership, rates, alert):
    groups = {}
    for row in rows(data, "ic"):
        fields(row, "id entity counterparty account currency amount")
        a, b = parties(row, ownership, "entity", "counterparty")
        account = code(row["account"])
        cur = code(row["currency"], True)
        if account not in PAIRS and account not in REVERSE or cur not in rates:
            raise ValueError("IC 科目或汇率无效")
        reverse = account in REVERSE
        if reverse:
            a, b, account = b, a, REVERSE[account]
        rate = rates[cur][0 if account in ("AR", "LOAN") else 1]
        amount = number(row["amount"], "amount")
        if not amount:
            raise ValueError("IC 金额须大于零")
        sides = groups.setdefault((a, b, account), [ZERO, ZERO])
        sides[1 if reverse else 0] += money(amount * rate)
    total = report["consolidated"]
    for (a, b, account), (left, right) in sorted(groups.items()):
        diff = left - right
        matched = min(left, right)
        report["pairs"].append(dict(entity=a, counterparty=b, account=account,
            reciprocal=PAIRS[account], left=left, right=right, eliminated=matched, variance=diff))
        if diff:
            alert("IC_DIFFERENCE", f"{a}/{b}/{account}", diff, abs(diff) > report["tolerance"])
        if account in ("AR", "LOAN"):
            total["assets"] -= matched
            total["liabilities"] -= matched
        elif account == "DIVIDEND_INCOME":
            # Reversing the distribution restores equity by the same amount.
            total["profit"] -= matched
        # Revenue and cost decrease equally; net profit is unchanged.
    if total["assets"] < ZERO or total["liabilities"] < ZERO:
        alert("IC_EXCEEDS_BALANCE", "GROUP", min(total["assets"], total["liabilities"]))


def eliminate(data, report, ownership, alert):
    total = report["consolidated"]
    for row in rows(data, "transfers"):
        common = "id seller buyer tax_pct kind "
        kind = row.get("kind")
        if kind == "inventory":
            fields(row, common + "ending_ic_inventory seller_gross_margin_pct")
            amount = number(row["ending_ic_inventory"], "ending_ic_inventory")
            margin = number(row["seller_gross_margin_pct"], "seller_gross_margin_pct", "pct")
            gross = money(amount * margin / HUNDRED)
        elif kind == "fixed_asset":
            fields(row, common + "price carrying_value excess_depreciation")
            price, book, used = (number(row[k], k) for k in
                                 ("price", "carrying_value", "excess_depreciation"))
            if not price or used > price - book:
                raise ValueError("固定资产售价须为正，转让收益须覆盖多提折旧")
            gross = price - book - used
        else:
            raise ValueError("转让类型无效")
        seller, buyer = parties(row, ownership, "seller", "buyer")
        tax = number(row["tax_pct"], "tax_pct", "pct")
        dta = money(gross * tax / HUNDRED)
        net = gross - dta
        nci = money(net * ownership[seller] / HUNDRED)
        report["adjustments"].append(dict(id=row["id"], seller=seller, buyer=buyer,
            kind=kind, unrealized=gross, dta=dta, net=net, parent=net - nci, nci=nci))
        total["assets"] -= net
        total["profit"] -= net
        total["equity"] -= net
        total["nci_reduction"] += nci
        total["parent_reduction"] += net - nci
        total["unrealized"] += gross
        total["dta"] += dta
    if total["assets"] - total["dta"] < ZERO:
        alert("NEGATIVE_ASSETS_BEFORE_DTA", "GROUP", total["assets"] - total["dta"])


def calculate(data):
    fields(data, "currency parent tolerance rates entities ic transfers")
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        total = dict.fromkeys("assets liabilities equity profit cta unrealized dta parent_reduction nci_reduction".split(), ZERO)
        report = dict(policy=POLICY, disclaimer=NOTICE, currency=data["currency"],
                      tolerance=number(data["tolerance"], "tolerance"), translations=[],
                      pairs=[], adjustments=[], consolidated=total, alerts=[])

        def alert(issue, ref, diff, critical=True):
            report["alerts"].append(dict(level="CRITICAL" if critical else "WARNING",
                                         code=issue, ref=ref, variance=diff))

        ownership, rates = translate(data, report, alert)
        reconcile(data, report, ownership, rates, alert)
        eliminate(data, report, ownership, alert)
        total["variance"] = total["assets"] - total["liabilities"] - total["equity"]
        if total["variance"]:
            alert("GROUP_IMBALANCE", "GROUP", total["variance"])
        return report


def build_demo_data():
    return dict(currency="CNY", parent="P", tolerance="1.00",
        rates=[dict(id="CNY", closing=1, average=1), dict(id="USD", closing=7, average="6.8")],
        entities=[
            dict(id="P", currency="CNY", historical=1, nci_pct=0, assets=5000,
                 liabilities=2000, equity_base=2700, profit=300, reported_cta=0),
            dict(id="S", currency="USD", historical=6, nci_pct=20, assets=500,
                 liabilities=200, equity_base=250, profit=50, reported_cta=260)],
        ic=[dict(id=i, entity=a, counterparty=b, account=k, currency=c, amount=v)
            for i, a, b, k, c, v in [
                ("A", "P", "S", "AR", "CNY", 700), ("B", "S", "P", "AP", "USD", 100),
                ("C", "S", "P", "REVENUE", "USD", 20), ("D", "P", "S", "COGS", "CNY", 134),
                ("E", "P", "S", "LOAN", "CNY", "70.50"), ("F", "S", "P", "BORROWING", "USD", 10)]],
        transfers=[dict(id="I", seller="S", buyer="P", tax_pct=25, kind="inventory",
                        ending_ic_inventory=100, seller_gross_margin_pct=30),
                   dict(id="F", seller="P", buyer="S", tax_pct=25, kind="fixed_asset",
                        price=300, carrying_value=200, excess_depreciation=10)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"列报币 {r['currency']}，IC 容差 {r['tolerance']}（{POLICY}）。原币差额按主体币种。"]

    def table(title, labels, items):
        lines.extend(["", "## " + title, ""])
        if not items:
            lines.append("无。")
            return
        lines.extend(["|" + labels + "|", "|---" * len(items[0]) + "|"])
        for item in items:
            lines.append("|" + "|".join(map(str, item.values())) + "|")

    table("预警", "级别|代码|对象|差额", r["alerts"])
    table("折算", "主体|原币|资产|负债|基础权益|利润|理论CTA|报送CTA|原币差额|折算差额", r["translations"])
    table("双边抵销", "主体|对方|科目|对应科目|左额|右额|抵销|差额", r["pairs"])
    table("未实现收益抵销（减少额）", "编号|卖方|买方|类型|收益|递延税资产增加|税后|归母|少数股东", r["adjustments"])
    table("合并汇总", "资产|负债|权益|利润|报送CTA|未实现收益|递延税资产增加|归母减少|少数股东减少|差额",
          [r["consolidated"]])
    return "\n".join(lines)


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def literal(token):
    if not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,8})?", token):
        raise ValueError("仅支持普通十进制数")
    return token


def read_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
                      parse_int=lambda s: D(literal(s)), parse_float=lambda s: D(literal(s)),
                      parse_constant=literal)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        r = calculate(build_demo_data() if args.demo else read_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(r, ensure_ascii=False, default=lambda n: format(n or ZERO, "f"), indent=2)
          if args.format == "json" else render_markdown(r))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in r["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
