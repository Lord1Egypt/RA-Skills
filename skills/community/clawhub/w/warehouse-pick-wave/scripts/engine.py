"""仓库分区拣选波次切分。"""

import argparse
import json
import re
import sys
import unicodedata
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "仓库分区拣选波次切分"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作排波辅助工具，须经人工复核，不构成最终审计结论。"
ZERO = D("0")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅支持普通十进制，整数最多 30 位，小数最多 12 位")
    return D(token)


def parse_json(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def number(value, key, count=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = decimal_token(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or not -12 <= n.as_tuple().exponent <= 0 or n.adjusted() >= 30:
        raise ValueError(f"{key} 精度或范围无效")
    if n < ZERO or (count and n != n.to_integral_value()):
        raise ValueError(f"{key} 不得为负，箱数须为整数")
    if not n:
        return ZERO
    return n.to_integral_value() if count else n


def identifier(s):
    if (not isinstance(s, str) or not s or s != s.strip()
            or any(unicodedata.category(c) in ("Cc", "Cs", "Cf", "Zl", "Zp") for c in s)):
        raise ValueError("标识须为非空字符串，不得含首尾空白、控制符或分隔换行")
    return s


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"字段须恰为 {keys}")


def validate(data):
    fields(data, "setup_cost zones orders")
    setup = number(data["setup_cost"], "setup_cost")
    for key in ("zones", "orders"):
        if not isinstance(data[key], list) or not data[key]:
            raise ValueError(f"{key} 须为非空数组")
    zones = {}
    for z in data["zones"]:
        fields(z, "zone_id cap labor_per_tote")
        name = identifier(z["zone_id"])
        cap = number(z["cap"], "cap", True)
        if name in zones or not cap:
            raise ValueError("分区重复或容量为零")
        zones[name] = cap, number(z["labor_per_tote"], "labor_per_tote")

    orders = []
    seen = set()
    alerts = []
    for row in data["orders"]:
        fields(row, "order_id demand")
        oid = identifier(row["order_id"])
        if oid in seen or not isinstance(row["demand"], dict):
            raise ValueError("订单重复或 demand 不是对象")
        seen.add(oid)
        demand = {}
        blocked = False
        for key, value in row["demand"].items():
            zone = identifier(key)
            qty = number(value, "demand", True)
            if not qty:
                continue
            demand[zone] = qty
            if zone not in zones:
                code, cap = "MISSING_ZONE", None
            elif qty > zones[zone][0]:
                code, cap = "OVERSIZED_ORDER", str(zones[zone][0])
            else:
                continue
            blocked = True
            alerts.append(dict(level="CRITICAL", code=code, order_id=oid,
                               zone_id=zone, totes=str(qty), cap=cap))
        if not demand:
            raise ValueError("每单至少需要一个正箱数")
        orders.append((oid, None if blocked else demand))
    return setup, zones, orders, alerts


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def segments(orders, zones, end, lower):
    """向前扩展 [start, end)，正需求保证首次超容后可停止。"""
    loads = {}
    peak = ZERO
    for start in range(end - 1, lower - 1, -1):
        for zone, qty in orders[start][1].items():
            cap, rate = zones[zone]
            loads[zone] = loads.get(zone, ZERO) + qty
            if loads[zone] > cap:
                return
            peak = max(peak, loads[zone] * rate)
        yield start, peak


def optimize(orders, zones, setup):
    best = [ZERO]
    previous = [None]
    lower = 0
    for end, (_, demand) in enumerate(orders, 1):
        if demand is None:
            lower = end
            best.append(best[-1])
            previous.append(None)
            continue
        # 元组按精确成本、末波起点依次比较。单单已校验，至少有一个候选。
        cost, start, peak = min(
            (best[i] + setup + labor, i, labor)
            for i, labor in segments(orders, zones, end, lower))
        best.append(cost)
        previous.append((start, peak))

    waves = []
    end = len(orders)
    while end:
        if previous[end] is None:
            end -= 1
            continue
        start, peak = previous[end]
        loads = {}
        for _, demand in orders[start:end]:
            for zone, qty in demand.items():
                loads[zone] = loads.get(zone, ZERO) + qty
        waves.append(dict(start=start + 1, end=end,
                          order_ids=[oid for oid, _ in orders[start:end]],
                          loads={z: str(q) for z, q in loads.items()},
                          max_labor=money(peak), cost=money(setup + peak)))
        end = start
    return waves[::-1], best[-1]


def calculate(data):
    with localcontext() as ctx:
        # 最大乘积有 60 位整数和 12 位小数，另留足订单累加空间。
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        setup, zones, orders, alerts = validate(data)
        waves, subtotal = optimize(orders, zones, setup)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    setup_cost=money(setup), waves=waves, alerts=alerts,
                    planned_cost=money(subtotal), total_cost=None if alerts else money(subtotal))


def escape(s):
    return re.sub(r"([!-/:-@\[-`{-~])", r"\\\1", s)


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"分区容量及计费参数均为{POLICY}。",
             f"每波启动费 {r['setup_cost']} 元。各项独立四舍五入。", "", "## 异常订单", ""]
    if not r["alerts"]:
        lines.append("无异常。")
    for a in r["alerts"]:
        reason = "分区未配置" if a["cap"] is None else f"超过容量 {a['cap']} 箱"
        lines.append(f"- **CRITICAL** {a['code']} 订单 {escape(a['order_id'])}，"
                     f"分区 {escape(a['zone_id'])} 需求 {a['totes']} 箱，{reason}。")
    lines += ["", "## 波次明细", "", "|订单位置|订单|分区箱数|最高人工费（元）|波次费用（元）|",
              "|---|---|---|---:|---:|"]
    for w in r["waves"]:
        ids = "、".join(map(escape, w["order_ids"]))
        loads = "、".join(f"{escape(z)} {q}" for z, q in w["loads"].items())
        lines.append(f"|{w['start']}–{w['end']}|{ids}|{loads}|{w['max_labor']}|{w['cost']}|")
    total = "存在未排订单，全量总成本不可用。" if r["alerts"] else f"全量总成本 {r['total_cost']} 元。"
    return "\n".join(lines + ["", f"已排小计 {r['planned_cost']} 元。{total}"])


def demo():
    return dict(setup_cost="4.50", zones=[
        dict(zone_id="甲", cap=6, labor_per_tote="1.25"),
        dict(zone_id="乙", cap=5, labor_per_tote="2.10")],
        orders=[dict(order_id=f"单{i}", demand=d) for i, d in enumerate(
            [{"甲": 4}, {"乙": 3}, {"甲": 3}, {"乙": 6}, {"丙": 1}, {"甲": 6}], 1)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重异常时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = parse_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
