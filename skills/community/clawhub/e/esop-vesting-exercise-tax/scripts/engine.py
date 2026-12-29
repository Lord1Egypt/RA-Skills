#!/usr/bin/env python3
"""员工股权归属、行权与退出情景测算。"""
import argparse
import calendar
import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, localcontext, ROUND_HALF_UP
from pathlib import Path

TITLE = "员工期权/RSU 归属计划（4年/1年悬崖）、行权税负（股权激励单独计税 / AMT）与早行权核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = ("仅供个人与人力资源辅助测算，非正式税务建议或最终审计结论。各笔独立模拟，"
          "不合并年度收入。83(b) 假设有效，ISO 仅按增量参数估算，未核验资格、申报期限或抵免。")
ZERO = D(0)
ONE = D(1)
DEFAULT = [[36000, 3], [144000, 10], [300000, 20], [420000, 25],
           [660000, 30], [960000, 35], [None, 45]]


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def array(value, key, low=1, high=100):
    if not isinstance(value, list) or not low <= len(value) <= high:
        raise ValueError(f"{key} 需要 {low} 至 {high} 项")
    return value


def number(value, key, high=10**12, places=6, low=0):
    if isinstance(value, bool) or not isinstance(value, (int, D, str)):
        raise ValueError(f"{key} 需要数值")
    token = str(value)
    if len(token) > 32 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError(f"{key} 需要普通十进制数")
    n = D(token)
    if not D(low) <= n <= D(high) or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 超出范围或精度")
    return n or ZERO


def money(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP) or D("0.00")


def fixed(n):
    return format(n, "f")


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def bands(rows):
    table = []
    previous = rate = ZERO
    for i, pair in enumerate(array(rows, "prc_brackets", 2, 20)):
        cap, pct = array(pair, "税档", 2, 2)
        pct = number(pct, "税率", 45, 6, 3)
        if pct <= rate or (i == 0 and pct != 3):
            raise ValueError("税率需从 3 递增")
        if i == len(rows) - 1:
            if cap is not None or pct != 45:
                raise ValueError("末档须为 [null,45]")
        else:
            cap = money(number(cap, "税档上限", places=2))
            if cap <= previous:
                raise ValueError("税档上限须严格递增")
            previous = cap
        table.append([cap, pct])
        rate = pct
    return table


def progressive(base, table):
    tax = floor = ZERO
    for cap, pct in table:
        end = base if cap is None else min(base, cap)
        tax += (end - floor) * pct / 100
        if end == base:
            break
        floor = end
    return money(tax)


def anniversary(start, month):
    year, index = divmod(start.month - 1 + month, 12)
    year += start.year
    if year > 9999:
        raise ValueError("归属日期越界")
    return date(year, index + 1, min(start.day, calendar.monthrange(year, index + 1)[1]))


def vesting(g, start, term, total):
    weights = [number(x, "weights_pct", 100) for x in
               array(g.get("weights_pct", [25]*4), "weights_pct", 1, 10)]
    if sum(weights, ZERO) != 100:
        raise ValueError("年度比例之和须为 100")
    duration = len(weights) * 12
    cliff = number(g.get("cliff_months", 12), "cliff_months", duration, 0)
    pauses = set()
    last = 0
    for pair in array(g.get("pauses", []), "pauses", 0):
        a, b = [int(number(x, "暂停月", 240, 0, 1)) for x in array(pair, "暂停区间", 2, 2)]
        if not last < a <= b or a > duration + len(pauses):
            raise ValueError("暂停区间重叠、逆序或已完成归属")
        pauses.update(range(a, b + 1))
        last = b

    trigger = None
    if "ma" in g:
        ma = g["ma"]
        fields(ma, "mode date")
        deal = day(ma["date"])
        if deal < start or ma["mode"] not in ("single", "double"):
            raise ValueError("并购日期或模式无效")
        if term is None or deal <= term:
            trigger = deal if ma["mode"] == "single" else term

    rows = []
    service = 0
    end = anniversary(start, duration + len(pauses))
    if trigger and trigger >= end:
        trigger = None

    def snapshot(at):
        # Only completed calendar anniversaries count. Recalculate the cutoff
        # independently so a mid-month trigger cannot be lost at termination.
        cutoff = min(at, term) if term else at
        if trigger and cutoff >= trigger:
            vested = total
        else:
            elapsed = (cutoff.year - start.year)*12 + cutoff.month - start.month
            if anniversary(start, elapsed) > cutoff:
                elapsed -= 1
            count = min(duration, elapsed - sum(m <= elapsed for m in pauses))
            year, part = divmod(count, 12)
            units = sum(weights[:year], ZERO)*12
            if part:
                units += weights[year]*part
            vested = ZERO if count < cliff else (total*units/1200).quantize(ONE, rounding=ROUND_HALF_UP)
        remaining = total - vested
        lost = remaining if term and at >= term else ZERO
        return dict(vested=int(vested), unvested=int(remaining-lost), forfeited=int(lost))

    for m in range(1, duration + len(pauses) + 1):
        at = anniversary(start, m)
        if m not in pauses and (term is None or at <= term):
            service += 1
        rows.append(dict(month=m, date=at.isoformat(), service_months=service, **snapshot(at)))
    return rows, snapshot, trigger


