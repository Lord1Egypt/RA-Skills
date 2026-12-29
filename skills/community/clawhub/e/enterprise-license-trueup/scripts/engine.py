#!/usr/bin/env python3
"""企业软件许可核对与年度补差测算。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "企业软件许可证合规审计、年度 True-Up 补差罚款测算与闲置席位（Shelfware）核销器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论。请核对合同及遥测证据后再行核销。"
ZERO = D("0")
REVIEW, RECLAIM, URGENT = D("60"), D("90"), D("30")
EXTRA = {
    "named_user": "seats downgrade_saving reclaim_saving unit_price",
    "concurrent_peak": "peak unit_price",
    "per_core": "cores core_factor cluster_factor unit_price",
    "consumption_tier": "usage tiers",
}
COSTS = ("true_up", "penalty", "maintenance", "liability", "annual_savings")


def fields(obj, keys, optional=""):
    required = set(keys.split())
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {keys}，可选 {optional or '无'}")


def rows(value, key, empty=False):
    if not isinstance(value, list) or (not value and not empty):
        raise ValueError(f"{key} 需要{'非空' if not empty else ''}数组")
    return value


def identifier(obj, seen):
    key = obj["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", key):
        raise ValueError("id 格式错误")
    if key in seen:
        raise ValueError("id 重复")
    seen.add(key)
    return key


def number(v, key, *, whole=False, low=ZERO, high=D("999999999999999")):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(v, str) and not re.fullmatch(r"-?[0-9]{1,15}(?:\.[0-9]{1,6})?", v):
        raise ValueError(f"{key} 格式错误")
    n = D(v)
    if (not n.is_finite() or not low <= n <= high or n.as_tuple().exponent < -6
            or (whole and n != n.to_integral_value())):
        raise ValueError(f"{key} 超出范围或精度错误")
    return n.normalize() if n else ZERO


def plain(n):
    return format(n, "f")


def money(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def day(v):
    if not isinstance(v, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", v):
        raise ValueError("日期必须为 YYYY-MM-DD")
    return date.fromisoformat(v)


def seat_usage(c, today, alert):
    down = number(c["downgrade_saving"], "downgrade_saving")
    reclaim = number(c["reclaim_saving"], "reclaim_saving", low=down)
    seen, idle = set(), []
    saving = ZERO
    for seat in rows(c["seats"], "seats", empty=True):
        fields(seat, "id assigned last_active")
        sid = identifier(seat, seen)
        start = day(seat["assigned"])
        last = start if seat["last_active"] is None else day(seat["last_active"])
        if not start <= last <= today:
            raise ValueError("须满足 分配日 ≤ 最后活跃日 ≤ 审计日")
        days = D((today - last).days)
        if days >= REVIEW:
            action, amount = ("RECLAIM", reclaim) if days >= RECLAIM else ("DOWNGRADE", down)
            idle.append(dict(id=sid, inactive_days=plain(days), action=action))
            saving += amount
    if idle:
        alert("WARNING", "SHELFWARE", "存在闲置席位，请复核降级或回收条件")
    return D(len(seen)), idle, saving


def tier_charge(tiers, excess):
    """按超额累计量分段，末段无上限。即使没有超额也校验完整费表。"""
    bands = rows(tiers, "tiers")
    lower = total = ZERO
    for i, band in enumerate(bands, 1):
        fields(band, "up_to unit_price")
        rate = number(band["unit_price"], "unit_price")
        if i == len(bands):
            if band["up_to"] is not None:
                raise ValueError("末档 up_to 须为 null")
            upper = excess
        else:
            upper = number(band["up_to"], "up_to")
            if upper <= lower:
                raise ValueError("阶梯上限须从正数严格递增")
        total += max(ZERO, min(excess, upper) - lower) * rate
        lower = upper
    return total


def reconcile(c, today, seen, alerts):
    metric = c.get("metric") if isinstance(c, dict) else None
    if not isinstance(metric, str) or metric not in EXTRA:
        raise ValueError("metric 无效")
    fields(c, "id metric entitled " + EXTRA[metric],
           "penalty_multiplier maintenance_pct back_months opt_out_date")
    cid = identifier(c, seen)

    def alert(level, code, message):
        alerts.append(dict(contract_id=cid, level=level, code=code, message=message))

    tiered = metric == "consumption_tier"
    entitled = number(c["entitled"], "entitled", whole=not tiered)
    idle, saving = [], ZERO
    if metric == "named_user":
        actual, idle, saving = seat_usage(c, today, alert)
    elif metric == "concurrent_peak":
        actual = number(c["peak"], "peak", whole=True)
    elif metric == "per_core":
        actual = number(c["cores"], "cores", whole=True)
        for key in ("core_factor", "cluster_factor"):
            actual *= number(c[key], key, low=D("0.000001"))
    else:
        actual = number(c["usage"], "usage")
    excess = max(ZERO, actual - entitled)
    if excess:
        alert("CRITICAL", "OVER_DEPLOYMENT", f"实际用量超过授权 {plain(excess)} 单位")
    base = (tier_charge(c["tiers"], excess) if tiered
            else excess * number(c["unit_price"], "unit_price"))
    multiplier = number(c.get("penalty_multiplier", 1), "penalty_multiplier", low=D("1"))
    pct = number(c.get("maintenance_pct", 0), "maintenance_pct", high=D("100"))
    months = number(c.get("back_months", 0), "back_months", whole=True)
    fee = money(base)
    penalty = money(base * (multiplier - D("1")))
    maintenance = money(base * pct * months / D("1200"))
    remaining = None
    if "opt_out_date" in c:
        days = D((day(c["opt_out_date"]) - today).days)
        remaining = plain(days)
        if days <= URGENT:
            alert("CRITICAL", "OPT_OUT", f"退订期限已过 {plain(-days)} 天" if days < ZERO
                  else f"距退订截止日还有 {remaining} 天")
    return dict(id=cid, metric=metric, entitled=plain(entitled), actual=plain(actual),
                excess=plain(excess), penalty_multiplier=plain(multiplier),
                maintenance_pct=plain(pct), back_months=plain(months),
                true_up=fee, penalty=penalty, maintenance=maintenance,
                liability=fee + penalty + maintenance, idle_seats=idle,
                annual_savings=money(saving), opt_out_date=c.get("opt_out_date"),
                days_to_opt_out=remaining)


def calculate(data):
    fields(data, "as_of contracts")
    today = day(data["as_of"])
    with localcontext() as ctx:
        ctx.prec = 120
        ctx.rounding = ROUND_HALF_UP
        seen, alerts = set(), []
        contracts = [reconcile(c, today, seen, alerts) for c in rows(data["contracts"], "contracts")]
        totals = {k: plain(sum((c[k] for c in contracts), ZERO)) for k in COSTS}
        for c in contracts:
            for k in COSTS:
                c[k] = plain(c[k])
        return dict(as_of=data["as_of"], policy=POLICY, disclaimer=NOTICE,
                    thresholds=dict(downgrade_days=plain(REVIEW), reclaim_days=plain(RECLAIM),
                                    opt_out_days=plain(URGENT)),
                    contracts=contracts, totals=totals, alerts=alerts)


def build_demo_data():
    return dict(as_of="2026-04-01", contracts=[
        dict(id="Seats", metric="named_user", entitled=3, unit_price=900,
             downgrade_saving=120, reclaim_saving=480, seats=[
                 dict(id="S1", assigned="2026-01-01", last_active=None),
                 dict(id="S2", assigned="2026-01-01", last_active="2026-01-31"),
                 dict(id="S3", assigned="2026-01-01", last_active="2026-03-31")]),
        dict(id="Pool", metric="concurrent_peak", entitled=50, peak=46, unit_price=700),
        dict(id="Compute", metric="per_core", entitled=8, cores=12, core_factor="0.5",
             cluster_factor=2, unit_price=1500, penalty_multiplier="1.5",
             maintenance_pct=18, back_months=6, opt_out_date="2026-05-01"),
        dict(id="Meter", metric="consumption_tier", entitled=1000, usage=1150,
             tiers=[dict(up_to=100, unit_price=2), dict(up_to=None, unit_price="1.5")])])


def render_markdown(r):
    t = r["totals"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"审计日 {r['as_of']}。所有费率、倍数及阈值均为{r['policy']}，金额单位为元。",
             f"闲置满 {REVIEW} 天建议降级，满 {RECLAIM} 天建议回收。退订剩余 ≤ {URGENT} 天为严重风险。",
             "", f"预计负债 **{t['liability']}**（补差 {t['true_up']}，罚款 {t['penalty']}，"
             f"追溯维护 {t['maintenance']}）。潜在年节省 **{t['annual_savings']}**，单独列示。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** `{a['contract_id']}` · {a['code']}　{a['message']}"
                 for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 授权与费用核对", "",
              "|合同|口径|授权|实际|超额|补差|罚款|追溯维护|负债|年节省|退订截止|剩余天数|",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|"]
    for c in r["contracts"]:
        keys = ("metric", "entitled", "actual", "excess", *COSTS, "opt_out_date", "days_to_opt_out")
        lines.append(f"|`{c['id']}`|" + "|".join(c[k] or "—" for k in keys) + "|")
    lines += ["", "## 条款与闲置席位复核", ""]
    for c in r["contracts"]:
        lines.append(f"- `{c['id']}` 含本金倍数 {c['penalty_multiplier']}，年维护率 "
                     f"{c['maintenance_pct']}%，追溯 {c['back_months']} 个月。")
        for s in c["idle_seats"]:
            action = "回收" if s["action"] == "RECLAIM" else "降级"
            lines.append(f"  - `{s['id']}` 闲置 {s['inactive_days']} 天，建议{action}。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def numeric_token(token):
    return number(token, "JSON 数值", low=D("-999999999999999"))


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数错误，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", action="append", help="UTF-8 JSON 文件，仅可指定一次")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    if args.input and (len(args.input) != 1 or re.search(r"[\x00-\x1f\x7f-\x9f]", args.input[0])):
        parser.error("--input 仅接受一个不含控制字符的路径")
    try:
        data = build_demo_data() if args.demo else json.loads(
            Path(args.input[0]).read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_float=numeric_token, parse_int=numeric_token, parse_constant=numeric_token)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
