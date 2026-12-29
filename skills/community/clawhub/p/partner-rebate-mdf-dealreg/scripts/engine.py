#!/usr/bin/env python3
"""渠道伙伴周期返利、MDF 与报备快照审计。"""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "渠道代理商/分销商阶梯返利、市场发展基金（MDF）核销与报备撞单（Deal-Reg）冲突审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助核算与复核，不构成最终审计结论或付款、报备授权。"
NAMES = ("Silver", "Gold", "Platinum")
ZERO, CENT, HUNDRED = D("0"), D("0.01"), D("100")


def fields(row, required, optional=""):
    keys = set(required.split())
    if not isinstance(row, dict) or not keys <= row.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def rows(obj, key):
    value = obj[key]
    if not isinstance(value, list) or len(value) > 10000:
        raise ValueError(f"{key} 须为至多一万项的数组")
    return value


def ident(value, seen=None):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿][A-Za-z0-9一-鿿_.-]{0,63}", value):
        raise ValueError("标识符格式错误")
    if seen is not None:
        if value in seen:
            raise ValueError(f"重复标识符 {value}")
        seen.add(value)
    return value


def stamp(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        raise ValueError("时间须为 UTC 整秒格式")
    datetime.fromisoformat(value[:-1])
    return value  # 固定宽度 UTC 可直接比较


def raw_number(token):
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,6})?", token):
        raise ValueError("仅接受普通十进制数，整数部分至多24位，小数至多6位")
    return D(token)


