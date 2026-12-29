#!/usr/bin/env python3
"""光伏组串电压窗口选型。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "光伏组串电压窗口选型"
POLICY = "全部参数及阈值均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助选型，不构成最终审核。仅按冷端开路电压限串，须复核设备资料和现场工况。"
KEYS = ("voc_v", "vmp_v", "voc_pct_c", "vmp_pct_c", "cold_delta_c",
        "hot_delta_c", "dc_max_v", "mppt_min_v", "mppt_max_v")
LABELS = {"cold_voc": "冷端开路", "cold_vmp": "冷端跟踪",
          "hot_voc": "热端开路", "hot_vmp": "热端跟踪"}
ONE = D("1")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, D, int)):
        raise ValueError("数值须为普通十进制数或数字字符串")
    if isinstance(value, D):
        if not value.is_finite() or not -18 <= value.as_tuple().exponent <= 0:
            raise ValueError("小数精度或格式无效")
        value = format(value, "f")
    token = str(value)
    if "e" in token.lower() or not re.fullmatch(r"[+-]?[0-9]{1,30}(?:\.[0-9]{1,18})?", token):
        raise ValueError("仅接受普通十进制，整数最多30位，小数最多18位")
    return D(token) or D("0")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse(text):
    return json.loads(text, parse_int=number, parse_float=number,
                      parse_constant=number, object_pairs_hook=unique_object)


def display(voltage):
    rounded = voltage.quantize(D("0.001"), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else D("0.000"), "f")


def tracking(low, high, voltage):
    quotient, remainder = divmod(low, voltage)
    return [int(quotient + ONE if remainder else quotient), int(high // voltage)]


def evaluate(row):
    if not isinstance(row, dict) or row.keys() != {"id", *KEYS}:
        raise ValueError("方案字段缺失或多余")
    label = row["id"]
    if not isinstance(label, str) or not re.fullmatch(r"[A-Za-z0-9_一-龥-]{1,64}", label):
        raise ValueError("方案 id 格式无效")
    voc, vmp, a, b, cold, hot, cap, low, high = (number(row[k]) for k in KEYS)
    if not (0 < vmp <= voc and 0 < low <= high <= cap and cold <= hot):
        raise ValueError("组件电压、逆变器界限或温差顺序无效")

    volts = {}
    for end, delta in (("cold", cold), ("hot", hot)):
        volts[end + "_voc"] = voc * (ONE + a * delta / D("100"))
        volts[end + "_vmp"] = vmp * (ONE + b * delta / D("100"))
    result = dict(id=label, corrected_v={k: display(v) for k, v in volts.items()},
                  cold_max=None, cold_mppt=None, hot_mppt=None, series=None, alerts=[])

    def alert(level, code, message):
        result["alerts"].append(dict(level=level, code=code, message=message))

    for key, voltage in volts.items():
        if voltage <= 0:
            alert("CRITICAL", "NONPOSITIVE_VOLTAGE", LABELS[key] + "修正电压非正")
    if result["alerts"]:
        return result
    if volts["cold_vmp"] > volts["cold_voc"] or volts["hot_vmp"] > volts["hot_voc"]:
        alert("CRITICAL", "VOLTAGE_CONFLICT", "修正后跟踪电压高于同端开路电压")
        return result
    if volts["hot_voc"] > volts["cold_voc"]:
        alert("WARNING", "HOT_VOC_HIGHER", "热端开路电压更高，冷端上限不能保证热端安全")
    ceiling = int(cap // volts["cold_voc"])
    left = tracking(low, high, volts["cold_vmp"])
    right = tracking(low, high, volts["hot_vmp"])
    result.update(cold_max=ceiling, cold_mppt=left, hot_mppt=right)
    lower, upper = max(left[0], right[0]), min(ceiling, left[1], right[1])
    if lower > upper:
        alert("CRITICAL", "EMPTY_RANGE", "冷端开路限制与两端跟踪窗口无共同正整数")
    else:
        result["series"] = [lower, upper]
    return result


def calculate(data):
    if (not isinstance(data, dict) or data.keys() != {"cases"}
            or not isinstance(data["cases"], list) or not data["cases"]):
        raise ValueError("须提供非空 cases 数组")
    seen, results = set(), []
    with localcontext() as ctx:
        # 三个最多48位的操作数相乘，百分数换算另留两位。
        ctx.prec, ctx.rounding = 160, ROUND_HALF_UP
        for row in data["cases"]:
            result = evaluate(row)
            if result["id"] in seen:
                raise ValueError("方案 id 重复")
            seen.add(result["id"])
            results.append(result)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results)


def demo():
    base = dict(id="A", voc_v=50, vmp_v=40, voc_pct_c="-0.25", vmp_pct_c="-0.30",
                cold_delta_c=-40, hot_delta_c=50, dc_max_v=1100,
                mppt_min_v=500, mppt_max_v=900)
    return {"cases": [base, dict(base, id="B", mppt_min_v=700)]}


def interval(pair):
    if pair is None:
        return "无"
    return f"{pair[0]}–{pair[1]}" if pair[0] <= pair[1] else "空集"


def render_markdown(report):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "",
             "电压显示至 0.001 V，串数按未舍入值计算。"]
    for item in report["results"]:
        lines.extend(["", f"## 方案 `{item['id']}`", "",
                      "|工况|开路电压 (V)|跟踪电压 (V)|跟踪串数|",
                      "|---|---:|---:|---:|"])
        v = item["corrected_v"]
        for key, label in (("cold", "冷端"), ("hot", "热端")):
            lines.append(f"|{label}|{v[key+'_voc']}|{v[key+'_vmp']}|"
                         f"{interval(item[key+'_mppt'])}|")
        cap = item["cold_max"]
        lines.extend(["", f"冷端开路串数上限为 {cap if cap is not None else '未计算'}，"
                      f"共同串数范围为 **{interval(item['series'])}**。", ""])
        for alert in item["alerts"]:
            lines.append(f"- **{alert['level']}** `{alert['code']}` {alert['message']}")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = parse(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md"
          else json.dumps(report, ensure_ascii=False, indent=2))
    critical = any(a["level"] == "CRITICAL" for r in report["results"] for a in r["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
