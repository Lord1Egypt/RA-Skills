#!/usr/bin/env python3
"""智慧温室气候、积温与水肥核算。"""

import argparse
import json
import re
import sys
from datetime import date, datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from itertools import combinations
from pathlib import Path

TITLE = "智慧温室大棚饱和水汽压差（VPD）、生长度日（GDD）与水肥一体化 NPK 配方平衡核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供农艺辅助核算，非最终审计或施肥指令。作物阈值、盐成分与实测值须人工复核。"
ELEMENTS = ("N", "P", "K", "Ca", "Mg")
ZERO, HUNDRED = D(0), D(100)
LOW, HIGH = D("0.4"), D("1.6")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段不符，必填 {required}，可选 {optional or '无'}")


def rows(value, name, limit=10000):
    if not isinstance(value, list) or not 1 <= len(value) <= limit:
        raise ValueError(f"{name} 应为含 1 至 {limit} 条记录的数组")
    return value


def number(v, key, low="0", high="10000"):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(v, str) and not re.fullmatch(r"-?[0-9]{1,8}(?:\.[0-9]{1,6})?", v):
        raise ValueError(f"{key} 数字格式无效")
    n = D(v)
    if not n.is_finite() or n.as_tuple().exponent < -6 or not D(low) <= n <= D(high):
        raise ValueError(f"{key} 须在 {low} 至 {high}，最多六位小数")
    return n or ZERO


def temp(row, key):
    return number(row[key], key, "-50", "70")


def fmt(n):
    rounded = n.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def alert(alerts, code, message, level="CRITICAL"):
    alerts.append(dict(level=level, code=code, message=message))


def svp(t):
    return D("0.61078") * (D("17.27") * t / (t + D("237.3"))).exp()


def check_vpd(value, kind, stamp, alerts):
    if value < LOW:
        alert(alerts, kind + "_LOW", f"{stamp} {kind} VPD 低于 0.4 kPa，有霉菌风险")
    elif value > HIGH:
        alert(alerts, kind + "_HIGH", f"{stamp} {kind} VPD 高于 1.6 kPa，有气孔关闭风险", "WARN")


def climate(logs, alerts):
    result = []
    previous = None
    for row in rows(logs, "sensors"):
        fields(row, "time air_c leaf_c rh_pct")
        stamp = row["time"]
        if not isinstance(stamp, str) or not re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}", stamp):
            raise ValueError("time 格式错误")
        instant = datetime.fromisoformat(stamp)
        if previous and instant <= previous:
            raise ValueError("time 必须严格递增")
        previous = instant
        air, leaf = temp(row, "air_c"), temp(row, "leaf_c")
        rh = number(row["rh_pct"], "rh_pct", "0.000001", "100")
        sat = svp(air)
        actual = sat * (rh / HUNDRED)
        air_vpd, leaf_vpd = sat - actual, svp(leaf) - actual
        gamma = (actual / D("0.61078")).ln()
        dew = air if rh == HUNDRED else D("237.3") * gamma / (D("17.27") - gamma)
        check_vpd(air_vpd, "AIR", stamp, alerts)
        check_vpd(leaf_vpd, "LEAF", stamp, alerts)
        if leaf_vpd <= ZERO:
            alert(alerts, "CONDENSATION", f"{stamp} 叶温不高于露点，有结露风险")
        result.append(dict(time=stamp, svp_kpa=fmt(sat), actual_kpa=fmt(actual),
                           air_vpd_kpa=fmt(air_vpd), leaf_vpd_kpa=fmt(leaf_vpd),
                           dew_c=fmt(dew), margin_c=fmt(leaf - dew)))
    return result


