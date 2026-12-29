#!/usr/bin/env python3
"""配电分接档位电压偏差测算。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "配电分接档位电压偏差测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不作为最终审计结论或现场调档指令。"
SCALE = D("0.0001")
HUNDRED = D("100")


def number(value, key, *, signed=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    raw = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", raw):
        raise ValueError(f"{key} 格式无效，整数最多24位，小数最多12位")
    n = D(raw)
    if not signed and n < 0:
        raise ValueError(f"{key} 不得为负")
    return n if n else D(0)


def token(raw):
    if "e" in raw.lower():
        raise ValueError("不支持科学计数法")
    return number(raw, "JSON", signed=True)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def position(value):
    n = number(value, "档号", signed=True)
    if n != n.to_integral_value():
        raise ValueError("档号须为整数")
    return n.to_integral_value()


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def rounded(n):
    result = n.quantize(SCALE, rounding=ROUND_HALF_UP)
    return format(result.copy_abs() if not result else result, "f")


def validate(data):
    fields(data, "primary_readings nominal_ratio taps target_voltage",
           "current_tap warning_pct")
    for key, limit in (("primary_readings", 1000), ("taps", 100)):
        if not isinstance(data[key], list) or not 1 <= len(data[key]) <= limit:
            raise ValueError(f"{key} 需要1至{limit}项")
    readings = {}
    for row in data["primary_readings"]:
        fields(row, "id voltage")
        label = row["id"]
        if not isinstance(label, str) or not re.fullmatch(r"[\w-]{1,64}", label):
            raise ValueError("读数标识仅允许1至64个字母、数字、下划线或短横线")
        if label in readings:
            raise ValueError("读数标识重复")
        readings[label] = number(row["voltage"], "voltage")

    taps = {}
    for row in data["taps"]:
        fields(row, "position multiplier")
        p = position(row["position"])
        if p in taps:
            raise ValueError("档号重复")
        taps[p] = number(row["multiplier"], "multiplier")

    target = number(data["target_voltage"], "target_voltage")
    if not target:
        raise ValueError("目标电压须大于零")
    nominal = number(data["nominal_ratio"], "nominal_ratio")
    current = position(data["current_tap"]) if "current_tap" in data else None
    warning = number(data["warning_pct"], "warning_pct") if "warning_pct" in data else None
    return readings, taps, target, nominal, current, warning


def calculate(data):
    # 每项放大至12位小数后最多36位，六因子交叉乘积最多216位。
    with localcontext(Context(prec=240, rounding=ROUND_HALF_UP)):
        return evaluate(*validate(data))


def evaluate(readings, taps, target, nominal, current, warning):
    alerts = []
    results = []
    report = dict(title=TITLE, disclaimer=NOTICE, policy=POLICY,
                  nominal_ratio=plain(nominal), target_voltage=plain(target),
                  current_tap=int(current) if current is not None else None,
                  warning_pct=plain(warning) if warning is not None else None,
                  results=results, recommended_tap=None, alerts=alerts)

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    if current not in taps:
        alert("CRITICAL", "CURRENT_TAP_ABSENT", "未提供当前档或当前档不在档表中")
    if not nominal:
        alert("CRITICAL", "ZERO_NOMINAL_RATIO", "额定变比为零")

    best = None
    for p, multiplier in sorted(taps.items()):
        ratio = nominal * multiplier
        movement = abs(p - current) if current in taps else None
        samples = []
        row = dict(position=int(p), multiplier=plain(multiplier), effective_ratio=plain(ratio),
                   movement=int(movement) if movement is not None else None,
                   samples=samples, worst_abs_pct=None)
        results.append(row)
        if not multiplier:
            alert("CRITICAL", "ZERO_MULTIPLIER", f"档位 {p} 的倍率为零")
        if not ratio:
            continue

        # 相对偏差 = (一次电压 - 目标电压 × 变比) / (目标电压 × 变比)。
        base = target * ratio
        worst = D(0)
        for label, voltage in readings.items():
            delta = (voltage - base) * HUNDRED
            worst = max(worst, abs(delta))
            samples.append(dict(id=label, primary_voltage=plain(voltage),
                                secondary_voltage=rounded(voltage / ratio),
                                deviation_pct=rounded(delta / base)))
        row["worst_abs_pct"] = rounded(worst / base)
        if warning is not None and worst > warning * base:
            alert("WARNING", "ABOVE_WARNING", f"档位 {p} 最大绝对偏差超过拟议阈值")
        if movement is None:
            continue
        # 交叉相乘比较精确分数，同偏差、同移动量时保留较小档号。
        if best is not None:
            numerator, denominator, distance, _ = best
            if (worst * denominator, movement) >= (numerator * base, distance):
                continue
        best = worst, base, movement, p

    if best and not any(a["level"] == "CRITICAL" for a in alerts):
        report["recommended_tap"] = int(best[3])
    return report


def render_markdown(r):
    def show(value):
        return "—" if value is None else str(value)

    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"额定变比 {r['nominal_ratio']}，目标 {r['target_voltage']} V，"
             f"当前档 {show(r['current_tap'])}，推荐档 **{show(r['recommended_tap'])}**。",
             f"告警阈值（%）{show(r['warning_pct'])}（{r['policy']}）。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    if r["recommended_tap"] is None:
        lines.append("存在数据冲突，暂停推荐。")
    lines.extend(["", "## 档位比较", "", "|档号|倍率|实际变比|移动档数|最大绝对偏差（%）|",
                  "|---:|---:|---:|---:|---:|"])
    for row in r["results"]:
        lines.append(f"|{row['position']}|{row['multiplier']}|{row['effective_ratio']}|"
                     f"{show(row['movement'])}|{show(row['worst_abs_pct'])}|")
    lines.extend(["", "## 逐次测算", "", "|档号|读数|一次侧（V）|二次侧（V）|偏差（%）|",
                  "|---:|---|---:|---:|---:|"])
    for row in r["results"]:
        for s in row["samples"]:
            lines.append(f"|{row['position']}|`{s['id']}`|{s['primary_voltage']}|"
                         f"{s['secondary_voltage']}|{s['deviation_pct']}|")
    return "\n".join(lines)


def build_demo_data():
    return dict(primary_readings=[dict(id="A", voltage=9800), dict(id="B", voltage=10300)],
                nominal_ratio=25, target_voltage=400, current_tap=0, warning_pct=5,
                taps=[dict(position=-1, multiplier="0.975"), dict(position=0, multiplier=1),
                      dict(position=1, multiplier="1.025"), dict(position=2, multiplier=0)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, RecursionError, DecimalException) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
