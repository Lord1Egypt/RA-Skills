#!/usr/bin/env python3
"""单机最少延期订单排程。"""

import argparse
import heapq
import json
import re
import sys
from dataclasses import dataclass
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "单机最少延期订单排程"
POLICY = "交期及延期告警规则为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作排程辅助工具，不构成最终审计结论或交付承诺。"


@dataclass(frozen=True)
class Job:
    id: str
    processing: Decimal
    due: Decimal
    release: Decimal


def number(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,99})(?:\.[0-9]{1,100})?", token):
        raise ValueError("须使用普通十进制数，整数和小数部分各最多 100 位")
    value = Decimal(token)
    return value if value else Decimal(0)


def hours(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("小时数类型错误")
    if isinstance(value, Decimal):
        if not value.is_finite() or not -100 <= value.as_tuple().exponent <= 100:
            raise ValueError("小时数无效")
        return number(format(value, "f"))
    return number(str(value))


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(source):
    return json.loads(source, parse_float=number, parse_int=number,
                      parse_constant=number, object_pairs_hook=unique_object)


def validate(data):
    if not isinstance(data, dict) or set(data) != {"jobs"}:
        raise ValueError("顶层对象须仅含 jobs")
    rows = data["jobs"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("jobs 须为非空数组")
    required = {"id", "processing_hours", "due_hour"}
    jobs = []
    seen = set()
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or not required <= row.keys() <= required | {"release_hour"}:
            raise ValueError(f"jobs[{i}] 字段缺失或多余")
        key = row["id"]
        if (not isinstance(key, str) or not key or key != key.strip()
                or not key.isprintable()):
            raise ValueError(f"jobs[{i}] 订单 ID 无效")
        if key in seen:
            raise ValueError(f"jobs[{i}] 订单 ID 重复")
        seen.add(key)
        job = Job(key, hours(row["processing_hours"]), hours(row["due_hour"]),
                  hours(row.get("release_hour", 0)))
        if job.processing <= 0 or job.release < 0 or job.due < job.release:
            raise ValueError(f"jobs[{i}] 要求工时 > 0 且 0 ≤ 释放时刻 ≤ 交期")
        if jobs and job.release != jobs[0].release:
            raise ValueError(f"jobs[{i}] 释放时刻不一致")
        jobs.append(job)
    return jobs


def display(value):
    rounded = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def calculate(data):
    jobs = validate(data)
    # 输入两侧各至多 100 位，另留累加进位及释放时刻空间。
    with localcontext() as ctx:
        ctx.prec = 202 + len(str(len(jobs)))
        ctx.rounding = ROUND_HALF_UP
        release = jobs[0].release
        finish = release
        rank = {key: i for i, key in enumerate(sorted(j.id for j in jobs))}
        jobs.sort(key=lambda j: (j.due, j.id))
        heap = []
        removed = []
        for job in jobs:
            finish += job.processing
            heapq.heappush(heap, (-job.processing, -rank[job.id], job))
            if finish > job.due:
                victim = heapq.heappop(heap)[2]
                removed.append(victim)
                finish -= victim.processing

        excluded = {j.id for j in removed}
        order = [j for j in jobs if j.id not in excluded] + removed
        finish = release
        schedule = []
        alerts = []
        for job in order:
            finish += job.processing
            late = finish > job.due
            schedule.append(dict(id=job.id, processing_hours=display(job.processing),
                                 due_hour=display(job.due), completion_hour=display(finish),
                                 late=late))
            if late:
                alerts.append(dict(level="CRITICAL", code="LATE_JOB", id=job.id))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    release_hour=display(release), removed_ids=[j.id for j in removed],
                    schedule=schedule, late_count=len(alerts), alerts=alerts)


def md_id(key):
    return re.sub(r"([!-/:-@\[-\x60{-~])", r"\\\1", key)


def render_markdown(report):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "",
             f"共同释放时刻 {report['release_hour']} 小时，延期 {report['late_count']} 单。",
             "移除顺序为 " + (" → ".join(map(md_id, report["removed_ids"])) or "无"),
             "", "## 执行顺序", "", "单位为小时，显示最多两位小数，延期按舍入前时刻判定。", "",
             "|订单 ID|加工工时|交期|完工时刻|状态|", "|---|---:|---:|---:|---|"]
    for row in report["schedule"]:
        status = "延期 CRITICAL" if row["late"] else "按期"
        lines.append(f"|{md_id(row['id'])}|{row['processing_hours']}|{row['due_hour']}|"
                     f"{row['completion_hour']}|{status}|")
    return "\n".join(lines)


def demo():
    return {"jobs": [
        {"id": "A", "processing_hours": "4.5", "due_hour": 5},
        {"id": "B", "processing_hours": 3, "due_hour": 6},
        {"id": "C", "processing_hours": 4, "due_hour": 7},
        {"id": "D", "processing_hours": 2, "due_hour": 8},
    ]}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="延期时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = parse_json(raw.decode("utf-8-sig"))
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
