#!/usr/bin/env python3
"""轮班周末负担公平性核算。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import MAX_EMAX, MIN_EMIN, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from functools import cmp_to_key
from pathlib import Path

TITLE = "轮班周末负担公平性核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供排班复核辅助使用，不构成最终审计结论。"
ZERO = D(0)
DAY = "2026-01-03"
DEMO = {
    "daily_weights": {DAY: "1", "2026-01-04": "1.5"},
    "workers": [
        {"id": "W01", "fte": "1", "days": []},
        {"id": "W02", "fte": "1", "days": [{"date": DAY, "hours": "4"}]},
        {"id": "W03", "fte": "0.5", "days": [
            {"date": DAY, "hours": "4"}, {"date": "2026-01-04", "hours": "8"}]},
    ],
}


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", token):
        raise ValueError("须用普通十进制数，整数最多24位，小数最多12位")
    return D(token) or ZERO


def number(value, field, maximum=None):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{field} 数值无效")
        value = format(value, "f")
    n = decimal_token(str(value))
    if maximum is None:
        if n <= ZERO:
            raise ValueError(f"{field} 必须大于零")
    elif not ZERO <= n <= maximum:
        raise ValueError(f"{field} 必须在 0 至 {maximum} 之间")
    return n


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("JSON 对象存在重复键")
        obj[key] = value
    return obj


def parse_json(source):
    return json.loads(source, object_pairs_hook=unique_object, parse_int=decimal_token,
                      parse_float=decimal_token, parse_constant=decimal_token)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失或多余，必填字段为 " + ", ".join(required))


def weekend(key):
    if not isinstance(key, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", key):
        raise ValueError("日期须为 YYYY-MM-DD")
    if date.fromisoformat(key).weekday() < 5:
        raise ValueError("仅接受星期六、星期日")
    return key


def collect(data):
    fields(data, ("workers", "daily_weights"), ("gini_limit",))
    limit = number(data.get("gini_limit", "0.30"), "gini_limit", D(1))
    if not isinstance(data["daily_weights"], dict):
        raise ValueError("daily_weights 必须为日期到权重的对象")
    weights = {weekend(k): number(v, "weight") for k, v in data["daily_weights"].items()}
    if not isinstance(data["workers"], list) or not data["workers"]:
        raise ValueError("workers 必须为非空数组")
    workers = {}
    for worker in data["workers"]:
        fields(worker, ("id", "fte", "days"))
        key = worker["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[\w.-]+", key):
            raise ValueError("员工 ID 须为字母、数字、下划线、点或短横线组成的非空串")
        if key in workers:
            raise ValueError("员工 ID 重复")
        fte = number(worker["fte"], "fte")
        if not isinstance(worker["days"], list):
            raise ValueError("days 必须为数组")
        previous = ""
        total = ZERO
        for row in worker["days"]:
            fields(row, ("date", "hours"))
            day = weekend(row["date"])
            if day <= previous:
                raise ValueError(f"{key} 日期重复或未升序")
            if day not in weights:
                raise ValueError(f"{day} 缺失权重")
            total += number(row["hours"], "hours", D(24)) * weights[day]
            previous = day
        workers[key] = (fte, total)
    return workers, limit


def display(value):
    rounded = value.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def display_ratio(numerator, denominator):
    # 非负比值只需截取到第 13 位，再由 display 执行一次四舍五入。
    scale = D(10) ** 13
    return display((numerator * scale // denominator) / scale)


def gini_result(workers, ordered, limit):
    count = len(ordered)
    # 降序第 i 项（从 0 起）在无序对差值和中的系数为 n - 1 - 2i。
    # 零项仍计入人数和位置，但不需要把它的 FTE 纳入分母。
    terms = []
    for i, key in enumerate(ordered):
        fte, total = workers[key]
        if total:
            terms.append((D(count - 1 - 2 * i) * total, total, fte))
    if not terms:
        return "0", "OK"

    def combine(start, end):
        # 分治合并差值和、工时和及二者的公分母，避免给每人保存全员连乘积。
        if end - start == 1:
            return terms[start]
        mid = (start + end) // 2
        a, b, p = combine(start, mid)
        c, d, q = combine(mid, end)
        if p == q:
            return a + c, b + d, p
        return a * q + c * p, b * q + d * p, p * q

    with localcontext() as ctx:
        # 每个 FTE 最多贡献 36 位；大名册还需同步放宽指数范围。
        ctx.prec += 36 * len(terms)
        ctx.Emax, ctx.Emin = MAX_EMAX, MIN_EMIN
        differences, total, _ = combine(0, len(terms))
        divisor = D(count) * total
        status = "CRITICAL" if differences > limit * divisor else "OK"
        return display_ratio(differences, divisor), status


def calculate(data):
    with localcontext() as ctx:
        # 加权工时最多 56 位，个人超额的交叉乘积另需至多两个 36 位 FTE。
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        workers, limit = collect(data)
        ids = sorted(workers)

        def compare(left, right):
            p, a = workers[left]
            q, b = workers[right]
            return (a * q).compare(b * p)

        ordered = sorted(ids, key=cmp_to_key(compare), reverse=True)
        count = len(ordered)
        p, a = workers[ordered[(count - 1) // 2]]
        q, b = workers[ordered[count // 2]]
        middle, denominator = a * q + b * p, D(2) * p * q
        gini, status = gini_result(workers, ordered, limit)
        results = []
        for key in ids:
            fte, total = workers[key]
            results.append(dict(id=key, fte=display(fte), weighted_hours=display(total),
                                normalized_hours=display_ratio(total, fte)))
        ranking = []
        for key in ordered:
            fte, total = workers[key]
            excess = total * denominator - middle * fte
            if excess <= ZERO:
                break
            ranking.append(dict(id=key, excess=display_ratio(excess, denominator * fte)))
        return dict(policy=POLICY, disclaimer=NOTICE, status=status, gini_limit=display(limit),
                    worker_count=count, gini=gini, median=display_ratio(middle, denominator),
                    workers=results, ranking=ranking)


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"## 复核结果 {report['status']}", "",
             f"- 基尼系数 {report['gini']}，上限 {report['gini_limit']}（{report['policy']}）",
             "- 按未舍入值判定，超过上限时请复核排班。",
             f"- 共 {report['worker_count']} 人，标准化工时中位数 {report['median']} 小时",
             "", "## 员工明细", "", "|员工 ID|FTE|加权工时|标准化工时|", "|---|---:|---:|---:|"]
    for row in report["workers"]:
        lines.append("|`{id}`|{fte}|{weighted_hours}|{normalized_hours}|".format(**row))
    lines.extend(["", "## 高于中位数的负担排名", ""])
    for rank, row in enumerate(report["ranking"], 1):
        lines.append(f"{rank}. `{row['id']}` 超出 {row['excess']} 小时")
    if not report["ranking"]:
        lines.append("无人高于中位数。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"参数错误 {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", metavar="PATH", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = DEMO
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = parse_json(raw.decode("utf-8"))
        report = calculate(data)
        print(render_markdown(report) if args.format == "md" else
              json.dumps(report, ensure_ascii=False, indent=2))
        return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"输入错误 {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
