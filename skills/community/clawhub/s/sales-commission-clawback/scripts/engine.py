#!/usr/bin/env python3
"""单销售、单考核期的边际提成与退单对账。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, localcontext, ROUND_HALF_UP
from pathlib import Path

TITLE = "销售阶梯提成加速系数、指标达成率、回款挂钩与退单追回（Clawback）精确对账器"
ZERO, CENT, FULL = D("0"), D("0.01"), D("100")
LIMIT = D("999999999999999999.99")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段不符，必填 {required}，可选 {optional or '无'}")


def rows(value, key, maximum=1000):
    if not isinstance(value, list) or not 1 <= len(value) <= maximum:
        raise ValueError(f"{key} 需要 1 至 {maximum} 项")
    return value


def number(value, key, limit=LIMIT, places=2, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,6})?", token):
        raise ValueError(f"{key} 数字格式无效")
    n = D(token)
    if n.as_tuple().exponent < -places or n < ZERO or n > limit or (positive and not n):
        raise ValueError(f"{key} 超出范围或精度")
    return n or ZERO


def pct(value, key, limit=FULL):
    return number(value, key, limit, 6)


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return rounded if rounded else rounded.copy_abs()


def fixed(n):
    return format(n.copy_abs() if not n else n, "f")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", value):
        raise ValueError("需要有效的脱敏代号")
    return value


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期格式须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def plan(data):
    tiers = []
    lower = ZERO
    items = rows(data["tiers"], "tiers", 100)
    for i, item in enumerate(items):
        fields(item, "up_to_pct rate_pct")
        upper = item["up_to_pct"]
        if (upper is None) != (i == len(items) - 1):
            raise ValueError("仅末档上限必须为 null")
        if upper is not None:
            upper = pct(upper, "up_to_pct", D("10000"))
            if upper <= lower:
                raise ValueError("档位上限须严格递增")
            lower = upper
        rate = pct(item["rate_pct"], "rate_pct")
        if tiers and rate < tiers[-1]["rate_pct"]:
            raise ValueError("加速费率不可递减")
        tiers.append(dict(up_to_pct=upper, rate_pct=rate, base=ZERO, exact_commission=ZERO))
    return tiers


def transaction(item, rep, weights, window, alerts):
    fields(item, "id booked_on annual_amounts shares collected", "event")
    key = identifier(item["id"])
    booked = day(item["booked_on"])
    amounts = [number(x, "annual_amounts") for x in
               rows(item["annual_amounts"], "annual_amounts", len(weights))]
    gross = sum(amounts, ZERO)
    collected = number(item["collected"], "collected")
    if not gross or collected > gross:
        raise ValueError("合同总额须为正且回款不得超过合同总额")
    shares = {}
    for entry in rows(item["shares"], "shares"):
        fields(entry, "rep pct")
        who = identifier(entry["rep"])
        if who in shares:
            raise ValueError("单内销售代号重复")
        shares[who] = number(entry["pct"], "shares.pct", FULL, 6, True)
    if rep not in shares:
        raise ValueError("缺少目标销售份额")
    total = sum(shares.values(), ZERO)
    if total > FULL:
        alerts.append(dict(level="CRITICAL", code="OVER_CREDIT", message=f"{key} 份额合计超过 100%"))
    weighted = sum((a * w for a, w in zip(amounts, weights)), ZERO) / FULL
    eligible = weighted * shares[rep] / FULL
    kind = age = None
    reversal = ZERO
    if "event" in item:
        event = item["event"]
        if not isinstance(event, dict) or event.get("kind") not in ("churn", "refund"):
            raise ValueError("事件须为 churn 或 refund")
        kind = event["kind"]
        fields(event, "kind on amount" if kind == "refund" else "kind on")
        age = D((day(event["on"]) - booked).days)
        if age < ZERO:
            raise ValueError("退单早于签约")
        reversal = gross if kind == "churn" else number(event["amount"], "amount", collected, 2, True)
        if age > window:
            reversal = ZERO
            alerts.append(dict(level="WARNING", code="OUTSIDE_WINDOW", message=f"{key} 已超追回期"))
    return dict(id=key, booked_on=booked.isoformat(), gross=gross, weighted=weighted,
                share_pct=shares[rep], total_share_pct=total, eligible=eligible, collected=collected,
                event_kind=kind, event_days=age, reversible_amount=reversal)


def settle(row, start, quota, tiers, passed, booking_pct):
    end = start + row["eligible"]
    lower = exact = ZERO
    parts = []
    for tier in tiers:
        upper = tier["up_to_pct"]
        stop = end if upper is None else quota * upper / FULL
        base = min(end, stop) - max(start, lower)
        if base > ZERO:
            fee = base * tier["rate_pct"] / FULL if passed else ZERO
            tier["base"] += base
            tier["exact_commission"] += fee
            parts.append(dict(base=base, rate_pct=tier["rate_pct"], exact_commission=fee))
            exact += fee
        if stop >= end:
            break
        lower = stop

    commission = money(exact)
    booking = money(commission * booking_pct / FULL)
    cash = money((commission - booking) * row["collected"] / row["gross"])
    unlocked = booking + cash
    clawback = money(unlocked * row["reversible_amount"] / row["gross"])
    row.update(parts=parts, commission=commission, booking=booking, cash=cash,
               deferred=commission - unlocked, clawback=clawback, payout=unlocked - clawback)
    return end


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        return reconcile(data)


def reconcile(data):
    fields(data, "rep quota floor_pct booking_pct window_days year_weights_pct tiers deals proposed")
    rep = identifier(data["rep"])
    quota = number(data["quota"], "quota", positive=True)
    floor = pct(data["floor_pct"], "floor_pct")
    booking = pct(data["booking_pct"], "booking_pct")
    window = number(data["window_days"], "window_days", D("36500"), 0)
    proposed = money(number(data["proposed"], "proposed"))
    weights = [pct(w, "year_weights_pct") for w in rows(data["year_weights_pct"], "year_weights_pct", 100)]
    tiers = plan(data)
    alerts, deals, seen = [], [], set()
    for item in rows(data["deals"], "deals"):
        row = transaction(item, rep, weights, window, alerts)
        if row["id"] in seen or (deals and row["booked_on"] < deals[-1]["booked_on"]):
            raise ValueError("合同代号重复或签约日期逆序")
        seen.add(row["id"])
        deals.append(row)
    eligible = sum((r["eligible"] for r in deals), ZERO)
    passed = eligible * FULL >= quota * floor
    if not passed:
        alerts.append(dict(level="WARNING", code="BELOW_FLOOR", message="未达起提门槛"))
    start = ZERO
    for row in deals:
        start = settle(row, start, quota, tiers, passed, booking)
    totals = {k: money(sum((r[k] for r in deals), ZERO))
              for k in ("commission", "booking", "cash", "deferred", "clawback", "payout")}
    variance = totals["payout"] - proposed
    if abs(variance) > CENT:
        alerts.append(dict(level="CRITICAL", code="PAYOUT_VARIANCE", message="应付与拟付差额绝对值超过 0.01 元"))
    return dict(policy="拟议 / PENDING_POLICY_PARAM", disclaimer="仅作辅助对账，不构成最终审计结论或发薪指令。",
                rep=rep, quota=quota, floor_pct=floor, booking_pct=booking, window_days=window,
                year_weights_pct=weights, tolerance=CENT, eligible_bookings=eligible,
                attainment_pct=(eligible * FULL / quota).quantize(D("0.000001"), rounding=ROUND_HALF_UP),
                passed=passed, tiers=tiers, deals=deals, totals=totals, proposed=proposed,
                variance=variance, alerts=alerts)


def build_demo_data():
    return dict(rep="R", quota=100000, floor_pct=50, booking_pct=40, window_days=90,
                year_weights_pct=[100, 50], proposed=10000,
                tiers=[dict(up_to_pct=u, rate_pct=r) for u, r in [(100, 8), (120, 12), (None, 15)]],
                deals=[
                    dict(id="A", booked_on="2025-01-01", annual_amounts=[80000, 40000],
                         shares=[dict(rep="R", pct=80), dict(rep="S", pct=20)], collected=120000),
                    dict(id="B", booked_on="2025-01-02", annual_amounts=[50000],
                         shares=[dict(rep="R", pct=100)], collected=25000,
                         event=dict(kind="refund", on="2025-02-02", amount=10000)),
                    dict(id="C", booked_on="2025-01-03", annual_amounts=[10000],
                         shares=[dict(rep="R", pct=100)], collected=10000,
                         event=dict(kind="churn", on="2025-05-01"))])


def render_markdown(r):
    t = r["totals"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"全部政策参数均为{r['policy']}。金额单位为元。",
             "", f"## 销售 {r['rep']} 对账", "",
             f"有效签约 {fixed(r['eligible_bookings'])} / 指标 {r['quota']}，达成率 {r['attainment_pct']}%，"
             f"门槛 {r['floor_pct']}%，{'达标' if r['passed'] else '未达标'}。",
             "", f"签约释放 {r['booking_pct']}%，年度权重 {' / '.join(fixed(w)+'%' for w in r['year_weights_pct'])}，"
             f"追回期 {r['window_days']} 天，差异容限 {r['tolerance']} 元。",
             "", f"计提 {t['commission']}，签约 {t['booking']}，回款释放 {t['cash']}，待释放 {t['deferred']}，"
             f"追回 {t['clawback']}。", "",
             f"**应付 {t['payout']}**，拟付 {r['proposed']}，差额 {r['variance']}。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 边际分档", "", "|上限|费率|基数|未舍入提成|", "|---|---:|---:|---:|"]
    for tier in r["tiers"]:
        cap = "无上限" if tier["up_to_pct"] is None else fixed(tier["up_to_pct"]) + "%"
        lines.append(f"|{cap}|{tier['rate_pct']}%|{fixed(tier['base'])}|{fixed(tier['exact_commission'])}|")
    lines += ["", "## 逐单明细", "", "|合同|份额%|合计%|有效签约|计提|签约|回款释放|待释放|事件|天数|追回|应付|",
              "|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|"]
    for row in r["deals"]:
        cells = ["—" if v is None else fixed(v) if isinstance(v, D) else v
                 for v in (row[k] for k in "id share_pct total_share_pct eligible commission booking cash deferred event_kind event_days clawback payout".split())]
        lines.append("|" + "|".join(cells) + "|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(token):
    if "e" in token.lower() or len(token) > 26 or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止指数和非有限数或超长数字")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_float=decimal_token, parse_int=decimal_token, parse_constant=decimal_token)
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, default=fixed, indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