def taxation(regime, base, policy, sale=False):
    positive = max(ZERO, base)
    preference = ZERO
    if regime == "PRC":
        due = progressive(positive, policy["prc_brackets"])
    elif regime in ("NSO", "ORDINARY") or sale:
        due = money(positive * policy["ordinary_pct"]/100)
    else:
        preference = positive
        due = money(max(ZERO, preference-policy["amt_buffer"])*policy["amt_pct"]/100)
    return money(preference), due


def grant_report(g, today, exit_day, multiples, policy, alerts):
    fields(g, "id type regime grant_date shares quantity fmv",
           "strike weights_pct cliff_months pauses ma termination ptew_days early")
    key, kind, regime = g["id"], g["type"], g["regime"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", key):
        raise ValueError("id 格式无效")
    option = kind == "OPTION"
    regimes = ("PRC", "NSO", "ISO") if option else ("PRC", "ORDINARY")
    if kind not in ("OPTION", "RSU") or regime not in regimes:
        raise ValueError("type 或 regime 无效")
    if not option and {"strike", "early", "ptew_days"} & g.keys():
        raise ValueError("RSU 不适用 ISO、行权价、早行权或窗口")
    start = day(g["grant_date"])
    term = day(g["termination"]) if "termination" in g else None
    if start > today or (term and term < start):
        raise ValueError("授予日不得晚于估值日或离职日")
    if "ptew_days" in g and term is None:
        raise ValueError("窗口需要离职日")
    early = g.get("early", False)
    if type(early) is not bool:
        raise ValueError("early 须为布尔值")
    total = number(g["shares"], "shares", places=0, low=1)
    qty = number(g["quantity"], "quantity", total, 0, 1)
    strike = number(g.get("strike"), "strike", places=2, low="0.01") if option else ZERO
    fmv = number(g["fmv"], "fmv", places=2)
    rows, snapshot, trigger = vesting(g, start, term, total)
    current, future = snapshot(today), snapshot(exit_day)
    deadline = None

    def warn(level, code, message):
        alerts.append(dict(id=key, level=level, code=code, message=message))

    if option:
        if fmv <= strike:
            warn("WARN" if fmv == strike else "CRITICAL", "UNDERWATER", "现价等于或低于行权价")
        if term:
            window = number(g.get("ptew_days", 90), "ptew_days", 3650, 0)
            deadline = term + timedelta(days=int(window))
            if current["vested"] and today > deadline:
                warn("CRITICAL", "PTEW_EXPIRED", "离职行权窗口已过，未行权部分失效")
            elif current["vested"] and term <= today:
                warn("WARN", "PTEW_OPEN", "已离职，请核对最后行权日")
    available = D(current["vested"] + (current["unvested"] if early else 0))
    if deadline and today > deadline:
        available = ZERO
    now_ok = qty <= available
    wait_ok = qty <= future["vested"] and (deadline is None or exit_day <= deadline)
    if not now_ok:
        warn("CRITICAL", "UNAVAILABLE", "当前可用数量不足，暂停今日方案")
    if qty > future["vested"]:
        warn("WARN", "EXIT_UNVESTED", "退出时可出售股数不足，暂停比较")
    elif deadline and today <= deadline < exit_day:
        warn("WARN", "EXIT_AFTER_PTEW", "退出日已过行权截止日")
    cash = strike*qty
    spread = (fmv-strike)*qty
    preference, tax = taxation(regime, spread, policy)
    event = dict(cash=money(cash), spread=money(spread), amt_preference=preference,
                 tax=tax, funding=money(cash+tax)) if now_ok else None
    scenarios = []
    for multiple in multiples:
        price = money(fmv*multiple)
        gain = (price-strike)*qty
        net = wait = sale_tax = wait_tax = None
        if now_ok and qty <= future["vested"]:
            sale_tax = money(max(ZERO, (price-max(fmv, strike))*qty)*policy["gain_pct"]/100)
            net = money(gain-tax-sale_tax)
        if option and wait_ok:
            wait_tax = taxation(regime, gain, policy, sale=True)[1]
            wait = money(gain-wait_tax)
            if gain <= ZERO:
                wait = money(ZERO)
        scenarios.append(dict(multiple=multiple, price=price, sale_tax=sale_tax, net_today=net,
                              tax_at_exit=wait_tax, net_wait=wait,
                              advantage=money(net-wait) if None not in (net, wait) else None))
    return dict(id=key, type=kind, regime=regime, shares=int(total), quantity=int(qty),
                strike=money(strike), fmv=money(fmv), early=early, current=current,
                exit_balance=future, available=int(available), event=event, schedule=rows,
                acceleration_date=trigger.isoformat() if trigger else None,
                deadline=deadline.isoformat() if deadline else None, scenarios=scenarios)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        fields(data, "as_of exit_date multiples grants", "prc_brackets ordinary_pct amt_pct amt_buffer gain_pct")
        today, exit_day = day(data["as_of"]), day(data["exit_date"])
        if exit_day < today:
            raise ValueError("退出日早于估值日")
        multiples = [number(x, "倍数", 1000) for x in array(data["multiples"], "multiples")]
        if len(set(multiples)) != len(multiples):
            raise ValueError("倍数重复")
        policy = dict(prc_brackets=bands(data.get("prc_brackets", DEFAULT)),
                      amt_buffer=money(number(data.get("amt_buffer", 0), "amt_buffer", places=2)))
        for key, default in (("ordinary_pct", 30), ("amt_pct", 26), ("gain_pct", 20)):
            policy[key] = number(data.get(key, default), key, 100)
        grants, alerts, seen = [], [], set()
        for g in array(data["grants"], "grants"):
            report = grant_report(g, today, exit_day, multiples, policy, alerts)
            if report["id"] in seen:
                raise ValueError("id 重复")
            seen.add(report["id"])
            grants.append(report)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, parameters=policy,
                    as_of=data["as_of"], exit_date=data["exit_date"], grants=grants, alerts=alerts)


