#!/usr/bin/env python3
"""透析椅消毒周转占用核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "透析椅消毒周转占用核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作排班辅助，须人工复核，不构成最终审计结论。"
ZERO = D("0")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("分钟数必须是十进制数")
    token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,6})?", token):
        raise ValueError("分钟数须为普通十进制，整数最多18位，小数最多6位")
    n = D(token)
    if n < ZERO:
        raise ValueError("分钟数不可为负")
    return n or ZERO


def raw_number(token):
    if "e" in token or "E" in token:
        raise ValueError("不支持科学计数法")
    # 返回 Decimal，避免 JSON 数值充当字符串 ID。
    return number(token)


def display(n):
    with localcontext() as ctx:
        ctx.prec = 50
        rounded = n.quantize(D("0.000001"), rounding=ROUND_HALF_UP)
        return format(rounded.normalize(), "f") if rounded else "0"


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 存在重复字段")
    return obj


def parse_json(source):
    return json.loads(source, parse_int=raw_number, parse_float=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names.split()):
        raise ValueError(f"对象应且仅应包含 {names}")


def identifier(value, seen):
    if not isinstance(value, str) or not re.fullmatch(r"[\w.-]{1,64}", value):
        raise ValueError("ID 须为 1 至 64 位字母、数字、下划线、点或短横线")
    if value in seen:
        raise ValueError(f"重复 ID {value}")
    seen.add(value)
    return value


def interval(row, label):
    start, end = number(row["start"]), number(row["end"])
    if end < start:
        raise ValueError(f"REVERSED_INTERVAL {label} 结束早于开始")
    if end == start:
        raise ValueError(f"EMPTY_INTERVAL {label} 时段长度为零")
    return start, end


def merge(ranges):
    result = []
    for start, end in sorted(ranges):
        if result and start <= result[-1][1]:
            result[-1] = (result[-1][0], max(end, result[-1][1]))
        else:
            result.append((start, end))
    return result


def gaps_in(windows, occupied):
    for left, right in windows:
        cursor = left
        for start, end in occupied:
            if start >= right:
                break
            if start > cursor:
                yield cursor, start
            cursor = max(cursor, end)
            if cursor >= right:
                break
        if cursor < right:
            yield cursor, right


def span(start, end):
    return dict(start=display(start), end=display(end))


def prior_conflicts(releases, first, limit, start):
    # 固定同椅先场的索引范围。嵌套场次可能早于首场释放，仍需逐项判断。
    for index in range(first, limit):
        stop, sid = releases[index]
        if stop > start:
            yield sid


def chair_report(row, chair, session_ids, cleaning, cycle, alerts, stream):
    windows = []
    for i, window in enumerate(row["windows"]):
        fields(window, "start end")
        windows.append(interval(window, f"{chair} windows[{i}]"))
    windows = merge(windows)
    sessions = []
    for item in row["sessions"]:
        fields(item, "session_id start end")
        sid = identifier(item["session_id"], session_ids)
        start, end = interval(item, sid)
        sessions.append((start, end, sid))

    extended = []
    releases = []
    first = 0
    for start, end, sid in sorted(sessions):
        release = end + cleaning
        extended.append(dict(session_id=sid, **span(start, end), release=display(release)))
        # 开始时间单调递增，已释放的连续前缀不再参与之后的冲突检查。
        while first < len(releases) and releases[first][0] <= start:
            first += 1
        if first < len(releases):
            prior = prior_conflicts(releases, first, len(releases), start)
            alerts.append(dict(level="CRITICAL", code="CHAIR_OVERLAP", chair_id=chair,
                               session_id=sid, conflicts_with=prior if stream else list(prior)))
        releases.append((release, sid))
        if not any(a <= start and release <= b for a, b in windows):
            alerts.append(dict(level="WARNING", code="OUTSIDE_WINDOW", chair_id=chair,
                               session_id=sid, conflicts_with=[]))

    occupied = merge((start, end + cleaning) for start, end, _ in sessions)
    gaps = []
    count = ZERO
    for start, end in gaps_in(windows, occupied):
        slots = (end - start) // cycle
        count += slots
        gaps.append(dict(**span(start, end), slots=display(slots)))
    return dict(chair_id=chair, windows=[span(*w) for w in windows], sessions=extended,
                occupied=[span(*s) for s in occupied], gaps=gaps, slots=display(count))


def calculate(data, *, stream=False):
    """默认返回可复用的 JSON 数据。CLI 按需逐条展开冲突先场。"""
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        fields(data, "session_minutes cleaning_minutes chairs")
        duration = number(data["session_minutes"])
        cleaning = number(data["cleaning_minutes"])
        if not duration:
            raise ValueError("session_minutes 必须大于零")
        cycle = duration + cleaning
        if not isinstance(data["chairs"], list) or not 1 <= len(data["chairs"]) <= 1000:
            raise ValueError("chairs 须有 1 至 1000 条记录")
        chair_ids, session_ids = set(), set()
        alerts, chairs = [], []
        total = ZERO
        for row in data["chairs"]:
            fields(row, "chair_id windows sessions")
            chair = identifier(row["chair_id"], chair_ids)
            if not isinstance(row["windows"], list) or not 1 <= len(row["windows"]) <= 1000:
                raise ValueError("每椅 windows 须有 1 至 1000 条记录")
            if not isinstance(row["sessions"], list) or len(row["sessions"]) > 1000:
                raise ValueError("每椅 sessions 须为至多 1000 条记录的数组")
            result = chair_report(row, chair, session_ids, cleaning, cycle, alerts, stream)
            chairs.append(result)
            total += D(result["slots"])
        return dict(policy=POLICY, disclaimer=NOTICE, session_minutes=display(duration),
                    cleaning_minutes=display(cleaning), cycle_minutes=display(cycle),
                    chairs=chairs, total_slots=display(total), alerts=alerts)


def build_demo_data():
    return dict(session_minutes=240, cleaning_minutes=30, chairs=[
        dict(chair_id="A", windows=[dict(start=480, end=1290)], sessions=[
            dict(session_id="S1", start=480, end=720),
            dict(session_id="S2", start=735, end=975)]),
        dict(chair_id="B", windows=[dict(start=480, end=1260)], sessions=[
            dict(session_id="S3", start=480, end=720),
            dict(session_id="S4", start=1020, end=1260)])])


def markdown_lines(report):
    yield from [
        f"# {TITLE}", "", report["disclaimer"], "",
        f"参数均为{report['policy']}。拟增场次 {report['session_minutes']} 分钟，"
        f"清洁 {report['cleaning_minutes']} 分钟，完整周期 {report['cycle_minutes']} 分钟。",
        "", f"合计可增 **{report['total_slots']}** 场。", "", "## 复核提示", "",
    ]
    for alert in report["alerts"]:
        reason = "含清洁的占用超出开放窗口"
        if alert["code"] == "CHAIR_OVERLAP":
            reason = "与 " + "、".join(f"`{sid}`" for sid in alert["conflicts_with"]) + " 占用重叠"
        yield (f"- **{alert['level']}** {alert['code']} 椅 `{alert['chair_id']}` "
               f"场次 `{alert['session_id']}` {reason}")
    if not report["alerts"]:
        yield "无预警。"
    for row in report["chairs"]:
        yield from [
            "", f"## 椅 `{row['chair_id']}`（可增 {row['slots']} 场）", "",
            "|类别|开始（分钟）|结束（分钟）|清洁结束或可增场数|", "|---|---:|---:|---:|",
        ]
        for key, label in (("windows", "开放"), ("sessions", "场次"),
                           ("occupied", "合并占用"), ("gaps", "空档")):
            for item in row[key]:
                detail = item.get("release", item.get("slots", "—"))
                sid = f"`{item['session_id']}`" if key == "sessions" else ""
                yield f"|{label} {sid}|{item['start']}|{item['end']}|{detail}|"


def render_markdown(report):
    return "\n".join(markdown_lines(report))


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = parse_json(raw.decode("utf-8-sig"))
        report = calculate(data, stream=True)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    if args.format == "json":
        # dump 逐块写出，default 仅展开当前告警的先场迭代器。
        json.dump(report, sys.stdout, ensure_ascii=False, indent=2, default=list)
        print()
    else:
        for line in markdown_lines(report):
            print(line)
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
