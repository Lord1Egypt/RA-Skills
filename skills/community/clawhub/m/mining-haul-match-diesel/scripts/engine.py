#!/usr/bin/env python3
"""矿山与采石场装运效率辅助审计。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "矿山/采石场矿卡运距循环时间、铲车匹配系数（Match Factor）与吨矿油耗效率审计器"
NOTICE = "本辅助工具仅供调度复核，不构成最终审计或安全鉴定，油耗异常不能证明盗油。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
ZERO = D("0")
PHASES = "spot load haul_loaded queue_dump dump return_empty".split()
LIMITS = dict(mf_low=D("0.85"), mf_high=D("1.15"), under=D("0.90"),
              band_low=D("1.10"), band_high=D("1.20"), band_share=D("0.10"),
              fuel_multiple=D("1.25"))


def plain(value):
    if not value:
        return "0"
    s = format(value, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def ratio(a, b):
    return plain((a / b).quantize(D("0.000001"), rounding=ROUND_HALF_UP))


def token(raw):
    if "e" in raw.lower() or not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,9})?", raw):
        raise ValueError("仅接受普通十进制数，整数最多18位，小数最多9位")
    return D(raw) or ZERO


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(raw):
    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique)


def number(row, key, *, allow_zero=False, count=False):
    value = row[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    n = token(str(value)) if not isinstance(value, D) else value
    if (not n.is_finite() or not -9 <= n.as_tuple().exponent <= 0
            or n.adjusted() >= 18 or n < ZERO or (not allow_zero and not n)
            or (count and n != n.to_integral_value())):
        raise ValueError(f"{key} 数值或精度无效")
    return n or ZERO


def fields(row, keys):
    if not isinstance(row, dict) or row.keys() != set(keys.split()):
        raise ValueError(f"对象须恰含字段 {keys}")


def records(rows, key, seen):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError(f"{key} 对应数组须有1至10000条记录")
    for row in rows:
        ident = row.get(key) if isinstance(row, dict) else None
        if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿][A-Za-z0-9一-鿿_-]{0,63}", ident):
            raise ValueError(f"{key} 标识无效")
        if ident in seen:
            raise ValueError(f"{key} 重复")
        seen.add(ident)
        yield ident, row


def metrics(tons, tkm, liters, price):
    cost = liters * price
    return dict(tons=plain(tons), ton_km=plain(tkm), diesel_l=plain(liters),
                cost=plain(cost), l_per_t=ratio(liters, tons),
                l_per_tkm=ratio(liters, tkm), cost_per_t=ratio(cost, tons),
                cost_per_tkm=ratio(cost, tkm))


def audit_route(rid, row, price, load_ids, alerts):
    fields(row, "route_id num_trucks num_shovels minutes rated_t distance_km baseline_l_per_tkm loads")
    trucks = number(row, "num_trucks", count=True)
    shovels = number(row, "num_shovels", count=True)
    rated = number(row, "rated_t")
    km = number(row, "distance_km")
    baseline = number(row, "baseline_l_per_tkm")
    fields(row["minutes"], " ".join(PHASES))
    times = {p: number(row["minutes"], p, allow_zero=p in ("spot", "queue_dump"))
             for p in PHASES}
    cycle = sum(times.values(), ZERO)
    busy, available = trucks * times["load"], shovels * cycle
    limits = LIMITS

    def flag(code, message, lid=None, level="WARN"):
        alerts.append(dict(route_id=rid, load_id=lid, level=level, code=code, message=message))

    # 判定使用未舍入的交叉乘积，显示精度不参与比较。
    if busy < available * limits["mf_low"]:
        flag("STARVATION", "矿卡偏少，铲车可能等车")
    elif busy > available * limits["mf_high"]:
        flag("CONGESTION", "矿卡偏多，可能排队拥堵")

    tons = liters = band = heavy = under = ZERO
    for lid, load in records(row["loads"], "load_id", load_ids):
        fields(load, "load_id payload_t diesel_l")
        weight = number(load, "payload_t")
        fuel = number(load, "diesel_l")
        tons += weight
        liters += fuel
        if weight > rated * limits["band_high"]:
            heavy += D(1)
            flag("OVERLOAD", f"实载 {plain(weight)} 吨，超过额定的120%，存在轮胎及车架风险",
                 lid, "CRITICAL")
        elif weight >= rated * limits["band_low"]:
            band += D(1)
        elif weight < rated * limits["under"]:
            under += D(1)
            flag("UNDERLOAD", f"实载 {plain(weight)} 吨，欠载降低运输效率", lid)
        if fuel > baseline * weight * km * limits["fuel_multiple"]:
            flag("FUEL_SPIKE", f"油耗 {ratio(fuel, weight * km)} 升/吨公里，"
                 "请核查怠速、设备故障、计量或燃油流失", lid)

    count = D(len(row["loads"]))
    if band > count * limits["band_share"]:
        flag("BAND_SHARE", "110%至120%区间车次占比超过10%", level="CRITICAL")
    tkm = tons * km
    result = dict(route_id=rid, cycle_min=plain(cycle), mf=ratio(busy, available),
                  rated_t=plain(rated), distance_km=plain(km), baseline_l_per_tkm=plain(baseline),
                  load_count=plain(count), band_count=plain(band), band_share=ratio(band, count),
                  overload_count=plain(heavy), under_count=plain(under),
                  **metrics(tons, tkm, liters, price))
    return result, tons, tkm, liters


def calculate(data):
    # 输入至多27位有效数字，最长比较乘积含三个输入量和一个阈值。
    with localcontext() as ctx:
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        fields(data, "price_per_l routes")
        price = number(data, "price_per_l")
        routes, alerts, load_ids = [], [], set()
        tons = tkm = liters = ZERO
        for rid, row in records(data["routes"], "route_id", set()):
            result, weight, work, fuel = audit_route(rid, row, price, load_ids, alerts)
            routes.append(result)
            tons += weight
            tkm += work
            liters += fuel
        return dict(policy=POLICY, thresholds={k: plain(v) for k, v in LIMITS.items()},
                    disclaimer=NOTICE, price_per_l=plain(price), routes=routes,
                    total=metrics(tons, tkm, liters, price), alerts=alerts)


def build_demo_data():
    def route(key, trucks, samples):
        return dict(route_id=key, num_trucks=trucks, num_shovels=1, rated_t=100,
                    minutes=dict(zip(PHASES, [1, 4, 8, 1, 1, 5])),
                    distance_km=3, baseline_l_per_tkm="0.05",
                    loads=[dict(load_id=f"{key}-{i}", payload_t=t, diesel_l=l)
                           for i, (t, l) in enumerate(samples, 1)])
    return dict(price_per_l="7.2", routes=[
        route("A", 5, [(98, 15), (100, 14)]),
        route("B", 4, [(85, 20), (100, 15)]),
        route("C", 6, [(115, 17), (121, 18), (99, 15)])])


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"阈值均为{report['policy']}。柴油单价 {report['price_per_l']} 元/升。", "",
             "、".join(f"{k}={v}" for k, v in report["thresholds"].items()),
             "", "## 风险提示", ""]
    for a in report["alerts"]:
        ref = a["route_id"] + ("/" + a["load_id"] if a["load_id"] else "")
        lines.append(f"- **{a['level']}** {a['code']} \x60{ref}\x60 {a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    # 表格中的下划线可能触发强调语法。只转义显示副本，保留原始编号。
    rows = [dict(r, route_id=r["route_id"].replace("_", r"\_")) for r in report["routes"]]
    lines += ["", "## 循环与载荷", "",
              "|线路|循环分钟|MF|额定吨|车次|110%至120%车次|占比（小数）|超120%|欠载|",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        lines.append("|{route_id}|{cycle_min}|{mf}|{rated_t}|{load_count}|{band_count}|"
                     "{band_share}|{overload_count}|{under_count}|".format(**r))
    lines += ["", "## 柴油与运输成本", "",
              "|线路|重载公里|基准升/吨公里|吨|吨公里|升|元|升/吨|升/吨公里|元/吨|元/吨公里|",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    rows.append(dict(route_id="合计（全部线路）", distance_km="—",
                     baseline_l_per_tkm="—", **report["total"]))
    for r in rows:
        lines.append("|{route_id}|{distance_km}|{baseline_l_per_tkm}|{tons}|{ton_km}|"
                     "{diesel_l}|{cost}|{l_per_t}|{l_per_tkm}|{cost_per_t}|{cost_per_tkm}|".format(**r))
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重告警返回2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = (sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes())
            data = decode(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