def thermal(g):
    fields(g, "base_c cap_c days flowering harvest")
    base, cap = temp(g, "base_c"), temp(g, "cap_c")
    flower, harvest = (number(g[k], k, "0.000001", "1000000") for k in ("flowering", "harvest"))
    if base >= cap or flower >= harvest:
        raise ValueError("须满足 base_c < cap_c 且 flowering < harvest")
    milestones = {k: dict(target=fmt(t), reached_on=None)
                  for k, t in (("flowering", flower), ("harvest", harvest))}
    total = ZERO
    daily = []
    previous = None
    for row in rows(g["days"], "days"):
        fields(row, "date min_c max_c")
        day = row["date"]
        if not isinstance(day, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
            raise ValueError("date 格式错误")
        current = date.fromisoformat(day)
        if previous and (current - previous).days != 1:
            raise ValueError("days 须逐日连续递增")
        previous = current
        lo, hi = temp(row, "min_c"), temp(row, "max_c")
        if lo > hi:
            raise ValueError("min_c 不得超过 max_c")
        gain = max(ZERO, (min(hi, cap) + max(lo, base)) / D(2) - base)
        total += gain
        daily.append(dict(date=day, gdd=fmt(gain), cumulative=fmt(total)))
        for item in milestones.values():
            if item["reached_on"] is None and total >= D(item["target"]):
                item["reached_on"] = day
    for item in milestones.values():
        item["remaining"] = fmt(max(ZERO, D(item["target"]) - total))
    return dict(base_c=fmt(base), cap_c=fmt(cap), days=daily, total=fmt(total), milestones=milestones)


def determinant(matrix):
    if len(matrix) == 1:
        return matrix[0][0]
    value = ZERO
    for j, x in enumerate(matrix[0]):
        if x:
            minor = [r[:j] + r[j+1:] for r in matrix[1:]]
            value += (-x if j % 2 else x) * determinant(minor)
    return value


def solve(columns, needs):
    # A nonnegative feasible blend has an independent support of at most five salts.
    # Cross multiplication keeps sign and consistency tests exact before division.
    count = len(columns)
    if not any(needs):
        return [ZERO] * count
    rhs = [x * HUNDRED for x in needs]
    for size in range(1, min(5, count) + 1):
        for subset in combinations(range(count), size):
            matrix = [[columns[j][i] for j in subset] for i in range(5)]
            for indices in combinations(range(5), size):
                square = [matrix[i] for i in indices]
                den = determinant(square)
                if not den:
                    continue
                nums = [determinant([matrix[i][:j] + [rhs[i]] + matrix[i][j+1:]
                                     for i in indices]) for j in range(size)]
                if all(n and (n > ZERO) == (den > ZERO) for n in nums) and all(
                        sum((x * n for x, n in zip(row, nums)), ZERO) == goal * den
                        for row, goal in zip(matrix, rhs)):
                    weights = [ZERO] * count
                    for j, n in zip(subset, nums):
                        weights[j] = n / den
                    return weights
                break
    return None


def fertigation(f, alerts):
    fields(f, "target_ppm salts ec", "water_ppm")
    ec = f["ec"]
    fields(ec, "min max measured")
    low, high, measured = (number(ec[k], k, "0", "100") for k in ("min", "max", "measured"))
    if not ZERO < low <= high:
        raise ValueError("EC 须满足 0 < min ≤ max")
    if not low <= measured <= high:
        alert(alerts, "EC_RANGE", "实测 EC 超出目标区间", "WARN")
    target = f["target_ppm"]
    water = f.get("water_ppm", dict.fromkeys(ELEMENTS, ZERO))
    for obj in (target, water):
        fields(obj, "N P K Ca Mg")
    goals = [number(target[k], k) for k in ELEMENTS]
    background = [number(water[k], k) for k in ELEMENTS]
    salts = rows(f["salts"], "salts", 8)
    columns, seen = [], set()
    for salt in salts:
        fields(salt, "id tank pct sulfate phosphate")
        key = salt["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", key) or key in seen:
            raise ValueError("盐 id 格式错误或重复")
        seen.add(key)
        if salt["tank"] not in ("A", "B") or any(
                type(salt[k]) is not bool for k in ("sulfate", "phosphate")):
            raise ValueError("须指定 A/B 罐和布尔型离子标记")
        pct = salt["pct"]
        fields(pct, "", "N P K Ca Mg")
        col = [number(pct.get(k, ZERO), k, "0", "100") for k in ELEMENTS]
        if not ZERO < sum(col, ZERO) <= HUNDRED:
            raise ValueError("元素质量百分数合计须大于 0 且不超过 100")
        columns.append(col)
    weights = solve(columns, [a - b for a, b in zip(goals, background)])
    report = dict(target_ppm=dict(zip(ELEMENTS, map(fmt, goals))),
                  water_ppm=dict(zip(ELEMENTS, map(fmt, background))),
                  ec=dict(min=fmt(low), max=fmt(high), measured=fmt(measured)),
                  doses=None, delivered_ppm=None)
    if weights is None:
        alert(alerts, "MASS_CONFLICT", "无非负精确配方，暂停配量与同罐核查")
        return report
    report["doses"] = [dict(id=s["id"], tank=s["tank"], g_per_1000l=fmt(w))
                       for s, w in zip(salts, weights)]
    for tank in ("A", "B"):
        active = [(s, c) for s, c, w in zip(salts, columns, weights) if w and s["tank"] == tank]
        if any(c[3] for s, c in active):
            for ion in ("sulfate", "phosphate"):
                if any(s[ion] for s, c in active):
                    alert(alerts, "CA_" + ion.upper(), f"{tank} 罐钙与 {ion} 共存，有沉淀风险")
    # Recompute from the displayed doses, including rounding.
    report["delivered_ppm"] = {
        k: fmt(background[i] + sum((D(d["g_per_1000l"]) * c[i]
                                   for d, c in zip(report["doses"], columns)), ZERO) / HUNDRED)
        for i, k in enumerate(ELEMENTS)}
    if report["delivered_ppm"] != report["target_ppm"] or any(
            w and d["g_per_1000l"] == "0" for w, d in zip(weights, report["doses"])):
        alert(alerts, "DOSE_PRECISION", "显示精度不足以表达配方，请复核")
    return report


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 90
        ctx.rounding = ROUND_HALF_UP
        fields(data, "sensors gdd fertigation")
        alerts = []
        return dict(policy=POLICY, disclaimer=NOTICE, vpd_low_kpa=fmt(LOW), vpd_high_kpa=fmt(HIGH),
                    sensors=climate(data["sensors"], alerts), gdd=thermal(data["gdd"]),
                    fertigation=fertigation(data["fertigation"], alerts), alerts=alerts)


def build_demo_data():
    def salt(key, tank, pct, sulfate=False, phosphate=False):
        return dict(id=key, tank=tank, pct=pct, sulfate=sulfate, phosphate=phosphate)

    return dict(
        sensors=[dict(time="2026-04-01T06:00:00", air_c=20, leaf_c=18, rh_pct=95),
                 dict(time="2026-04-01T09:00:00", air_c=24, leaf_c=23, rh_pct=65),
                 dict(time="2026-04-01T12:00:00", air_c=30, leaf_c=29, rh_pct=45)],
        gdd=dict(base_c=10, cap_c=30, flowering=350, harvest=900,
                 days=[dict(date="2026-04-01", min_c=18, max_c=32),
                       dict(date="2026-04-02", min_c=16, max_c=28)]),
        fertigation=dict(target_ppm=dict(N=189, P=46, K=213, Ca=190, Mg=49),
                         ec=dict(min="1.6", max="2.4", measured="2.1"),
                         salts=[salt("CaN", "A", dict(N="15.5", Ca=19)),
                                salt("MKP", "B", dict(P=23, K=28), phosphate=True),
                                salt("MgS", "A", dict(Mg="9.8"), sulfate=True),
                                salt("KN", "B", dict(N="13.6", K=38)),
                                salt("KS", "B", dict(K=40), sulfate=True)]))


def render_markdown(r):
    g, f = r["gdd"], r["fertigation"]
    lines = [f"# {TITLE}", "", f"全部目标与阈值均为{r['policy']}。{r['disclaimer']}", "",
             "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 温室微气候", "",
              f"VPD 目标 {r['vpd_low_kpa']} 至 {r['vpd_high_kpa']} kPa。压力单位 kPa，温度单位 ℃。",
              "", "|时间|空气饱和压|实际压|空气 VPD|叶片 VPD|露点|叶温余量|", "|---|---:|---:|---:|---:|---:|---:|"]
    lines.extend("|" + "|".join(row.values()) + "|" for row in r["sensors"])
    lines += ["", "## 生长度日", "", f"基温 {g['base_c']} ℃，上限 {g['cap_c']} ℃，累计 {g['total']} ℃·日。",
              "", "|日期|当日|累计|", "|---|---:|---:|"]
    lines.extend("|" + "|".join(row.values()) + "|" for row in g["days"])
    lines.append("")
    for name, item in g["milestones"].items():
        label = "开花" if name == "flowering" else "采收"
        lines.append(f"- {label}目标 {item['target']}，尚差 {item['remaining']}，{item['reached_on'] or '未达到'}")
    ec = f["ec"]
    lines += ["", "## 水肥核算", "", f"EC 实测 {ec['measured']}，目标 {ec['min']} 至 {ec['max']} mS/cm。",
              "", "|元素|目标 ppm|原水 ppm|回算 ppm|", "|---|---:|---:|---:|"]
    for k in ELEMENTS:
        value = f["delivered_ppm"][k] if f["delivered_ppm"] else "—"
        lines.append(f"|{k}|{f['target_ppm'][k]}|{f['water_ppm'][k]}|{value}|")
    if f["doses"]:
        lines += ["", "|盐 ID|母液罐|克/1000 L 终液|", "|---|---|---:|"]
        lines.extend(f"|`{d['id']}`|{d['tank']}|{d['g_per_1000l']}|" for d in f["doses"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=D, parse_float=D,
            parse_constant=D, object_pairs_hook=unique_object)
        r = calculate(data)
        print(json.dumps(r, ensure_ascii=False, indent=2, allow_nan=False)
              if args.format == "json" else render_markdown(r))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in r["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
