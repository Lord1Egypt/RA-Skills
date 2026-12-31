#!/usr/bin/env python3
"""绿电属性剥离残余因子核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "绿电属性剥离残余因子核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不构成最终审计结论。"
ZERO = D("0")
QUANTUM = D("0.000000000001")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D) and (not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0):
        raise ValueError(f"{key} 十进制精度无效")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{key} 须为普通十进制，整数最多 24 位，小数最多 12 位")
    result = D(value)
    if result < ZERO:
        raise ValueError(f"{key} 不得为负")
    return result or ZERO


def plain(value):
    if not value:
        return "0"
    s = format(value, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"对象须且仅含 {keys}")


def validate(data):
    fields(data, "sources untracked_mwh")
    sources = data["sources"]
    if not isinstance(sources, list) or not 1 <= len(sources) <= 10000:
        raise ValueError("sources 需要 1 至 10000 条记录")
    seen = set()
    rows = []
    for row in sources:
        fields(row, "id generation_mwh factor assigned_mwh")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff.-]{1,64}", key):
            raise ValueError("来源 ID 格式错误")
        if key in seen:
            raise ValueError("来源 ID 重复")
        seen.add(key)
        rows.append((key, number(row["generation_mwh"], "generation_mwh"),
                     number(row["factor"], "factor"), number(row["assigned_mwh"], "assigned_mwh")))
    return rows, number(data["untracked_mwh"], "untracked_mwh")


def calculate(data):
    rows, consumption = validate(data)
    # 最多 4 位汇总进位，三个 36 位有效数相乘，并为除法保留保护位。
    with localcontext() as ctx:
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        return account(rows, consumption)


def account(rows, consumption):
    alerts = []
    details = []
    report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, alerts=alerts,
                  untracked_mwh=plain(consumption), sources=details, mix=None, usage=None)

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, message=message))

    generation = assigned = gross = attributed = residual = ZERO
    for key, volume, factor, claim in rows:
        remaining = volume - claim
        if remaining < ZERO:
            alert("OVERASSIGNED", f"{key} 分配量超过发电量 {plain(-remaining)} MWh")
        details.append(dict(id=key, generation_mwh=plain(volume), factor=plain(factor),
                            assigned_mwh=plain(claim),
                            residual_mwh=plain(remaining) if remaining >= ZERO else None,
                            attributed_t=plain(claim * factor) if remaining >= ZERO else None,
                            residual_t=plain(remaining * factor) if remaining >= ZERO else None))
        generation += volume
        assigned += claim
        gross += volume * factor
        attributed += claim * factor
        residual += remaining * factor
    if alerts:
        return report
    balance = generation - assigned
    if not balance:
        alert("EMPTY_MIX", "残余电量为零，无法计算因子")
        return report
    report["mix"] = dict(generation_mwh=plain(generation), assigned_mwh=plain(assigned),
                         residual_mwh=plain(balance), gross_t=plain(gross),
                         attributed_t=plain(attributed), residual_t=plain(residual),
                         residual_factor=plain((residual / balance).quantize(QUANTUM)),
                         difference_t=plain(gross - attributed - residual))
    if consumption > balance:
        alert("EXCESS_USAGE", f"未追踪用电超出残余电量 {plain(consumption - balance)} MWh")
        return report
    if consumption < balance:
        alert("PARTIAL_USAGE", "未追踪用电仅覆盖部分残余电量", "WARNING")
    # 直接用原始分子和分母分摊，不回用展示因子。余量承接舍入尾差。
    used = (residual * consumption / balance).quantize(D("0.000000000000000000000001"))
    unused = residual - used
    report["usage"] = dict(untracked_t=plain(used), unused_mwh=plain(balance - consumption),
                           unused_t=plain(unused), difference_t=plain(gross - attributed - used - unused))
    return report


def build_demo_data():
    return dict(sources=[
        dict(id="风电", generation_mwh="800", factor="0", assigned_mwh="600"),
        dict(id="常规电源", generation_mwh="600", factor="0.72", assigned_mwh="100")],
        untracked_mwh="720")


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, f"参数状态为{POLICY}。电量单位 MWh，排放单位 tCO₂e，因子单位 tCO₂e/MWh。",
             "", "## 核查提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']}　{a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 来源剥离", "", "|来源|发电量|因子|已分配|残余电量|归属排放|残余排放|",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for row in report["sources"]:
        lines.append("|" + "|".join(v if v is not None else "—" for v in row.values()) + "|")
    lines += ["", "## 排放核对", "", f"未追踪用电 {report['untracked_mwh']} MWh。"]
    m, u = report["mix"], report["usage"]
    if m:
        lines += ["", f"发电 {m['generation_mwh']}，已分配 {m['assigned_mwh']}，残余 {m['residual_mwh']}，"
                  f"残余因子 **{m['residual_factor']}**。",
                  "", f"总排放 {m['gross_t']}，归属排放 {m['attributed_t']}，残余排放 {m['residual_t']}，"
                  f"差额 {m['difference_t']}。"]
    if u:
        lines += ["", f"未追踪用电排放 {u['untracked_t']}，未使用电量 {u['unused_mwh']}，"
                  f"未使用排放 {u['unused_t']}，分摊后差额 {u['difference_t']}。"]
    else:
        lines += ["", "存在冲突，停止用电排放分摊。"]
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def numeric_token(token):
    if "e" in token or "E" in token or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("不接受指数或非有限数")
    return number(token, "JSON 数值")


def decode(raw):
    # 保留原始小数位数，避免极小十进制数转成指数形式。
    return json.loads(raw, parse_int=numeric_token, parse_float=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = (sys.stdin.buffer.read().decode("utf-8-sig") if args.input == Path("-")
                   else args.input.read_text(encoding="utf-8-sig"))
            data = decode(raw)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
