#!/usr/bin/env python3
"""控制证据登记表辅助预检。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "SOC 2 Type II / ISO 27001 附录 A 控制项证据新鲜度、抽样覆盖率与外审就绪度评分器"
NOTICE = "仅供外审就绪度辅助预检，不构成 CPA 鉴证意见、认证机构认证或最终审计结论。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
MINIMUM = dict(daily=25, weekly=5, monthly=3, quarterly=2, annual=1)
ZERO = D(0)
HUNDRED = D(100)
ACTIONS = {
    "MISSING": "收集窗口内的控制证据",
    "EXPIRED": "复核并更新过期证据",
    "INCOMPLETE": "补齐不完整证据",
    "GAP": "按缺口日期补核原始记录",
    "POPULATION": "核对预期总体与执行台账",
    "SAMPLE": "补抽至要求数量",
    "EXCEPTION": "调查超限例外并复测",
    "REVIEW": "跟踪容忍范围内的例外",
}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    check(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
          f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def array(value, name):
    check(isinstance(value, list), f"{name} 应为数组")
    return value


def number(value, name, *, percent=False, positive=False):
    check(not isinstance(value, bool) and isinstance(value, (str, int, D))
          and re.fullmatch(r"-?[0-9]{1,9}(?:[.][0-9]{1,6})?", str(value)),
          f"{name} 需要普通十进制数")
    n = D(value)
    check(n >= (1 if positive else 0) and (n <= HUNDRED if percent else n == n.to_integral_value()),
          f"{name} 数值越界或计数非整数")
    return n if n else ZERO


def day(value):
    check(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value),
          "日期格式须为 YYYY-MM-DD")
    return date.fromisoformat(value).toordinal()


def span(row):
    start, end = day(row["start"]), day(row["end"])
    check(start <= end, "起止日期倒置")
    return start, end


def register(value, seen):
    check(isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", value)
          and value.lower() not in {"nan", "infinity", "inf"}, "ID 无效")
    check(value not in seen, f"重复 ID {value}")
    seen.add(value)
    return value


def boolean(value):
    check(type(value) is bool, "complete 和 exception 必须为布尔值")
    return value


def pct(part, total):
    if not total:
        return None
    return format((part * HUNDRED / total).quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def evidence_gaps(rows, start, end, as_of, issues):
    valid = []
    seen = set()
    relevant = False
    for row in array(rows, "evidence"):
        fields(row, "id start end expires complete")
        register(row["id"], seen)
        left, right = span(row)
        expires = day(row["expires"])
        check(right <= expires and right <= as_of, "证据结束日晚于到期日或复核日")
        complete = boolean(row["complete"])
        if right < start or left > end:
            continue
        relevant = True
        if expires < as_of:
            issues.add("EXPIRED")
        if not complete:
            issues.add("INCOMPLETE")
        if complete and expires >= as_of:
            valid.append((max(left, start), min(right, end)))
    if not relevant:
        issues.add("MISSING")
    gaps = []
    cursor = start
    # Sentinel closes any trailing gap without converting end + 1 to a date.
    for left, right in sorted(valid) + [(end + 1, end)]:
        if left > cursor:
            gaps.append(dict(start=date.fromordinal(cursor).isoformat(),
                             end=date.fromordinal(left - 1).isoformat()))
        cursor = max(cursor, right + 1)
    if gaps:
        issues.add("GAP")
    return gaps


def audit(row, seen, window, minima, tolerance):
    fields(row, "id domains frequency expected population evidence samples")
    key = register(row["id"], seen)
    domains = array(row["domains"], "domains")
    check(domains and all(isinstance(d, str) and re.fullmatch(r"CC[1-9]|A[.][5-8]", d)
                          for d in domains) and len(set(domains)) == len(domains), "控制域无效或重复")
    shared = len({d[0] for d in domains}) == 2
    freq = row["frequency"]
    check(isinstance(freq, str) and freq in minima, "频率无效")
    expected = number(row["expected"], "expected", positive=True)
    population = number(row["population"], "population")
    issues = set()
    gaps = evidence_gaps(row["evidence"], *window, issues)
    if population != expected:
        issues.add("POPULATION")
    samples = set()
    exceptions = ZERO
    for item in array(row["samples"], "samples"):
        fields(item, "id date exception")
        register(item["id"], samples)
        check(window[0] <= day(item["date"]) <= window[1], "样本日期超出观察期")
        if boolean(item["exception"]):
            exceptions += 1
    count = D(len(samples))
    check(count <= population, "样本数超过总体")
    required = min(expected, minima[freq])
    if count < required:
        issues.add("SAMPLE")
    if exceptions:
        issues.add("EXCEPTION" if exceptions * HUNDRED > tolerance * count else "REVIEW")
    status = "CRITICAL" if issues - {"REVIEW"} else "WARNING" if issues else "PASS"
    return dict(id=key, domains=sorted(domains), shared=shared, status=status,
                issues=[code for code in ACTIONS if code in issues], gaps=gaps,
                frequency=freq, expected=int(expected), population=int(population),
                required=int(required), sampled=int(count), coverage_pct=pct(count, population),
                exceptions=int(exceptions), exception_pct=pct(exceptions, count))


def score(rows):
    ready = D(sum(r["status"] != "CRITICAL" for r in rows))
    total = D(len(rows))
    return dict(ready=int(ready), total=int(total), readiness_pct=pct(ready, total))


def calculate(data):
    fields(data, "start end as_of controls", "minimum tolerance_pct")
    start, end = span(data)
    as_of = day(data["as_of"])
    check(end <= as_of, "观察期晚于复核日")
    overrides = data.get("minimum", {})
    fields(overrides, "", " ".join(MINIMUM))
    minima = {k: number(overrides.get(k, v), k, positive=True) for k, v in MINIMUM.items()}
    tolerance = number(data.get("tolerance_pct", 5), "tolerance_pct", percent=True)
    seen = set()
    with localcontext() as ctx:
        ctx.prec = 40
        ctx.rounding = ROUND_HALF_UP
        rows = [audit(row, seen, (start, end, as_of), minima, tolerance)
                for row in array(data["controls"], "controls")]
        check(rows, "控制清单不能为空")
        domains = sorted({d for r in rows for d in r["domains"]})
        scores = {d: score([r for r in rows if d in r["domains"]]) for d in domains}
        order = sorted(rows, key=lambda r: (r["status"] != "CRITICAL", not r["shared"], r["id"]))
        tasks = [dict(id=r["id"], status=r["status"], shared=r["shared"],
                      actions=[ACTIONS[c] for c in r["issues"]]) for r in order if r["issues"]]
        return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY,
                    minimum={k: int(v) for k, v in minima.items()}, tolerance_pct=format(tolerance, "f"),
                    start=data["start"], end=data["end"], as_of=data["as_of"],
                    overall=score(rows), domains=scores, controls=rows, remediation=tasks)


def build_demo_data():
    start, end = "2025-01-01", "2025-12-31"

    def evidence(key, left=start, right=end, expires="2026-06-30"):
        return dict(id=key, start=left, end=right, expires=expires, complete=True)

    def sample(key, when, exception=False):
        return dict(id=key, date=when, exception=exception)

    return dict(start=start, end=end, as_of="2026-01-15", controls=[
        dict(id="DR", domains=["CC7", "A.5"], frequency="annual", expected=1, population=1,
             evidence=[evidence("Test")], samples=[sample("Run", "2025-10-20")]),
        dict(id="Access", domains=["CC6", "A.8"], frequency="quarterly", expected=4, population=4,
             evidence=[evidence("First", start, "2025-03-31"),
                       evidence("Second", "2025-04-01", "2025-06-30", end),
                       evidence("Last", "2025-10-01")],
             samples=[sample("Check", "2025-03-31", True)]),
        dict(id="Change", domains=["CC8"], frequency="daily", expected=250, population=249,
             evidence=[evidence("Log")], samples=[])])


def render_markdown(r):
    s = r["overall"]
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"观察期 {r['start']} 至 {r['end']}，复核日 {r['as_of']}。",
             f"抽样与评分规则均为{POLICY}，容忍度 {r['tolerance_pct']}%。",
             "最低抽样数 " + "、".join(f"{k} {v}" for k, v in r["minimum"].items()),
             "", f"## 总就绪度 {s['readiness_pct']}%（{s['ready']}/{s['total']}）", "",
             "|控制域|就绪数/总数|就绪度|", "|---|---:|---:|"]
    for domain, item in r["domains"].items():
        lines.append(f"|{domain}|{item['ready']}/{item['total']}|{item['readiness_pct']}%|")
    lines += ["", "## 控制明细", "",
              "|控制|域|共享|频率|总体/预期|抽样/要求|覆盖率|例外数及比例|状态|问题|缺口|",
              "|---|---|---|---|---|---|---|---|---|---|---|"]

    def rate(value):
        return value + "%" if value is not None else "—"

    for c in r["controls"]:
        gaps = "、".join(g["start"] + " 至 " + g["end"] for g in c["gaps"])
        lines.append(f"|{c['id']}|{','.join(c['domains'])}|{'是' if c['shared'] else '否'}|"
                     f"{c['frequency']}|{c['population']}/{c['expected']}|{c['sampled']}/{c['required']}|"
                     f"{rate(c['coverage_pct'])}|{c['exceptions']} {rate(c['exception_pct'])}|"
                     f"{c['status']}|{','.join(c['issues'])}|{gaps}|")
    lines += ["", "## 整改优先顺序", ""]
    for task in r["remediation"]:
        lines.append(f"- **{task['status']}** {task['id']}　{'；'.join(task['actions'])}")
    if not r["remediation"]:
        lines.append("无待办。")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "JSON 字段重复")
    return obj


def numeric_token(token):
    check(re.fullmatch(r"-?[0-9]{1,9}(?:[.][0-9]{1,6})?", token), "数字格式无效")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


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
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_int=numeric_token, parse_float=numeric_token, parse_constant=numeric_token)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(c["status"] == "CRITICAL" for c in report["controls"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