def number(row, key, kind="money"):
    value = row[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    n = raw_number(str(value))
    if n < ZERO:
        raise ValueError(f"{key} 不得为负")
    n = n.copy_abs()
    if kind == "pct":
        if n > HUNDRED:
            raise ValueError(f"{key} 不得超过100")
        return n
    if kind == "count":
        if n != n.to_integral_value():
            raise ValueError(f"{key} 必须为整数")
        return n.to_integral_value()
    if n.as_tuple().exponent < -2:
        raise ValueError(f"{key} 金额至多两位小数")
    return money(n)


def money(n):
    return n.quantize(CENT, rounding=ROUND_HALF_UP)


def flag(row, key):
    if type(row[key]) is not bool:
        raise ValueError(f"{key} 须为布尔值")
    return row[key]


def read_tiers(data):
    tiers = []
    fields(data["tiers"], "Silver Gold Platinum")
    for name in NAMES:
        row = data["tiers"][name]
        fields(row, "floor rate_pct min_cert")
        floor = number(row, "floor")
        rate = number(row, "rate_pct", "pct")
        count = number(row, "min_cert", "count")
        if tiers:
            prev = tiers[-1]
            if floor <= prev["floor"] or rate < prev["rate_pct"] or count < prev["min_cert"]:
                raise ValueError("档位起点须递增，费率与人数门槛不得下降")
        tiers.append(dict(name=name, floor=floor, rate_pct=rate, min_cert=count))
    return tiers


def rebates(net, cert, tiers, pid, alert):
    qualified = []
    for tier in tiers:
        if net < tier["floor"]:
            break
        if cert < tier["min_cert"]:
            alert("WARNING", "CERT_SHORT", pid, f"认证人数未达 {tier['name']} 要求")
            break
        qualified.append(tier)
    slab = retro = ZERO
    for i, tier in enumerate(qualified):
        upper = qualified[i+1]["floor"] if i+1 < len(qualified) else net
        slab += (upper - tier["floor"]) * tier["rate_pct"] / HUNDRED
        retro = net * tier["rate_pct"] / HUNDRED
    return dict(tier=qualified[-1]["name"] if qualified else None,
                retroactive=money(retro), marginal=money(slab))


def fund(row, accrued, match, deadline, now, seen, alert):
    balance = accrued
    claims = []
    pending = []
    for c in rows(row, "claims"):
        fields(c, "id submitted_at cost amount proof")
        cid = ident(c["id"], seen)
        at = stamp(c["submitted_at"])
        cost, amount = number(c, "cost"), number(c, "amount")
        if at > now or not cost or not amount:
            raise ValueError("核销不得晚于审计时点，成本和申请额须为正")
        pending.append((at, cid, cost, amount, flag(c, "proof")))
    for at, cid, cost, amount, proof in sorted(pending):
        cap = money(cost * match / HUNDRED)
        issues = []
        if not proof:
            issues.append(("NO_PROOF", "缺少执行凭证"))
        if at > deadline:
            issues.append(("MDF_EXPIRED", "超过核销期限"))
        if amount > cap:
            issues.append(("MATCH_EXCEEDED", "超出共同出资上限"))
        if amount > balance:
            issues.append(("OVER_BUDGET", "超出当时基金余额"))
        for code, message in issues:
            alert("CRITICAL", code, cid, message)
        if not issues:
            balance -= amount
        claims.append(dict(id=cid, submitted_at=at, cost=cost, amount=amount, proof=proof,
                           cap=cap, accepted=not issues, balance=balance))
    expired = balance if now > deadline else money(ZERO)
    return dict(accrued=accrued, used=accrued-balance, forfeited=expired,
                available=balance-expired, claims=claims)


def registry(data, now, alert):
    seen, groups, records, collisions = set(), {}, [], []
    for row in rows(data, "registrations"):
        fields(row, "id partner customer products submitted_at verified expires_at", "extended_until")
        rid = ident(row["id"], seen)
        pid, customer = ident(row["partner"]), ident(row["customer"])
        products = set()
        for product in rows(row, "products"):
            ident(product, products)
        if not products:
            raise ValueError("产品范围不能为空")
        start, end = stamp(row["submitted_at"]), stamp(row["expires_at"])
        if start > now or end <= start:
            raise ValueError("报备提交或到期时序错误")
        if "extended_until" in row:
            extension = stamp(row["extended_until"])
            if extension <= end:
                raise ValueError("延期必须晚于原到期时间")
            end = extension
            if now > end:
                alert("WARNING", "EXTENSION_EXPIRED", rid, "延期已失效")
        verified = flag(row, "verified")
        active = now <= end
        records.append(dict(id=rid, partner=pid, customer=customer, products=sorted(products),
                            submitted_at=start, verified=verified, effective_until=end, active=active))
        if active:
            if not verified:
                alert("WARNING", "UNVERIFIED", rid, "提交时间未核验，不参与优先权排序")
            for product in sorted(products):
                groups.setdefault((customer, product), []).append(records[-1])
    for (customer, product), group in sorted(groups.items()):
        if len(group) < 2:
            continue
        candidates = sorted((r["submitted_at"], r["id"]) for r in group if r["verified"])
        winner = None
        if candidates and (len(candidates) == 1 or candidates[0][0] < candidates[1][0]):
            winner = candidates[0][1]
        ids = sorted(r["id"] for r in group)
        collisions.append(dict(customer=customer, product=product, ids=ids, winner=winner))
        alert("CRITICAL", "COLLISION", f"{customer}/{product}", "有效报备重叠，优先单为" + (winner or "待复核"))
    return records, collisions


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "period as_of tiers mdf_pct match_pct deadline partners registrations")
    period = data["period"]
    if not isinstance(period, str) or not re.fullmatch(r"[1-9][0-9]{3}(?:-Q[1-4])?", period):
        raise ValueError("周期须为年份或年份-Q季度")
    now, deadline = stamp(data["as_of"]), stamp(data["deadline"])
    start = period[:4] + "-" + ({"1":"01","2":"04","3":"07","4":"10"}[period[-1]] if "-" in period else "01")
    if min(now, deadline)[:7] < start:
        raise ValueError("审计时点或截止时间早于周期")
    tiers = read_tiers(data)
    pct, match = number(data, "mdf_pct", "pct"), number(data, "match_pct", "pct")
    alerts, partners = [], []
    pids, cids = set(), set()

    def alert(level, code, ref, message):
        alerts.append(dict(level=level, code=code, ref=ref, message=message))

    for row in rows(data, "partners"):
        fields(row, "id bookings returns certified method claimed claims")
        pid = ident(row["id"], pids)
        bookings, returns = number(row, "bookings"), number(row, "returns")
        net = bookings - returns
        method = row["method"]
        if net < ZERO or method not in ("retroactive", "marginal"):
            raise ValueError("退货不得超过订货，返利方式须为 retroactive 或 marginal")
        cert = number(row, "certified", "count")
        result = rebates(net, cert, tiers, pid, alert)
        claimed = number(row, "claimed")
        variance = claimed - result[method]
        if abs(variance) > CENT:
            alert("CRITICAL", "REBATE_VARIANCE", pid, "申报与核算差额绝对值超过0.01元")
        mdf = fund(row, money(net*pct/HUNDRED), match, deadline, now, cids, alert)
        if any(c["submitted_at"][:7] < start for c in mdf["claims"]):
            raise ValueError("核销早于周期")
        partners.append(dict(id=pid, bookings=bookings, returns=returns, eligible_rev=net,
                             certified=cert, method=method, claimed=claimed, computed=result[method],
                             variance=variance, mdf=mdf, **result))
    records, collisions = registry(data, now, alert)
    if not partners and not records:
        raise ValueError("至少需要一个伙伴或一条报备")
    return dict(policy=POLICY, disclaimer=NOTICE, period=period, as_of=now, tiers=tiers,
                mdf_pct=pct, match_pct=match, deadline=deadline, partners=partners,
                registrations=records, collisions=collisions, alerts=alerts)


