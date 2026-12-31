#!/usr/bin/env python3
"""分割共形预测区间校准。"""

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import dataclass
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "分割共形预测区间校准"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助分析，不构成最终审计结论，也不保证单点覆盖。"
PLAIN = r"-?[0-9]{1,36}(?:\.[0-9]{1,36})?"
UNIT = D("1e-72")


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{field} 必须是十进制数")
    if not re.fullmatch(PLAIN, str(value)) and not isinstance(value, D):
        raise ValueError(f"{field} 仅接受普通十进制，整数和小数部分各最多 36 位")
    result = D(value)
    if (not result.is_finite() or result.adjusted() >= 36
            or not -36 <= result.as_tuple().exponent <= 0):
        raise ValueError(f"{field} 超出数值范围")
    return result or D(0)


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("禁止科学计数法")
    return number(raw, "JSON 数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(source):
    return json.loads(source, parse_int=token, parse_float=token,
                      parse_constant=token, object_pairs_hook=unique_object)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional):
        raise ValueError("字段缺失或多余，必填字段为 " + ", ".join(sorted(required)))


def records(data, key, seen):
    rows = data[key]
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{key} 须为非空数组")
    required = {"id", "prediction", "scale"}
    if key == "calibration":
        required.add("actual")
    for row in rows:
        fields(row, required)
        name = row["id"]
        if (not isinstance(name, str) or not name or name != name.strip()
                or any(unicodedata.category(c) in {"Cc", "Cs", "Cf", "Zl", "Zp"} for c in name)):
            raise ValueError("id 须为非空字符串，不能含首尾空白、控制符或分隔行")
        if name in seen:
            raise ValueError("id 重复")
        seen.add(name)
        scale = number(row["scale"], "scale")
        if scale <= 0:
            raise ValueError("scale 必须为正")
        yield row, number(row["prediction"], "prediction"), scale


@dataclass(frozen=True)
class Score:
    error: D
    scale: D

    def __lt__(self, other):
        return self.error * other.scale < other.error * self.scale


def display(value):
    rounded = value.quantize(UNIT, rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def calculate(data):
    # Each input has at most 72 digits. Products need at most 145 digits.
    # After division, allow 109 integer places, 72 output places and guard digits.
    with localcontext(Context(prec=300, rounding=ROUND_HALF_UP)):
        return calibrate(data)


def calibrate(data):
    fields(data, {"a", "calibration", "forecasts"}, {"max_width"})
    a = number(data["a"], "a")
    if not 0 < a < 1:
        raise ValueError("a 必须在开区间 (0,1) 内")
    limit = number(data["max_width"], "max_width") if "max_width" in data else None
    if limit is not None and limit < 0:
        raise ValueError("max_width 不能为负")
    seen = set()
    scores = sorted(Score(abs(number(row["actual"], "actual") - pred), scale)
                    for row, pred, scale in records(data, "calibration", seen))
    n = len(scores)
    numerator, denominator = a.as_integer_ratio()
    rank = ((n + 1) * (denominator - numerator) + denominator - 1) // denominator
    selected = scores[rank - 1] if rank <= n else None
    alerts = []
    intervals = []
    if selected is None:
        alerts.append(dict(level="CRITICAL", code="UNBOUNDED", id=None,
                           message="所需秩超过校准样本数，所有区间均无界。"))
    for row, pred, scale in records(data, "forecasts", seen):
        item = dict(id=row["id"], prediction=display(pred), scale=display(scale),
                    lower=None, upper=None, width=None, excessive=None)
        if selected is not None:
            radius_num = selected.error * scale
            divisor = selected.scale
            center_num = pred * divisor
            item.update(lower=display((center_num - radius_num) / divisor),
                        upper=display((center_num + radius_num) / divisor),
                        width=display(2 * radius_num / divisor))
            if limit is not None:
                item["excessive"] = 2 * radius_num > limit * divisor
                if item["excessive"]:
                    alerts.append(dict(level="CRITICAL", code="EXCESSIVE_WIDTH", id=row["id"],
                                       message="区间全宽超过拟议上限。"))
        intervals.append(item)
    return dict(skill_id="551_ml_conformal_interval", policy=POLICY, disclaimer=NOTICE,
                a=display(a), max_width=None if limit is None else display(limit),
                n=n, rank=rank, unbounded=selected is None,
                score=display(selected.error / selected.scale) if selected else None,
                intervals=intervals, alerts=alerts)


def build_demo_data():
    return dict(a="0.25", max_width=6,
                calibration=[dict(id="C1", actual=104, prediction=100, scale=2),
                             dict(id="C2", actual=92, prediction=93, scale=1),
                             dict(id="C3", actual=112, prediction=103, scale=3)],
                forecasts=[dict(id="F1", prediction=105, scale=1),
                           dict(id="F2", prediction=108, scale=2)])


def md_id(name):
    return "".join(c if c.isalnum() else f"&#{ord(c)};" for c in name)


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"误差比例 a = {r['a']}，全宽上限 {r['max_width'] or '未设置'}（{r['policy']}）。",
             f"校准样本 {r['n']} 条，秩 {r['rank']}，选中分数 {r['score'] or '无界'}。",
             "", "## 预测区间", "", "|编号|点预测|尺度|下界|上界|全宽|超限|",
             "|---|---:|---:|---:|---:|---:|---|"]
    for item in r["intervals"]:
        flag = {True: "是", False: "否", None: "未比较"}[item["excessive"]]
        lines.append(f"|{md_id(item['id'])}|{item['prediction']}|{item['scale']}|"
                     f"{item['lower'] or '−∞'}|{item['upper'] or '+∞'}|{item['width'] or '∞'}|{flag}|")
    lines += ["", "## 风险提示", ""]
    for alert in r["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']} {md_id(alert['id'] or '')} {alert['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
