#!/usr/bin/env python3
"""串联电芯被动均衡时长辅助估算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "串联电芯被动均衡时长"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助估算，不作为最终审计结论或设备控制依据。"
ZERO = D("0")
ONE = D("1")
CELL_KEYS = {"id", "capacity_ah", "initial_fraction", "bleed_a", "duty_fraction", "mean_voltage_v"}


def plain(token):
    if not re.fullmatch(r"-?[0-9]{1,40}(?:\.[0-9]{1,18})?", token):
        raise ValueError("仅接受普通十进制数，整数最多 40 位，小数最多 18 位")
    return D(token)


def number(obj, key, *, positive=False, fraction=False):
    value = obj[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = value if isinstance(value, D) else plain(str(value))
    if not n.is_finite() or not -18 <= n.as_tuple().exponent <= 0 or n.adjusted() >= 40:
        raise ValueError(f"{key} 数值无效")
    if n < ZERO or (positive and not n) or (fraction and n > ONE):
        raise ValueError(f"{key} 超出允许范围")
    return n or ZERO


def display(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def hours(n):
    return display(n.quantize(D("0.000001"), rounding=ROUND_HALF_UP))


def calculate(data):
    # 每个输入因子最多 58 位，给乘积、累加和除法留足保护位。
    with localcontext() as ctx:
        ctx.prec = 300
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    if not isinstance(data, dict) or set(data) not in (
        {"target_fraction", "cells"}, {"target_fraction", "cells", "limit_hours"}
    ):
        raise ValueError("须提供 target_fraction、cells，可选 limit_hours")
    target = number(data, "target_fraction", fraction=True)
    limit = number(data, "limit_hours", positive=True) if "limit_hours" in data else None
    if not isinstance(data["cells"], list) or not data["cells"]:
        raise ValueError("cells 须为非空数组")

    seen = set()
    rows, alerts = [], []
    longest = total = ZERO
    for index, cell in enumerate(data["cells"]):
        if not isinstance(cell, dict) or set(cell) != CELL_KEYS:
            raise ValueError(f"cells[{index}] 字段缺失或多余")
        cid = cell["id"]
        if (not isinstance(cid, str) or not cid or cid != cid.strip()
                or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                       or 0xD800 <= ord(c) <= 0xDFFF for c in cid) or cid in seen):
            raise ValueError(f"cells[{index}] 的 id 无效或重复")
        seen.add(cid)
        capacity = number(cell, "capacity_ah", positive=True)
        initial = number(cell, "initial_fraction", fraction=True)
        current = number(cell, "bleed_a")
        duty = number(cell, "duty_fraction", fraction=True)
        voltage = number(cell, "mean_voltage_v", positive=True)
        if initial < target:
            raise ValueError(f"cells[{index}] 初始荷电比例低于目标")
        removed = capacity * (initial - target)
        effective = current * duty
        if removed and not effective:
            raise ValueError(f"cells[{index}] 有余量但有效电流为零")
        duration = removed / effective if removed else ZERO
        energy = removed * voltage
        total += energy
        longest = max(longest, duration)
        rows.append(dict(id=cid, removable_ah=display(removed), effective_a=display(effective),
                         hours=hours(duration), dissipated_wh=display(energy)))
        # 使用精确乘积，避免输出舍入掩盖越限。
        if limit is not None and removed > limit * effective:
            alerts.append(dict(level="CRITICAL", code="HOURS_EXCEEDED", id=cid))

    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, target_fraction=display(target),
                limit_hours=display(limit) if limit is not None else None, cells=rows,
                max_hours=hours(longest), total_dissipated_wh=display(total), alerts=alerts)


def build_demo_data():
    return dict(target_fraction="0.8", limit_hours="3", cells=[
        dict(id="A", capacity_ah="50", initial_fraction="0.81", bleed_a="0.25",
             duty_fraction="1", mean_voltage_v="3.6"),
        dict(id="B", capacity_ah="50", initial_fraction="0.82", bleed_a="0.25",
             duty_fraction="0.5", mean_voltage_v="3.7"),
    ])


def md_id(value):
    return re.sub(r"([\\|\x60*_{}\[\]()<>!&~])", r"\\\1", value)


def render_markdown(r):
    limit = "未设置" if r["limit_hours"] is None else r["limit_hours"] + " h"
    lines = [f"# {TITLE}", "", NOTICE, "", f"目标荷电比例 {r['target_fraction']}，时长上限 {limit}（{POLICY}）。",
             "", f"并行均衡最长用时 **{r['max_hours']} h**，总耗散能量 **{r['total_dissipated_wh']} Wh**。",
             "", "|电芯|需移除 Ah|有效电流 A|时长 h|耗散 Wh|", "|---|---:|---:|---:|---:|"]
    for row in r["cells"]:
        lines.append(f"|{md_id(row['id'])}|{row['removable_ah']}|{row['effective_a']}|"
                     f"{row['hours']}|{row['dissipated_wh']}|")
    lines += ["", "## 时长核对", ""]
    for alert in r["alerts"]:
        lines.append(f"- CRITICAL HOURS_EXCEEDED 电芯 {md_id(alert['id'])} 的未舍入时长超过拟议上限。")
    if not r["alerts"]:
        lines.append("未设置上限，未判定越限。" if r["limit_hours"] is None else "均未超过拟议上限。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(source):
    return json.loads(source, parse_float=plain, parse_int=plain,
                      parse_constant=plain, object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="越限返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
