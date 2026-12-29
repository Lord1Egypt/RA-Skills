#!/usr/bin/env python3
"""商业保险逐案赔付模拟。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "商业保险理赔免赔额、不足额共保罚则（Coinsurance）、分项限额与多层保单赔付核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供风险与理赔辅助测算，不构成保险人最终赔付决定或最终审计意见。"
ZERO = D("0.00")
HUNDRED = D("100")
LAYERS = ("Primary", "Excess1", "Excess2")


def money(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(v, key, *, pct=False, positive=False):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,6})?", str(v)):
        raise ValueError(f"{key} 格式无效")
    n = D(v)
    if n < ZERO or (positive and not n) or (pct and n > HUNDRED):
        raise ValueError(f"{key} 超出范围")
    if not pct and n.as_tuple().exponent < -2:
        raise ValueError(f"{key} 最多两位小数")
    return abs(n) if pct else money(abs(n))


def records(items, maximum):
    if not isinstance(items, list) or not 1 <= len(items) <= maximum:
        raise ValueError(f"需要 1 至 {maximum} 条记录")
    return items


def identifier(key):
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", key):
        raise ValueError("标识符格式无效")
    return key


def tower_config(items):
    tower = []
    for name, item in zip(LAYERS, records(items, 3)):
        fields(item, "name limit shares")
        if item["name"] != name:
            raise ValueError("层级重复或顺序错误")
        shares = item["shares"]
        if not isinstance(shares, dict) or not 1 <= len(shares) <= 50:
            raise ValueError("每层需要 1 至 50 个承保人")
        rates = {identifier(k): number(v, "share", pct=True, positive=True)
                 for k, v in shares.items()}
        if sum(rates.values(), ZERO) != HUNDRED:
            raise ValueError("每层份额总和必须等于 100%")
        tower.append((name, number(item["limit"], "limit", positive=True), rates))
    return tower


def allocate(amount, tower):
    rows = []
    for name, limit, shares in tower:
        paid = min(limit, amount)
        amount -= paid
        # 累计份额舍入后作差，保证小额赔付也不会出现负尾差。
        cumulative = previous = ZERO
        payouts = {}
        for insurer in sorted(shares):
            cumulative += shares[insurer]
            current = money(paid * cumulative / HUNDRED)
            payouts[insurer] = current - previous
            previous = current
        rows.append(dict(name=name, paid=paid, payouts=payouts))
    if amount:
        raise ArithmeticError("层级容量不足")
    return rows


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "tiv coinsurance_pct severe_gap_pct deductible aggregate_limit perils layers claims")
    tiv = number(data["tiv"], "tiv", positive=True)
    rate = number(data["coinsurance_pct"], "coinsurance_pct", pct=True)
    severe = number(data["severe_gap_pct"], "severe_gap_pct", pct=True, positive=True)
    required = tiv * rate / HUNDRED
    tower = tower_config(data["layers"])
    carried = sum((layer[1] for layer in tower), ZERO)
    gap = max(ZERO, required - carried)
    alerts = []
    if gap:
        level = "CRITICAL" if gap * HUNDRED >= severe * required else "WARN"
        alerts.append(dict(level=level, code="UNDERINSURANCE", claim_id=None))

    ded = data["deductible"]
    fields(ded, "mode amount")
    if ded["mode"] not in ("annual", "occurrence"):
        raise ValueError("免赔模式无效")
    fixed = number(ded["amount"], "amount")
    balance = fixed if ded["mode"] == "annual" else None
    aggregate = number(data["aggregate_limit"], "aggregate_limit", positive=True)
    if not isinstance(data["perils"], dict) or not data["perils"]:
        raise ValueError("需要险因配置")
    rules = {}
    for key, rule in data["perils"].items():
        fields(rule, "", "sublimit tiv_pct wait_hours")
        # 各层已逐项校验，合计可比单项输入多一位整数。
        cap = number(rule["sublimit"], "sublimit") if "sublimit" in rule else carried
        if cap > carried:
            raise ValueError("分项限额超过总保额")
        cat = number(rule.get("tiv_pct", 0), "tiv_pct", pct=True)
        wait = number(rule.get("wait_hours", 0), "wait_hours")
        rules[identifier(key)] = cap, money(tiv * cat / HUNDRED), wait

    seen = set()
    last = None
    rows = []
    totals = {}
    gross = ZERO
    for claim in records(data["claims"], 1000):
        fields(claim, "id date peril loss", "hours")
        cid = identifier(claim["id"])
        peril = identifier(claim["peril"])
        if cid in seen or peril not in rules:
            raise ValueError("案件重复或险因未配置")
        seen.add(cid)
        stamp = claim["date"]
        if not isinstance(stamp, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", stamp):
            raise ValueError("日期格式无效")
        day = date.fromisoformat(stamp)
        if last and (day < last or day.year != last.year):
            raise ValueError("案件须按同一自然年日期升序排列")
        last = day
        loss = number(claim["loss"], "loss")
        cap, catastrophe, wait = rules[peril]
        eligible = loss
        if wait:
            hours = number(claim.get("hours"), "hours", positive=True)
            eligible = money(loss * max(ZERO, hours - wait) / hours)
        elif "hours" in claim:
            raise ValueError("无等待期时不得指定 hours")

        adjusted = money(eligible * carried / required) if gap else eligible
        base = fixed if balance is None else balance
        deduction = min(adjusted, max(base, catastrophe))
        if balance is not None:
            balance -= min(balance, deduction)
        net = adjusted - deduction
        capped = min(net, cap)
        paid = min(capped, aggregate)
        aggregate -= paid
        if paid < net:
            alerts.append(dict(level="WARN", code="LIMIT_SHORTFALL", claim_id=cid))
        layers = allocate(paid, tower)
        for layer in layers:
            for insurer, part in layer["payouts"].items():
                totals[insurer] = totals.get(insurer, ZERO) + part
        gross += loss
        rows.append(dict(id=cid, date=stamp, peril=peril, loss=loss,
                         waiting_loss=loss - eligible, penalty=eligible - adjusted,
                         deductible=deduction, annual_deductible_left=balance,
                         limit_loss=net - capped, aggregate_loss=capped - paid,
                         aggregate_left=aggregate, layers=layers, paid=paid,
                         retention=loss - paid))
    payout = sum(totals.values(), ZERO)
    retention = sum((r["retention"] for r in rows), ZERO)
    if payout + retention != gross:
        raise ArithmeticError("赔款对账失败")
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, required_limit=required,
                carried_limit=carried, gap=gap, severe_gap_pct=severe,
                alerts=alerts, claims=rows, insurer_payouts=totals, total_paid=payout,
                insured_retention=retention, total_covered_loss=gross)


def build_demo_data():
    return dict(tiv=1000000, coinsurance_pct=80, severe_gap_pct=25,
                deductible=dict(mode="annual", amount=10000), aggregate_limit=650000,
                perils=dict(equipment={}, flood=dict(tiv_pct=2, sublimit=80000),
                            cyber_bi=dict(wait_hours=24)),
                layers=[dict(name="Primary", limit=200000, shares=dict(A=60, B=40)),
                        dict(name="Excess1", limit=200000, shares=dict(C=100)),
                        dict(name="Excess2", limit=200000, shares=dict(D=100))],
                claims=[dict(id="A1", date="2026-01-01", peril="equipment", loss=800000),
                        dict(id="A2", date="2026-02-01", peril="flood", loss=200000),
                        dict(id="A3", date="2026-03-01", peril="cyber_bi", loss=50000, hours=48)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"保单参数均为{POLICY}。金额单位为元。{NOTICE}", "",
             f"应保 {r['required_limit']:f}，实保 {r['carried_limit']}，缺口 {r['gap']:f}，"
             f"严重缺口阈值 {r['severe_gap_pct']:f}%。", "", "## 风险提示", ""]
    for alert in r["alerts"]:
        reason = "不足额投保" if alert["code"] == "UNDERINSURANCE" else "赔款受限"
        lines.append(f"- **{alert['level']}** {alert['claim_id'] or '保单'} {reason}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 逐案核算", "", "|案件|日期|险因|损失|等待期扣减|共保罚减|免赔|年免赔余额|分项或层限截留|年限截留|年限余额|赔款|自留|",
              "|" + "---|" * 13]
    for row in r["claims"]:
        keys = "id date peril loss waiting_loss penalty deductible annual_deductible_left limit_loss aggregate_loss aggregate_left paid retention"
        lines.append("|" + "|".join(str(row[k]) if row[k] is not None else "—" for k in keys.split()) + "|")
    lines += ["", "## 分层赔付", ""]
    for row in r["claims"]:
        for layer in row["layers"]:
            detail = "，".join(f"{k} {v}" for k, v in layer["payouts"].items())
            lines.append(f"- {row['id']} {layer['name']} 合计 {layer['paid']}（{detail}）")
    lines += ["", "## 总额对账", "", "，".join(f"{k} {v}" for k, v in r["insurer_payouts"].items()),
              "", f"保险人赔款 {r['total_paid']} + 自留 {r['insured_retention']} = 损失 {r['total_covered_loss']}"]
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(token):
    raise ValueError("不允许非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="count")
    source.add_argument("--input", action="append")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    if args.demo and args.demo > 1:
        parser.error("--demo 不得重复")
    if args.input and len(args.input) > 1:
        parser.error("--input 不得重复")
    try:
        if args.demo:
            data = build_demo_data()
        else:
            path = args.input[0]
            if re.search(r"[\x00-\x1f\x7f-\x9f]", path):
                raise ValueError("输入路径含控制字符")
            raw = sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8-sig")
            data = json.loads(raw, object_pairs_hook=unique_object, parse_constant=reject_constant,
                              parse_float=str, parse_int=str)
        report = calculate(data)
    except (ValueError, OSError, ArithmeticError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, default=lambda n: format(n, "f"))
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8-sig")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
