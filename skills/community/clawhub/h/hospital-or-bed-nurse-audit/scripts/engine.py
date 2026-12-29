#!/usr/bin/env python3
"""医院手术室接台周转、病床使用率与护患比/排班合规核验器。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "医院手术室接台周转、病床使用率与护患比/排班合规核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作医院运营辅助核验，不构成临床建议或最终审计结论。请复核适用的法定标准。"
ZERO, HUNDRED = D("0"), D("100")
LIMIT = D("999999999")
DEFAULTS = dict(ICU="2", NICU="2", General="8", ER="4")
WARN_MIN, CRIT_MIN = D("30"), D("45")
LOW, HIGH = D("70"), D("95")
WINDOW = D("90")


class ValueConflict(ValueError):
    """各字段单独有效，但取值互相矛盾。"""


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, key, *, positive=False, fractional=False, maximum=LIMIT):
    if isinstance(value, bool) or not isinstance(value, (D, int, str)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 数值格式无效")
    n = D(value)
    if (not n.is_finite() or not ZERO <= n <= maximum or n.as_tuple().exponent < -6
            or (positive and not n) or (not fractional and n != n.to_integral_value())):
        raise ValueError(f"{key} 数值越界或精度无效")
    return n or ZERO


def fixed(n):
    rounded = n.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(abs(rounded) if not rounded else rounded, "f")


def exact(n):
    return format(n.normalize(), "f")


def divide(total, count):
    return fixed(total / count) if count else None


def records(rows, keys, seen, optional=""):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("数组须有 1 至 1000 条记录")
    for row in rows:
        fields(row, "id " + keys, optional)
        uid = row["id"]
        if not isinstance(uid, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", uid):
            raise ValueError("id 格式无效")
        if uid in seen:
            raise ValueError(f"重复 id {uid}")
        seen.add(uid)
        yield row


def minute(value):
    if not isinstance(value, str) or not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
        raise ValueError("时间须为 HH:MM")
    return D(value[:2]) * D("60") + D(value[3:])


def turnover_alert(minutes, count, uid, alert):
    if minutes > CRIT_MIN * count:
        alert("CRITICAL", "TURNOVER", uid)
    elif minutes > WARN_MIN * count:
        alert("WARN", "TURNOVER", uid)


def operating(blocks, seen, alert):
    capacity = used = overtime = gaps = pairs = ZERO
    starts = timely = scheduled = cancelled = ZERO
    for block in records(blocks, "start end cases", seen):
        start, end = minute(block["start"]), minute(block["end"])
        if end <= start:
            raise ValueError("黄金时段起止倒置或相同")
        capacity += end - start
        previous = planned = None
        for case in records(block["cases"], "scheduled", seen, "in out"):
            target = minute(case["scheduled"])
            if planned is not None and target <= planned:
                raise ValueError("计划时间须严格递增")
            planned = target
            scheduled += D("1")
            if "in" not in case and "out" not in case:
                cancelled += D("1")
                continue
            fields(case, "id scheduled in out")
            begin, finish = minute(case["in"]), minute(case["out"])
            if finish <= begin or (previous is not None and begin < previous):
                raise ValueError("手术时间倒置、重叠或时长为零")
            if previous is None:
                starts += D("1")
                if begin <= target:
                    timely += D("1")
            else:
                gap = begin - previous
                gaps += gap
                pairs += D("1")
                turnover_alert(gap, D("1"), case["id"], alert)
            previous = finish
            used += max(ZERO, min(end, finish) - max(start, begin))
            overtime += max(ZERO, finish - max(end, begin))
    turnover_alert(gaps, pairs, "总计", alert)
    return dict(fcots_pct=divide(timely * HUNDRED, starts),
                prime_utilization_pct=divide(used * HUNDRED, capacity),
                avg_turnover_min=divide(gaps, pairs),
                overtime_hours=divide(overtime, D("60")),
                cancelled_pct=divide(cancelled * HUNDRED, scheduled))


def ward(row, alert):
    uid = row["id"]
    days = number(row["days"], "days", positive=True)
    capacity = number(row["available_bed_days"], "available_bed_days", positive=True)
    used = number(row["inpatient_bed_days"], "inpatient_bed_days")
    exits = number(row["discharges"], "discharges")
    stay = number(row["discharged_stay_days"], "discharged_stay_days")
    if not exits and stay:
        raise ValueConflict("无出院人次却有出院住院日")
    if used > capacity:
        alert("CRITICAL", "OVER_CAPACITY", uid)
    elif used * HUNDRED > HIGH * capacity:
        alert("CRITICAL", "CROWDED", uid)
    elif days >= WINDOW and used * HUNDRED < LOW * capacity:
        alert("WARN", "LOW_USE", uid)
    return dict(id=uid, occupancy_pct=divide(used * HUNDRED, capacity),
                alos_days=divide(stay, exits), interval_days=divide(capacity - used, exits))


def shift(row, limits, alert):
    unit = row["unit"]
    if not isinstance(unit, str) or unit not in limits:
        raise ValueError("unit 无效")
    active = number(row["active_rn"], "active_rn")
    groups = row["groups"]
    if not isinstance(groups, list) or not 1 <= len(groups) <= 1000:
        raise ValueError("groups 须有 1 至 1000 组")
    weighted = ZERO
    for group in groups:
        fields(group, "patients weight")
        weighted += number(group["patients"], "patients") * number(
            group["weight"], "weight", positive=True, fractional=True)
    limit = limits[unit]
    # 先求整商再按余数补足，避免显示精度掩盖缺编。
    required = weighted // limit
    if required * limit < weighted:
        required += D("1")
    if active < required:
        alert("CRITICAL", "RN_SHORTAGE", row["id"])
    return dict(id=row["id"], unit=unit, active_rn=exact(active),
                weighted_patients=exact(weighted), required_rn=exact(required),
                rn_per_weighted_patient=divide(active, weighted))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        fields(data, "blocks wards shifts", "patients_per_rn")
        overrides = data.get("patients_per_rn", {})
        fields(overrides, "", " ".join(DEFAULTS))
        limits = {key: number(overrides.get(key, val), key, positive=True, fractional=True)
                  for key, val in DEFAULTS.items()}
        alerts = []
        seen = set()

        def alert(level, code, uid):
            alerts.append(dict(level=level, code=code, id=uid))

        metrics = operating(data["blocks"], seen, alert)
        keys = "days available_bed_days inpatient_bed_days discharges discharged_stay_days"
        wards = [ward(r, alert) for r in records(data["wards"], keys, seen)]
        shifts = [shift(r, limits, alert) for r in records(data["shifts"], "unit active_rn groups", seen)]
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    patients_per_rn={k: exact(v) for k, v in limits.items()},
                    operating=metrics, wards=wards, shifts=shifts, alerts=alerts)


def build_demo_data():
    return dict(
        blocks=[dict(id="B1", start="08:00", end="16:00", cases=[
            {"id": "C1", "scheduled": "08:00", "in": "07:55", "out": "10:00"},
            {"id": "C2", "scheduled": "10:30", "in": "10:35", "out": "12:00"},
            {"id": "C3", "scheduled": "12:30"},
            {"id": "C4", "scheduled": "13:00", "in": "13:00", "out": "16:30"}])],
        wards=[dict(id="W1", days=30, available_bed_days=900, inpatient_bed_days=870,
                    discharges=120, discharged_stay_days=840)],
        shifts=[dict(id="S1", unit="ICU", active_rn=3, groups=[
            dict(patients=4, weight=1), dict(patients=2, weight="1.5")]),
            dict(id="S2", unit="General", active_rn=4, groups=[dict(patients=30, weight=1)])])


def render_markdown(r):
    def cell(key, value):
        if key == "id":
            # 编号不含反引号，行内代码可防止下划线被解析为强调标记。
            return f"`{value}`"
        return "—" if value is None else value

    def table(labels, rows):
        lines.extend(["", "|" + labels + "|", "|" + "---|" * len(labels.split("|"))])
        for row in rows:
            lines.append("|" + "|".join(cell(k, v) for k, v in row.items()) + "|")

    lines = ["# " + r["title"], "", r["disclaimer"], "", "全部阈值均为" + r["policy"],
             "", "每名在岗 RN 可承担的加权人数上限 " +
             "，".join(f"{k} {v}" for k, v in r["patients_per_rn"].items()),
             "", "## 手术室（— 表示无分母）"]
    table("首台准点率%|黄金时段使用率%|平均接台分钟|加班小时|取消率%", [r["operating"]])
    lines += ["", "## 病区"]
    table("编号|使用率%|平均住院日|床位周转间隔（日）", r["wards"])
    lines += ["", "## 排班"]
    table("班次|单元|在岗RN|加权人数|最低RN|每加权患者RN数", r["shifts"])
    lines += ["", "## 风险提示"]
    if r["alerts"]:
        table("等级|原因代码|编号", r["alerts"])
    else:
        lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_number(token):
    if not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,6})?", token):
        raise ValueError("仅接受普通十进制数，整数最多九位，小数最多六位")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警或数值冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_int=parse_number, parse_float=parse_number, parse_constant=parse_number)
        report = calculate(data)
    except ValueConflict as exc:
        print(f"[ERROR] 数值冲突，{exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
