#!/usr/bin/env python3
"""铁路坡道牵引与编组长度测算。"""

import argparse
import json
import re
import sys
import unicodedata
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "铁路坡道牵引与编组长度测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审核或行车许可。"
ZERO = D("0")


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,36}(?:\.[0-9]{1,36})?", token):
        raise ValueError("仅支持普通十进制数，整数和小数部分各限 36 位")
    return D(token)


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def load_json(text):
    return json.loads(text, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def number(obj, key, *, allow_zero=False):
    value = obj[key]
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if (not value.is_finite() or value.adjusted() >= 36 or
                not -36 <= value.as_tuple().exponent <= 0):
            raise ValueError(f"{key} 超出数值范围")
        n = value
    else:
        n = parse_number(str(value))
    if n < ZERO or (not allow_zero and not n):
        raise ValueError(f"{key} 必须为" + ("非负数" if allow_zero else "正数"))
    return n or ZERO


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def fields(obj, required, optional=()):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional):
        raise ValueError(f"字段缺失或多余，必填 {required}")


def segment_id(value):
    if (not isinstance(value, str) or not value or value != value.strip()
            or any(unicodedata.category(c) in {"Cc", "Cf", "Cs", "Zl", "Zp"}
                   for c in value)):
        raise ValueError("区段 id 须为非空文本，禁止首尾空白、控制符及行段分隔符")
    return unicodedata.normalize("NFC", value)


def calculate(data):
    # 输入每项最多 72 位有效数字，整车商最多 111 位，保留足够空间精确回乘。
    with localcontext() as ctx:
        ctx.prec = 300
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "net_drawbar_kn car_tonnes car_length_m segments", ("planned_cars",))
    force = number(data, "net_drawbar_kn", allow_zero=True)
    mass = number(data, "car_tonnes")
    length = number(data, "car_length_m")
    plan = None
    if "planned_cars" in data:
        plan = number(data, "planned_cars")
        if plan != plan.to_integral_value():
            raise ValueError("planned_cars 必须为正整数")
    if not isinstance(data["segments"], list) or not data["segments"]:
        raise ValueError("segments 须为非空数组")

    limits = {}
    for row in data["segments"]:
        fields(row, "id resistance_n_per_t usable_length_m")
        name = segment_id(row["id"])
        if name in limits:
            raise ValueError("区段 id 重复")
        per_car = mass * number(row, "resistance_n_per_t") / D("1000")
        usable = number(row, "usable_length_m", allow_zero=True)
        limits[name] = (per_car, usable, force // per_car, usable // length)

    maximum = min(min(f, l) for _, _, f, l in limits.values())
    following = maximum + D("1")
    binding = []
    rows = []
    for name, (per_car, usable, f, l) in limits.items():
        reasons = []
        if f == maximum:
            reasons.append("force")
        if l == maximum:
            reasons.append("length")
        if reasons:
            binding.append(name)
        rows.append(dict(id=name, per_car_kn=plain(per_car), force_limit=int(f),
                         length_limit=int(l), binding=reasons,
                         next_excess_kn=plain(max(ZERO, following * per_car - force)),
                         next_excess_m=plain(max(ZERO, following * length - usable))))

    alerts = []
    if not maximum:
        alerts.append(dict(level="CRITICAL", code="NO_CAR", message="全线无法容纳一辆尾车。"))
    if plan is not None and plan > maximum:
        alerts.append(dict(level="CRITICAL", code="PLAN_EXCEEDED",
                           message=f"计划超过全线上限 {plain(plan - maximum)} 辆。"))
    return dict(policy=POLICY, disclaimer=NOTICE, max_cars=int(maximum),
                next_cars=int(following), planned_cars=None if plan is None else int(plan),
                binding_segments=binding, segments=rows, alerts=alerts)


def render_markdown(report):
    plan = report["planned_cars"]
    lines = [f"# {TITLE}", "", f"参数均为{report['policy']}。{report['disclaimer']}", "",
             f"全线最多 **{report['max_cars']} 辆**，计划"
             + ("未提供。" if plan is None else f" {plan} 辆。"),
             "", f"## 增至 {report['next_cars']} 辆时的超限量", "",
             "|区段|单车阻力 kN|牵引上限（辆）|长度上限（辆）|全线限制因素|超力 kN|超长 m|",
             "|---|---:|---:|---:|---|---:|---:|"]
    labels = {"force": "牵引", "length": "长度"}
    for row in report["segments"]:
        name = re.sub(r"([\\|*_\[\]<>~&`])", r"\\\1", row["id"])
        reasons = "、".join(labels[k] for k in row["binding"]) or "—"
        lines.append(f"|{name}|{row['per_car_kn']}|{row['force_limit']}|{row['length_limit']}|"
                     f"{reasons}|{row['next_excess_kn']}|{row['next_excess_m']}|")
    lines.extend(["", "## 风险提示", ""])
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def build_demo_data():
    return dict(net_drawbar_kn=120, car_tonnes=80, car_length_m="15.5", planned_cars=51,
                segments=[dict(id="坡段甲", resistance_n_per_t=30, usable_length_m=900),
                          dict(id="站段乙", resistance_n_per_t=20, usable_length_m=780),
                          dict(id="缓段丙", resistance_n_per_t=15, usable_length_m=930)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = load_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
