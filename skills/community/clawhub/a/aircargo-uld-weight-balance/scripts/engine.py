#!/usr/bin/env python3
"""航空货运 ULD 装载与计费辅助预检。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "航空货运集装器（ULD）载重平衡、体积重计费核对与舱位重心（CG）包线安全审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供航空货运规划辅助预检。仅计算清单货载重心，非全机重心，非认证签派载重平衡表，不能作为最终审计或放行依据。"
HOLDS = ("forward", "aft", "bulk")
ZERO, HUNDRED = D(0), D(100)
DIVISOR, CUBE = D(6000), D(1000000)
CENT = D("0.01")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def raw_number(token):
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,9})?", token):
        raise ValueError("仅接受普通十进制数，整数最多18位，小数最多9位")
    return D(token)


def number(obj, key, *, signed=False, positive=False):
    value = obj[key]
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -9 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 18:
            raise ValueError(f"{key} 数值无效")
        n = value
    else:
        n = raw_number(str(value))
    if (positive and n <= ZERO) or (not signed and n < ZERO):
        raise ValueError(f"{key} 数值越界")
    return n or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse(text):
    return json.loads(text, parse_int=raw_number, parse_float=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


def fmt(n):
    s = format(n, "f") if n else "0"
    return s.rstrip("0").rstrip(".") if "." in s else s


def ratio(a, b):
    return fmt((a / b).quantize(D("0.000000001"), rounding=ROUND_HALF_UP))


def money(n):
    return n.quantize(CENT, rounding=ROUND_HALF_UP)


ULD_FIELDS = ("id type hold tare_kg net_cargo_kg max_gross_kg floor_area_m2 "
              "max_floor_kg_m2 length_cm width_cm height_cm capacity_m3 "
              "pivot_kg pivot_fee over_rate billed_fee")


def audit_unit(row, seen, threshold, alerts):
    fields(row, ULD_FIELDS)
    uid = row["id"]
    if not isinstance(uid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", uid):
        raise ValueError("ULD 编号无效")
    if uid in seen:
        raise ValueError("ULD 编号重复")
    seen.add(uid)
    if row["type"] not in ("LD3", "LD7", "PMC", "PAG") or row["hold"] not in HOLDS:
        raise ValueError("类型或舱位无效")
    values = {k: number(row, k, positive=k not in ("pivot_kg", "pivot_fee", "over_rate", "billed_fee"))
              for k in ULD_FIELDS.split()[3:]}
    if values["tare_kg"] > values["max_gross_kg"]:
        raise ValueError("皮重超过额定毛重")
    billed = values["billed_fee"]
    if billed != money(billed):
        raise ValueError("账单金额必须精确到分")
    net = values["net_cargo_kg"]
    gross = values["tare_kg"] + net
    area = values["floor_area_m2"]
    volume = values["length_cm"] * values["width_cm"] * values["height_cm"]
    capacity = values["capacity_m3"] * CUBE
    if volume > capacity:
        raise ValueError("货物体积超过可用容积")

    # 共用分母，避免循环小数在跨过基重或半分界点前被截断。
    charge = max(net * DIVISOR, volume)
    excess = max(ZERO, charge - values["pivot_kg"] * DIVISOR)
    expected = money((values["pivot_fee"] * DIVISOR + excess * values["over_rate"]) / DIVISOR)
    if gross > values["max_gross_kg"]:
        alerts.append(issue("ULD_OVERLOAD", uid, "毛重超过额定值"))
    if gross > area * values["max_floor_kg_m2"]:
        alerts.append(issue("FLOOR_OVERLOAD", uid, "平均地板载荷超限"))
    if billed != expected:
        alerts.append(issue("BILL_CONFLICT", uid, "账单与应付金额冲突"))
    if volume * HUNDRED < threshold * capacity:
        alerts.append(issue("LOW_CUBE", uid, "容积利用率偏低，建议复核合板机会", "WARNING"))

    return dict(id=uid, type=row["type"], hold=row["hold"], gross_kg=gross,
                max_gross_kg=values["max_gross_kg"], floor_kg_m2=ratio(gross, area),
                max_floor_kg_m2=values["max_floor_kg_m2"], volume_m3=volume / CUBE,
                capacity_m3=values["capacity_m3"], utilization_pct=ratio(volume * HUNDRED, capacity),
                volumetric_kg=ratio(volume, DIVISOR), chargeable_kg=ratio(charge, DIVISOR),
                pivot_kg=values["pivot_kg"], over_kg=ratio(excess, DIVISOR),
                expected_fee=expected, billed_fee=billed, difference=billed - expected)


def issue(code, target, message, level="CRITICAL"):
    return dict(level=level, code=code, target=target, message=message)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        return formatted(_calculate(data))


def formatted(value):
    if isinstance(value, D):
        return fmt(value)
    if isinstance(value, dict):
        return {k: formatted(v) for k, v in value.items()}
    if isinstance(value, list):
        return [formatted(v) for v in value]
    return value


def _calculate(data):
    fields(data, "holds envelope ulds", "low_cube_pct")
    fields(data["holds"], "forward aft bulk")
    env = data["envelope"]
    fields(env, "lemac_m mac_m forward_pct aft_pct")
    lemac = number(env, "lemac_m", signed=True)
    mac = number(env, "mac_m", positive=True)
    front = number(env, "forward_pct", signed=True)
    rear = number(env, "aft_pct", signed=True)
    threshold = number({"low_cube_pct": data.get("low_cube_pct", 60)}, "low_cube_pct")
    if front >= rear or threshold > HUNDRED:
        raise ValueError("重心包线或利用率阈值无效")
    if not isinstance(data["ulds"], list) or not 1 <= len(data["ulds"]) <= 10000:
        raise ValueError("ulds 必须包含 1 至 10000 条记录")
    seen, alerts = set(), []
    units = [audit_unit(row, seen, threshold, alerts) for row in data["ulds"]]
    holds = {}
    total = moment = ZERO
    for name in HOLDS:
        h = data["holds"][name]
        fields(h, "arm_m max_kg")
        arm = number(h, "arm_m", signed=True)
        limit = number(h, "max_kg", positive=True)
        weight = sum((u["gross_kg"] for u in units if u["hold"] == name), ZERO)
        holds[name] = dict(arm_m=arm, max_kg=limit, gross_kg=weight, moment_kg_m=weight * arm)
        total += weight
        moment += weight * arm
        if weight > limit:
            alerts.append(issue("HOLD_OVERLOAD", name, "舱位累计毛重超限"))
    if holds["forward"]["arm_m"] >= holds["aft"]["arm_m"]:
        raise ValueError("前舱力臂须小于后舱力臂")
    numerator = (moment - lemac * total) * HUNDRED
    denominator = total * mac
    if numerator < front * denominator:
        alerts.append(issue("CG_FORWARD", "cargo", "货载重心越过前限"))
    if numerator > rear * denominator:
        alerts.append(issue("CG_AFT", "cargo", "货载重心越过后限"))
    return dict(policy=POLICY, disclaimer=NOTICE, low_cube_pct=threshold, ulds=units,
                holds=holds, total_weight_kg=total, total_moment_kg_m=moment,
                cg_m=ratio(moment, total), cg_pct_mac=ratio(numerator, denominator),
                envelope=dict(lemac_m=lemac, mac_m=mac, forward_pct=front, aft_pct=rear),
                alerts=alerts)


def build_demo_data():
    base = dict(id="U1", type="LD3", hold="forward", tare_kg=80, net_cargo_kg=920,
                max_gross_kg=1500, floor_area_m2=2, max_floor_kg_m2=750,
                length_cm=150, width_cm=150, height_cm=120, capacity_m3=4,
                pivot_kg=800, pivot_fee=2000, over_rate=3, billed_fee=2360)
    return dict(holds=dict(forward=dict(arm_m=8, max_kg=3000),
                           aft=dict(arm_m=14, max_kg=1500), bulk=dict(arm_m=16, max_kg=800)),
                envelope=dict(lemac_m=10, mac_m=5, forward_pct=15, aft_pct=30),
                ulds=[base, dict(base, id="U2", hold="aft", net_cargo_kg=1520,
                                 height_cm=80, billed_fee=4100)])


def render_markdown(r):
    env = r["envelope"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"全部限值和费率均为{r['policy']}。合板提示阈值 {r['low_cube_pct']}%。",
             "", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} `{a['target']}` {a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 舱位与货载重心", "",
              f"总毛重 {r['total_weight_kg']} kg，总力矩 {r['total_moment_kg_m']} kg·m，"
              f"重心 {r['cg_m']} m，{r['cg_pct_mac']}% MAC，包线 [{env['forward_pct']}, {env['aft_pct']}]% MAC。",
              "", "|舱位|力臂 m|限重 kg|毛重 kg|力矩 kg·m|", "|---|---:|---:|---:|---:|"]
    for name, h in r["holds"].items():
        lines.append(f"|{name}|{h['arm_m']}|{h['max_kg']}|{h['gross_kg']}|{h['moment_kg_m']}|")
    for title, headers, keys in (
        ("装载", "类型|舱位|毛重 kg|限重 kg|地板 kg/m²|上限 kg/m²|体积 m³|容积 m³|利用率 %",
         "type hold gross_kg max_gross_kg floor_kg_m2 max_floor_kg_m2 volume_m3 capacity_m3 utilization_pct"),
        ("计费核对", "体积重 kg|计费重 kg|基重 kg|超基重 kg|应付|账单|账单减应付",
         "volumetric_kg chargeable_kg pivot_kg over_kg expected_fee billed_fee difference")):
        lines += ["", f"## {title}", "", f"|ULD|{headers}|", "|---|" + "---:|" * len(keys.split())]
        for u in r["ulds"]:
            lines.append(f"|`{u['id']}`|" + "|".join(u[k] for k in keys.split()) + "|")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = parse(raw.decode("utf-8-sig"))
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
