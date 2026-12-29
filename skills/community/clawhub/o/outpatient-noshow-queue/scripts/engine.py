#!/usr/bin/env python3
"""门诊爽约与候诊排队推演。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "门诊爽约与候诊排队推演"
POLICY = "排队规则与阈值均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供预约台辅助推演，须经专业人员复核，不作为最终审计或诊疗依据。"
ZERO = D("0")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(row, keys):
    require(isinstance(row, dict) and set(row) == set(keys.split()),
            f"对象须恰含字段 {keys}")


def identifier(value):
    require(isinstance(value, str) and re.fullmatch("[A-Za-z0-9_-]{1,48}", value),
            "编号须为 1 至 48 位 ASCII 字母、数字、下划线或短横线")
    return value


def number(value):
    require(not isinstance(value, bool) and isinstance(value, (int, str, D)),
            "分钟须为十进制数")
    token = str(value)
    require(re.fullmatch(r"-?(?:0|[1-9][0-9]{0,23})(?:\.[0-9]{1,6})?", token),
            "分钟格式错误，整数最多 24 位，小数最多 6 位")
    result = D(token)
    require(result >= ZERO, "分钟不得为负")
    return result or ZERO


def decimal_text(value):
    if not value:
        return "0"
    s = format(value, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 含重复字段")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=number, parse_float=number, parse_constant=number,
                      object_pairs_hook=unique_object)


def indexed(rows, keys, seen=None):
    require(isinstance(rows, list) and rows, "须提供非空数组")
    if seen is None:
        seen = set()
    for row in rows:
        fields(row, keys)
        key = identifier(row["id"])
        require(key not in seen, f"编号重复或保留 {key}")
        seen.add(key)
        yield key, row


def visits(rows, team, seen):
    result = {}
    previous = ZERO
    for key, row in indexed(rows, "id slot duration eligible", seen):
        slot, duration = number(row["slot"]), number(row["duration"])
        require(slot >= previous and duration > ZERO, "预约时间须非递减且时长须正")
        previous = slot
        allowed = row["eligible"]
        require(isinstance(allowed, list) and allowed, "须指定可接诊人员")
        ids = {identifier(item) for item in allowed}
        require(len(ids) == len(allowed) and ids <= team.keys(), "接诊人员重复或未知")
        require(any(team[c][0] <= slot < team[c][1] for c in ids),
                "预约时刻须在至少一位可接诊人员班内")
        result[key] = (slot, duration, ids)
    return result


def percentile(sorted_waits, fraction):
    if not sorted_waits:
        return None
    position = D(len(sorted_waits) - 1) * fraction
    lower = int(position)
    a = sorted_waits[lower]
    b = sorted_waits[min(lower + 1, len(sorted_waits) - 1)]
    return a + (b - a) * (position - D(lower))


def simulate(team, bookings, arrivals, limits):
    free = {key: start for key, (start, _) in team.items()}
    unused = sum((end - start for start, end in team.values()), ZERO)
    overtime = ZERO
    records = []
    absent = sorted(k for k in bookings if arrivals[k] is None)
    queue = sorted((arrivals[k], bookings[k][0], k) for k in bookings
                   if arrivals[k] is not None)
    for arrival, slot, key in queue:
        _, duration, eligible = bookings[key]
        start, clinician = min((max(arrival, free[c]), c) for c in eligible)
        finish = start + duration
        free[clinician] = finish
        inside = max(ZERO, min(finish, team[clinician][1]) - start)
        unused -= inside
        overtime += duration - inside
        records.append(dict(id=key, slot=slot, arrival=arrival, clinician=clinician,
                            start=start, finish=finish, wait=start - arrival))
    waits = sorted(row["wait"] for row in records)
    p95 = percentile(waits, D("0.95"))
    alerts = []
    if p95 is not None and p95 > limits["p95"]:
        alerts.append(dict(level="WARNING", code="P95_WAIT"))
    if overtime > limits["overtime"]:
        alerts.append(dict(level="CRITICAL", code="OVERTIME"))
    return dict(booked=len(bookings), attended=len(records), absent=absent,
                p50=percentile(waits, D("0.50")), p95=p95, unused=unused,
                overtime=overtime, visits=records, alerts=alerts)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        fields(data, "clinicians bookings templates scenarios limits")
        fields(data["limits"], "p95 overtime")
        limits = {k: number(data["limits"][k]) for k in ("p95", "overtime")}
        team = {}
        for key, row in indexed(data["clinicians"], "id start end"):
            start, end = number(row["start"]), number(row["end"])
            require(start < end, "班次结束须晚于开始")
            team[key] = start, end
        seen = set()
        base = visits(data["bookings"], team, seen)
        plans = {"BASE": {}}
        for key, row in indexed(data["templates"], "id extra", {"BASE"}):
            plans[key] = visits(row["extra"], team, seen)
        results = []
        for scenario, row in indexed(data["scenarios"], "id arrivals"):
            raw = row["arrivals"]
            require(isinstance(raw, dict) and raw.keys() == seen, "到诊表须覆盖全部预约且无多余编号")
            arrivals = {k: None if v is None else number(v) for k, v in raw.items()}
            for template, extra in plans.items():
                result = simulate(team, base | extra, arrivals, limits)
                results.append(dict(scenario=scenario, template=template, **result))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, limits=limits, results=results)


def build_demo_data():
    return dict(
        clinicians=[dict(id="C1", start=0, end=60), dict(id="C2", start=0, end=45)],
        bookings=[dict(id="A", slot=0, duration=30, eligible=["C1", "C2"]),
                  dict(id="B", slot=15, duration=20, eligible=["C2"]),
                  dict(id="C", slot=30, duration=25, eligible=["C1"])],
        templates=[dict(id="PLUS1", extra=[
            dict(id="X", slot=15, duration=25, eligible=["C1"])]),
            dict(id="FLEX", extra=[
                dict(id="Y", slot=15, duration=15, eligible=["C1", "C2"])])],
        scenarios=[dict(id="GAP", arrivals=dict(A=None, B=10, C=30, X=10, Y=10)),
                   dict(id="FULL", arrivals=dict(A=0, B=15, C=30, X=15, Y=15))],
        limits=dict(p95=10, overtime=5))


def render_markdown(report):
    limits = report["limits"]
    lines = [f"# {TITLE}", "", POLICY, NOTICE, "",
             f"候诊 P95 超过 {decimal_text(limits['p95'])} 分钟预警，"
             f"总加班超过 {decimal_text(limits['overtime'])} 分钟触发严重提示。", "",
             "## 方案比较（分钟）", "",
             "|场景|模板|预约|到诊|爽约编号|P50|P95|班内空闲|加班|提示|",
             "|---|---|---:|---:|---|---:|---:|---:|---:|---|"]
    details = ["", "## 接诊明细（分钟）", "",
               "|场景|模板|预约编号|预约|到达|接诊人|开始|结束|候诊|",
               "|---|---|---|---:|---:|---|---:|---:|---:|"]
    for row in report["results"]:
        prefix = f"|`{row['scenario']}`|`{row['template']}`|"
        alerts = "、".join(a["level"] + " " + a["code"] for a in row["alerts"])
        absent = "、".join(f"`{k}`" for k in row["absent"])
        metrics = "|".join(decimal_text(row[k]) if row[k] is not None else "—"
                           for k in ("p50", "p95", "unused", "overtime"))
        lines.append(prefix + f"{row['booked']}|{row['attended']}|{absent or '无'}|"
                     f"{metrics}|{alerts or '无'}|")
        for visit in row["visits"]:
            details.append(prefix + "|".join(f"`{v}`" if isinstance(v, str) else decimal_text(v)
                                             for v in visit.values()) + "|")
    return "\n".join(lines + details)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="本地 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print("[ERROR] 输入无效", str(exc) if type(exc) is ValueError else "请核对文件及 JSON 格式",
              file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, default=decimal_text, indent=2))
    critical = any(a["level"] == "CRITICAL" for r in report["results"] for a in r["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
