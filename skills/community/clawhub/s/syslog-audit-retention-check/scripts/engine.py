#!/usr/bin/env python3
"""离线核验日志覆盖区间、关键操作样本及同轮授时偏差。"""
import argparse
import hashlib
import ipaddress
import json
import re
import sys
from bisect import bisect_right
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "安全日志留存 180 天合规核验、NTP 时间漂移与关键操作审计字段完整性体检器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核验，依据所交区间和样本，非最终审计或法律结论。"
DEFAULTS = dict(retention_days=180, gap_hours=24, warn_ms=1000, critical_ms=5000)
FIELDS = ("timestamp", "actor_id", "src_ip", "action", "target_resource", "result")
GENESIS = "0" * 64
HOUR = D(3600)
DAY = D(86400)
ZERO = D(0)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def schema(obj, required, optional=()):
    check(isinstance(obj, dict) and set(required) <= obj.keys() <= set(required).union(optional),
          "对象字段缺失或多余，必填 " + ", ".join(required))


def rows(value, key):
    check(isinstance(value, list) and value, key + " 必须是非空数组")
    return value


def identifier(value, seen, key):
    check(isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", value)
          and value.casefold() not in {"nan", "inf", "infinity"}, key + " 格式无效")
    check(value not in seen, key + " 重复")
    seen.add(value)
    return value


def number(value, key):
    check(not isinstance(value, bool) and isinstance(value, (int, str, D))
          and re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,6})?", str(value)),
          key + " 需要最多九位整数、六位小数的普通十进制数")
    n = D(value)
    return n if n else ZERO


def fixed(n):
    return format(n if n else ZERO, "f")


def rounded(n):
    return format(n.quantize(D("0.000001"), rounding=ROUND_HALF_UP), "f")


def instant(value):
    check(isinstance(value, str) and re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?Z", value),
        "时间须为 UTC，精度最多微秒")
    return datetime.fromisoformat(value[:19]).replace(
        microsecond=int(value[20:-1].ljust(6, "0")))


def seconds(start, end):
    delta = end - start
    return D(delta.days) * DAY + D(delta.seconds) + D(delta.microseconds) / D(1000000)


def digest(record):
    payload = {k: v for k, v in record.items() if k != "hash"}
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def coverage(intervals, cutoff, policy, alert):
    spans = []
    for window in rows(intervals, "coverage"):
        schema(window, ("start", "end"))
        start, end = instant(window["start"]), instant(window["end"])
        check(start < end <= cutoff and (not spans or start >= spans[-1][1]),
              "覆盖区间须顺序、正长、无重叠且不晚于 as_of")
        spans.append((start, end))
    span = seconds(spans[0][0], spans[-1][1])
    if span < policy["retention_days"] * DAY:
        alert("CRITICAL", "SHORT_RETENTION", "首尾跨度不足")
    longest = ZERO
    for index, (_, end) in enumerate(spans, 1):
        following = spans[index][0] if index < len(spans) else cutoff
        gap = seconds(end, following)
        longest = max(longest, gap)
        if gap > policy["gap_hours"] * HOUR:
            alert("CRITICAL", "LOG_GAP", f"区间 {index} 后缺口 {fixed(gap)} 秒")
    return spans, rounded(span / DAY), rounded(longest / HOUR)


