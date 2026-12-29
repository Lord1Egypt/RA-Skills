#!/usr/bin/env python3
"""流水并行微批空泡测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "流水并行微批空泡测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助测算工具，结果须经人工复核，不构成最终审计结论。"
ZERO = D("0")
HUNDRED = D("100")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def token(raw):
    if "e" in raw or "E" in raw or raw in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("不接受科学计数法或非有限数")
    # Preserve the spelling and distinguish numeric tokens from string IDs.
    if len(raw) > 32:
        raise ValueError("数值过长")
    return D(raw)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -9 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 精度或格式无效")
        raw = format(value, "f")
    else:
        raw = str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,17})(?:\.[0-9]{1,9})?", raw):
        raise ValueError(f"{key} 格式或位数无效")
    n = D(raw)
    if n < ZERO:
        raise ValueError(f"{key} 不得为负")
    return n or ZERO


def validate(data):
    required = {"batch_count", "stages"}
    if not isinstance(data, dict) or not required <= data.keys() <= required | {"min_utilization_pct"}:
        raise ValueError("顶层字段缺失或多余")
    count = number(data["batch_count"], "batch_count")
    if count != count.to_integral_value() or count < D("1"):
        raise ValueError("微批数须为正整数")
    rows = data["stages"]
    if not isinstance(rows, list) or not rows or count * D(len(rows)) > D("1000000"):
        raise ValueError("阶段列表须非空，阶段数乘微批数不得超过 1000000")
    limit = None
    if "min_utilization_pct" in data:
        limit = number(data["min_utilization_pct"], "min_utilization_pct")
        if limit > HUNDRED:
            raise ValueError("利用率下限不得超过 100")
    stages = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or row.keys() != {"id", "forward_ms", "backward_ms"}:
            raise ValueError("阶段字段缺失或多余")
        name = row["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[\w.-]{1,64}", name):
            raise ValueError("阶段 ID 无效")
        if name in seen:
            raise ValueError("阶段 ID 重复")
        seen.add(name)
        stages.append((name, number(row["forward_ms"], "forward_ms"),
                       number(row["backward_ms"], "backward_ms")))
    return count, stages, limit


def sweep(stages, batches, start, backward=False):
    # In-place frontier: each entry still holds this stage's previous batch finish.
    ends = [start] * len(stages)
    order = range(len(stages))
    if backward:
        order = order[::-1]
        batches = batches[::-1]
    for _ in batches:
        upstream = start
        for i in order:
            runtime = stages[i][2 if backward else 1]
            upstream = max(upstream, ends[i]) + runtime
            ends[i] = upstream
    return ends


def plain(value):
    s = format(value.quantize(D("0.000000001"), rounding=ROUND_HALF_UP), "f")
    return s.rstrip("0").rstrip(".")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        count, stages, limit = validate(data)
        batches = range(int(count))
        forward = sweep(stages, batches, ZERO)
        flush = forward[-1]
        backward = sweep(stages, batches, flush, backward=True)
        total = backward[0]
        rows, alerts = [], []
        for i, (name, fwd, bwd) in enumerate(stages):
            for field, duration in (("forward_ms", fwd), ("backward_ms", bwd)):
                if duration == ZERO:
                    alerts.append(dict(level="CRITICAL", code="ZERO_RUNTIME", id=name, field=field))
            busy = count * (fwd + bwd)
            pct = None
            if total:
                if limit is not None and busy * HUNDRED < limit * total:
                    alerts.append(dict(level="WARNING", code="LOW_UTILIZATION",
                                       id=name, field="utilization_pct"))
                pct = format((busy * HUNDRED / total).quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")
            rows.append(dict(id=name, forward_finish_ms=plain(forward[i]),
                             backward_finish_ms=plain(backward[i]), busy_ms=plain(busy),
                             idle_ms=plain(total - busy), utilization_pct=pct))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, batch_count=int(count),
                    min_utilization_pct=None if limit is None else plain(limit),
                    flush_ms=plain(flush), total_ms=plain(total), stages=rows, alerts=alerts)


def build_demo_data():
    return dict(batch_count=4, min_utilization_pct=60, stages=[
        dict(id="S1", forward_ms=3, backward_ms=6),
        dict(id="S2", forward_ms=2, backward_ms=3),
        dict(id="S3", forward_ms=0, backward_ms=4)])


def render_markdown(r):
    limit = r["min_utilization_pct"]
    threshold = "未设置" if limit is None else limit + "%"
    lines = [f"# {TITLE}", "", NOTICE, "", f"利用率下限（{POLICY}）为 {threshold}。",
             f"微批数 {r['batch_count']}，前向清空时刻 {r['flush_ms']} ms，总耗时 {r['total_ms']} ms。",
             "", "## 阶段统计（时间单位 ms）", "",
             "|阶段|前向完成|反向完成|忙碌|空闲|利用率|", "|---|---:|---:|---:|---:|---:|"]
    for s in r["stages"]:
        pct = "无法计算" if s["utilization_pct"] is None else s["utilization_pct"] + "%"
        lines.append(f"|`{s['id']}`|{s['forward_finish_ms']}|{s['backward_finish_ms']}|"
                     f"{s['busy_ms']}|{s['idle_ms']}|{pct}|")
    lines += ["", "## 风险提示", ""]
    labels = {"forward_ms": "前向耗时为零", "backward_ms": "反向耗时为零",
              "utilization_pct": "利用率低于拟议下限"}
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']}　`{a['id']}` {labels[a['field']]}")
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=token, parse_int=token,
            parse_constant=token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        reason = str(exc) if type(exc) is ValueError else "请检查文件路径、UTF-8 编码及 JSON 格式"
        print(f"[ERROR] 输入无效，{reason}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
