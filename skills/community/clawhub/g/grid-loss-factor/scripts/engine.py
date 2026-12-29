#!/usr/bin/env python3
"""配电馈线分段铜损测算。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "配电馈线分段铜损测算"
NOTICE = "仅供辅助测算，须人工复核，不作为最终审计结论。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
ZERO = D("0")
STEP = D("0.000001")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    token = str(value) if not isinstance(value, D) else format_decimal_input(value)
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{key} 需要普通十进制数，整数最多24位，小数最多12位")
    n = D(token)
    return n if n else ZERO


def format_decimal_input(value):
    if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
        raise ValueError("十进制精度或格式无效")
    return format(value, "f")


def raw_number(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return number(token, "JSON")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 键重复")
    return obj


def read_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=raw_number,
                      parse_int=raw_number, parse_constant=raw_number,
                      object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象必须且只能含 {keys}")


def identifier(value, seen):
    if not isinstance(value, str) or not re.fullmatch(r"[\w-]{1,64}", value):
        raise ValueError("id 仅限 1 至 64 个字母、汉字、数字、下划线或短横线")
    if value in seen:
        raise ValueError("id 重复")
    seen.add(value)
    return value


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def rounded(n):
    return plain(n.quantize(STEP, rounding=ROUND_HALF_UP))


def calculate(data):
    # 四个最多 36 位的因子，加上电流求和、平方和跨段跨时段累加的余量。
    with localcontext(Context(prec=200, rounding=ROUND_HALF_UP)):
        return _calculate(data)


def _calculate(data):
    fields(data, "segments expected_hours intervals")
    segments, intervals = data["segments"], data["intervals"]
    if not isinstance(segments, list) or not segments or not isinstance(intervals, list):
        raise ValueError("segments 须为非空数组，intervals 须为数组")
    expected = number(data["expected_hours"], "expected_hours")
    if expected <= ZERO:
        raise ValueError("expected_hours 必须为正")
    alerts = []
    report = dict(title=TITLE, disclaimer=NOTICE, policy=POLICY, alerts=alerts,
                  expected_hours=plain(expected), observed_hours="0", intervals=[],
                  segments=[], observed_kwh=None, total_kwh=None, largest_segment_ids=[])

    def critical(code, message):
        alerts.append(dict(level="CRITICAL", code=code, message=message))

    resistance = {}
    segment_ids = set()
    for row in segments:
        fields(row, "id resistance_ohm")
        sid = identifier(row["id"], segment_ids)
        r = number(row["resistance_ohm"], "resistance_ohm")
        if r < ZERO:
            critical("NEGATIVE_RESISTANCE", f"段 {sid} 每相电阻为 {plain(r)} Ω，暂停测算。")
        resistance[sid] = r

    def check_gap(start, end):
        if start < end:
            critical("MISSING_INTERVAL", f"缺失时段 [{plain(start)}, {plain(end)}) h。")

    end = observed = ZERO
    seen = set()
    validated = []
    for row in intervals:
        fields(row, "id start_h hours tap_a")
        iid = identifier(row["id"], seen)
        start = number(row["start_h"], "start_h")
        hours = number(row["hours"], "hours")
        if start < end or hours <= ZERO or start + hours > expected:
            raise ValueError(f"{iid} 时段倒序、重叠、越界或时长非正")
        check_gap(end, start)
        end = start + hours
        observed += hours
        taps = row["tap_a"]
        if not isinstance(taps, dict) or taps.keys() != segment_ids:
            raise ValueError(f"{iid} 的 tap_a 必须逐段完整提供")
        currents = {sid: number(taps[sid], "tap_a") for sid in resistance}
        if any(a < ZERO for a in currents.values()):
            raise ValueError(f"{iid} 分接电流不可为负")
        validated.append((iid, start, hours, currents))
    check_gap(end, expected)
    report["observed_hours"] = plain(observed)
    if not validated or any(r < ZERO for r in resistance.values()):
        return report

    energy = dict.fromkeys(resistance, ZERO)
    for iid, start, hours, taps in validated:
        current = ZERO
        rows = []
        for sid in reversed(resistance):
            current += taps[sid]
            watts = D("3") * current * current * resistance[sid]
            kwh = watts * hours / D("1000")
            energy[sid] += kwh
            rows.append(dict(id=sid, tap_a=plain(taps[sid]), current_a=plain(current),
                             loss_w=rounded(watts), loss_kwh=rounded(kwh)))
        report["intervals"].append(dict(id=iid, start_h=plain(start), hours=plain(hours),
                                        segments=rows[::-1]))

    report["segments"] = [dict(id=sid, resistance_ohm=plain(resistance[sid]),
                               observed_kwh=rounded(kwh)) for sid, kwh in energy.items()]
    report["observed_kwh"] = rounded(sum(energy.values(), ZERO))
    if not alerts:
        report["total_kwh"] = report["observed_kwh"]
        peak = max(energy.values())
        report["largest_segment_ids"] = [sid for sid, kwh in energy.items() if kwh == peak]
    return report


def build_demo_data():
    return dict(expected_hours=4,
                segments=[dict(id="S1", resistance_ohm="0.08"),
                          dict(id="S2", resistance_ohm="0.12")],
                intervals=[dict(id="T1", start_h=0, hours=2, tap_a=dict(S1=40, S2=60)),
                           dict(id="T2", start_h=3, hours=1, tap_a=dict(S1=20, S2=30))])


def markdown_id(value):
    # identifier() excludes backticks and table delimiters.
    return f"`{value}`"


def render_markdown(r):
    lines = [f"# {r['title']}", "", r["disclaimer"], f"参数标记为 {r['policy']}。",
             "", f"预期 {r['expected_hours']} h，已观测 {r['observed_hours']} h。",
             "", "## 数据复核", ""]
    for a in r["alerts"]:
        message = a["message"]
        if a["code"] == "NEGATIVE_RESISTANCE":
            # JSON keeps the plain message. IDs cannot contain spaces.
            prefix, sid, detail = message.split(" ", 2)
            message = f"{prefix} {markdown_id(sid)} {detail}"
        lines.append(f"- **{a['level']}** {a['code']}　{message}")
    if not r["alerts"]:
        lines.append("未发现数据冲突。")
    if r["observed_kwh"] is None:
        return "\n".join(lines + ["", "无可用测算结果。"])
    lines += ["", "## 分段汇总", "", "|段|每相电阻 Ω|观测铜损 kWh|", "|---|---:|---:|"]
    for s in r["segments"]:
        lines.append(f"|{markdown_id(s['id'])}|{s['resistance_ohm']}|{s['observed_kwh']}|")
    lines += ["", f"观测小计 {r['observed_kwh']} kWh。"]
    if r["total_kwh"] is None:
        lines.append("时段不完整，暂停全期合计与最大损耗段判定。")
    else:
        winners = "、".join(markdown_id(sid) for sid in r["largest_segment_ids"])
        lines.append(f"全期合计 {r['total_kwh']} kWh，最大损耗段为 {winners}。")
    lines += ["", "## 时段明细", "", "|时段|起点 h|时长 h|段|分接 A|段电流 A|铜损 W|铜损 kWh|",
              "|---|---:|---:|---|---:|---:|---:|---:|"]
    for t in r["intervals"]:
        for s in t["segments"]:
            lines.append(f"|{markdown_id(t['id'])}|{t['start_h']}|{t['hours']}|"
                         f"{markdown_id(s['id'])}|{s['tap_a']}|"
                         f"{s['current_a']}|{s['loss_w']}|{s['loss_kwh']}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 路径")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else read_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
