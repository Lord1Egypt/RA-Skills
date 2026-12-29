#!/usr/bin/env python3
"""光纤、无线及 PoE 供电辅助预检。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from fractions import Fraction
from pathlib import Path

TITLE = "光纤/无线链路光功率衰减预算（Link Budget）与 PoE 交换机供电功率预算核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供工程辅助预检，不代替认证设计、现场实测或最终审计。"
FIBER = {D(850): D(3), D(1310): D("0.35"), D(1550): D("0.22")}
CABLE = {"Cat5e": D("0.0938"), "Cat6": D("0.075")}
# PD 上限、PSE 上限、并联回路数
PROFILES = {"802.3af": (D("12.95"), D("15.4"), D(1)),
            "802.3at": (D("25.5"), D(30), D(1)),
            "802.3bt": (D(71), D(90), D(2))}
LIMIT = D(100)
CONST = D("32.44")
ZERO = D(0)


def fields(row, required, optional=""):
    keys = set(required.split())
    if not isinstance(row, dict) or not keys <= row.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段错误，必填 {required or '至少一组'}，可选 {optional or '无'}")


def decimal_literal(text):
    if not re.fullmatch(r"-?[0-9]{1,8}(?:\.[0-9]{1,12})?", text):
        raise ValueError("数字须为普通十进制，整数最多 8 位，小数最多 12 位")
    return D(text)


def num(row, key, default=None, low="0", high="1000", *, positive=False):
    v = row.get(key, default)
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = decimal_literal(v) if isinstance(v, str) else D(v)
    if (not n.is_finite() or n.as_tuple().exponent < -12
            or not D(low) <= n <= D(high) or (positive and not n)):
        raise ValueError(f"{key} 超出范围")
    return n or ZERO


def records(rows, seen):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("每组需 1 至 1000 条记录")
    for row in rows:
        uid = row.get("id") if isinstance(row, dict) else None
        if not isinstance(uid, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,31}", uid):
            raise ValueError("id 格式错误")
        if uid in seen:
            raise ValueError(f"id 重复 {uid}")
        seen.add(uid)
        yield row


def optical(r, alert):
    fields(r, "id wavelength_nm fiber_km tx_dbm sensitivity_dbm overload_dbm min_loss_db",
           "db_per_km connectors connector_db splices splice_db passive_db margin_db")
    wave = num(r, "wavelength_nm", high="1550")
    if wave not in FIBER:
        raise ValueError("波长仅限 850/1310/1550")
    rate = num(r, "db_per_km", FIBER[wave], positive=True)
    fiber = num(r, "fiber_km", positive=True) * rate

    def component(count, loss, fallback):
        n = num(r, count, 0, high="10000")
        if n != n.to_integral_value():
            raise ValueError(f"{count} 必须为整数")
        return n * num(r, loss, fallback)

    connectors = component("connectors", "connector_db", "0.5")
    splices = component("splices", "splice_db", "0.1")
    passive = num(r, "passive_db", 0)
    margin = num(r, "margin_db", "3.0")
    physical = fiber + connectors + splices + passive
    minimum = num(r, "min_loss_db", high="99999999")
    tx, sensitivity, overload = (num(r, k, low="-200", high="100")
                                 for k in ("tx_dbm", "sensitivity_dbm", "overload_dbm"))
    if sensitivity >= overload or minimum > physical:
        raise ValueError("接收窗口或链路损耗范围倒置")
    total = physical + margin
    weak, strong = tx - total, tx - minimum
    if weak < sensitivity:
        alert(r, "FIBER_WEAK", "最弱光功率低于灵敏度")
    if strong > overload:
        alert(r, "FIBER_OVERLOAD", "最强光功率超过接收过载点")
    return dict(id=r["id"], wavelength_nm=wave, db_per_km=rate, fiber_db=fiber,
                connectors_db=connectors, splices_db=splices, passive_db=passive,
                margin_db=margin, total_loss_db=total, min_loss_db=minimum,
                weak_dbm=weak, strong_dbm=strong, sensitivity_margin_db=weak-sensitivity,
                overload_margin_db=overload-strong)


def wireless(r, alert):
    fields(r, "id distance_km frequency_mhz tx_dbm target_dbm",
           "tx_gain_dbi rx_gain_dbi cable_db fade_db")
    distance = num(r, "distance_km", high="100000", positive=True)
    freq = num(r, "frequency_mhz", high="1000000", positive=True)
    tx, target = (num(r, k, low="-300", high="100") for k in ("tx_dbm", "target_dbm"))
    gain = sum((num(r, k, 0, "-100", "100") for k in ("tx_gain_dbi", "rx_gain_dbi")), ZERO)
    loss = num(r, "cable_db", 0) + num(r, "fade_db", 0)
    # 分离指数，十的整数次幂在等号边界无对数残差。
    product = distance * freq
    exponent = product.adjusted()
    logarithm = D(exponent) + product.scaleb(-exponent).ln() / D(10).ln()
    fspl = D(20) * logarithm + CONST
    rx = tx + gain - loss - fspl
    if rx < target:
        alert(r, "RSSI_LOW", "预计接收功率低于目标")
    return dict(id=r["id"], fspl_db=fspl, rssi_dbm=rx, target_dbm=target, margin_db=rx-target)


def switch(r, seen, alert):
    fields(r, "id budget_w ports", "voltage_v")
    budget = num(r, "budget_w", high="1000000", positive=True)
    voltage = num(r, "voltage_v", 54, "50", "57")
    ports = []
    total = Fraction(0)
    loads = ZERO
    feasible = True
    for p in records(r["ports"], seen):
        fields(p, "id standard cable length_m pd_w", "ohm_per_m")
        if p["standard"] not in tuple(PROFILES) or p["cable"] not in tuple(CABLE):
            raise ValueError("端口档位或线型错误")
        pd_cap, pse_cap, circuits = PROFILES[p["standard"]]
        resistance = num(p, "ohm_per_m", CABLE[p["cable"]], high="1", positive=True)
        length = num(p, "length_m", high="10000")
        load = num(p, "pd_w", positive=True)
        loads += load
        loop = resistance * length / circuits
        if length > LIMIT:
            alert(p, "RUN_LONG", "铜缆超过 100 m")
        if load > pd_cap:
            alert(p, "PD_LIMIT", "受电负载超过档位上限")
        # P = I(V - IR)，取较小电流根的有理化形式，兼容零线长。
        disc = voltage * voltage - D(4) * loop * load
        current = drop = loss = required = None
        if disc < ZERO:
            alert(p, "NO_POWER_SOLUTION", "线路压降使恒功率供电无实数解")
            feasible = False
            total += Fraction(load)  # 仅用于判断预算必然超限的下界
        else:
            root = disc.sqrt()
            denominator = voltage + root
            current = D(2) * load / denominator
            drop = current * loop
            # VI 直接按 2PV/(V + √Δ) 求值，避免循环小数电流的舍入误差。
            numerator = D(2) * load * voltage
            required = numerator / denominator
            loss = required - load
            # 平方根精确时保留分数，避免多个循环小数相加错过预算等号。
            # 非完全平方使用工作精度，避免累积大量近似根的分母。
            if root.fma(root, -disc) == ZERO:
                total += Fraction(numerator) / Fraction(denominator)
            else:
                total += Fraction(required)
            if numerator > pse_cap * denominator:
                alert(p, "PSE_LIMIT", "端口送出功率超过档位上限")
        ports.append(dict(id=p["id"], standard=p["standard"], cable=p["cable"],
                          length_m=length, pd_w=load, loop_ohm=loop, current_a=current,
                          drop_v=drop, loss_w=loss, pse_w=required))
    if total >= budget:
        alert(r, "BUDGET_EXHAUSTED", "交换机供电预算用尽或超额")
    remaining = Fraction(budget) - total
    return dict(id=r["id"], budget_w=budget, voltage_v=voltage, pd_total_w=loads,
                pse_total_w=D(total.numerator) / D(total.denominator) if feasible else None,
                remaining_w=D(remaining.numerator) / D(remaining.denominator) if feasible else None,
                ports=ports)


def calculate(data):
    fields(data, "", "fiber wireless switches")
    if not data:
        raise ValueError("至少提供一组记录")
    seen, alerts = set(), []

    def alert(row, code, message):
        alerts.append(dict(level="CRITICAL", id=row["id"], code=code, message=message))

    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        report = dict(policy=POLICY, disclaimer=NOTICE, fspl_constant_db=CONST,
                      max_length_m=LIMIT, alerts=alerts)
        for key, handler in (("fiber", optical), ("wireless", wireless)):
            report[key] = [handler(r, alert) for r in records(data[key], seen)] if key in data else []
        report["switches"] = ([switch(r, seen, alert) for r in records(data["switches"], seen)]
                              if "switches" in data else [])
        return report


def fmt(n):
    with localcontext() as ctx:
        ctx.prec = 80
        rounded = n.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
        return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"全部阈值与默认参数均为{POLICY}。"
             f"自由空间常数 {CONST} dB，铜缆上限 {LIMIT} m，预算用尽即告警。",
             "", "## 风险提示", ""]
    lines.extend("- **{level}** {id} {code} {message}".format(**a) for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")

    def table(title, rows, labels, keys):
        if not rows:
            return
        lines.extend(["", "## " + title, "", "|" + labels + "|", "|---" * len(keys.split()) + "|"])
        for row in rows:
            values = [row[k] for k in keys.split()]
            lines.append("|" + "|".join(fmt(v) if isinstance(v, D) else v or "无解" for v in values) + "|")

    table("光纤", report["fiber"], "编号|波长 nm|预留 dB|总损耗 dB|最弱 dBm|最强 dBm|灵敏余量 dB|过载余量 dB",
          "id wavelength_nm margin_db total_loss_db weak_dbm strong_dbm sensitivity_margin_db overload_margin_db")
    table("无线", report["wireless"], "编号|FSPL dB|RSSI dBm|目标 dBm|余量 dB",
          "id fspl_db rssi_dbm target_dbm margin_db")
    table("PoE 交换机", report["switches"], "编号|电压 V|预算 W|负载 W|送出 W|剩余 W",
          "id voltage_v budget_w pd_total_w pse_total_w remaining_w")
    for sw in report["switches"]:
        table("端口 " + sw["id"], sw["ports"], "编号|档位|线型|长度 m|负载 W|压降 V|线损 W|送出 W",
              "id standard cable length_m pd_w drop_v loss_w pse_w")
    return "\n".join(lines)


def demo():
    return dict(fiber=[dict(id="F1", wavelength_nm=1310, fiber_km=10, connectors=2,
                            splices=5, tx_dbm=-3, sensitivity_dbm=-20, overload_dbm=-2, min_loss_db=2),
                       dict(id="F2", wavelength_nm=1550, fiber_km=40, passive_db=14,
                            tx_dbm=1, sensitivity_dbm=-23, overload_dbm=-3, min_loss_db=18)],
                wireless=[dict(id="W1", distance_km=2, frequency_mhz=3500, tx_dbm=23,
                               tx_gain_dbi=12, rx_gain_dbi=5, cable_db=2, fade_db=10, target_dbm=-85)],
                switches=[dict(id="S1", budget_w=60, ports=[
                    dict(id="P1", standard="802.3at", cable="Cat5e", length_m=105, pd_w=22),
                    dict(id="P2", standard="802.3bt", cable="Cat6", length_m=80, pd_w=45)])])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 重复字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重告警返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_literal,
            parse_int=decimal_literal, parse_constant=decimal_literal, object_pairs_hook=unique_object)
        report = calculate(data)
        print(json.dumps(report, default=fmt, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
