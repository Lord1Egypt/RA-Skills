#!/usr/bin/env python3
"""流式水位线迟到丢弃复盘。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path
from string import punctuation

TITLE = "流式水位线迟到丢弃复盘"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助复盘，不作为最终审计结论。"
ZERO = D("0")
TICK = D("0.000000000001")
MD_ESCAPES = str.maketrans({c: "\\" + c for c in punctuation})


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("时间参数必须为十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,36}(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅支持普通十进制数，整数最多36位，小数最多12位")
    n = D(token)
    if n < ZERO:
        raise ValueError("时间参数不能为负")
    return n or ZERO


def identifier(value):
    if (not isinstance(value, str) or not value or value != value.strip()
            or any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029"
                   or 0xd800 <= ord(c) <= 0xdfff for c in value)):
        raise ValueError("标识须为无首尾空白、无控制字符的非空文本")
    return value


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_json(text):
    return json.loads(text, parse_int=number, parse_float=number, parse_constant=number,
                      object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names.split()):
        raise ValueError(f"字段必须且只能包含 {names}")


def display(n):
    if n is None:
        return None
    n = n.quantize(TICK, rounding=ROUND_HALF_UP)
    return format(n, "f").rstrip("0").rstrip(".") if n else "0"


def calculate(data):
    with localcontext() as ctx:
        # At most 48 digits in the integer window index, plus carry.
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return replay(data)


def replay(data):
    fields(data, "partitions lag window_width events")
    for key in ("partitions", "events"):
        if not isinstance(data[key], list) or not data[key]:
            raise ValueError(f"{key} 必须为非空数组")
    maxima = {}
    for item in data["partitions"]:
        part = identifier(item)
        if part in maxima:
            raise ValueError("活跃分区重复")
        maxima[part] = None
    lag = number(data["lag"])
    width = number(data["window_width"])
    seen = set()
    rows, alerts = [], []
    watermark = None
    late = accepted = skipped = ZERO

    def alert(level, code, message, event_id=None):
        alerts.append(dict(level=level, code=code, message=message, event_id=event_id))

    if not width:
        alert("CRITICAL", "ZERO_WIDTH", "窗宽为零，暂停窗口判定。")
    for event in data["events"]:
        fields(event, "id partition event_time")
        eid = identifier(event["id"])
        if eid in seen:
            raise ValueError("事件 ID 重复")
        seen.add(eid)
        part = identifier(event["partition"])
        t = number(event["event_time"])
        prior = watermark
        end = None
        status = "SKIPPED"
        if part not in maxima:
            alert("CRITICAL", "UNKNOWN_PARTITION", "未知分区，跳过该事件。", eid)
        else:
            if width:
                end = t - t % width + width
                if prior is not None and end <= prior:
                    status = "LATE_DROP"
                    late += D(1)
                    alert("WARNING", "LATE_DROP", "窗口已关闭，模拟丢弃。", eid)
                else:
                    status = "ACCEPTED"
                    accepted += D(1)
            if maxima[part] is None or t > maxima[part]:
                maxima[part] = t
                if None not in maxima.values():
                    watermark = min(maxima.values()) - lag
        if status == "SKIPPED":
            skipped += D(1)
        rows.append(dict(id=eid, partition=part, event_time=display(t),
                         window_end=display(end), prior_watermark=display(prior),
                         partition_max=display(maxima.get(part)), watermark=display(watermark),
                         status=status))
    total = accepted + late
    pct = (late * D(100) / total).quantize(D("0.01"), rounding=ROUND_HALF_UP) if total else None
    return dict(skill_id="453_stream_watermark_late", policy=POLICY, disclaimer=NOTICE,
                lag=display(lag), window_width=display(width),
                partition_maxima={p: display(t) for p, t in maxima.items()},
                watermark=display(watermark), accepted_count=int(accepted),
                late_count=int(late), skipped_count=int(skipped),
                late_pct=format(pct, "f") if total else None, trace=rows, alerts=alerts)


def build_demo_data():
    return dict(partitions=["A", "B"], lag=2, window_width=10,
                events=[dict(id=e, partition=p, event_time=t) for e, p, t in
                        [("a", "A", 25), ("b", "B", 22), ("c", "A", 19),
                         ("d", "B", 20), ("e", "X", 40)]])


def cell(value):
    if value is None:
        return "—"
    return value.translate(MD_ESCAPES)


def render_markdown(r):
    pct = r["late_pct"] + "%" if r["late_pct"] is not None else "无可判定事件"
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"参数及告警规则均为{r['policy']}。滞后量 {r['lag']}，窗宽 {r['window_width']}。",
             "", f"接收 {r['accepted_count']}，迟到丢弃 {r['late_count']}，跳过 {r['skipped_count']}，"
             f"丢弃率 {pct}。最终水位线 {r['watermark'] or '未初始化'}。",
             "", "## 告警", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']}（{cell(a['event_id'])}）{a['message']}")
    if not r["alerts"]:
        lines.append("无告警。")
    lines += ["", "## 最终分区最大值", ""]
    lines.extend(f"- {cell(p)}　{t or '未初始化'}" for p, t in r["partition_maxima"].items())
    lines += ["", "## 到达顺序明细", "",
              "|事件|分区|事件时间|窗口终点|此前水位|分区最大值|此后水位|结果|",
              "|---|---|---:|---:|---:|---:|---:|---|"]
    labels = {"ACCEPTED": "接收", "LATE_DROP": "迟到丢弃", "SKIPPED": "跳过"}
    for row in r["trace"]:
        lines.append(f"|{cell(row['id'])}|{cell(row['partition'])}|{row['event_time']}|"
                     f"{row['window_end'] or '—'}|{row['prior_watermark'] or '—'}|"
                     f"{row['partition_max'] or '—'}|{row['watermark'] or '—'}|{labels[row['status']]}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重告警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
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
