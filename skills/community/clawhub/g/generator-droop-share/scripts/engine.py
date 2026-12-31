#!/usr/bin/env python3
"""并联机组下垂负荷分摊。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "并联机组下垂负荷分摊"
POLICY = "未确认的机组限值均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成调度指令或最终审计结论。"
ZERO = D(0)
QUANTUM = D("0.000001")
NUMBERS = ("initial_mw", "slope_mw_per_hz", "headroom_mw", "footroom_mw")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    token = str(value)
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,24}(?:\.[0-9]{1,6})?", token):
        raise ValueError(f"{key} 仅支持普通十进制，整数最多24位，小数最多6位")
    result = D(token)
    return result if result else ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_token(token):
    return number(token, "JSON 数值")


def read_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=parse_token,
                      parse_int=parse_token, parse_constant=parse_token,
                      object_pairs_hook=unique_object)


def validate(data):
    if not isinstance(data, dict) or set(data) != {"step_mw", "units"}:
        raise ValueError("顶层须且仅含 step_mw 和 units")
    step = number(data["step_mw"], "step_mw")
    if not isinstance(data["units"], list) or not data["units"]:
        raise ValueError("units 必须为非空数组")
    units = {}
    for row in data["units"]:
        if not isinstance(row, dict) or set(row) != {"id", *NUMBERS}:
            raise ValueError("机组字段缺失或多余")
        uid = row["id"]
        if not isinstance(uid, str) or not re.fullmatch(
                r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", uid):
            raise ValueError("机组 ID 无效")
        if uid in units:
            raise ValueError("机组 ID 重复")
        initial, slope, up, down = (number(row[k], k) for k in NUMBERS)
        if slope <= ZERO or initial < ZERO or up < ZERO or not ZERO <= down <= initial:
            raise ValueError("斜率须为正，初始出力和备用须非负，下调备用不得超过初始出力")
        units[uid] = (initial, slope, up if step >= ZERO else down)
    return step, units


def rounded(value):
    result = value.quantize(QUANTUM, rounding=ROUND_HALF_UP)
    return result if result else ZERO


def display(value):
    value = rounded(value)
    return format(value, "f").rstrip("0").rstrip(".") if value else "0"


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        step, units = validate(data)
        direction = D(-1) if step < ZERO else D(1)
        remaining = abs(step)
        active = sum((s for _, s, _ in units.values()), ZERO)
        limited = set()
        shift = ZERO
        if step:
            # 按触限频差递增移除机组。交叉乘法避免循环小数影响等号判断。
            for uid in sorted(units, key=lambda k: units[k][2] / units[k][1]):
                _, slope, reserve = units[uid]
                if remaining * slope < reserve * active:
                    shift = remaining / active
                    break
                limited.add(uid)
                shift = reserve / slope
                remaining -= reserve
                active -= slope

        unmet = direction * remaining if not active else ZERO
        delivered = step - unmet
        rows = []
        shown = ZERO
        for uid, (initial, slope, reserve) in units.items():
            share = reserve if uid in limited else remaining * slope / active
            response = direction * rounded(share)
            shown += response
            rows.append(dict(id=uid, initial_mw=display(initial), response_mw=display(response),
                             final_mw=display(initial + response), saturated=uid in limited))
        status = "CRITICAL" if unmet else "WARNING" if limited else "OK"
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, status=status,
                    step_mw=display(step), frequency_shift_hz=display(-direction * shift),
                    delivered_mw=display(delivered), unmet_mw=display(unmet),
                    rounding_delta_mw=display(delivered - shown), units=rows)


def build_demo_data():
    return dict(step_mw=18, units=[
        dict(id="机组甲", initial_mw=40, slope_mw_per_hz=20, headroom_mw=5, footroom_mw=10),
        dict(id="机组乙", initial_mw=35, slope_mw_per_hz=10, headroom_mw=10, footroom_mw=8)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "", f"## 分摊结果（{r['status']}）", "",
             f"需求 {r['step_mw']} MW，已响应 {r['delivered_mw']} MW，未满足 {r['unmet_mw']} MW。",
             f"共同频差 {r['frequency_shift_hz']} Hz，分项舍入差额 {r['rounding_delta_mw']} MW。"]
    if r["status"] == "CRITICAL":
        lines.append("方向备用耗尽，频差仅表示最后触限点，无法达到平衡。")
    lines += ["", "|机组|初始 MW|响应 MW|最终 MW|触限|", "|---|---:|---:|---:|---|"]
    for row in r["units"]:
        lines.append(f"|`{row['id']}`|{row['initial_mw']}|{row['response_mw']}|"
                     f"{row['final_mw']}|{'是' if row['saturated'] else '否'}|")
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
    parser.add_argument("--strict-exit", action="store_true", help="备用不足返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else read_input(args.input))
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
