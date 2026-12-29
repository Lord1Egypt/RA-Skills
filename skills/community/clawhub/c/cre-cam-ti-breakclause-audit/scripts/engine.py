#!/usr/bin/env python3
"""租户年度 CAM、租赁激励及退出方案复核。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "商业地产/仓储租赁公共区域维护费（CAM）年度核对、装修补贴（TI）摊销与解约罚金审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本辅助工具仅按输入情景测算，非最终审计结论或法律意见，须复核合同和原始凭证。"
ZERO = D("0.00")
CENT = D("0.01")


def rounded(value, unit=CENT):
    result = value.quantize(unit, rounding=ROUND_HALF_UP)
    return result if result else result.copy_abs()


def number(value, key, places=2, limit=D("999999999999999"), positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 应为十进制数")
    raw = str(value)
    if len(raw) > 32 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw):
        raise ValueError(f"{key} 数字格式错误")
    n = D(raw)
    if n < 0 or n > limit or n.as_tuple().exponent < -places or (positive and not n):
        raise ValueError(f"{key} 超出范围或精度")
    return rounded(n.copy_abs()) if places == 2 else n.copy_abs()


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象须且仅须包含 {names}")


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期应为 YYYY-MM-DD")
    return date.fromisoformat(value)


def ledger(entries, names, start, end, seen):
    if not isinstance(entries, list):
        raise ValueError("明细须为数组")
    previous = start
    for row in entries:
        fields(row, "id date " + names)
        key = row["id"]
        if (not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", key)
                or key in seen):
            raise ValueError("明细 ID 非法或重复")
        seen.add(key)
        when = day(row["date"])
        if not previous <= when <= end:
            raise ValueError("明细日期越界或倒序")
        previous = when
        yield row, when


def reconcile(c, alerts):
    fields(c, "tenant_area building_rentable_area occupancy target controllable fixed variable "
              "cap_base cap_rate years cap_mode stop billed_stop excluded_capex billed")
    tenant = number(c["tenant_area"], "tenant_area", 6, positive=True)
    area = number(c["building_rentable_area"], "building_rentable_area", 6, positive=True)
    if tenant > area:
        raise ValueError("承租面积超过可租面积")
    occ = number(c["occupancy"], "occupancy", 6, D(1), True)
    target = number(c["target"], "target", 6, D(1), True)
    rate = number(c["cap_rate"], "cap_rate", 6, D(1))
    years = number(c["years"], "years", 0, D(100))
    mode = c["cap_mode"]
    if mode not in ("compounded", "cumulative"):
        raise ValueError("cap_mode 无效")
    factor = (1 + rate) ** years if mode == "compounded" else 1 + rate * years
    ceiling = number(c["cap_base"], "cap_base") * factor
    control = number(c["controllable"], "controllable")
    allowed = min(control, ceiling)
    fixed = number(c["fixed"], "fixed")
    variable = number(c["variable"], "variable")
    stop = number(c["stop"], "stop")
    declared = number(c["billed_stop"], "billed_stop")
    excluded = number(c["excluded_capex"], "excluded_capex")
    billed = number(c["billed"], "billed")
    # Keep occupancy and area denominators until the final division.
    scaled_variable = variable * max(occ, target)
    pool = max(ZERO, (allowed + fixed - stop) * occ + scaled_variable)
    due = rounded(pool * tenant / (occ * area))
    delta = billed - due
    if control > ceiling:
        alerts.append(("WARNING", "CAP_APPLIED", "可控费用超限，已按上限重算"))
    if declared < stop:
        alerts.append(("CRITICAL", "STOP_SHORT", "账单基年扣除额不足"))
    if declared > stop:
        alerts.append(("WARNING", "STOP_HIGH", "账单基年扣除额偏高"))
    if excluded:
        alerts.append(("CRITICAL", "EXCLUDED_CAPEX", "账单转嫁了约定排除的资本支出"))
    if delta > CENT:
        alerts.append(("CRITICAL", "OVERCHARGE", "年度账单超收超过一分"))
    return dict(tenant_area=tenant, building_rentable_area=area,
                share=rounded(tenant / area, D("0.000000000000000000000001")),
                gross_variable=rounded(scaled_variable / occ), cap_mode=mode,
                ceiling=rounded(ceiling), allowed=rounded(allowed), stop=stop,
                billed_stop=declared, excluded_capex=excluded, due=due, billed=billed, delta=delta)


def incentives(data, start, cut, end, alerts, seen):
    fields(data, "cap draws commission free_rent")
    cap = number(data["cap"], "cap")
    remaining = D((end - cut).days)

    def residual(amount, when):
        return rounded(amount * remaining / D((end - when).days))

    total = balance = ZERO
    details = []
    for row, when in ledger(data["draws"], "amount", start, cut, seen):
        amount = number(row["amount"], "amount", positive=True)
        if when == end:
            raise ValueError("提款日须早于到期日")
        left = residual(amount, when)
        details.append(dict(id=row["id"], date=row["date"], amount=amount, balance=left))
        total += amount
        balance += left
    if total > cap:
        alerts.append(("CRITICAL", "TI_OVER_CAP", "装修补贴提款超过额度，按实提金额试算"))
    commission = residual(number(data["commission"], "commission"), start)
    free = residual(number(data["free_rent"], "free_rent"), start)
    return dict(cap=cap, drawn=total, unused=max(ZERO, cap-total), excess=max(ZERO, total-cap),
                draws=details, ti_balance=balance, commission_balance=commission,
                free_rent_balance=free, clawback=balance + commission + free)


def compare(data, cut, end, clawback, seen):
    fields(data, "fee annual_rate flows")
    fee = number(data["fee"], "fee")
    rate = number(data["annual_rate"], "annual_rate", 6, D(1))
    if not data["flows"] and cut < end:
        raise ValueError("提前退出须提供转租现金流")
    # Keep both numerators over the same denominator, base ** year.
    # The ledger is chronological, so we only ever multiply to advance it.
    base = (1 + rate).normalize()
    year = 0
    weights = {0: D(1)}
    rent = recovery = ZERO
    for row, when in ledger(data["flows"], "rent receipt cost", cut, end, seen):
        days = (when - cut).days
        next_year = (days + 364) // 365
        if next_year > year:
            growth = base ** (next_year - year)
            rent *= growth
            recovery *= growth
            year = next_year
        # Carry the flow to the next 365-day boundary. Only fractional
        # powers need approximation, with one shared weight per offset.
        offset = year * 365 - days
        if offset not in weights:
            with localcontext() as ctx:
                ctx.prec = 60
                weights[offset] = base ** (D(offset) / D(365))
        weight = weights[offset]
        rent += number(row["rent"], "rent") * weight
        net = number(row["receipt"], "receipt") - number(row["cost"], "cost")
        recovery += net * weight
    discount = base ** year
    penalty = fee + clawback
    cost = rounded((rent - recovery) / discount)
    choice = "BREAK" if penalty < cost else "SUBLEASE" if penalty > cost else "TIE"
    return dict(fee=fee, penalty=penalty, rent_pv=rounded(rent / discount),
                net_recovery_pv=rounded(recovery / discount),
                sublease_cost=cost, choice=choice, savings=abs(cost - penalty))


def calculate(data):
    with localcontext() as ctx:
        # Up to 100 powers of a six-place rate, plus amounts and area products.
        ctx.prec = 720
        ctx.rounding = ROUND_HALF_UP
        fields(data, "start break_date end cam ti exit")
        start, cut, end = (day(data[k]) for k in ("start", "break_date", "end"))
        if not start <= cut <= end or start == end:
            raise ValueError("租期或解约日无效")
        alerts, seen = [], set()
        cam = reconcile(data["cam"], alerts)
        ti = incentives(data["ti"], start, cut, end, alerts, seen)
        with localcontext() as cash:
            # 60 digits for a fractional weight, 40 for amounts and row
            # totals, and at most seven more per exact annual multiplier.
            cash.prec = 100 + 7 * (((end - cut).days + 364) // 365)
            comparison = compare(data["exit"], cut, end, ti["clawback"], seen)
        return dict(policy=POLICY, disclaimer=NOTICE, break_date=data["break_date"],
                    cam=cam, ti=ti, exit=comparison,
                    alerts=[dict(level=a, code=b, message=c) for a, b, c in alerts])


def demo():
    return dict(start="2024-01-01", break_date="2026-01-01", end="2028-01-01",
                cam=dict(tenant_area=800, building_rentable_area=16000, occupancy="0.80",
                         target="0.95", controllable=560000, fixed=240000, variable=320000,
                         cap_base=500000, cap_rate="0.05", years=2, cap_mode="compounded",
                         stop=900000, billed_stop=900000, excluded_capex=500, billed=15000),
                ti=dict(cap=120000, draws=[dict(id="D1", date="2024-01-01", amount=80000),
                                          dict(id="D2", date="2025-01-01", amount=30000)],
                        commission=24000, free_rent=35000),
                exit=dict(fee=30000, annual_rate="0.06", flows=[
                    dict(id="A", date="2027-01-01", rent=420000, receipt=330000, cost=15000),
                    dict(id="B", date="2028-01-01", rent=420000, receipt=390000, cost=5000)]))


def display(value):
    if isinstance(value, D):
        return format(value, "f")
    if isinstance(value, dict):
        return {k: display(v) for k, v in value.items()}
    if isinstance(value, list):
        return [display(v) for v in value]
    return value


def markdown(report):
    c, t, e = report["cam"], report["ti"], report["exit"]
    choices = {"BREAK": "解约", "SUBLEASE": "转租", "TIE": "成本相同"}
    lines = [f"# {TITLE}", "", f"解约日 {report['break_date']}，金额单位为元。"
             f"全部政策参数均为{POLICY}。{NOTICE}", "", "## 核对提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 年度 CAM", "",
              f"分摊比例 {c['share'].rstrip('0').rstrip('.')}，折算变动费用 {c['gross_variable']}。"
              f"可控费用上限（{c['cap_mode']}）{c['ceiling']}，计入 {c['allowed']}。",
              "", f"基年应扣 {c['stop']}，实扣 {c['billed_stop']}，转嫁资本支出 {c['excluded_capex']}。",
              "", f"租户应付 **{c['due']}**，账单 {c['billed']}，差额 {c['delta']}。",
              "", "## 装修补贴及激励", "",
              f"额度 {t['cap']}，已提 {t['drawn']}，可用 {t['unused']}，超提 {t['excess']}。",
              "", "|提款编号|日期|提款额|未摊销|", "|---|---|---:|---:|"]
    lines.extend(f"|{r['id'].replace('_', '&#95;')}|{r['date']}|{r['amount']}|{r['balance']}|"
                 for r in t["draws"])
    lines += ["", f"未摊销装修补贴 {t['ti_balance']}，佣金 {t['commission_balance']}，"
              f"免租 {t['free_rent_balance']}，合计追回 {t['clawback']}。",
              "", "## 退出方案（解约日现值）", "",
              f"固定罚金 {e['fee']}，含追回款的解约总成本 **{e['penalty']}**。",
              "", f"原租约付款现值 {e['rent_pv']}，转租净回收现值 {e['net_recovery_pv']}，"
              f"转租净成本 **{e['sublease_cost']}**。",
              "", f"按成本比较为 **{choices[e['choice']]}**，差额 {e['savings']}。"]
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def literal(raw):
    if len(raw) > 32 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw):
        raise ValueError("仅接受有限普通十进制数")
    return D(raw)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            (sys.stdin.buffer.read().decode("utf-8-sig") if str(args.input) == "-"
             else args.input.read_text(encoding="utf-8-sig")), object_pairs_hook=unique,
            parse_int=literal, parse_float=literal, parse_constant=literal)
        report = display(calculate(data))
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