def demo():
    return dict(as_of="2026-02-01", exit_date="2029-01-01", multiples=["0.5", 1, 3],
                grants=[
                    dict(id="A", type="OPTION", regime="ISO", grant_date="2025-01-01",
                         shares=4800, quantity=2400, strike=2, fmv=5, early=True,
                         weights_pct=[10, 20, 30, 40], pauses=[[3, 4]],
                         ma=dict(mode="single", date="2028-01-01")),
                    dict(id="B", type="OPTION", regime="NSO", grant_date="2024-01-01",
                         shares=4800, quantity=500, strike=6, fmv=6, termination="2025-10-01"),
                    dict(id="C", type="RSU", regime="PRC", grant_date="2024-01-01",
                         shares=4800, quantity=2000, fmv=20)])


def markdown(r):
    p = r["parameters"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"估值日 {r['as_of']}，退出日 {r['exit_date']}。",
             f"全部参数与规则均为{POLICY}。普通税率 {fixed(p['ordinary_pct'])}%，"
             f"AMT 情景税率 {fixed(p['amt_pct'])}%，缓冲额 {fixed(p['amt_buffer'])}，"
             f"资本利得税率假设 {fixed(p['gain_pct'])}%。",
             "单独计税各档上限与边际税率 " + "、".join(
                 f"{fixed(cap) if cap else '无上限'} / {fixed(rate)}%" for cap, rate in p["prc_brackets"]),
             "", "## 预警", ""]
    lines.extend([f"- **{a['level']}** {a['id']} {a['code']} {a['message']}" for a in r["alerts"]] or ["无预警。"])
    for g in r["grants"]:
        c = g["current"]
        lines += ["", f"## {g['id']} · {g['type']} · {g['regime']}", "",
                  f"授予 {g['shares']} 股，测算 {g['quantity']} 股，现价 {g['fmv']}，行权价 {g['strike']}。",
                  f"已归属 {c['vested']}，未归属 {c['unvested']}，离职取消 {c['forfeited']}，"
                  f"当前可用 {g['available']}，退出已归属 {g['exit_balance']['vested']}。",
                  f"加速日 {g['acceleration_date'] or '无'}，行权截止日 {g['deadline'] or '无'}，"
                  f"允许早行权 {'是' if g['early'] else '否'}。"]
        e = g["event"]
        if e:
            lines.append(f"今日行权款 {e['cash']}，价差或结算价值 {e['spread']}，"
                         f"AMT 调整额 {e['amt_preference']}，估税 {e['tax']}，需备款 {e['funding']}。")
        else:
            lines.append("今日方案不可用。")
        lines += ["", "### 退出情景（— 表示不适用或不可执行）", "",
                  "|倍数|退出价|今日方案卖出税|今日方案净收益|等待行权税|等待净收益|今日优势|",
                  "|---:|---:|---:|---:|---:|---:|---:|"]
        for s in g["scenarios"]:
            lines.append("|" + "|".join("—" if v is None else fixed(v) for v in s.values()) + "|")
        lines += ["", "### 月度归属", "", "|月|日期|服务月|已归属|未归属|取消|",
                  "|---:|---|---:|---:|---:|---:|"]
        lines.extend("|" + "|".join(map(str, row.values())) + "|" for row in g["schedule"])
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def reject(token):
    raise ValueError("非法数值")


def decimal_token(token):
    if "e" in token.lower() or len(token) > 32:
        reject(token)
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数错误，请使用 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_token,
            parse_int=decimal_token, parse_constant=reject, object_pairs_hook=unique)
        result = calculate(data)
        print(markdown(result) if args.format == "md" else
              json.dumps(result, default=fixed, ensure_ascii=False, allow_nan=False, indent=2))
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in result["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
