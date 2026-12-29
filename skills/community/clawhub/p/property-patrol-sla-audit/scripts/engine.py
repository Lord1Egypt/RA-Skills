#!/usr/bin/env python3
"""单供应商自然月巡检与工单复核。"""
import argparse
import json
import re
import sys
from datetime import datetime, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "物业/校园/园区安防消控与给排水多周期巡检漏检统计、闭环超时与月度考核扣分器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助复核，非最终审计结论。疑似假巡检须核验证据，扣分须按合同确认。"
ZERO = D(0)
DAY = D(86400)
PERIOD = {"hourly": D(3600), "daily": DAY, "weekly": DAY * 7}
DEFAULTS = dict(min_interval_sec=60, response_sec=900, fix_sec=14400,
                missed_points=1, fast_points=5, response_points="0.50", fix_points=2)
LABELS = dict(MISSED="漏检", OUT_OF_WINDOW="窗口外扫码", FAST_SCAN="疑似假巡检",
              RESPONSE_LATE="响应超时", FIX_LATE="核验闭环超时")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"对象字段错误，必填 {required}，可选 {optional or '无'}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,31}", value):
        raise ValueError("代号格式错误")
    return value


def records(data, name, required):
    rows = data[name]
    if not isinstance(rows, list) or (name == "checkpoints" and not rows):
        raise ValueError(f"{name} 需要数组，点位不可为空")
    seen = set()
    for row in rows:
        fields(row, required)
        key = identifier(row["id"])
        if key in seen:
            raise ValueError(f"{name} 代号重复")
        seen.add(key)
        yield row


def numeric_literal(raw):
    if not re.fullmatch(r"-?[0-9]{1,8}(?:\.[0-9]{1,2})?", raw):
        raise ValueError("仅支持最多八位整数、两位小数的普通十进制数")
    return D(raw)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要数字")
    n = numeric_literal(str(value))
    if key.endswith("_points"):
        if not ZERO <= n <= 100:
            raise ValueError(f"{key} 应在 0 至 100 之间")
        return format(abs(n), "f")
    if not 1 <= n <= 31536000 or n != n.to_integral_value():
        raise ValueError(f"{key} 须为 1 至 31536000 的整秒数")
    return n.to_integral_value()


def seconds(delta):
    return D(delta.days) * DAY + D(delta.seconds)


def stamp(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}", value):
        raise ValueError("时间须为 YYYY-MM-DDTHH:MM:SS")
    return datetime.fromisoformat(value)


def month_bounds(month):
    if not isinstance(month, str) or not re.fullmatch("[0-9]{4}-[0-9]{2}", month):
        raise ValueError("month 须为 YYYY-MM")
    start = stamp(month + "-01T00:00:00")
    end = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
    return start, end


def schedules(data, start, end):
    plans = {}
    length = seconds(end - start)
    for row in records(data, "checkpoints", "id cycle first_at window_sec"):
        cycle = row["cycle"]
        if cycle not in (*PERIOD, "monthly"):
            raise ValueError("cycle 无效")
        step = PERIOD.get(cycle, length)
        first = stamp(row["first_at"])
        width = number(row["window_sec"], "window_sec")
        if not ZERO <= seconds(first - start) < step or width > step:
            raise ValueError("首窗须从月初首周期内开始，窗宽不可超过周期")
        plans[row["id"]] = (first, step, width, set())
    return plans


