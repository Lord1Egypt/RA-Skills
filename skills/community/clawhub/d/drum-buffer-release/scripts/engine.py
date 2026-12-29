#!/usr/bin/env python3
"""瓶颈鼓缓冲绳投料排程，单鼓连续时间模型。"""

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "瓶颈鼓缓冲绳投料排程"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作排程辅助工具，不构成最终审计结论或投料指令。"
ZERO = D("0")
HUNDRED = D("100")
REQUIRED = {"job_id", "sequence", "drum_minutes", "due_time", "lead_minutes", "buffer_minutes"}


def decimal_token(token):
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,6})?", token):
        raise ValueError("请使用普通十进制数，整数最多24位，小数最多6位")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -6 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{field} 精度或数值无效")
        value = format(value, "f")
    n = decimal_token(str(value))
    if n < ZERO or (field in ("sequence", "drum_minutes", "due_time") and not n):
        raise ValueError(f"{field} 超出允许范围")
    if field == "sequence" and n != n.to_integral_value():
        raise ValueError("sequence 必须为正整数")
    return n or ZERO


def validate(data):
    if not isinstance(data, dict) or set(data) != {"jobs"}:
        raise ValueError("根对象仅允许 jobs")
    jobs = data["jobs"]
    if not isinstance(jobs, list) or not 1 <= len(jobs) <= 10000:
        raise ValueError("jobs 须为含1至10000项的数组")
    seen = set()
    rows = []
    for index, job in enumerate(jobs, 1):
        if not isinstance(job, dict) or not REQUIRED <= job.keys() <= REQUIRED | {"actual_arrival"}:
            raise ValueError(f"第{index}项字段缺失或多余")
        key = job["job_id"]
        if (not isinstance(key, str) or not 1 <= len(key) <= 64 or key != key.strip()
                or any(unicodedata.category(c) in {"Cc", "Cf", "Cs", "Zl", "Zp"} for c in key)):
            raise ValueError(f"第{index}项 job_id 无效")
        if key in seen:
            raise ValueError(f"第{index}项 job_id 重复")
        seen.add(key)
        row = {k: number(v, k) for k, v in job.items() if k != "job_id"}
        if rows and row["sequence"] < rows[-1]["sequence"]:
            raise ValueError(f"第{index}项 sequence 倒序")
        rows.append(dict(row, job_id=key))
    return rows


def display(value, scale="0.000001"):
    if value is None:
        return None
    rounded = value.quantize(D(scale), rounding=ROUND_HALF_UP)
    return format(rounded.normalize(), "f") if rounded else "0"


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        rows = validate(data)
        next_start = None
        for row in reversed(rows):
            due = row["due_time"]
            end = due if next_start is None else min(due, next_start)
            start = end - row["drum_minutes"]
            protected = start - row["buffer_minutes"]
            release = protected - row["lead_minutes"]
            row.update(drum_start=start, drum_end=end, protected_arrival=protected,
                       release_time=release)
            next_start = start
        return report(rows)


def report(rows):
    counts = Counter(row["sequence"] for row in rows)
    alerts, schedule = [], []
    for row in rows:
        key = row["job_id"]

        def alert(level, code, message):
            alerts.append(dict(job_id=key, level=level, code=code, message=message))

        if counts[row["sequence"]] > 1:
            alert("CRITICAL", "DUPLICATE_SEQUENCE", "序号重复，暂按输入顺序试排")
        if row["release_time"] < ZERO:
            alert("CRITICAL", "BEFORE_ORIGIN", "投料早于时间原点，请复核可行性")
        buffer = row["buffer_minutes"]
        if not buffer:
            alert("WARNING", "ZERO_BUFFER", "零缓冲，无法计算穿透率")
        actual = row.get("actual_arrival")
        delay = pct = None
        if actual is not None:
            delay = max(ZERO, actual - row["protected_arrival"])
            if buffer:
                pct = delay * HUNDRED / buffer
            if actual > row["drum_start"]:
                alert("CRITICAL", "LATE_ARRIVAL", "实到晚于鼓开工")
            elif delay:
                alert("WARNING", "BUFFER_USED", "已消耗缓冲，尚未晚于鼓开工")
        slot = {k: display(row.get(k)) for k in (
            "sequence", "due_time", "drum_minutes", "lead_minutes", "buffer_minutes",
            "release_time", "protected_arrival", "drum_start", "drum_end", "actual_arrival")}
        schedule.append(dict(job_id=key, **slot, penetration_minutes=display(delay),
                             penetration_pct=display(pct, "0.01")))
    return dict(skill_id="437_drum_buffer_release", policy=POLICY, disclaimer=NOTICE,
                schedule=schedule, alerts=alerts)


def build_demo_data():
    return {"jobs": [
        dict(job_id=key, sequence=seq, drum_minutes=30, due_time=due, lead_minutes=20,
             buffer_minutes=buffer, actual_arrival=actual)
        for key, seq, due, buffer, actual in (
            ("A", 1, 110, 10, 49), ("B", 2, 120, 10, 85), ("C", 3, 170, 0, 142))
    ]}


def markdown_id(key):
    return re.sub(r"([^a-zA-Z0-9\u4e00-\u9fff ])", lambda m: f"&#{ord(m[0])};", key)


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"告警规则为{r['policy']}。",
             "", "## 投料与鼓排程（分钟）", "",
             "|作业|序号|交期|鼓时长|前置|缓冲|投料|保护到达|鼓开工|鼓完工|实到|穿透分钟|穿透率 (%)|",
             "|---|" + "---:|" * 12]
    for row in r["schedule"]:
        cells = [markdown_id(row["job_id"])]
        cells.extend(v if v is not None else "—" for k, v in row.items() if k != "job_id")
        lines.append("|" + "|".join(cells) + "|")
    lines.extend(["", "## 风险提示", ""])
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} · {markdown_id(a['job_id'])} · {a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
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
        result = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(result))
    critical = any(a["level"] == "CRITICAL" for a in result["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
