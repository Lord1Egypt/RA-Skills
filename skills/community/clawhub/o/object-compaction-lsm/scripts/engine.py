#!/usr/bin/env python3
"""分层合并写放大核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "分层合并写放大核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或设备寿命承诺。"
VOLUMES = {
    "logical_bytes": "窗口逻辑写入",
    "flush_bytes": "刷盘写入",
    "daily_logical_bytes": "日逻辑写入",
    "device_endurance_bytes": "设备剩余耐写量",
}
PARTS = ("source_bytes", "overlap_bytes", "discarded_bytes")
ZERO = D("0")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def plain_token(token):
    if "e" in token or "E" in token or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止指数及非有限数")
    return D(token)


def parse_json(raw):
    return json.loads(raw, parse_int=plain_token, parse_float=plain_token,
                      parse_constant=plain_token, object_pairs_hook=unique_object)


def byte_count(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 应为字节数")
    if isinstance(value, str) and not re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", value):
        raise ValueError(f"{key} 需要普通十进制表示")
    n = D(value)
    if not n.is_finite() or n < ZERO or n.adjusted() >= 38 or n != n.to_integral_value():
        raise ValueError(f"{key} 应为最多 38 位的非负整数")
    return n.quantize(D("1"), rounding=ROUND_HALF_UP).copy_abs()


def fields(obj, keys, label):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError(f"{label} 必须为对象且仅含字段 {', '.join(keys)}")


def rounded(value, scale):
    return format(value.quantize(D(scale), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        # 每个量小于 10^38，最多 10000 次合并，天数公式的分母小于 10^81。
        ctx.prec = 180
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, (*VOLUMES, "merges"), "输入")
    volumes = {k: byte_count(data[k], k) for k in VOLUMES}
    merges = data["merges"]
    if not isinstance(merges, list) or len(merges) > 10000:
        raise ValueError("merges 应为最多 10000 项的数组")
    alerts = []

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    for key, value in volumes.items():
        if not value:
            level = "WARNING" if key == "flush_bytes" else "CRITICAL"
            alert(level, "ZERO_" + key.upper(), VOLUMES[key] + "为零")

    rows = []
    seen = set()
    total = ZERO
    conflict = False
    for index, item in enumerate(merges):
        fields(item, ("id", *PARTS), f"merges[{index}]")
        mid = item["id"]
        if not isinstance(mid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", mid):
            raise ValueError(f"merges[{index}] 的 id 无效")
        if mid in seen:
            raise ValueError(f"merges[{index}] 的 id 重复")
        seen.add(mid)
        source, overlap, discarded = (byte_count(item[k], f"merges[{index}].{k}") for k in PARTS)
        available = source + overlap
        if not source:
            alert("WARNING", "ZERO_SOURCE", f"合并 {mid} 源字节为零")
        if discarded > available:
            conflict = True
            rewritten = None
            alert("CRITICAL", "EXCESS_DISCARD", f"合并 {mid} 丢弃量超过输入 {available} 字节")
        else:
            rewritten = available - discarded
            total += rewritten
        rows.append(dict(id=mid, source_bytes=source, overlap_bytes=overlap,
                         discarded_bytes=discarded, rewritten_bytes=rewritten))

    written = amplification = daily_written = days = None
    logical = volumes["logical_bytes"]
    daily = volumes["daily_logical_bytes"]
    if not conflict:
        written = volumes["flush_bytes"] + total
        if not written:
            alert("CRITICAL", "ZERO_WRITES", "窗口总写入为零，无法推算耐写天数")
        if logical:
            amplification = rounded(written / logical, "0.000001")
            # 保留原始分子和分母，避免用显示值反推天数。
            product = daily * written
            daily_written = rounded(product / logical, "0.01")
            if product:
                days = rounded(volumes["device_endurance_bytes"] * logical / product, "0.01")
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, **volumes, merges=rows,
                rewritten_bytes=None if conflict else total, total_written_bytes=written,
                write_amplification=amplification, daily_written_bytes=daily_written,
                endurance_days=days, alerts=alerts)


def build_demo_data():
    return dict(logical_bytes=1048576, flush_bytes=983040, daily_logical_bytes=1073741824,
                device_endurance_bytes=5000000000000, merges=[
                    dict(id="L1", source_bytes=983040, overlap_bytes=65536, discarded_bytes=32768),
                    dict(id="L2", source_bytes=524288, overlap_bytes=0, discarded_bytes=524289),
                ])


def render_markdown(report):
    def show(value):
        return "无法计算" if value is None else str(value)

    lines = [f"# {TITLE}", "", report["disclaimer"], f"预警规则为{report['policy']}。",
             "", "## 风险提示", ""]
    for a in report["alerts"]:
        # 仅在展示时标记“合并 <编号> ”前缀，保留 JSON 原文。
        message = re.sub(r"^合并 (\S+) ", r"合并 `\1` ", a["message"])
        lines.append(f"- **{a['level']}** {a['code']}　{message}")
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 核算结果", "", "|指标|数值|", "|---|---:|"]
    labels = {**{k: v + "（字节）" for k, v in VOLUMES.items()},
              "rewritten_bytes": "合并重写（字节）", "total_written_bytes": "窗口总写入（字节）",
              "write_amplification": "写放大倍数", "daily_written_bytes": "日写入（字节）",
              "endurance_days": "预计耐写天数"}
    lines.extend(f"|{label}|{show(report[key])}|" for key, label in labels.items())
    lines += ["", "## 合并明细（字节）", "", "|编号|源|重叠|丢弃|重写|", "|---|---:|---:|---:|---:|"]
    for row in report["merges"]:
        counts = "|".join(show(row[k]) for k in (*PARTS, "rewritten_bytes"))
        lines.append(f"|`{row['id']}`|{counts}|")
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
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=str, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
