#!/usr/bin/env python3
"""脱敏体检数据辅助筛查。"""
import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "体检报告人群百分位分层、跨年度连续恶化指标预警与危急值随访闭环核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助数据筛查，不构成医学诊断或最终审计结论。"
POINTS = (10, 25, 50, 75, 90)
LIMITS = "critical_low low high critical_high delta"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def rows(obj, key):
    items = obj[key]
    require(isinstance(items, list) and items, f"{key} 须为非空数组")
    return items


def code(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Z][A-Z0-9_]{0,15}", value)
            and not re.search(r"[0-9]{11}", value)
            and value not in ("NAN", "INFINITY"), "代号无效")
    return value


def number(value):
    require(not isinstance(value, bool) and isinstance(value, (str, int, D)),
            "须为非负十进制数")
    raw = format(value, "f") if isinstance(value, D) and value.is_finite() else str(value)
    require(re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,6})?", raw), "数值格式或精度无效")
    n = D(raw)
    require(n >= 0, "数值不能为负")
    return n if n else D(0)


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def timestamp(value):
    require(isinstance(value, str) and re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value),
        "时间须为 UTC 整秒")
    return datetime.fromisoformat(value[:-1])


def policies(data):
    rules = {}
    for item in rows(data, "markers"):
        fields(item, "marker " + LIMITS)
        key = code(item["marker"])
        require(key not in rules, "指标重复")
        rule = {k: number(item[k]) for k in LIMITS.split()}
        require(rule["critical_low"] < rule["low"] < rule["high"] < rule["critical_high"],
                "危急界限与参考区间顺序错误")
        rules[key] = rule
    notify, recheck = (number(data[k]) for k in ("notify_hours", "recheck_hours"))
    require(0 < notify <= recheck, "通知与复查时限无效")
    return rules, notify, recheck


def summarize(key, values, rule):
    year, marker, band, sex = key
    values.sort()
    count = len(values)
    abnormal = sum(not rule["low"] <= v <= rule["high"] for v in values)
    pct = (D(abnormal) * 100 / D(count)).quantize(D("0.01"), rounding=ROUND_HALF_UP)
    result = dict(year=year, marker=marker, age_band=f"{band}-{min(band + 9, 120)}",
                  sex=sex, count=count, abnormal=abnormal, abnormal_pct=format(pct, "f"))
    for p in POINTS:
        position = (D(count) - 1) * D(p) / 100
        i = int(position)
        left = values[i]
        right = values[min(i + 1, count - 1)]
        result[f"P{p}"] = plain(left + (right - left) * (position - i))
    return result


def detect(series, subject, marker, rule):
    for direction, sign, bound in (("UP", D(1), rule["high"]), ("DOWN", D(-1), rule["low"])):
        start = 0
        for end, (year, value) in enumerate(series):
            if end:
                prev_year, prev = series[end - 1]
                if year != prev_year + 1 or (value - prev) * sign <= rule["delta"]:
                    start = end
            if end - start < 2:
                continue
            first_year, first = series[start]
            if (first - bound) * sign <= 0 < (value - bound) * sign:
                yield dict(subject=subject, marker=marker, direction=direction,
                           start_year=first_year, end_year=year, start_value=plain(first),
                           end_value=plain(value), level="WARNING")


