#!/usr/bin/env python3
"""塔吊幅度载荷表余量复核。"""

import argparse
import json
import re
import sys
from bisect import bisect_left
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "塔吊幅度载荷表余量复核"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助复核，不构成最终审核或吊装许可。请核实原始载荷表、设备工况和全部吊重。"
SCALE = D("0.000001")
ZERO = D("0")


def number(value, key="数值"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    token = str(value)
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,17})(?:\.[0-9]{1,6})?", token):
        raise ValueError(f"{key} 只接受普通十进制，整数最多18位，小数最多6位")
    return D(token) or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=number, parse_float=number, parse_constant=number,
                      object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象必须且只能包含 {names}")


def fixed(value):
    rounded = value.quantize(SCALE, rounding=ROUND_HALF_UP)
    return format(rounded if rounded else ZERO, "f").rstrip("0").rstrip(".") or "0"


def calculate(data):
    with localcontext() as ctx:
        # 每项最多24位有效数字，平方和最多49位。选档不依赖开方精度。
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return review(data)


def review(data):
    fields(data, "chart lifts")
    for key in ("chart", "lifts"):
        if not isinstance(data[key], list) or not 1 <= len(data[key]) <= 10000:
            raise ValueError(f"{key} 必须是含1至10000项的数组")

    chart, squares, alerts = [], [], []
    for index, row in enumerate(data["chart"], 1):
        fields(row, "radius_m capacity_kg")
        radius = number(row["radius_m"], "radius_m")
        capacity = number(row["capacity_kg"], "capacity_kg")
        if radius <= ZERO or capacity <= ZERO or (chart and radius <= chart[-1][0]):
            raise ValueError(f"载荷表第{index}行幅度和容量须为正，幅度须严格递增")
        if chart and capacity > chart[-1][1]:
            alerts.append(dict(level="CRITICAL", code="RISING_CAPACITY", lift_id=None,
                               message=f"载荷表第{index}行容量较前一档回升，整表待核。"))
        chart.append((radius, capacity))
        squares.append(radius * radius)

    conflict = bool(alerts)
    results, seen = [], set()
    for lift in data["lifts"]:
        fields(lift, "id dx_m dy_m component_kg rigging_kg")
        ident = lift["id"]
        if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿-]{1,64}", ident):
            raise ValueError("吊次 ID 格式无效")
        if ident in seen:
            raise ValueError("吊次 ID 重复")
        seen.add(ident)
        x, y = (number(lift[k], k) for k in ("dx_m", "dy_m"))
        component, rigging = (number(lift[k], k) for k in ("component_kg", "rigging_kg"))
        if component <= ZERO or rigging < ZERO:
            raise ValueError("构件毛重须为正，索具重量不得为负")
        total = component + rigging
        squared = x * x + y * y
        result = dict(id=ident, demand_m=fixed(squared.sqrt()), component_kg=fixed(component),
                      rigging_kg=fixed(rigging), total_kg=fixed(total), selected_m=None,
                      capacity_kg=None, margin_kg=None, status="CRITICAL" if conflict else "OK")
        results.append(result)
        if squared < squares[0] or squared > squares[-1]:
            result["status"] = "CRITICAL"
            alerts.append(dict(level="CRITICAL", code="OUT_OF_RANGE", lift_id=ident,
                               message=f"需求幅度超出表列范围 [{fixed(chart[0][0])}, {fixed(chart[-1][0])}] m。"))
            continue
        if conflict:
            continue
        radius, capacity = chart[bisect_left(squares, squared)]
        margin = capacity - total
        result.update(selected_m=fixed(radius), capacity_kg=fixed(capacity), margin_kg=fixed(margin))
        if margin < ZERO:
            result["status"] = "CRITICAL"
            alerts.append(dict(level="CRITICAL", code="OVERLOAD", lift_id=ident,
                               message=f"总吊重超过表列容量 {fixed(-margin)} kg。"))
        elif margin == ZERO:
            result["status"] = "WARNING"
            alerts.append(dict(level="WARNING", code="ZERO_MARGIN", lift_id=ident,
                               message="总吊重等于表列容量，余量为零。"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results, alerts=alerts)


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"表值与预警规则为{POLICY}。按未舍入幅度向上选档，不插值。",
             "", "## 吊次明细", "", "|吊次|需求幅度 m|选档 m|容量 kg|毛重 kg|索具 kg|总重 kg|余量 kg|状态|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    keys = ("demand_m", "selected_m", "capacity_kg", "component_kg",
            "rigging_kg", "total_kg", "margin_kg", "status")
    for row in report["results"]:
        lines.append(f"|`{row['id']}`|" + "|".join(row[k] or "—" for k in keys) + "|")
    lines.extend(["", "## 风险提示", ""])
    for alert in report["alerts"]:
        target = "整表" if alert["lift_id"] is None else f"`{alert['lift_id']}`"
        lines.append(f"- **{alert['level']}** {alert['code']} · {target} · {alert['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def demo():
    return dict(chart=[dict(radius_m=10, capacity_kg=5000), dict(radius_m=20, capacity_kg=3500),
                       dict(radius_m=30, capacity_kg=2400)],
                lifts=[dict(id="甲", dx_m=12, dy_m=9, component_kg=3000, rigging_kg=100),
                       dict(id="乙", dx_m=20, dy_m=0, component_kg=3400, rigging_kg=100),
                       dict(id="丙", dx_m=24, dy_m=7, component_kg=2400, rigging_kg=80),
                       dict(id="丁", dx_m=31, dy_m=0, component_kg=1500, rigging_kg=60)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="出现 CRITICAL 时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
