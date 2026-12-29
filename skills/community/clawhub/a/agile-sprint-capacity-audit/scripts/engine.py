#!/usr/bin/env python3
"""脱敏 Sprint 容量、速率、范围及发布承诺审计。"""
import argparse
import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, ROUND_CEILING, localcontext
from pathlib import Path

TITLE = "敏捷研发 Sprint 速率稳定性、团队可用工时容量、范围蔓延与确定性发布预测审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助复核，不构成最终审计结论或交付保证。"
ZERO, HUNDRED = D("0"), D("100")
LIMIT, WARN, RED = D("1.15"), D("15"), D("20")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, names):
    require(isinstance(obj, dict) and set(obj) == set(names.split()), "字段须严格匹配 " + names)


def number(value, key, maximum=D("1000000000"), positive=False):
    require(not isinstance(value, bool) and isinstance(value, (str, int, D))
            and re.fullmatch(r"-?[0-9]{1,10}(?:[.][0-9]{1,6})?", str(value)),
            key + " 须为普通十进制数，最多六位小数")
    n = D(value)
    require(ZERO <= n <= maximum and (n or not positive), key + " 超出范围")
    return n or ZERO


def day(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value),
            "日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def rows(items, names, minimum):
    require(isinstance(items, list) and minimum <= len(items) <= 10000, "列表长度无效")
    seen = set()
    for item in items:
        fields(item, names)
        key = item["id"]
        require(isinstance(key, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", key)
                and key not in seen, "ID 无效或重复")
        seen.add(key)
        yield item


def capacity(data, span, alert):
    days = number(data["workdays"], "workdays", span, True)
    require(days == days.to_integral_value(), "workdays 须为整数")
    hours = number(data["hours_per_day"], "hours_per_day", D("24"), True)
    overhead = sum((number(data[k], k, HUNDRED) for k in ("on_call_pct", "ceremony_pct")), ZERO)
    require(overhead <= HUNDRED, "开销合计超过 100%")
    focus = number(data["focus_factor"], "focus_factor", D("1"))
    cost = number(data["hours_per_pt"], "hours_per_pt", positive=True)
    available = ZERO
    for m in rows(data["members"], "id pto_days holiday_days", 1):
        leave = number(m["pto_days"], "pto_days", days) + number(m["holiday_days"], "holiday_days", days)
        require(leave <= days, "个人休假合计超过工作日")
        available += (days - leave) * hours
    net = available * (HUNDRED - overhead) / HUNDRED * focus
    committed = number(data["committed_pts"], "committed_pts")
    if committed * cost > net * LIMIT:
        alert("CRITICAL", "OVERCOMMITTED", "承诺点数超过容量的 115%")
    return dict(headcount=len(data["members"]), available_hours=available, net_hours=net,
                capacity_pts=net / cost, committed_pts=committed)


def history(items, start, alert):
    previous = None
    result = []
    for row in rows(items, "id start end committed_pts added_pts completed_pts", 6):
        first, last = day(row["start"]), day(row["end"])
        require(first <= last < start and (previous is None or previous < first),
                "历史迭代须按时间升序、不重叠且早于预测起点")
        previous = last
        base = number(row["committed_pts"], "committed_pts", positive=True)
        added = number(row["added_pts"], "added_pts")
        done = number(row["completed_pts"], "completed_pts")
        require(done <= base + added, "完成量超过承诺与新增之和")
        if added * HUNDRED > base * WARN:
            severe = added * HUNDRED > base * RED
            alert("CRITICAL" if severe else "WARN", "SCOPE_CREEP",
                  "新增范围超过承诺的 " + ("20%" if severe else "15%"), row["id"])
        result.append(dict(id=row["id"], completed_pts=done, added_pct=added * HUNDRED / base,
                           spillover_pct=max(ZERO, base - done) * HUNDRED / base))
    return result


def statistics(values):
    n = D(len(values))
    total = sum(values, ZERO)
    # 先计算 n² 倍总体方差，避免循环小数导致整轮边界偏移。
    spread = (n * sum((v * v for v in values), ZERO) - total * total).sqrt()
    ordered = sorted(values)
    mid = len(values) // 2
    median = (ordered[mid] + ordered[(len(values) - 1) // 2]) / D("2")
    stats = dict(mean=total / n, median=median, sd=spread / n,
                 cv_pct=spread * HUNDRED / total if total else None)
    return stats, total, spread


def forecast(data, start, span, summary, total, spread, alert):
    due = day(data["release_date"])
    require(due >= start, "发布日早于预测起点")
    backlog = number(data["backlog_pts"], "backlog_pts")
    slots = D((due - start).days + 1) // span
    result = dict(start=start.isoformat(), release_date=due.isoformat(),
                  backlog_pts=backlog, available_sprints=slots)
    six = D("6")
    for name, scaled in (("optimistic", total + spread), ("expected", summary["median"] * six),
                         ("conservative", total - spread)):
        count = finish = None
        if not backlog:
            count, finish = ZERO, start.isoformat()
        elif scaled > ZERO:
            count = (backlog * six / scaled).to_integral_value(rounding=ROUND_CEILING)
            offset = count * span - D("1")
            if offset <= D((date.max - start).days):
                finish = (start + timedelta(days=int(offset))).isoformat()
        result[name] = dict(velocity=scaled / six, sprints=count, finish=finish)
    needed = result["conservative"]["sprints"]
    if needed is None or needed > slots:
        alert("CRITICAL", "RELEASE_CONFLICT", "按保守速率无法在承诺日内完成积压")
    return result


def display(value):
    if isinstance(value, D):
        rounded = value.quantize(D("0.000001"), rounding=ROUND_HALF_UP)
        return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"
    if isinstance(value, dict):
        return {k: display(v) for k, v in value.items()}
    if isinstance(value, list):
        return [display(v) for v in value]
    return value


def calculate(data):
    fields(data, "start sprint_days workdays hours_per_day members on_call_pct ceremony_pct "
                 "focus_factor hours_per_pt committed_pts history backlog_pts release_date")
    alerts = []

    def alert(level, code, message, sprint=None):
        alerts.append(dict(level=level, code=code, message=message, sprint_id=sprint, policy=POLICY))

    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 100, ROUND_HALF_UP
        start = day(data["start"])
        span = number(data["sprint_days"], "sprint_days", D("366"), True)
        require(span == span.to_integral_value(), "sprint_days 须为整数")
        team = capacity(data, span, alert)
        audits = history(data["history"], start, alert)
        values = [row["completed_pts"] for row in audits[-6:]]
        recent = statistics(values[-3:])[0]
        summary, total, spread = statistics(values)
        release = forecast(data, start, span, summary, total, spread, alert)
        return display(dict(title=TITLE, disclaimer=NOTICE, policy=POLICY,
                            thresholds=dict(capacity_multiplier=LIMIT, scope_warn_pct=WARN,
                                            scope_critical_pct=RED),
                            capacity=team, history=audits, rolling_3=recent, rolling_6=summary,
                            forecast=release, alerts=alerts))


def build_demo_data():
    return dict(start="2026-04-01", sprint_days=14, workdays=10, hours_per_day=8,
                members=[dict(id="M1", pto_days=1, holiday_days=1),
                         dict(id="M2", pto_days=0, holiday_days=1)],
                on_call_pct=10, ceremony_pct=10, focus_factor="0.75", hours_per_pt=4,
                committed_pts=24, backlog_pts=60, release_date="2026-05-12",
                history=[dict(id=f"S{i+1}", start=(date(2026, 1, 7) + timedelta(days=14*i)).isoformat(),
                              end=(date(2026, 1, 20) + timedelta(days=14*i)).isoformat(),
                              committed_pts=20, added_pts=added, completed_pts=done)
                         for i, (added, done) in enumerate([(0, 18), (3, 20), (4, 22),
                                                          (5, 16), (0, 20), (2, 21)])])


def render_markdown(r):
    c, f = r["capacity"], r["forecast"]
    lines = ["# " + r["title"], "", r["disclaimer"], "",
             f"阈值均为{r['policy']}。容量上限 115%，范围预警 15%，严重 20%，均按严格超过判定。",
             "", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} `{a['sprint_id'] or '整体'}` {a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 团队容量", "",
              f"{c['headcount']} 人，可用 {c['available_hours']} 小时，净投入 {c['net_hours']} 小时，"
              f"容量 {c['capacity_pts']} 点，承诺 {c['committed_pts']} 点。",
              "", "## 速率稳定性", "", "|最近轮数|均值|中位数|总体标准差|变异系数 (%)|",
              "|---:|---:|---:|---:|---:|"]
    for size in ("3", "6"):
        s = r["rolling_" + size]
        lines.append(f"|{size}|{s['mean']}|{s['median']}|{s['sd']}|{s['cv_pct'] or '未定义'}|")
    lines += ["", "## 范围与结转", "", "|迭代|完成点数|新增 (%)|结转 (%)|", "|---|---:|---:|---:|"]
    for h in r["history"]:
        lines.append(f"|`{h['id']}`|{h['completed_pts']}|{h['added_pct']}|{h['spillover_pct']}|")
    lines += ["", "## 发布预测", "",
              f"{f['start']} 起剩余 {f['backlog_pts']} 点，截至 {f['release_date']} 可用 {f['available_sprints']} 轮。",
              "", "|情景|点/轮|所需轮数|完成日|", "|---|---:|---:|---|"]
    for key, label in (("optimistic", "乐观"), ("expected", "预期"), ("conservative", "保守")):
        row = f[key]
        lines.append(f"|{label}|{row['velocity']}|{row['sprints'] or '无法完成'}|{row['finish'] or '不可用'}|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 字段重复")
    return obj


def parse_number(token):
    require("e" not in token.lower() and len(token) <= 18, "数值格式无效")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏模拟")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=parse_number,
            parse_float=parse_number, parse_constant=parse_number, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException, json.JSONDecodeError):
        print("[ERROR] 无法读取或解析 UTF-8 JSON", file=sys.stderr)
        return 1
    except ValueError as exc:
        print("[ERROR] 输入无效，" + str(exc), file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
