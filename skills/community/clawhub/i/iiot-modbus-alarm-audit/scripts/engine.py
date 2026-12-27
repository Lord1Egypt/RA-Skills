#!/usr/bin/env python3
"""工业物联网点表与报警治理离线复算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "工业物联网多协议点位表校验、分级报警阈值冲突与误报核销复算器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助筛查，不构成最终审计结论或现场调参授权。"
WIDTH = {"INT16": D(1), "UINT16": D(1), "INT32": D(2), "UINT32": D(2),
         "FLOAT32": D(2), "FLOAT64": D(4)}
COMMON = "id gateway protocol data_type scale sample_s limits alarms false_alarms mute_s"
LIMITS = "min LL L H HH max"
DEFAULTS = dict(false_pct="5", mute_s="1800", scale_min="0.000001", scale_max="1000000")


def number(value, key, *, positive=False, integer=False, signed=False):
    if type(value) not in (str, int, D) or (
        isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,15}(?:\.[0-9]{1,9})?", value)
    ):
        raise ValueError(f"{key} 需要十进制数")
    n = D(value)
    if (not n.is_finite() or n.copy_abs() >= D("1000000000000000")
            or n.as_tuple().exponent < -9 or (not signed and n < 0)
            or (positive and n <= 0) or (integer and n != n.to_integral_value())):
        raise ValueError(f"{key} 数值越界或精度不符")
    return n if n else D(0)


def fixed(n):
    return format(n if n else D(0), "f")


def fields(row, required, optional=""):
    keys = set(required.split())
    if not isinstance(row, dict) or not keys <= row.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def rows(items, key):
    if not isinstance(items, list) or not 1 <= len(items) <= 10000:
        raise ValueError(f"{key} 须有 1 至 10000 条记录")
    seen = set()
    for row in items:
        name = row.get("id") if isinstance(row, dict) else None
        if not isinstance(name, str) or not re.fullmatch("[A-Za-z0-9_-]{1,64}", name):
            raise ValueError(f"{key} 标识无效")
        if name in seen:
            raise ValueError(f"{key} 标识重复 {name}")
        seen.add(name)
        yield name, row


def policy(raw):
    fields(raw, "", " ".join(DEFAULTS))
    p = {k: number(raw.get(k, v), k) for k, v in DEFAULTS.items()}
    if p["false_pct"] > 100 or not 0 < p["scale_min"] <= p["scale_max"]:
        raise ValueError("误报率上限或缩放范围无效")
    return p


def check_mapping(row, name, registers, topics, flag):
    dtype = row["data_type"]
    if not isinstance(dtype, str) or not dtype.strip():
        raise ValueError("data_type 须为非空字符串")
    width = WIDTH.get(dtype)
    if width is None:
        flag("DATA_TYPE", "数据类型不受支持")
    if row["protocol"] == "MQTT":
        topic = row["topic"]
        if (not isinstance(topic, str) or not topic.strip() or len(topic.encode()) > 65535
                or re.search(r"[+#\x00-\x1f\x7f-\x9f]", topic)):
            raise ValueError("MQTT 发布主题无效")
        owner = topics.setdefault(topic, name)
        if owner != name:
            flag("TOPIC_DUPLICATE", f"主题与 {owner} 重复")
        return

    unit = number(row["unit"], "unit", integer=True)
    start = number(row["address"], "address", integer=True)
    if row["area"] not in ("holding", "input"):
        raise ValueError("area 限 holding/input")
    if not 1 <= unit <= 247:
        flag("UNIT_RANGE", "从站号超出拟议范围 1 至 247")
    if start > 65535 or (width and start + width > 65536):
        flag("ADDRESS_RANGE", "寄存器起点或末地址越界")
    if width is None:
        return
    group = (row["protocol"], row["gateway"], unit, row["area"])
    address = start
    conflicts = {}
    while address < start + width:
        owner = registers.setdefault((group, address), name)
        if owner != name:
            conflicts.setdefault(owner, address)
        address += D(1)
    for other, addr in conflicts.items():
        flag("REGISTER_OVERLAP", f"与 {other} 重叠，首个重叠地址 {fixed(addr)}")


def audit_sensor(row, name, gateways, p, registers, topics, alerts):
    if row.get("protocol") not in ("MQTT", "MODBUS_RTU", "MODBUS_TCP"):
        raise ValueError("protocol 无效")
    suffix = "topic" if row["protocol"] == "MQTT" else "unit area address"
    fields(row, COMMON + " " + suffix)
    gateway = row["gateway"]
    if not isinstance(gateway, str) or gateway not in gateways:
        raise ValueError(f"{name} 引用未知网关")

    def flag(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, scope="sensor", id=name, code=code, message=message))

    check_mapping(row, name, registers, topics, flag)
    scale = number(row["scale"], "scale", signed=True)
    if not p["scale_min"] <= scale <= p["scale_max"]:
        flag("SCALE_RANGE", f"缩放系数 {fixed(scale)} 越界")
    if number(row["sample_s"], "sample_s", positive=True) >= gateways[gateway]:
        flag("SAMPLE_TIMEOUT", "采样周期必须短于离线超时")
    limits = row["limits"]
    fields(limits, LIMITS)
    low, ll, lower, upper, hh, high = values = [
        number(limits[k], k, signed=True) for k in LIMITS.split()]
    if not ll < lower < upper < hh:
        flag("LIMIT_ORDER", "阈值须满足 LL < L < H < HH")
    if low >= high or any(not low <= n <= high for n in values[1:-1]):
        flag("PHYSICAL_RANGE", "物理量程无效或阈值超出量程")

    total = number(row["alarms"], "alarms", integer=True)
    false = number(row["false_alarms"], "false_alarms", integer=True)
    mute = number(row["mute_s"], "mute_s")
    if mute > p["mute_s"]:
        flag("MUTE_OVERRUN", "维护旁路持续时间超过允许窗口")
    rate = None
    advice = "维持监测"
    if false > total:
        flag("COUNT_CONFLICT", "已核销误报数超过报警总数")
        advice = "先核对核销台账"
    elif not total:
        advice = "无报警样本，暂不评估"
    else:
        numerator = false * D(100)
        rate = format((numerator / total).quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")
        if numerator > total * p["false_pct"]:
            flag("FALSE_RATE", "未舍入误报率超过上限", "WARNING")
            advice = "复核核销证据、量程与标定，回放历史数据后人工评估阈值"
    return dict(id=name, gateway=gateway, protocol=row["protocol"], alarms=fixed(total),
                false_alarms=fixed(false), false_pct=rate, mute_s=fixed(mute), advice=advice)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        fields(data, "gateways sensors", "policy")
        p = policy(data.get("policy", {}))
        gateways, registers, topics = {}, {}, {}
        alerts, results, sensors = [], [], []
        for name, row in rows(data["gateways"], "gateways"):
            fields(row, "id timeout_s max_gap_s")
            timeout = number(row["timeout_s"], "timeout_s", positive=True)
            gap = number(row["max_gap_s"], "max_gap_s", positive=True)
            if gap > 604800:
                raise ValueError("max_gap_s 超过七天窗口")
            gateways[name] = timeout
            ok = gap <= timeout
            results.append(dict(id=name, timeout_s=fixed(timeout), max_gap_s=fixed(gap), sla_ok=ok))
            if not ok:
                alerts.append(dict(level="CRITICAL", scope="gateway", id=name,
                                   code="HEARTBEAT_SLA", message="7×24 小时最大心跳间隔超过离线超时"))
        for name, row in rows(data["sensors"], "sensors"):
            sensors.append(audit_sensor(row, name, gateways, p, registers, topics, alerts))
        return dict(title=TITLE, policy_tag=TAG, disclaimer=NOTICE,
                    policy={k: fixed(v) for k, v in p.items()}, gateways=results,
                    sensors=sensors, alerts=alerts)


def build_demo_data():
    base = dict(gateway="G1", protocol="MODBUS_RTU", data_type="FLOAT32", scale="0.1",
                sample_s=10, limits=dict(min=0, LL=5, L=10, H=80, HH=90, max=100),
                alarms=20, false_alarms=1, mute_s=0)
    return dict(gateways=[dict(id="G1", timeout_s=60, max_gap_s=45),
                          dict(id="G2", timeout_s=60, max_gap_s=65)],
                sensors=[dict(base, id="P1", unit=1, area="holding", address=10),
                         dict(base, id="P2", gateway="G2", protocol="MQTT", topic="line/p2",
                              limits=dict(base["limits"], H=90), mute_s=1801, false_alarms=3)])


def render_markdown(r):
    p = r["policy"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"全部阈值及参数均为{TAG}。",
             f"误报率上限 {p['false_pct']}%，旁路上限 {p['mute_s']} 秒，"
             f"缩放范围 [{p['scale_min']}, {p['scale_max']}]。", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['scope']}/{a['id']} {a['message']}"
                 for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 网关 7×24 小时心跳", "", "|网关|最大间隔（秒）|超时（秒）|SLA|",
              "|---|---:|---:|---|"]
    for g in r["gateways"]:
        lines.append(f"|{g['id']}|{g['max_gap_s']}|{g['timeout_s']}|"
                     f"{'达标' if g['sla_ok'] else '超时'}|")
    lines += ["", "## 误报核销与复校建议", "", "|点位|网关|协议|误报/总数|误报率|旁路（秒）|建议|",
              "|---|---|---|---:|---:|---:|---|"]
    for s in r["sensors"]:
        rate = s["false_pct"] + "%" if s["false_pct"] is not None else "不可计算"
        lines.append(f"|{s['id']}|{s['gateway']}|{s['protocol']}|{s['false_alarms']}/"
                     f"{s['alarms']}|{rate}|{s['mute_s']}|{s['advice']}|")
    return "\n".join(lines)


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def literal(token):
    return number(token, "JSON 数值", signed=True)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=literal, parse_float=literal,
            parse_constant=literal, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
