#!/usr/bin/env python3
"""洁净室环境确认记录辅助审计。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from math import isqrt
from pathlib import Path

TITLE = "制药/电子 GMP 洁净室 ISO 14644 悬浮粒子分级、压差梯度与换气次数（ACH）合规审计器"
POLICY = "全部限值和统计判据均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供设施质量辅助复核，不构成 GMP 认证或最终审计结论。"
CHANNELS = ("p05", "p50")
# ISO 14644-1:2015 表 1、EU GMP Annex 1 (2022) 表 1 的分级参考值。
I5 = (D("3520"), None)
I6 = (D("35200"), D("293"))
I7 = (D("352000"), D("2930"))
I8 = (D("3520000"), D("29300"))
CAPS = {"ISO5": (I5, I5), "ISO6": (I6, I6), "ISO7": (I7, I7), "ISO8": (I8, I8),
        "A": (I5, I5), "B": (I5, I7), "C": (I7, I8), "D": (I8, (None, None))}
ACH = dict(zip(CAPS, map(D, "240 90 30 15 240 60 30 15".split())))
# 单侧 Student t 分位数，按点数 2..9 排列。
T95 = tuple(map(D, "6.314 2.920 2.353 2.132 2.015 1.943 1.895 1.860".split()))
LOW, HIGH = D("0.36"), D("0.54")
DISPLAY_UNIT = D("0.000000000001")


class LimitConflict(ValueError):
    """现场补充值与同一粒径的预设限值不同。"""


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required or '无'}，可选 {optional or '无'}")


def rows(value, key, minimum=1):
    if not isinstance(value, list) or not minimum <= len(value) <= 10000:
        raise ValueError(f"{key} 须为含 {minimum} 至 10000 项的数组")
    return value


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿][A-Za-z0-9一-鿿_-]{0,47}", value):
        raise ValueError("标识符无效")
    return value


def number(value, key, *, signed=False, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 须为十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{key} 数字格式或位数无效")
    n = D(token)
    if (not signed and n < 0) or (positive and n <= 0):
        raise ValueError(f"{key} 超出允许范围")
    return n or D(0)


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def fmt(n):
    if n is None:
        return None
    n = n.quantize(DISPLAY_UNIT, rounding=ROUND_HALF_UP)
    return format(n, "f").rstrip("0").rstrip(".") if n else "0"


def ucl_for_display(total, n, spread, factor):
    # UCL = (total + √(t² × spread / (n−1))) / n。保留到第 13 位供 fmt 半入。
    # 放大后 total 为整数，根号项向下取整不改变最终整除 n 的商。
    scale = D(10) / DISPLAY_UNIT
    squared = factor * factor * spread * scale * scale
    root = D(isqrt(int(squared // (n - 1))))
    return ((total * scale + root) // n) / scale


def statistics(points, channel, cap, use_ucl, alert):
    values = [p[channel] for p in points]
    n = D(len(values))
    total = sum(values, D(0))
    mean = total / n
    sd = ucl = factor = None
    if cap is None:
        alert("NO_CAP", f"{channel} 无预设分级限值，需复核", "WARNING")
    else:
        for p in points:
            if p[channel] > cap:
                alert("POINT_HIGH", f"{p['id']} {channel} {fmt(p[channel])} > {fmt(cap)} 粒/m³")
    if n > 1:
        # n 倍离差平方和，避免先将循环小数均值舍入。
        spread = n * sum((v * v for v in values), D(0)) - total * total
        sd = (spread / (n * (n - 1))).sqrt()
        if use_ucl and n <= 9:
            factor = T95[len(values) - 2]
            ucl = ucl_for_display(total, n, spread, factor)
            if cap is not None:
                gap = n * cap - total
                if gap < 0 or factor * factor * spread > gap * gap * (n - 1):
                    alert("UCL_HIGH", f"{channel} UCL95 超过 {fmt(cap)} 粒/m³")
    return dict(cap=fmt(cap), mean=fmt(mean), sd=fmt(sd), t95=fmt(factor), ucl95=fmt(ucl))


def audit_room(room, today, use_ucl, alert):
    fields(room, "id grade state points pressure_pa supply_airflow_m3h room_volume_m3 "
           "recovery_min hepa_test hepa_due", "velocity_ms site_caps min_ach max_recovery_min")
    grade, state = room["grade"], room["state"]
    states = ("at_rest", "in_operation")
    if not isinstance(grade, str) or grade not in CAPS or state not in states:
        raise ValueError("等级或状态无效")
    caps = CAPS[grade][states.index(state)]
    site = room.get("site_caps", {})
    fields(site, "", "p05 p50")
    limits = {}
    for key, cap in zip(CHANNELS, caps):
        if key in site:
            supplied = number(site[key], key, positive=True)
            if cap is not None:
                if supplied != cap:
                    raise LimitConflict(f"{room['id']} {key} 现场补充值 {fmt(supplied)} 与已有分级限值 {fmt(cap)} 冲突")
                raise ValueError("现场补充值不得重复已有分级限值")
            cap = supplied
        limits[key] = cap
    if None not in limits.values() and limits["p50"] > limits["p05"]:
        raise ValueError("粒径限值次序错误")
    points = []
    seen = set()
    for p in rows(room["points"], "points"):
        fields(p, "id p05 p50")
        pid = identifier(p["id"])
        if pid in seen:
            raise ValueError("采样点重复")
        seen.add(pid)
        point = {key: number(p[key], key) for key in CHANNELS}
        if point["p50"] > point["p05"]:
            raise ValueError("累计浓度次序错误")
        points.append(dict(id=pid, **point))
    stats = {k: statistics(points, k, limits[k], use_ucl, alert) for k in CHANNELS}
    pressure = number(room["pressure_pa"], "pressure_pa", signed=True)
    speed = None
    if grade == "A":
        speed = number(room.get("velocity_ms"), "velocity_ms")
        if not LOW <= speed <= HIGH:
            alert("VELOCITY", "A级单向流风速越界")
    elif "velocity_ms" in room:
        raise ValueError("velocity_ms 仅适用于 A 级")
    supply = number(room["supply_airflow_m3h"], "supply_airflow_m3h")
    volume = number(room["room_volume_m3"], "room_volume_m3", positive=True)
    minimum = number(room.get("min_ach", ACH[grade]), "min_ach", positive=True)
    if supply < volume * minimum:
        alert("ACH_LOW", "换气次数低于下限")
    recovery = number(room["recovery_min"], "recovery_min")
    maximum = number(room.get("max_recovery_min", 20), "max_recovery_min", positive=True)
    if recovery > maximum:
        alert("RECOVERY_SLOW", "恢复时间超过上限")
    test, due = day(room["hepa_test"]), day(room["hepa_due"])
    if test > today or test >= due:
        raise ValueError("HEPA 测试日期晚于审计日或不早于到期日")
    if today > due:
        alert("HEPA_OVERDUE", "HEPA 完整性测试逾期")
    elif today == due:
        alert("HEPA_DUE", "HEPA 完整性测试今日到期", "WARNING")
    return dict(id=room["id"], grade=grade, state=state, point_count=len(points),
                particles=stats, pressure_pa=fmt(pressure), velocity_ms=fmt(speed),
                ach=fmt(supply / volume), min_ach=fmt(minimum), recovery_min=fmt(recovery),
                max_recovery_min=fmt(maximum), hepa_test=str(test), hepa_due=str(due))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "audit_date rooms pairs", "use_ucl95")
    today = day(data["audit_date"])
    use = data.get("use_ucl95", True)
    if type(use) is not bool:
        raise ValueError("use_ucl95 须为布尔值")
    rooms, pairs, alerts = {}, [], []

    def reporter(target):
        def alert(code, message, level="CRITICAL"):
            alerts.append(dict(level=level, target=target, code=code, message=message))
        return alert

    for room in rows(data["rooms"], "rooms"):
        rid = identifier(room.get("id") if isinstance(room, dict) else None)
        if rid in rooms:
            raise ValueError("房间重复")
        rooms[rid] = audit_room(room, today, use, reporter(rid))
    if len({room["state"] for room in rooms.values()}) > 1:
        raise ValueError("同批房间的 state 须一致，静态和动态工况请分批输入")
    seen, covered = set(), set()
    for pair in rows(data["pairs"], "pairs", 0):
        fields(pair, "room adjacent direction", "min_pa")
        a, b = identifier(pair["room"]), identifier(pair["adjacent"])
        edge = frozenset((a, b))
        direction = pair["direction"]
        if a == b or edge in seen or not edge <= rooms.keys() or direction not in ("positive", "negative"):
            raise ValueError("邻接关系或压差方向无效，禁止自连、重复及未知房间")
        seen.add(edge)
        covered.update(edge)
        first, second = rooms[a], rooms[b]
        default = 10 if first["grade"] == second["grade"] else 15
        minimum = number(pair.get("min_pa", default), "min_pa", positive=True)
        delta = D(first["pressure_pa"]) - D(second["pressure_pa"])
        gradient = delta if direction == "positive" else -delta
        alert = reporter(f"{a}/{b}")
        if gradient < 0:
            alert("REVERSAL", "压差反向，存在污染风险")
        elif gradient < minimum:
            alert("GRADIENT_LOW", "定向压差不足")
        pairs.append(dict(room=a, adjacent=b, direction=direction, delta_pa=fmt(delta),
                          gradient_pa=fmt(gradient), min_pa=fmt(minimum)))
    if len(rooms) > 1 and covered != rooms.keys():
        raise ValueError("多房间时每间须提供邻接关系")
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, audit_date=str(today),
                use_ucl95=use, velocity_range_ms=[fmt(LOW), fmt(HIGH)],
                rooms=list(rooms.values()), pairs=pairs, alerts=alerts)


def build_demo_data():
    base = dict(state="at_rest", supply_airflow_m3h=3000, room_volume_m3=100,
                recovery_min=18, hepa_test="2025-01-01", hepa_due="2026-01-01")
    a = dict(base, id="R1", grade="A", pressure_pa=10, velocity_ms="0.54",
             points=[dict(id="P1", p05=3000, p50=0), dict(id="P2", p05=3521, p50=1)])
    b = dict(base, id="R2", grade="C", pressure_pa=25,
             points=[dict(id="P1", p05=20000, p50=200), dict(id="P2", p05=21000, p50=220)])
    b["hepa_due"] = "2026-02-01"
    return dict(audit_date="2026-01-02", rooms=[a, b],
                pairs=[dict(room="R1", adjacent="R2", direction="positive")])


def render_markdown(r):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "", f"审计日 {r['audit_date']}，"
             f"内部 UCL95 {'启用' if r['use_ucl95'] else '关闭'}，A级风速 0.36–0.54 m/s。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['target']} {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    for room in r["rooms"]:
        lines += ["", f"## {room['id']} · {room['grade']} · {room['state']}", "",
                  f"{room['point_count']} 点，浓度单位为粒/m³，— 表示未设定或不适用。", "",
                  "|粒径|上限|均值|样本 SD|t|UCL95|", "|---|---:|---:|---:|---:|---:|"]
        for key, size in zip(CHANNELS, ("0.5", "5.0")):
            stats = room["particles"][key]
            lines.append(f"|≥{size} μm|" + "|".join(v or "—" for v in stats.values()) + "|")
        lines += ["", f"压力 {room['pressure_pa']} Pa，风速 {room['velocity_ms'] or '—'} m/s，"
                  f"ACH {room['ach']}（下限 {room['min_ach']}），"
                  f"恢复 {room['recovery_min']} 分钟（上限 {room['max_recovery_min']}）。",
                  "", f"HEPA 测试 {room['hepa_test']}，到期 {room['hepa_due']}。"]
    lines += ["", "## 压差梯度（Pa）", ""]
    for p in r["pairs"]:
        lines.append("- {room}/{adjacent} {direction}，原始差 {delta_pa}，定向差 {gradient_pa}，下限 {min_pa}".format(**p))
    if not r["pairs"]:
        lines.append("单室无邻接检查。")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 键")
    return obj


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw):
        raise ValueError("禁止指数及非有限数字")
    # 在 Decimal 转换前检查原始数字的位数。
    number(raw, "JSON", signed=True)
    return D(raw)


def check_controls(value):
    if isinstance(value, str):
        if re.search(r"[\x00-\x1f\x7f-\x9f]", value):
            raise ValueError("JSON 字符串不得含控制字符")
    elif isinstance(value, dict):
        for key, item in value.items():
            check_controls(key)
            check_controls(item)
    elif isinstance(value, list):
        for item in value:
            check_controls(item)


def parse_json(raw):
    data = json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)
    check_controls(data)
    return data


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if str(args.input) == "-" else args.input.read_bytes()
            data = parse_json(raw.decode("utf-8-sig"))
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except LimitConflict as exc:
        print(f"[ERROR] 限值冲突，{exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