def demo():
    return dict(
        period="2025-Q1", as_of="2025-04-05T00:00:00Z", deadline="2025-03-31T23:59:59Z",
        tiers=dict(Silver=dict(floor=0, rate_pct=1, min_cert=1),
                   Gold=dict(floor=100000, rate_pct=2, min_cert=2),
                   Platinum=dict(floor=300000, rate_pct=4, min_cert=4)),
        mdf_pct=2, match_pct=50,
        partners=[
            dict(id="P1", bookings=160000, returns=10000, certified=2, method="marginal",
                 claimed=2000, claims=[
                     dict(id="M1", submitted_at="2025-03-10T00:00:00Z", cost=4000, amount=2000, proof=True),
                     dict(id="M2", submitted_at="2025-04-01T00:00:00Z", cost=3000, amount=1800, proof=False)]),
            dict(id="P2", bookings=320000, returns=0, certified=3, method="retroactive",
                 claimed=12800, claims=[])],
        registrations=[
            dict(id="R1", partner="P1", customer="C1", products=["A", "B"], verified=True,
                 submitted_at="2025-03-01T00:00:00Z", expires_at="2025-05-01T00:00:00Z"),
            dict(id="R2", partner="P2", customer="C1", products=["B"], verified=True,
                 submitted_at="2025-03-02T00:00:00Z", expires_at="2025-05-01T00:00:00Z")])


def markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"周期 {r['period']}，审计时点 {r['as_of']}，金额单位为元。",
             f"全部门槛及上限均为{POLICY}。MDF 计提 {r['mdf_pct']}%，"
             f"出资上限 {r['match_pct']}%，截止 {r['deadline']}。",
             "", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} · {a['ref']} · {a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 阶梯返利", ""]
    for t in r["tiers"]:
        lines.append(f"- {t['name']} 起点 {t['floor']}，费率 {t['rate_pct']}%，至少 {t['min_cert']} 人")
    lines += ["", "|伙伴|净额|人数|档位|追溯|分段|方式|申报|核算|差额|", "|---"*10+"|"]
    for p in r["partners"]:
        lines.append(f"|{p['id']}|{p['eligible_rev']}|{p['certified']}|{p['tier'] or '未达标'}|"
                     f"{p['retroactive']}|{p['marginal']}|{p['method']}|{p['claimed']}|{p['computed']}|{p['variance']}|")
    lines += ["", "## MDF 核销", ""]
    for p in r["partners"]:
        m = p["mdf"]
        lines.append(f"- {p['id']} 计提 {m['accrued']}，已用 {m['used']}，失效 {m['forfeited']}，可用 {m['available']}")
        for c in m["claims"]:
            lines.append(f"  - {c['id']} 申请 {c['amount']}，上限 {c['cap']}，"
                         f"{'通过' if c['accepted'] else '拒绝'}，当时账余 {c['balance']}")
    lines += ["", "## 报备与撞单", ""]
    for s in r["registrations"]:
        lines.append(f"- {s['id']}（{s['partner']}）{s['customer']} / {','.join(s['products'])}，"
                     f"{s['submitted_at']} 至 {s['effective_until']}，"
                     f"{'有效' if s['active'] else '失效'}，{'已核验' if s['verified'] else '未核验'}")
    for c in r["collisions"]:
        lines.append(f"- {c['customer']}/{c['product']} 撞单 {','.join(c['ids'])}，优先单 {c['winner'] or '待复核'}")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(source):
    return json.loads(source, parse_int=raw_number, parse_float=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    choice.add_argument("--demo", action="store_true", help="脱敏演示")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, default=str, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