def followup(row, subject, reported, notify, recheck):
    times = []
    result = dict(subject=subject, marker=row["marker"], reported_at=row["reported_at"])
    for field, limit in (("notified_at", notify), ("rechecked_at", recheck)):
        event = timestamp(row[field]) if field in row else None
        times.append(event)
        result[field] = row.get(field)
        status = "MISSING"
        if event:
            diff = event - reported
            seconds = D(diff.days) * 86400 + D(diff.seconds)
            require(seconds >= 0, "随访时间早于报告")
            status = "OK" if seconds <= limit * 3600 else "LATE"
        result[field + "_status"] = status
    require(not all(times) or times[0] <= times[1], "复查早于通知")
    closed = result["notified_at_status"] == result["rechecked_at_status"] == "OK"
    result["level"] = "OK" if closed else "CRITICAL"
    return result


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "markers subjects notify_hours recheck_hours")
    rules, notify, recheck = policies(data)
    groups = defaultdict(list)
    seen = set()
    trends, checks = [], []
    for person in rows(data, "subjects"):
        fields(person, "subject birth_year sex records")
        subject = code(person["subject"])
        require(subject not in seen, "受检代号重复")
        seen.add(subject)
        birth, sex = person["birth_year"], person["sex"]
        require(type(birth) is int and birth >= 1 and sex in ("F", "M"), "出生年或性别无效")
        history = defaultdict(list)
        for row in rows(person, "records"):
            fields(row, "marker reported_at value", "notified_at rechecked_at")
            marker = code(row["marker"])
            require(marker in rules, "指标未配置")
            rule = rules[marker]
            reported = timestamp(row["reported_at"])
            year = reported.year
            age = year - birth
            require(0 <= age <= 120, "报告年龄越界")
            series = history[marker]
            require(not series or year > series[-1][0], "同人同指标年份重复或倒序")
            v = number(row["value"])
            series.append((year, v))
            groups[year, marker, age // 10 * 10, sex].append(v)
            if v <= rule["critical_low"] or v >= rule["critical_high"]:
                check = followup(row, subject, reported, notify, recheck)
                check["value"] = plain(v)
                checks.append(check)
            else:
                require("notified_at" not in row and "rechecked_at" not in row,
                        "非危急记录不能附危急随访字段")
        for marker, series in history.items():
            trends.extend(detect(series, subject, marker, rules[marker]))
    cohorts = [summarize(k, groups[k], rules[k[1]]) for k in sorted(groups)]
    level = "WARNING" if trends else "OK"
    if any(c["level"] == "CRITICAL" for c in checks):
        level = "CRITICAL"
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, level=level,
                notify_hours=plain(notify), recheck_hours=plain(recheck),
                markers=[dict(marker=k, **{f: plain(v) for f, v in rule.items()})
                         for k, rule in rules.items()],
                cohorts=cohorts, trends=trends, followups=checks)


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"整体等级 **{report['level']}**",
             f"所有阈值均为{POLICY}。自报告起通知 ≤ {report['notify_hours']} 小时，"
             f"复查 ≤ {report['recheck_hours']} 小时。"]

    def table(title, key, labels, columns):
        lines.extend(["", "## " + title, ""])
        if not report[key]:
            lines.append("无记录。")
            return
        names = columns.split()
        lines.extend(["|" + labels + "|", "|" + "---|" * len(names)])
        for item in report[key]:
            lines.append("|" + "|".join(str(item[n]) if item[n] is not None else "缺失"
                                        for n in names) + "|")

    table("指标参数", "markers", "指标|危急下限|参考下限|参考上限|危急上限|年变化阈值",
          "marker " + LIMITS)
    table("年度分层", "cohorts", "年度|指标|年龄|性别|人数|异常人数|异常率(%)|P10|P25|P50|P75|P90",
          "year marker age_band sex count abnormal abnormal_pct P10 P25 P50 P75 P90")
    table("连续恶化预警", "trends", "代号|指标|方向|起年|末年|起值|末值|等级",
          "subject marker direction start_year end_year start_value end_value level")
    table("危急值随访", "followups", "代号|指标|数值|报告|通知|通知状态|复查|复查状态|等级",
          "subject marker value reported_at notified_at notified_at_status rechecked_at rechecked_at_status level")
    return "\n".join(lines)


def build_demo_data():
    def record(year, value, **events):
        return dict(marker="LAB_A", reported_at=f"{year}-04-01T08:00:00Z", value=value, **events)

    return dict(notify_hours=1, recheck_hours=24,
                markers=[dict(marker="LAB_A", critical_low=2, low=4, high=8, critical_high=12, delta=1)],
                subjects=[
                    dict(subject="S01", birth_year=1985, sex="F",
                         records=[record(2022, 6), record(2023, 8), record(2024, 12,
                                  notified_at="2024-04-01T08:30:00Z")]),
                    dict(subject="S02", birth_year=1986, sex="F", records=[record(2024, 7)]),
                    dict(subject="S03", birth_year=1980, sex="M", records=[record(
                        2024, 2, notified_at="2024-04-01T09:00:00Z",
                        rechecked_at="2024-04-02T08:00:00Z")])])


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 含重复字段")
    return obj


def decimal_token(token):
    require("e" not in token.lower(), "不接受指数表示")
    return number(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object,
                              parse_float=decimal_token, parse_constant=decimal_token)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError):
        print("[ERROR] 输入无效，请检查路径、JSON、字段、数值范围及时间顺序。", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