def audit_records(records, spans, alert):
    seen = set()
    present = ZERO
    latest = None
    previous = GENESIS
    chained = None
    for record in rows(records, "records"):
        schema(record, ("record_id",), FIELDS + ("hash", "prev_hash"))
        rid = identifier(record["record_id"], seen, "record_id")
        missing = []
        for key in FIELDS:
            value = record.get(key)
            check(value is None or isinstance(value, str), key + " 须为字符串或 null")
            if value is None or not value.strip():
                missing.append(key)
            else:
                present += D(1)
        if missing:
            alert("CRITICAL", "MISSING_FIELDS", rid + " 缺少 " + ", ".join(missing))
        actor = (record.get("actor_id") or "").strip().casefold()
        if actor in {"", "anonymous", "unknown", "-", "匿名", "root", "admin"}:
            alert("CRITICAL", "UNATTRIBUTED", rid + " 身份缺失或疑似共享")
        if "src_ip" not in missing:
            ip = record["src_ip"]
            check("%" not in ip, "src_ip 不接受区域标识")
            try:
                ipaddress.ip_address(ip)
            except ValueError as exc:
                raise ValueError("src_ip 格式无效") from exc
        if "timestamp" not in missing:
            stamp = instant(record["timestamp"])
            if latest is not None and stamp < latest:
                alert("CRITICAL", "OUT_OF_ORDER", rid + " 时间回退")
            latest = stamp if latest is None else max(stamp, latest)
            pos = bisect_right(spans, (stamp, datetime.max))
            if not pos or stamp > spans[pos - 1][1]:
                alert("CRITICAL", "OUTSIDE_COVERAGE", rid + " 与覆盖区间冲突")
        supplied = "hash" in record
        check(supplied == ("prev_hash" in record) and chained in (None, supplied),
              "同系统须全部提供 hash 和 prev_hash，或全部省略")
        chained = supplied
        if chained:
            for key in ("hash", "prev_hash"):
                check(isinstance(record[key], str) and re.fullmatch("[0-9a-f]{64}", record[key]),
                      "摘要须为 64 位小写十六进制")
            if record["prev_hash"] != previous or record["hash"] != digest(record):
                alert("CRITICAL", "CHAIN_MISMATCH", rid + " 链接或内容摘要不符")
            previous = record["hash"]
    if not chained:
        alert("WARN", "NO_CHAIN", "未提供哈希链，无法核验完整性")
    total = D(len(records)) * D(len(FIELDS))
    return dict(record_count=len(records), present_fields=int(present), total_fields=int(total),
                completeness_pct=rounded(present * D(100) / total), chain_supplied=chained)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    schema(data, ("as_of", "systems"), ("policy",))
    cutoff = instant(data["as_of"])
    overrides = data.get("policy", {})
    schema(overrides, (), DEFAULTS)
    policy = {k: number(overrides.get(k, v), k) for k, v in DEFAULTS.items()}
    check(ZERO < policy["retention_days"] <= D(3652059)
          and policy["gap_hours"] > ZERO and ZERO <= policy["warn_ms"] < policy["critical_ms"],
          "留存天数或缺口上限无效，或漂移阈值冲突")
    results, alerts, offsets = [], [], {}
    seen = set()
    for system in rows(data["systems"], "systems"):
        schema(system, ("system_id", "coverage", "records", "offset_ms"))
        sid = identifier(system["system_id"], seen, "system_id")
        offset = number(system["offset_ms"], "offset_ms")
        offsets[sid] = offset

        def alert(level, code, message, source=sid):
            alerts.append(dict(system_id=source, level=level, code=code, message=message))

        spans, days, gap = coverage(system["coverage"], cutoff, policy, alert)
        stats = audit_records(system["records"], spans, alert)
        results.append(dict(system_id=sid, span_days=days, max_gap_hours=gap,
                            offset_ms=fixed(offset), **stats))

    def drift(value, source, code, detail):
        if value > policy["warn_ms"]:
            level = "CRITICAL" if value > policy["critical_ms"] else "WARN"
            alerts.append(dict(system_id=source, level=level, code=code,
                               message=f"{detail} {fixed(value)} ms"))

    for sid, offset in offsets.items():
        drift(abs(offset), sid, "NTP_OFFSET", "相对授时源偏差")
    low, high = min(offsets, key=offsets.get), max(offsets, key=offsets.get)
    spread = offsets[high] - offsets[low]
    drift(spread, None, "NTP_SPREAD", f"{low} 与 {high} 最大时差")
    status = "CRITICAL" if any(a["level"] == "CRITICAL" for a in alerts) else (
        "WARN" if alerts else "OK")
    return dict(title=TITLE, disclaimer=NOTICE, policy_tag=TAG, as_of=data["as_of"],
                policy={k: fixed(v) for k, v in policy.items()}, status=status,
                max_source_drift_ms=fixed(spread), systems=results, alerts=alerts)


def render_markdown(report):
    p = report["policy"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"截至 {report['as_of']}　**{report['status']}**",
             "", f"## 核验参数（{TAG}）", "",
             f"留存 ≥ {p['retention_days']} 天，缺口 ≤ {p['gap_hours']} 小时，"
             f"偏差 > {p['warn_ms']} ms 预警，> {p['critical_ms']} ms 严重。",
             "", f"最大源间时差 {report['max_source_drift_ms']} ms", "",
             "|系统|跨度（天）|最大缺口（小时）|偏移（ms）|样本数|已填/应填|完整率|提供链|",
             "|---|---:|---:|---:|---:|---:|---:|---|"]
    for row in report["systems"]:
        lines.append(("|\x60{system_id}\x60|{span_days}|{max_gap_hours}|{offset_ms}|{record_count}|"
                      "{present_fields}/{total_fields}|{completeness_pct}%|").format(**row)
                     + ("是|" if row["chain_supplied"] else "否|"))
    lines.extend(["", "## 风险提示", ""])
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['system_id'] or '跨系统'} {a['code']}　{a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def demo():
    end = "2026-07-01T00:00:00Z"
    start = "2026-01-01T00:00:00Z"
    record = dict(record_id="R1", timestamp=end, actor_id="U1", src_ip="192.0.2.1",
                  action="授权", target_resource="X", result="成功", prev_hash=GENESIS)
    record["hash"] = digest(record)
    return dict(as_of=end, systems=[
        dict(system_id="S1", offset_ms=0, coverage=[dict(start=start, end=end)], records=[record]),
        dict(system_id="S2", offset_ms=1200, coverage=[
            dict(start="2026-03-01T00:00:00Z", end="2026-04-01T00:00:00Z"),
            dict(start="2026-04-03T00:00:00Z", end=end)],
             records=[dict(record, actor_id="admin", result=None)])])


def unique(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "JSON 键重复")
    return obj


def token(raw):
    check("e" not in raw.lower() and len(raw) <= 17, "禁止指数或过长数字")
    return number(raw, "JSON 数字")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "参数无效，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = args.input.read_text(encoding="utf-8-sig")
            data = json.loads(raw, parse_int=token, parse_float=token,
                              parse_constant=token, object_pairs_hook=unique)
            json.dumps(data, ensure_ascii=False, default=str).encode("utf-8")
        report = calculate(data)
    except (UnicodeError, OSError, RecursionError, DecimalException, OverflowError):
        print("输入文件、编码或数据范围无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
