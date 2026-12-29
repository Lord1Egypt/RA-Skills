#!/usr/bin/env python3
"""多月 SLA 扣款、追回与慢性违约审计。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "IT 外包与云供应商 SLA 违约扣款、连续达标追回机制（Earn-Back）与慢性违约解约触发审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助工具，非最终审计结论。解约资格提示须按合同人工复核。"
ZERO = D("0")
CENT = D("0.01")
HUNDRED = D("100")
RULES = ((6, D("3")), (12, D("4")))


def money(n):
    return n.quantize(CENT, rounding=ROUND_HALF_UP)


def plain(n):
    return format(n, "f")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段不符，必填 {required}，可选 {optional or '无'}")


def number(v, key, limit=HUNDRED, positive=False, places=6):
    if isinstance(v, bool) or not isinstance(v, (D, int, str)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(v, str) and not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,6})?", v):
        raise ValueError(f"{key} 格式无效")
    n = D(v)
    if (not n.is_finite() or not ZERO <= n <= limit or n.as_tuple().exponent < -places
            or (positive and not n)):
        raise ValueError(f"{key} 超出范围或精度")
    return n if n else ZERO


def validate(data):
    fields(data, "risk_pct metrics months", "allocation_cap_pct earnback_months")
    risk = number(data["risk_pct"], "risk_pct", positive=True)
    cap = number(data.get("allocation_cap_pct", 200), "allocation_cap_pct", D("10000"), True)
    window = number(data.get("earnback_months", 3), "earnback_months")
    if window not in (D("3"), D("6"), D("12")):
        raise ValueError("追回期仅支持 3、6、12 个月")
    for key, maximum in (("metrics", 100), ("months", 1200)):
        if not isinstance(data[key], list) or not 1 <= len(data[key]) <= maximum:
            raise ValueError(f"{key} 需要 1 至 {maximum} 条记录")
    metrics = {}
    for item in data["metrics"]:
        fields(item, "id weight_pct target_pct")
        key = item["id"]
        if (not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,31}", key)
                or key.lower() in ("nan", "infinity", "inf") or key in metrics):
            raise ValueError("指标 ID 无效或重复")
        metrics[key] = (number(item["weight_pct"], "weight_pct", positive=True),
                        number(item["target_pct"], "target_pct", positive=True))
    previous = None
    months = []
    for row in data["months"]:
        fields(row, "month fee actual_pct")
        date = row["month"]
        if (not isinstance(date, str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", date)
                or date.startswith("0000")):
            raise ValueError("月份须为 YYYY-MM")
        index = D(date[:4]) * D("12") + D(date[-2:])
        if previous is not None and index != previous + D("1"):
            raise ValueError("月份必须连续递增且唯一")
        previous = index
        fee = number(row["fee"], "fee", D("1000000000000000"), True, 2)
        actual = row["actual_pct"]
        if not isinstance(actual, dict) or actual.keys() != metrics.keys():
            raise ValueError(f"{date} 实绩须完整匹配指标")
        months.append((date, money(fee), {k: number(actual[k], "actual_pct") for k in metrics}))
    return risk, cap, window, metrics, months


def allocate(pool, metrics, actual):
    # 按累计未舍入份额取分，再作差，确保逐项扣款之和与封顶总额一致。
    missed = sum((w for k, (w, target) in metrics.items() if actual[k] < target), ZERO)
    denominator = max(HUNDRED, missed)
    cumulative = charged = ZERO
    details = []
    for key, (weight, target) in metrics.items():
        miss = actual[key] < target
        if miss:
            cumulative += weight
        total = money(pool * cumulative / denominator)
        details.append(dict(id=key, actual_pct=plain(actual[key]), miss=miss,
                            allocation=plain(money(pool * weight / HUNDRED)),
                            credit=plain(total - charged)))
        charged = total
    return details, charged, bool(missed)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        return audit(*validate(data))


def audit(risk, cap, window, metrics, months):
    weight = sum((w for w, _ in metrics.values()), ZERO)
    policy = dict(tag=POLICY, risk_pct=plain(risk), allocation_cap_pct=plain(cap),
                  weight_sum_pct=plain(weight), earnback_months=plain(window),
                  chronic=[dict(months=size, misses=plain(n)) for size, n in RULES],
                  metrics=[dict(id=k, weight_pct=plain(w), target_pct=plain(t))
                           for k, (w, t) in metrics.items()])
    alerts, rows, ledger = [], [], []
    result = dict(policy=policy, disclaimer=NOTICE, months=rows, ledger=ledger,
                  alerts=alerts, totals=None)
    if weight > cap:
        alerts.append(dict(level="CRITICAL", code="WEIGHT_CAP", month=None))
        return result

    history = []
    pending = None
    gross = released = lost = ZERO
    for date, fee, actual in months:
        pool = money(fee * risk / HUNDRED)
        details, credit, breach = allocate(pool, metrics, actual)
        gross += credit
        history.append(D(breach))
        if breach:
            alerts.append(dict(level="WARN", code="SLA_MISS", month=date))
        counts = {}
        for size, threshold in RULES:
            count = sum(history[-size:], ZERO)
            counts[str(size)] = plain(count)
            if count >= threshold:
                alerts.append(dict(level="CRITICAL", code=f"CHRONIC_{size}", month=date))

        earned = forfeited = ZERO
        # 任一新违约先关闭旧批次，因此最多只有一个待追回批次。
        if pending:
            if breach:
                forfeited = D(pending["amount"])
                pending.update(status="REPEAT", closed=date)
                pending = None
            else:
                streak = D(pending["green_months"]) + D("1")
                pending["green_months"] = plain(streak)
                if streak == window:
                    earned = D(pending["amount"])
                    pending.update(status="EARNED", closed=date)
                    pending = None
        if credit:
            pending = dict(origin=date, amount=plain(credit), green_months="0",
                           status="PENDING", closed=None)
            ledger.append(pending)
        if pending and date.endswith("-12"):
            forfeited += D(pending["amount"])
            pending.update(status="YEAR_END", closed=date)
            pending = None
        released += earned
        lost += forfeited
        balance = pending["amount"] if pending else "0.00"
        rows.append(dict(month=date, fee=plain(fee), pool=plain(pool), metrics=details,
                         green=not breach, misses=counts, credit=plain(credit),
                         earned=plain(money(earned)), forfeited=plain(money(forfeited)),
                         pending=balance))
    result["totals"] = dict(credit=plain(gross), earned=plain(money(released)),
                            forfeited=plain(money(lost)), pending=balance,
                            net=plain(gross - released))
    return result


def build_demo_data():
    return dict(risk_pct=12, metrics=[
        dict(id="UP", target_pct="99.95", weight_pct=80),
        dict(id="FAST", target_pct=98, weight_pct=60)],
        months=[dict(month=f"2025-{i:02d}", fee=50000,
                     actual_pct=dict(UP=99 if i in (1, 5, 7, 8) else 100,
                                     FAST=95 if i == 8 else 99)) for i in range(1, 9)])


def render_markdown(r):
    p = r["policy"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"## 合同参数（{POLICY}）", "",
             f"风险池 {p['risk_pct']}%，权重合计 {p['weight_sum_pct']}%，上限 {p['allocation_cap_pct']}%。"
             f"连续全绿 {p['earnback_months']} 月追回，复违或年末失效。金额单位为元。",
             "慢性违约解约资格阈值为 " + " 或 ".join(
                 f"{c['months']} 月内 ≥ {c['misses']} 个违约月" for c in p["chronic"]), ""]
    for m in p["metrics"]:
        lines.append(f"- {m['id']} 权重 {m['weight_pct']}%，目标 ≥ {m['target_pct']}%")
    lines += ["", "## 风险提示", ""]
    labels = {"WEIGHT_CAP": "权重超限，暂停结算", "SLA_MISS": "指标未达标",
              "CHRONIC_6": "六个月慢性违约，复核解约资格", "CHRONIC_12": "十二个月慢性违约，复核解约资格"}
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['month'] or '配置'} {a['code']} {labels[a['code']]}")
    if not r["alerts"]:
        lines.append("无预警。")
    t = r["totals"]
    if t:
        lines += ["", "## 月度结算", "",
                  "|月份|月费|风险池|实绩及扣款（* 为未达标）|近6/12月违约月数|扣款|追回|失效|待追回|",
                  "|---|---:|---:|---|---:|---:|---:|---:|---:|"]
        for row in r["months"]:
            detail = "，".join(f"{m['id']} {m['actual_pct']}%{'*' if m['miss'] else ''} 扣{m['credit']}"
                              for m in row["metrics"])
            lines.append(f"|{row['month']}|{row['fee']}|{row['pool']}|{detail}|"
                         f"{row['misses']['6']}/{row['misses']['12']}|{row['credit']}|"
                         f"{row['earned']}|{row['forfeited']}|{row['pending']}|")
        lines += ["", "## 追回台账", "",
                  f"累计扣款 {t['credit']}，已追回 {t['earned']}，永久失效 {t['forfeited']}，"
                  f"待追回 {t['pending']}，净扣款 {t['net']}。", ""]
        states = dict(PENDING="待追回", EARNED="已追回", REPEAT="复违失效", YEAR_END="年末失效")
        for lot in r["ledger"]:
            lines.append(f"- {lot['origin']} 扣款 {lot['amount']}，连续全绿 {lot['green_months']} 月，"
                         f"{lot['closed'] or '期末'} {states[lot['status']]}。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(token):
    if not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,6})?", token):
        raise ValueError("仅接受普通十进制数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏模拟")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_float=parse_number, parse_int=parse_number, parse_constant=parse_number)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