def patrol(data, start, end, policy, alert):
    plans = schedules(data, start, end)
    previous = {}
    last = start
    for row in records(data, "scans", "id checkpoint_id inspector_id at"):
        point = identifier(row["checkpoint_id"])
        worker = identifier(row["inspector_id"])
        at = stamp(row["at"])
        if point not in plans or not last <= at < end:
            raise ValueError("扫码点位未知、时间倒序或不在本月")
        last = at
        if worker in previous:
            prior, other, prior_id = previous[worker]
            gap = seconds(at - prior)
            if other != point and gap < policy["min_interval_sec"]:
                alert("FAST_SCAN", row["id"], f"{worker} 从 {other} 到 {point}，"
                      f"{prior_id} 与本次相隔 {gap} 秒，时间 {at.isoformat()}")
        previous[worker] = at, point, row["id"]
        first, step, width, hits = plans[point]
        elapsed = seconds(at - first)
        if elapsed < ZERO or elapsed % step >= width:
            alert("OUT_OF_WINDOW", row["id"], f"{point} 于 {at.isoformat()} 扫码")
        else:
            hits.add(elapsed // step)

    result = []
    for point, (first, step, width, hits) in plans.items():
        index = ZERO
        opening = first
        while opening < end:
            if index not in hits:
                closing = opening + timedelta(seconds=int(min(width, seconds(end - opening))))
                alert("MISSED", point, f"[{opening.isoformat()}, {closing.isoformat()})")
            index += 1
            if seconds(end - opening) <= step:
                break
            opening += timedelta(seconds=int(step))
        result.append(dict(id=point, expected=index, completed=D(len(hits)),
                           missed=index - D(len(hits))))
    return result


def defects(data, start, end, policy, alert):
    results = []
    for row in records(data, "tickets", "id discovered_at responded_at verified_at"):
        found = stamp(row["discovered_at"])
        response = None if row["responded_at"] is None else stamp(row["responded_at"])
        verified = None if row["verified_at"] is None else stamp(row["verified_at"])
        if (not start <= found < end or response and not found <= response < end
                or verified and (not response or not response <= verified < end)):
            raise ValueError("工单须在本月依次发现、响应、核验")
        item = dict(id=row["id"])
        for kind, event, code in (("response", response, "RESPONSE_LATE"),
                                  ("fix", verified, "FIX_LATE")):
            elapsed = seconds((event or end) - found)
            late = elapsed > policy[kind + "_sec"]
            item[kind + "_elapsed_sec"] = elapsed
            item[kind + "_status"] = ("LATE" if late else "ON_TIME") if event else (
                "OVERDUE" if late else "PENDING")
            if late:
                state = "已完成" if event else "截至月末未完成"
                alert(code, row["id"], f"{state}，自发现起 {elapsed} 秒")
        results.append(item)
    return results


def rounded(value):
    return format(value.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def rate(count, total):
    return rounded(count * 100 / total) if total else None


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        fields(data, "month checkpoints scans tickets", "policy")
        start, end = month_bounds(data["month"])
        custom = data.get("policy", {})
        fields(custom, "", " ".join(DEFAULTS))
        policy = {k: number(custom.get(k, v), k) for k, v in DEFAULTS.items()}
        if policy["response_sec"] > policy["fix_sec"]:
            raise ValueError("响应时限不能大于闭环时限")
        alerts = []
        counts = dict.fromkeys(LABELS, ZERO)

        def alert(code, key, detail):
            level = "WARNING" if code == "OUT_OF_WINDOW" else "CRITICAL"
            counts[code] += 1
            alerts.append(dict(level=level, code=code, id=key, message=LABELS[code] + "，" + detail))

        points = patrol(data, start, end, policy, alert)
        tickets = defects(data, start, end, policy, alert)
        expected = sum((p["expected"] for p in points), ZERO)
        completed = sum((p["completed"] for p in points), ZERO)
        timely = sum((D(1) for t in tickets if t["fix_status"] == "ON_TIME"), ZERO)
        due = sum((D(1) for t in tickets if t["fix_status"] != "PENDING"), ZERO)
        weights = dict(MISSED="missed_points", FAST_SCAN="fast_points",
                       RESPONSE_LATE="response_points", FIX_LATE="fix_points")
        raw = sum((counts[c] * D(policy[k]) for c, k in weights.items()), ZERO)
        deduction = min(raw, D(100))
        summary = dict(expected=expected, completed=completed, completion_pct=rate(completed, expected),
                       timely_closed=timely, assessed_tickets=due, timely_closure_pct=rate(timely, due),
                       raw_deduction=rounded(raw), deduction=rounded(deduction), score=rounded(100-deduction))
        return dict(month=data["month"], policy_tag=TAG, policy=policy, disclaimer=NOTICE,
                    summary=summary, counts=counts, checkpoints=points, tickets=tickets, alerts=alerts)


def build_demo_data():
    return dict(month="2026-04", checkpoints=[
        dict(id="Fire", cycle="weekly", first_at="2026-04-07T08:00:00", window_sec=3600),
        dict(id="Pump", cycle="monthly", first_at="2026-04-07T08:00:00", window_sec=3600)],
        scans=[dict(id="S1", checkpoint_id="Fire", inspector_id="A", at="2026-04-07T08:01:00"),
               dict(id="S2", checkpoint_id="Pump", inspector_id="A", at="2026-04-07T08:01:09"),
               dict(id="S3", checkpoint_id="Fire", inspector_id="A", at="2026-04-14T09:00:00")],
        tickets=[dict(id="T1", discovered_at="2026-04-07T08:02:00",
                      responded_at="2026-04-07T08:12:00", verified_at="2026-04-07T09:00:00"),
                 dict(id="T2", discovered_at="2026-04-14T09:01:00",
                      responded_at="2026-04-14T09:20:00", verified_at=None)])


def render_markdown(report):
    s = report["summary"]
    closure = "暂无可考核工单" if s["timely_closure_pct"] is None else s["timely_closure_pct"] + "%"
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"## {report['month']} 月度考核", "",
             f"完成 {s['completed']}/{s['expected']} 窗，完成率 {s['completion_pct']}%。"
             f"按时核验 {s['timely_closed']}/{s['assessed_tickets']} 单，及时闭环率 {closure}。",
             f"原始扣分 {s['raw_deduction']}，实扣 {s['deduction']}，得分 **{s['score']}**。",
             "", f"## 参数（{TAG}）", "",
             "，".join(f"`{k}` = {v}" for k, v in report["policy"].items()),
             "", "## 点位统计", "", "|点位|应检|完成|漏检|", "|---|---:|---:|---:|"]
    for p in report["checkpoints"]:
        lines.append(f"|{p['id']}|{p['expected']}|{p['completed']}|{p['missed']}|")
    lines += ["", "## 工单", "", "|代号|响应状态|响应秒数|闭环状态|闭环秒数|", "|---|---|---:|---|---:|"]
    for t in report["tickets"]:
        lines.append(f"|{t['id']}|{t['response_status']}|{t['response_elapsed_sec']}|"
                     f"{t['fix_status']}|{t['fix_elapsed_sec']}|")
    lines += ["", "## 风险提示", "", "，".join(f"{LABELS[k]} {v}" for k, v in report["counts"].items())]
    lines.extend(f"- **{a['level']}** {a['code']} `{a['id']}` {a['message']}" for a in report["alerts"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object,
                              parse_float=numeric_literal, parse_int=numeric_literal,
                              parse_constant=numeric_literal)
        report = calculate(data)
    except (ValueError, OSError, RecursionError, OverflowError, DecimalException) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=lambda n: format(n, "f"), ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
