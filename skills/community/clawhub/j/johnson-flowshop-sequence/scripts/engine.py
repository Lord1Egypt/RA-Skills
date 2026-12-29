#!/usr/bin/env python3
"""双机流水作业最短工期排程。"""

import argparse
import json
import re
import string
import sys
from decimal import MAX_EMAX, MIN_EMIN, Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path
from typing import NamedTuple

TITLE = "双机流水作业最短工期排程"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作排程辅助工具，不构成最终审计结论或交期承诺。"
ZERO = Decimal("0")


class Job(NamedTuple):
    id: str
    a: Decimal
    b: Decimal


def parse_token(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("只接受普通十进制数")
    return Decimal(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_json(raw):
    return json.loads(raw, parse_int=parse_token, parse_float=parse_token,
                      parse_constant=parse_token, object_pairs_hook=unique_object)


def duration(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须为非负十进制数")
    n = parse_token(value) if isinstance(value, str) else Decimal(value)
    if not n.is_finite() or n < ZERO:
        raise ValueError(f"{key} 必须为非负有限数")
    return n if n else ZERO


def validate(data):
    if (not isinstance(data, dict) or "jobs" not in data
            or data.keys() - {"jobs", "makespan_limit"}):
        raise ValueError("根对象必填 jobs，仅可选 makespan_limit")
    if not isinstance(data["jobs"], list) or not data["jobs"]:
        raise ValueError("jobs 必须为非空数组")
    jobs = []
    seen = set()
    for index, row in enumerate(data["jobs"]):
        if not isinstance(row, dict) or row.keys() != {"id", "a", "b"}:
            raise ValueError(f"jobs[{index}] 须且仅含 id、a、b")
        name = row["id"]
        if (not isinstance(name, str) or not name or name != name.strip()
                or any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f
                       or c in '\u2028\u2029' or 0xd800 <= ord(c) <= 0xdfff for c in name)):
            raise ValueError(f"jobs[{index}] 的 id 无效")
        if name in seen:
            raise ValueError(f"jobs[{index}] 的 id 重复")
        seen.add(name)
        jobs.append(Job(name, duration(row["a"], f"jobs[{index}].a"),
                        duration(row["b"], f"jobs[{index}].b")))
    limit = duration(data["makespan_limit"], "makespan_limit") if "makespan_limit" in data else None
    return jobs, limit


def fmt(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def johnson_key(job):
    if job.a <= job.b:
        return (False, job.a, job.id)
    return (True, job.b.copy_negate(), job.id)


def schedule(jobs):
    end_a = end_b = ZERO
    rows = []
    idle_b = []
    for job in jobs:
        start_a = end_a
        end_a += job.a
        start_b = max(end_a, end_b)
        if start_b > end_b:
            # 零时长工序不切断连续空闲区间。
            if idle_b and idle_b[-1][1] == end_b:
                idle_b[-1][1] = start_b
            else:
                idle_b.append([end_b, start_b])
        end_b = start_b + job.b
        rows.append(dict(id=job.id, a_start=fmt(start_a), a_finish=fmt(end_a),
                         b_start=fmt(start_b), b_finish=fmt(end_b)))
    return end_b, dict(order=[job.id for job in jobs], makespan=fmt(end_b), schedule=rows,
                       idle_a=[[fmt(end_a), fmt(end_b)]] if end_b > end_a else [],
                       idle_b=[[fmt(left), fmt(right)] for left, right in idle_b])


def calculate(data):
    jobs, limit = validate(data)
    # 对齐最大小数位后，至多累加两倍作业数个时长，预留进位。
    times = [t for job in jobs for t in (job.a, job.b)]
    whole = max(t.adjusted() for t in times) + 1
    scale = max(-t.as_tuple().exponent for t in times)
    with localcontext() as ctx:
        ctx.prec = max(34, max(1, whole) + max(0, scale) + len(str(len(times))))
        # 精度不改变指数范围，进位后的工期也须能在当前 Decimal 实现中表示。
        ctx.Emax = MAX_EMAX
        ctx.Emin = MIN_EMIN
        ctx.rounding = ROUND_HALF_UP
        original, baseline = schedule(jobs)
        best, optimized = schedule(sorted(jobs, key=johnson_key))
        alerts = []
        if limit is not None and best > limit:
            alerts.append(dict(level="CRITICAL", message="最短工期仍超过拟议上限。"))
        elif limit is not None and original > limit:
            alerts.append(dict(level="WARN", message="输入顺序超限，优化后符合拟议上限。"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    makespan_limit=None if limit is None else fmt(limit),
                    baseline=baseline, optimized=optimized, saved_time=fmt(original - best),
                    alerts=alerts)


def build_demo_data():
    return {"jobs": [{"id": "C", "a": 6, "b": 1},
                     {"id": "A", "a": 2, "b": 5},
                     {"id": "B", "a": 3, "b": 3}], "makespan_limit": 11}


def escape_id(name):
    return "".join(f"&#{ord(c)};" if c in string.punctuation else c for c in name)


def render_markdown(report):
    limit = report["makespan_limit"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"工期上限（{POLICY}）为 {limit or '未设置'}。",
             f"输入工期 {report['baseline']['makespan']}，最短工期 {report['optimized']['makespan']}，"
             f"节省 {report['saved_time']}。", "", "## 工期提示", ""]
    lines.extend([f"- **{a['level']}** {a['message']}" for a in report["alerts"]] or ["无预警。"])
    for key, label in (("baseline", "输入顺序"), ("optimized", "优化顺序")):
        plan = report[key]
        lines.extend(["", f"## {label}（工期 {plan['makespan']}）", "",
                      "|作业|一机开始|一机结束|二机开始|二机结束|", "|---|---:|---:|---:|---:|"])
        for row in plan["schedule"]:
            lines.append(f"|{escape_id(row['id'])}|{row['a_start']}|{row['a_finish']}|"
                         f"{row['b_start']}|{row['b_finish']}|")
        lines.append("")
        for machine, field in (("一机", "idle_a"), ("二机", "idle_b")):
            spans = "、".join(f"[{s}, {e})" for s, e in plan[field])
            lines.append(f"- {machine}空闲区间为 {spans or '无'}。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重超限返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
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
