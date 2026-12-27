#!/usr/bin/env python3
"""合同履约、付款与保证金对账。"""
import argparse
import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "政企合同延迟违约金、分期付款里程碑与履约保证金无息退还对账核算器"
NOTICE = "仅供辅助筛查，不构成最终审计或法律意见。解除权须结合合同及证据复核。"
ZERO, HUNDRED = D("0"), D("100")
RATES = dict(delay_daily_pct="0.05", fault_pct="15", ip_pct="10", cap_pct="20",
             lpr_daily_pct="0.01", bond_pct="10")
DAYS = dict(delivery_limit=30, payment_limit=30, submit_workdays=15, refund_days=10)


def fields(obj, required, optional=()):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional):
        raise ValueError(f"字段缺失或多余，必填 {required or '无'}，可选 {' '.join(optional) or '无'}")


def number(value, key, limit=HUNDRED, places=8):
    literal = format(value, "f") if type(value) is D else str(value)
    if type(value) not in (str, int, D) or not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]+)?", literal):
        raise ValueError(f"{key} 须为普通十进制数")
    n = D(value)
    if not ZERO <= n <= limit or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 范围 0 至 {limit}，最多 {places} 位小数")
    return n if n else ZERO


def amount(value, key):
    return number(value, key, D("1000000000000000"), 2)


