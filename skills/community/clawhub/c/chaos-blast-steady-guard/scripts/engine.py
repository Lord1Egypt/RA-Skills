#!/usr/bin/env python3
"""混沌工程演练注入前静态校验。"""
import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from itertools import combinations
from pathlib import Path

TITLE = "混沌工程演练爆炸半径、稳态假设（Steady-State）熔断护栏与演练窗口合规校验器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供 SRE 注入前辅助检查，不执行注入，不构成最终审计或上线批准。"
DEFAULTS = dict(max_pod_pct=25, max_az=1, budget_floor_pct=25, max_duration_s=1800)
METRICS = ("error_pct", "p99_ms", "throughput_rps")
REQUIRED = ("id environment unit healthy targets per_unit_rps peak_rps dependencies "
            "start end budget_pct")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段不符，必填 {required or '无'}，可选 {optional or '无'}")


def token(raw):
    if "e" in raw.lower() or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("仅支持普通十进制，最多 30 位整数和 12 位小数")
    return D(raw) or D(0)


def number(obj, key, *, positive=False, count=False):
    value = obj[key]
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须为数字")
    n = token(format(value, "f") if isinstance(value, D) else str(value))
    if (n < 0 or (positive and not n) or (count and n != n.to_integral_value())
            or (key.endswith("_pct") and n > 100)):
        raise ValueError(f"{key} 超出范围或计数非整数")
    return n


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 键重复")
    return obj


def decode(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", value):
        raise ValueError("标识符格式错误")
    return value


def interval(row):
    def stamp(s):
        if not isinstance(s, str) or not re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", s):
            raise ValueError("时间须为 UTC 整秒")
        return datetime.fromisoformat(s[:-1])

    start, end = stamp(row["start"]), stamp(row["end"])
    if start >= end:
        raise ValueError("开始时间必须早于结束时间")
    return start, end


def overlaps(a, b):
    return a[0] < b[1] and b[0] < a[1]


def metrics(row, key, alert):
    obj = row.get(key, {})
    fields(obj, "", " ".join(METRICS))
    values = {k: number(obj, k, positive=k != "error_pct") for k in METRICS if k in obj}
    missing = [k for k in METRICS if k not in values]
    if missing:
        alert(key.upper() + "_MISSING", f"{key} 缺少 " + ", ".join(missing))
    return values


def guardrails(row, duration, policy, alert):
    steady = metrics(row, "steady", alert)
    abort = metrics(row, "auto_abort", alert)
    for k in METRICS:
        if k in steady and k in abort:
            if (abort[k] > steady[k] if k == "throughput_rps" else abort[k] < steady[k]):
                alert("TRIGGER_CONFLICT", f"{k} 自动熔断条件侵入稳态区间")
    if "duration_cap_s" not in row:
        alert("CAP_MISSING", "未声明自动停止时限")
    else:
        cap = number(row, "duration_cap_s", positive=True)
        if duration > cap or cap > policy["max_duration_s"]:
            alert("DURATION", f"计划时长超过上限或上限 {plain(cap)} 秒超过策略")
    rb = row.get("rollback", {})
    fields(rb, "", "verified seconds")
    verified = rb.get("verified", False)
    if type(verified) is not bool:
        raise ValueError("verified 必须为布尔值")
    seconds = number(rb, "seconds") if "seconds" in rb else None
    rto = number(row, "rto_s", positive=True) if "rto_s" in row else None
    if not verified or seconds is None or rto is None:
        alert("ROLLBACK_MISSING", "缺少已验证回滚、耗时或 RTO")
    if seconds is not None and rto is not None and seconds > rto:
        alert("ROLLBACK_SLOW", f"回滚 {plain(seconds)} 秒超过 RTO {plain(rto)} 秒")


def inspect_row(row, policy, windows):
    fields(row, REQUIRED, "steady auto_abort duration_cap_s rollback rto_s")
    name = identifier(row["id"])
    unit, env = row["unit"], row["environment"]
    if unit not in ("pod", "az") or env not in ("prod", "test"):
        raise ValueError("unit 或 environment 无效")
    deps = row["dependencies"]
    if not isinstance(deps, list) or not deps or len(set(map(identifier, deps))) != len(deps):
        raise ValueError("依赖列表必须非空且无重复")
    span = interval(row)
    delta = span[1] - span[0]
    duration = D(delta.days) * D(86400) + D(delta.seconds)
    healthy = number(row, "healthy", positive=True, count=True)
    targets = number(row, "targets", positive=True, count=True)
    if targets > healthy:
        raise ValueError("目标超过健康单元数")
    capacity = (healthy - targets) * number(row, "per_unit_rps", positive=True)
    peak = number(row, "peak_rps", positive=True)
    budget = number(row, "budget_pct")
    alerts = []

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, message=message))

    if unit == "pod":
        exceeded = targets * D(100) > healthy * policy["max_pod_pct"]
    else:
        exceeded = targets > policy["max_az"]
    if exceeded:
        alert("BLAST_RADIUS", "故障目标超过爆炸半径上限")
    if capacity < peak:
        alert("OUTAGE_RISK", "故障后剩余容量不足以承载峰值")
    elif capacity == peak:
        alert("NO_HEADROOM", "故障后容量恰好达到峰值，无余量", "WARNING")
    guardrails(row, duration, policy, alert)
    if env == "prod":
        if budget <= policy["budget_floor_pct"]:
            alert("ERROR_BUDGET", "月度剩余错误预算未高于安全线")
        for kind, window in windows:
            if overlaps(span, window):
                alert("PROTECTED_WINDOW", f"命中生产保护窗口 {kind}")
    pct = (targets * D(100) / healthy).quantize(D("0.01"), rounding=ROUND_HALF_UP)
    result = dict(id=name, environment=env, unit=unit, targets=plain(targets),
                  healthy=plain(healthy), blast_pct=plain(pct), remaining_rps=plain(capacity),
                  peak_rps=plain(peak), duration_s=plain(duration), budget_pct=plain(budget),
                  alerts=alerts)
    return result, span, set(deps)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        fields(data, "experiments windows", "policy")
        overrides = data.get("policy", {})
        fields(overrides, "", " ".join(DEFAULTS))
        config = {**DEFAULTS, **overrides}
        policy = {k: number(config, k, count=k == "max_az", positive=k == "max_duration_s")
                  for k in DEFAULTS}
        if not isinstance(data["windows"], list):
            raise ValueError("windows 必须为数组")
        windows = []
        for window in data["windows"]:
            fields(window, "kind start end")
            if window["kind"] not in ("freeze", "peak"):
                raise ValueError("窗口类型无效")
            windows.append((window["kind"], interval(window)))
        if not isinstance(data["experiments"], list) or not data["experiments"]:
            raise ValueError("experiments 必须为非空数组")
        entries = [inspect_row(row, policy, windows) for row in data["experiments"]]
        rows = [entry[0] for entry in entries]
        if len({row["id"] for row in rows}) != len(rows):
            raise ValueError("演练 ID 重复")
        for (a, ta, da), (b, tb, db) in combinations(entries, 2):
            shared = sorted(da & db)
            if shared and overlaps(ta, tb):
                for current, other in ((a, b), (b, a)):
                    current["alerts"].append(dict(
                        level="CRITICAL", code="SHARED_DEPENDENCY",
                        message=f"与 {other['id']} 同时使用 " + ", ".join(shared)))
        blocked = any(a["level"] == "CRITICAL" for row in rows for a in row["alerts"])
        return dict(policy_tag=TAG, disclaimer=NOTICE, blocked=blocked,
                    policy={k: plain(v) for k, v in policy.items()}, experiments=rows)


