"""单期收益、超售与同条件报价复核。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "酒店/航司/场馆收益管理（RevPAR / ADR / 入住率）、超售防溢出与动态底价核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助测算，不构成最终审计结论或销售授权。"
ZERO, ONE, HUNDRED = D(0), D(1), D(100)
LABELS = dict(occupancy_pct="入住率 (%)", adr="ADR", revpar="RevPAR",
              net_revpar="净 RevPAR", trevpar="TRevPAR", goppar="GOPPAR")


def fixed(value, places=2):
    rounded = value.quantize(ONE.scaleb(-places), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else abs(rounded), "f")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(obj, key, limit=D("1000000000000"), signed=False):
    v = obj[key]
    if (isinstance(v, bool) or not isinstance(v, (str, int, D))
            or not re.fullmatch(r"-?[0-9]{1,16}(?:[.][0-9]{1,2})?", str(v))):
        raise ValueError(f"{key} 需要普通十进制数，最多两位小数")
    n = D(v)
    if abs(n) > limit or (not signed and n < ZERO):
        raise ValueError(f"{key} 越界")
    return n or ZERO


def count(obj, key, limit):
    v = obj[key]
    if type(v) is not int or not ZERO <= D(v) <= limit:
        raise ValueError(f"{key} 需要范围内的非负整数")
    return D(v)


def overbooking(data, capacity, sold, revenue, cost, alert):
    fields(data, "no_show_pct cancel_pct walk_penalty relocation_cost max_walk_pct max_extra planned_extra")
    p = (number(data, "no_show_pct", HUNDRED) + number(data, "cancel_pct", HUNDRED)) / HUNDRED
    if p > ONE:
        raise ValueError("未到与取消合计超过 100%")
    q = ONE - p
    sla = number(data, "max_walk_pct", HUNDRED)
    cap = count(data, "max_extra", D(1000))
    plan = count(data, "planned_extra", cap)
    penalty = number(data, "walk_penalty") + number(data, "relocation_cost")
    margin = revenue - cost * sold
    # At C+b bookings, tail=P(shows>=C), mass=P(shows=C).
    # Each additional arrival walks iff the previous load was already full.
    tail = mass = q ** capacity
    walks = optimal = safe = b = ZERO
    while True:
        bookings = capacity + b
        within = walks * HUNDRED <= sla * bookings
        if within:
            safe = b
        if b == plan:
            planned_walks = walks
            rate = walks * HUNDRED / bookings
            if not within:
                alert("WALK_SLA", f"预计转送率超过拟议上限 {fixed(sla)}%")
        if b == cap:
            break
        # Compare marginal costs before dividing by sold or rounding ADR.
        if q and margin * (ONE - tail) > penalty * sold * tail:
            optimal = b + ONE
        walks += q * tail
        b += ONE
        mass = mass * p * (capacity + b) / b
        tail += mass * capacity / (capacity + b)  # New arrival fills the last vacancy.
    if plan > optimal:
        alert("ABOVE_OPTIMUM", "计划超售超过经济最优量", "WARNING")
    return dict(absence_pct=fixed(p * HUNDRED), spoilage_cost=fixed(margin / sold),
                walk_cost=fixed(penalty), max_extra=int(cap), planned_extra=int(plan),
                optimal_extra=int(optimal), sla_extra=int(safe), recommended_extra=int(min(optimal, safe)),
                expected_walks=fixed(planned_walks, 8), walk_pct=fixed(rate, 8), max_walk_pct=fixed(sla))


def calculate(data):
    with localcontext() as ctx:
        # At most 3000 Bernoulli factors, each with <=4 decimal places.
        ctx.prec = 12100
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "sector available_rooms rooms_sold recorded_walks room_rev other_rev operating_cost "
           "marginal_housekeeping_cost direct_rate channels overbooking", "reported")
    if data["sector"] not in ("hotel", "airline", "venue"):
        raise ValueError("sector 无效")
    c = count(data, "available_rooms", D(2000))
    s = count(data, "rooms_sold", D(3000))
    w = count(data, "recorded_walks", s)
    if not c or not s:
        raise ValueError("容量和销量须为正")
    rev = number(data, "room_rev")
    total = rev + number(data, "other_rev")
    expenses = number(data, "operating_cost")
    cost = number(data, "marginal_housekeeping_cost")
    direct = number(data, "direct_rate")
    alerts = []

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, message=message))

    if s - w > c:
        alert("UNRECORDED_WALKS", f"缺少 {int(s-w-c)} 个转送记录")
    if direct < cost:
        alert("DIRECT_FLOOR", "直销价低于边际成本", "WARNING")
    rows = data["channels"]
    if not isinstance(rows, list) or len(rows) > 100:
        raise ValueError("channels 需要最多 100 条记录的数组")
    ids, channels = set(), []
    fees = gross = ZERO
    for row in rows:
        fields(row, "id revenue commission_pct commission rate")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch("[A-Z][A-Z0-9_]{0,23}", key) or key in ids:
            raise ValueError("渠道 ID 格式无效或重复")
        ids.add(key)
        sales = number(row, "revenue")
        pct = number(row, "commission_pct", D("99.99"))
        charged = number(row, "commission")
        rate = number(row, "rate")
        fee = D(fixed(sales * pct / HUNDRED))
        gross += sales
        fees += fee
        if charged != fee:
            alert("COMMISSION", f"{key} 佣金与重算值不符")
        if rate < direct:
            alert("OTA_UNDERCUT", f"{key} 报价低于直销价", "WARNING")
        retained = HUNDRED - pct
        # Minimum whole-cent quote covering variable cost after commission.
        floor = D(fixed(cost * HUNDRED / retained))
        if floor * retained < cost * HUNDRED:
            floor += D("0.01")
        if rate < floor:
            alert("OTA_FLOOR", f"{key} 报价低于渠道保本价", "WARNING")
        channels.append(dict(id=key, expected_commission=fixed(fee), commission=fixed(charged),
                             floor=fixed(floor), rate=fixed(rate)))
    if gross > rev:
        alert("CHANNEL_REVENUE", "渠道收入合计超过主营收入")
    kpis = dict(occupancy_pct=fixed(s * HUNDRED / c), adr=fixed(rev / s), revpar=fixed(rev / c),
                net_revpar=fixed((rev - fees) / c), trevpar=fixed(total / c),
                goppar=fixed((total - fees - expenses) / c))
    if "reported" in data:
        reported = data["reported"]
        fields(reported, "", " ".join(kpis))
        if not reported:
            raise ValueError("reported 不能为空")
        for key, value in kpis.items():
            if key in reported and number(reported, key, D("1000000000000000"),
                                          key in ("goppar", "net_revpar")) != D(value):
                alert("KPI_MISMATCH", f"{LABELS[key]} 报送值与重算值 {value} 不符")
    risk = overbooking(data["overbooking"], c, s, rev, cost, alert)
    return dict(title=TITLE, sector=data["sector"], policy=POLICY, disclaimer=NOTICE,
                kpis=kpis, commission_total=fixed(fees), direct_floor=fixed(cost),
                direct_rate=fixed(direct), channels=channels, overbooking=risk, alerts=alerts)


def build_demo_data():
    return dict(sector="hotel", available_rooms=100, rooms_sold=90, recorded_walks=0,
                room_rev=36000, other_rev=6000, operating_cost=20000,
                marginal_housekeeping_cost=90, direct_rate=400,
                channels=[dict(id="OTA_A", revenue=20000, commission_pct=15, commission=3000, rate=390)],
                reported=dict(adr=400, revpar=360),
                overbooking=dict(no_show_pct=3, cancel_pct=2, walk_penalty=600,
                                 relocation_cost=300, max_walk_pct="0.50", max_extra=20, planned_extra=12))


def markdown(r):
    b = r["overbooking"]
    lines = [f"# {TITLE}", "", f"场景 {r['sector']} · 金额单位为元 · 政策参数均为{POLICY}。", NOTICE,
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 收益复核", "", "|指标|重算值|", "|---|---:|"]
    lines.extend(f"|{LABELS[k]}|{v}|" for k, v in r["kpis"].items())
    lines += ["", "## 超售决策", "",
              f"缺席率 {b['absence_pct']}%，空置成本 {b['spoilage_cost']}，转送成本 {b['walk_cost']}。",
              "", f"搜索上限 {b['max_extra']}，经济最优 {b['optimal_extra']}，SLA 上限 {b['sla_extra']}，"
              f"建议超售 **{b['recommended_extra']}**。",
              "", f"计划超售 {b['planned_extra']}，预计转送 {b['expected_walks']}，"
              f"转送率 {b['walk_pct']}%，拟议上限 {b['max_walk_pct']}%。",
              "", "## 渠道与底价", "", f"直销价 {r['direct_rate']}，底价 {r['direct_floor']}，重算佣金合计 {r['commission_total']}。",
              "", "|渠道|报价|保本价|账列佣金|重算佣金|", "|---|---:|---:|---:|---:|"]
    lines.extend(f"|{x['id']}|{x['rate']}|{x['floor']}|{x['commission']}|{x['expected_commission']}|"
                 for x in r["channels"])
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def literal(token):
    if not re.fullmatch(r"-?[0-9]{1,16}[.][0-9]{1,2}", token):
        raise ValueError("仅接受普通十进制数，最多两位小数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_float=literal, parse_constant=literal,
                              object_pairs_hook=unique)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
