#!/usr/bin/env python3
"""折弯机模具线载荷核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "折弯机模具线载荷核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核算，须人工复核，不构成最终审核或开机许可。"
FIELDS = ("factor_kn_mm2", "thickness_mm", "opening_mm", "bend_length_mm",
          "tool_length_mm", "tool_limit_kn_mm", "press_limit_kn")
MESSAGES = {
    "ZERO_OPENING": "模口为零，无法计算载荷",
    "EXCESS_ENGAGEMENT": "折弯长度超过模具可用长度",
    "TOOL_OVERLOAD": "局部线载荷超过模具限值",
    "PRESS_OVERLOAD": "总力超过整机限值",
}


def decimal_token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,18})?", raw):
        raise ValueError("须用普通十进制数，整数最多30位，小数最多18位")
    value = Decimal(raw)
    return value if value else Decimal("0")


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("JSON 字段重复")
        obj[key] = value
    return obj


def loads(text):
    return json.loads(text, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, Decimal):
        if not value.is_finite() or value.adjusted() >= 30 or value.as_tuple().exponent < -18:
            raise ValueError(f"{key} 数值无效")
        n = value if value else Decimal("0")
    else:
        n = decimal_token(str(value))
    if n < 0 or (not n and key != "opening_mm"):
        raise ValueError(f"{key} 须为正，仅模口允许零值并报警")
    return n


def plain(n):
    text = format(n, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def rounded(n):
    return plain(n.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP))


def check(row):
    values = {key: number(row[key], key) for key in FIELDS}
    factor, thickness, opening, length, available, tool, press = values.values()
    codes = []
    line = total = None
    if not opening:
        codes.append("ZERO_OPENING")
    if length > available:
        codes.append("EXCESS_ENGAGEMENT")
    if opening:
        # 正分母交叉相乘，判限和总力均不使用已舍入的线载荷。
        numerator = factor * thickness * thickness
        total_numerator = numerator * length
        if numerator > tool * opening:
            codes.append("TOOL_OVERLOAD")
        if total_numerator > press * opening:
            codes.append("PRESS_OVERLOAD")
        line = rounded(numerator / opening)
        total = rounded(total_numerator / opening)
    return dict(id=row["id"], inputs={k: plain(v) for k, v in values.items()},
                line_force_kn_mm=line, total_force_kn=total,
                status="CRITICAL" if codes else "OK", codes=codes)


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"bends"}:
        raise ValueError("顶层仅接受 bends")
    bends = data["bends"]
    if not isinstance(bends, list) or not bends:
        raise ValueError("bends 必须是非空数组")
    seen = set()
    results = []
    with localcontext() as ctx:
        # 四个因子各最多48位有效数字，另留除法及输出舍入余量。
        ctx.prec = 256
        ctx.rounding = ROUND_HALF_UP
        for index, row in enumerate(bends):
            if not isinstance(row, dict) or set(row) != {"id", *FIELDS}:
                raise ValueError(f"bends[{index}] 字段缺失或多余")
            label = row["id"]
            if not isinstance(label, str) or not re.fullmatch(
                    r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", label):
                raise ValueError(f"bends[{index}] id 无效")
            if label in seen:
                raise ValueError(f"bends[{index}] id 重复")
            seen.add(label)
            try:
                results.append(check(row))
            except ValueError as exc:
                raise ValueError(f"bends[{index}] {exc}") from exc
    critical = any(row["codes"] for row in results)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                status="CRITICAL" if critical else "OK", results=results)


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"整体状态 **{report['status']}**",
             f"所有限值均为{POLICY}。{NOTICE}", "",
             "## 分项核算", "", "载荷显示至多六位小数，判限采用未舍入值。", "",
             "|编号|受力/可用 (mm)|线载荷/模具限值 (kN/mm)|总力/整机限值 (kN)|状态|",
             "|---|---:|---:|---:|---|"]
    risks = []
    for row in report["results"]:
        v = row["inputs"]
        lines.append(f"|{row['id']}|{v['bend_length_mm']} / {v['tool_length_mm']}|"
                     f"{row['line_force_kn_mm'] or '—'} / {v['tool_limit_kn_mm']}|"
                     f"{row['total_force_kn'] or '—'} / {v['press_limit_kn']}|{row['status']}|")
        for code in row["codes"]:
            risks.append(f"- {row['id']} **CRITICAL** {code}　{MESSAGES[code]}")
    return "\n".join(lines + ["", "## 风险提示", ""] + (risks or ["无超限或零开口记录。"]))


def demo():
    base = dict(factor_kn_mm2="0.6", thickness_mm="4", opening_mm="32",
                bend_length_mm="800", tool_length_mm="1000",
                tool_limit_kn_mm="0.4", press_limit_kn="400")
    return {"bends": [dict(base, id="A"), dict(base, id="B", opening_mm="16"),
                      dict(base, id="C", opening_mm="0", bend_length_mm="1100")]}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"参数错误，{message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