def render_markdown(report):
    p = report["policy"]
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             "## " + ("阻断" if report["blocked"] else "未发现阻断项"), "",
             f"全部阈值均为{TAG}。Pod ≤ {p['max_pod_pct']}%，AZ ≤ {p['max_az']}，"
             f"时限 ≤ {p['max_duration_s']} 秒，生产剩余预算须 > {p['budget_floor_pct']}%。"]
    for row in report["experiments"]:
        lines.extend(["", "### `{id}`（{environment}）".format(**row), "",
                      "目标 {targets}/{healthy} {unit}（约 {blast_pct}%），剩余/峰值 "
                      "{remaining_rps}/{peak_rps} RPS，计划 {duration_s} 秒，"
                      "剩余预算 {budget_pct}%。".format(**row), ""])
        lines.extend("- **{level}** `{code}` {message}".format(**a) for a in row["alerts"])
        if not row["alerts"]:
            lines.append("无预警。")
    return "\n".join(lines)


def build_demo_data():
    normal = dict(id="probe-a", environment="prod", unit="pod", healthy=4, targets=1,
                  per_unit_rps=400, peak_rps=900, dependencies=["cache-a"],
                  start="2030-06-01T01:00:00Z", end="2030-06-01T01:10:00Z", budget_pct=60,
                  steady=dict(error_pct="0.1", p99_ms=150, throughput_rps=800),
                  auto_abort=dict(error_pct=1, p99_ms=300, throughput_rps=700),
                  duration_cap_s=900, rollback=dict(verified=True, seconds=45), rto_s=60)
    risky = dict(normal, id="probe-b", targets=2, budget_pct=25, dependencies=["queue-b"],
                 auto_abort={})
    return dict(experiments=[normal, risky], windows=[])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["blocked"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