def money(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def flag(row, key):
    if type(row[key]) is not bool:
        raise ValueError(f"{key} 须为布尔值")
    return row[key]


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def overdue(end, due):
    return max(ZERO, D((end - due).days))


def work_due(start, count):
    current = start
    while count:
        current += timedelta(days=1)
        if current.weekday() < 5:
            count -= D(1)
    return current


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return reconcile(data)


def reconcile(data):
    fields(data, "price signed_on as_of delivery_due delivered_on fault ip_encumbered milestones bond",
           ["policy"])
    price = money(amount(data["price"], "price"))
    signed, today = day(data["signed_on"]), day(data["as_of"])
    if not price or signed > today:
        raise ValueError("合同价须为正，签约日不得晚于核算日")

    def scheduled(value):
        result = day(value)
        if result < signed:
            raise ValueError("日期早于签约日")
        return result

    def actual(value):
        if value is None:
            return None
        result = scheduled(value)
        if result > today:
            raise ValueError("实际事件晚于核算日")
        return result

    params = data.get("policy", {})
    fields(params, "", RATES | DAYS)
    p = {k: number(params.get(k, v), k) for k, v in RATES.items()}
    for k, v in DAYS.items():
        p[k] = number(params.get(k, v), k, D("3650"), 0)

    alerts = []

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, message=message))

    due = scheduled(data["delivery_due"])
    delivered = actual(data["delivered_on"])
    days = overdue(delivered or today, due)
    delay = money(price * p["delay_daily_pct"] * days / HUNDRED)
    fault = money(price * p["fault_pct"] / HUNDRED) if flag(data, "fault") else money(ZERO)
    ip = money(price * p["ip_pct"] / HUNDRED) if flag(data, "ip_encumbered") else money(ZERO)
    gross = delay + fault + ip
    cap = money(price * p["cap_pct"] / HUNDRED)
    termination = days > p["delivery_limit"]
    if termination:
        alert("DELIVERY_TERMINATION", "交付逾期超过阈值，复核买方解除权")
    elif days:
        alert("DELIVERY_LATE", "交付逾期", "WARNING")
    if data["fault"]:
        alert("FAULT", "已标记过错赔偿事项")
    if data["ip_encumbered"]:
        alert("IP", "已标记知识产权权利负担")
    if gross > cap:
        alert("CAP_EXCEEDED", "累计违约金超过上限")
    penalty = dict(overdue_days=days, termination=termination, delay=delay, fault=fault,
                   ip=ip, gross=gross, cap=cap, capped=min(gross, cap))

    rows = data["milestones"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("milestones 须有 1 至 1000 项")
    seen = set()
    payments = []
    total = allocated = interest_total = ZERO
    for row in rows:
        fields(row, "id pct due_on paid_on invoice_required invoice_on acceptance_required acceptance_on")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch("[A-Za-z0-9_-]{1,40}", key) or key in seen:
            raise ValueError("里程碑编号无效或重复")
        seen.add(key)
        pct = number(row["pct"], "pct", HUNDRED, 2)
        if not pct:
            raise ValueError("分期比例须为正")
        total += pct
        target = money(price * total / HUNDRED)
        principal = target - allocated
        allocated = target
        due = scheduled(row["due_on"])
        paid = actual(row["paid_on"])
        ready = [due]
        missing = []
        for name in ("invoice", "acceptance"):
            event = actual(row[name + "_on"])
            if flag(row, name + "_required"):
                if event is None or (paid and event > paid):
                    missing.append(name)
                else:
                    ready.append(event)
        effective = None if missing else max(ready)
        late = overdue(paid or today, effective) if effective and principal else ZERO
        interest = money(principal * p["lpr_daily_pct"] * late / HUNDRED)
        interest_total += interest
        terminate = late > p["payment_limit"]
        if missing:
            labels = "、".join("发票" if x == "invoice" else "验收" for x in missing)
            alert("PAID_WITHOUT_PROOF" if paid else "PENDING_PROOF",
                  f"{key} 缺少付款前置凭证（{labels}），暂停计息", "CRITICAL" if paid else "WARNING")
        elif terminate:
            alert("PAYMENT_TERMINATION", f"{key} 付款逾期超过阈值，复核卖方解除权")
        elif late:
            alert("PAYMENT_LATE", f"{key} 付款逾期", "WARNING")
        payments.append(dict(id=key, pct=money(pct), principal=principal, due_on=due,
                             effective_due=effective, paid_on=paid, missing=missing,
                             overdue_days=late, interest=interest, termination=terminate))
    if total != HUNDRED:
        alert("PCT_CONFLICT", "分期比例合计与 100.00% 冲突，分期金额及利息仅供排查")

    bond = data["bond"]
    fields(bond, "submitted_on deposited warranty_end refunded_on")
    submitted = actual(bond["submitted_on"])
    deposited = money(amount(bond["deposited"], "deposited"))
    warranty = scheduled(bond["warranty_end"])
    refunded = actual(bond["refunded_on"])
    if bool(deposited) != bool(submitted) or (refunded and (not submitted or refunded < submitted)):
        raise ValueError("保证金实缴金额、提交日或退还日不一致")
    required = money(price * p["bond_pct"] / HUNDRED)
    submit_due = work_due(signed, p["submit_workdays"])
    refund_due = warranty + timedelta(days=int(p["refund_days"]))
    submit_late = overdue(submitted or today, submit_due) if required else ZERO
    refund_late = overdue(refunded or today, refund_due) if deposited else ZERO
    if submitted and required != deposited:
        alert("BOND_CONFLICT", "保证金实缴与应缴金额不符")
    if submit_late:
        alert("SUBMIT_LATE", "保证金提交逾期")
    if refund_late:
        alert("REFUND_LATE", "保证金无息退还逾期")
    if refunded and refunded < warranty:
        alert("EARLY_REFUND", "质保期满前已退还，需复核", "WARNING")
    tracker = dict(required=required, deposited=deposited, submit_due=submit_due,
                   submitted_on=submitted, submit_late_days=submit_late, warranty_end=warranty,
                   refund_due=refund_due, refunded_on=refunded, refund_late_days=refund_late,
                   outstanding=money(ZERO) if refunded else deposited, interest=money(ZERO))
    return dict(policy="拟议 / PENDING_POLICY_PARAM", disclaimer=NOTICE, parameters=p,
                price=price, signed_on=signed, as_of=today, penalty=penalty, payment_pct=money(total),
                milestones=payments, interest_total=interest_total, bond=tracker, alerts=alerts)


def build_demo_data():
    return dict(price="1200000", signed_on="2025-01-06", as_of="2026-04-15",
                delivery_due="2025-02-01", delivered_on="2025-03-05", fault=True,
                ip_encumbered=False, policy={"cap_pct": "16"},
                milestones=[
                    dict(id="M1", pct=30, due_on="2025-01-20", paid_on="2025-01-20",
                         invoice_required=True, invoice_on="2025-01-18",
                         acceptance_required=False, acceptance_on=None),
                    dict(id="M2", pct=60, due_on="2025-03-15", paid_on="2025-03-20",
                         invoice_required=True, invoice_on="2025-03-12",
                         acceptance_required=True, acceptance_on="2025-03-10"),
                    dict(id="M3", pct=10, due_on="2026-03-10", paid_on=None,
                         invoice_required=True, invoice_on="2026-03-11",
                         acceptance_required=True, acceptance_on="2026-03-10")],
                bond=dict(submitted_on="2025-01-20", deposited=120000,
                          warranty_end="2026-03-10", refunded_on=None))


def render_markdown(r):
    p, b, a = r["penalty"], r["bond"], r["parameters"]
    lines = [f"# {TITLE}", "", f"{r['policy']}。{NOTICE}", "",
             f"签约日 {r['signed_on']}，核算日 {r['as_of']}，合同价 {r['price']} 元。金额单位为元。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{x['level']}** {x['code']}　{x['message']}" for x in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 交付与违约金", "",
              f"逾期 {p['overdue_days']} 天，解除权复核阈值为超过 {a['delivery_limit']} 天。",
              f"延期（日 {a['delay_daily_pct']:f}%）{p['delay']}，过错（{a['fault_pct']:f}%）{p['fault']}，"
              f"知识产权（{a['ip_pct']:f}%）{p['ip']}。",
              f"累计 {p['gross']}，上限（{a['cap_pct']:f}%）{p['cap']}，封顶后 {p['capped']}。",
              "", "## 分期付款", "",
              f"比例合计 {r['payment_pct']}%，LPR 日利率 {a['lpr_daily_pct']:f}%，"
              f"利息合计 {r['interest_total']}，解除权复核阈值为超过 {a['payment_limit']} 天。", "",
              "|编号|比例|应付|约定日|有效到期日|实付日|逾期天数|利息|",
              "|---|---:|---:|---|---|---|---:|---:|"]
    for m in r["milestones"]:
        lines.append(f"|{m['id']}|{m['pct']}%|{m['principal']}|{m['due_on']}|"
                     f"{m['effective_due'] or '待核'}|{m['paid_on'] or '未付'}|{m['overdue_days']}|{m['interest']}|")
    lines += ["", "## 履约保证金与无息退还", "",
              f"应缴（{a['bond_pct']:f}%）{b['required']}，实缴 {b['deposited']}。"
              f"签约后 {a['submit_workdays']} 个工作日内（仅周一至周五），截止 {b['submit_due']}，"
              f"实际 {b['submitted_on'] or '未缴'}，逾期 {b['submit_late_days']} 个自然日。",
              f"质保期满 {b['warranty_end']} 后 {a['refund_days']} 天内退还，截止 {b['refund_due']}，"
              f"实际 {b['refunded_on'] or '未退'}，逾期 {b['refund_late_days']} 天，"
              f"未退本金 {b['outstanding']}，利息 {b['interest']}。"]
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def plain_number(token):
    if "e" in token.lower():
        raise ValueError("不接受科学计数法")
    return D(token)


def reject_constant(token):
    raise ValueError("不接受非有限数")


def serialize(value):
    if isinstance(value, D):
        return format(value, "f")
    return value.isoformat()


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=plain_number,
            parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, OverflowError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, default=serialize)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
