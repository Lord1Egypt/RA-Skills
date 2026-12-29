#!/usr/bin/env python3
"""离线审计废弃接口的通知窗口、消费方流量与下线条件。"""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "API 废弃日落窗口（Sunset/Deprecation）、下游调用方迁移进度与强制下线爆炸半径审计器"
TAG = "拟议 / PENDING_POLICY_PARAM"
DISCLAIMER = "仅为辅助工具，不构成最终审计结论或下线授权。零流量不能证明迁移已完成。"
DEFAULTS = dict(external_notice=90, internal_notice=30, external_freeze=30, internal_freeze=14)
DAY = D(86400)
ZERO = D(0)
EPOCH = datetime(1970, 1, 1)
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
WEEK = "Mon Tue Wed Thu Fri Sat Sun".split()
# NIST "Leap Seconds Inserted into the UTC Time Scale", through 2016-12-31.
LEAP_DATES = frozenset("""
1972-06-30 1972-12-31 1973-12-31 1974-12-31 1975-12-31 1976-12-31
1977-12-31 1978-12-31 1979-12-31 1981-06-30 1982-06-30 1983-06-30
1985-06-30 1987-12-31 1989-12-31 1990-12-31 1992-06-30 1993-06-30
1994-06-30 1995-12-31 1997-06-30 1998-12-31 2005-12-31 2008-12-31
2012-06-30 2015-06-30 2016-12-31
""".split())
MESSAGES = {
    "DEPRECATION_INVALID": "缺少或无法解析废弃时间",
    "SUNSET_INVALID": "缺少或无法解析日落日期",
    "LINK_INVALID": "缺少有效后继链接或指向自身",
    "NOTICE_SHORT": "通知期不足",
    "NO_EVIDENCE": "缺少调用方观测数据",
    "WAIT": "尚未到达日落时间",
    "TIER1_FREEZE": "冻结期内一级调用方仍有流量，强制下线可能中断服务",
    "DUE_ACTIVE": "已到期仍有调用",
    "ACTIVE": "近30天仍有调用，需确认迁移",
}


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def clean(value):
    if not isinstance(value, str) or any(
        ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
        or 0xD800 <= ord(c) <= 0xDFFF for c in value
    ):
        raise ValueError("字符串类型错误或含非法字符")
    return value


def identifier(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", clean(value)):
        raise ValueError("标识符无效")
    return value


def token(raw):
    if "e" in raw.lower() or not re.fullmatch(r"-?[0-9]{1,40}(?:\.[0-9]{1,40})?", raw):
        raise ValueError("仅接受普通十进制数，整数和小数各最多40位")
    return D(raw)


def count(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为整数")
    n = token(value) if isinstance(value, str) else D(value)
    if not n.is_finite() or not ZERO <= n < D(10) ** 40 or n != n.to_integral_value():
        raise ValueError(f"{key} 须为非负整数且不足41位")
    return abs(n.quantize(D(1), rounding=ROUND_HALF_UP))


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 键")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)


def seconds(dt):
    delta = dt - EPOCH
    return D(delta.days) * DAY + D(delta.seconds)


def sunset(raw):
    match = re.fullmatch(
        r"([A-Za-z]{3}), ([0-9]{2}) ([A-Za-z]{3}) ([0-9]{4}) "
        r"([0-9]{2}):([0-9]{2}):([0-9]{2}) GMT", raw)
    if not match:
        return None
    weekday, day, month, year, hour, minute, second = match.groups()
    leap = second == "60"
    try:
        dt = datetime(int(year), MONTHS.index(month) + 1, int(day),
                      int(hour), int(minute), 59 if leap else int(second))
    except ValueError:
        return None
    if dt.year < 1900 or WEEK[dt.weekday()] != weekday:
        return None
    if leap:
        if (hour, minute) != ("23", "59") or dt.date().isoformat() not in LEAP_DATES:
            return None
        # Validate the original weekday before mapping to POSIX midnight.
        return seconds(dt) + D(1)
    return seconds(dt)


def successor(raw, endpoint):
    # Only a single normalized link-value is accepted.
    match = re.fullmatch(
        r'<((?:https:/{2}[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?'
        r'(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*)?'
        r'(?:/[A-Za-z0-9_~-][A-Za-z0-9_.~-]*)+)> *; *(?i:rel)="successor-version"', raw)
    if match:
        target_id = match[1].rsplit("/", 1)[1]
        if target_id != endpoint and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", target_id):
            return match[1]
    return None


class TierConflict(ValueError):
    """Individually valid shards disagree on a consumer's tier."""


def aggregate(rows):
    if not isinstance(rows, list):
        raise ValueError("traffic 须为数组")
    seen, apps = set(), {}
    for row in rows:
        fields(row, "id consumer_app tier calls_7d calls_30d")
        source = identifier(row["id"])
        if source in seen:
            raise ValueError("重复流量分片")
        seen.add(source)
        app = identifier(row["consumer_app"])
        tier = count(row["tier"], "tier")
        recent = count(row["calls_7d"], "calls_7d")
        total = count(row["calls_30d"], "calls_30d")
        if tier not in (1, 2, 3) or recent > total:
            raise ValueError("分级或调用量范围错误")
        item = apps.setdefault(app, dict(consumer_app=app, tier=tier, calls_7d=ZERO, calls_30d=ZERO))
        if item["tier"] != tier:
            raise TierConflict("同一接口调用方分级冲突")
        item["calls_7d"] += recent
        item["calls_30d"] += total
    return [apps[k] for k in sorted(apps)]


def rounded(n, places):
    result = n.quantize(D(places), rounding=ROUND_HALF_UP)
    return result if result else abs(result)


def audit_endpoint(row, now, policy, outreach):
    fields(row, "id protocol scope traffic", "Deprecation Sunset Link")
    key = identifier(row["id"])
    scope = row["scope"]
    if scope not in ("internal", "external") or row["protocol"] not in ("REST", "GraphQL", "gRPC"):
        raise ValueError("scope 或 protocol 无效")
    headers = {k: clean(row.get(k, "")) for k in ("Deprecation", "Sunset", "Link")}
    raw = headers["Deprecation"]
    start = D(raw[1:]) if re.fullmatch(r"@-?[0-9]{1,15}", raw) else None
    end = sunset(headers["Sunset"])
    target = successor(headers["Link"], key)
    alerts = []

    def flag(code, level="CRITICAL", app=None):
        alerts.append(dict(level=level, code=code, consumer_app=app, message=MESSAGES[code]))

    if start is None:
        flag("DEPRECATION_INVALID")
    if end is None:
        flag("SUNSET_INVALID")
    if not target:
        flag("LINK_INVALID")
    notice = remaining = None
    if start is not None and end is not None:
        notice = end - start
        if notice < ZERO:
            raise ValueError("日落早于废弃")
        if notice < policy[scope + "_notice"] * DAY:
            flag("NOTICE_SHORT")
    if end is not None:
        remaining = end - now
        if remaining > ZERO:
            flag("WAIT", "WARNING")

    consumers = aggregate(row["traffic"])
    if not consumers:
        flag("NO_EVIDENCE")
    migrated = ZERO
    for item in consumers:
        if not item["calls_30d"]:
            migrated += D(1)
            continue
        if remaining is not None and remaining <= policy[scope + "_freeze"] * DAY and item["tier"] == 1:
            code = "TIER1_FREEZE"
        elif remaining is not None and remaining <= ZERO:
            code = "DUE_ACTIVE"
        else:
            code = "ACTIVE"
        level = "WARNING" if code == "ACTIVE" else "CRITICAL"
        flag(code, level, item["consumer_app"])
        outreach.append(dict(endpoint=key, **item, remaining_seconds=remaining, level=level, code=code))

    return dict(id=key, protocol=row["protocol"], scope=scope, headers=headers, successor=target,
                notice_days=rounded(notice / DAY, "0.000001") if notice is not None else None,
                days_remaining=rounded(remaining / DAY, "0.000001") if remaining is not None else None,
                calls_7d=sum((i["calls_7d"] for i in consumers), ZERO),
                calls_30d=sum((i["calls_30d"] for i in consumers), ZERO),
                migrated=migrated, active=D(len(consumers)) - migrated,
                migration_pct=rounded(migrated * D(100) / D(len(consumers)), "0.01") if consumers else None,
                consumers=consumers, alerts=alerts, decision="NO-GO" if alerts else "GO")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        fields(data, "as_of endpoints", "policy")
        stamp = clean(data["as_of"])
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", stamp):
            raise ValueError("as_of 必须为 UTC 秒级时间")
        now = seconds(datetime.fromisoformat(stamp[:-1]))
        overrides = data.get("policy", {})
        fields(overrides, "", " ".join(DEFAULTS))
        policy = {k: count(overrides.get(k, v), k) for k, v in DEFAULTS.items()}
        for scope in ("internal", "external"):
            if not ZERO < policy[scope + "_freeze"] <= policy[scope + "_notice"]:
                raise ValueError("冻结期须为正且不超过通知期")
        if not isinstance(data["endpoints"], list) or not data["endpoints"]:
            raise ValueError("endpoints 须为非空数组")
        outreach = []
        endpoints = [audit_endpoint(row, now, policy, outreach) for row in data["endpoints"]]
        if len({e["id"] for e in endpoints}) != len(endpoints):
            raise ValueError("重复接口 ID")
        outreach.sort(key=lambda x: (x["level"] != "CRITICAL", x["tier"],
                                     x["remaining_seconds"] is not None, x["remaining_seconds"],
                                     -x["calls_7d"], -x["calls_30d"], x["endpoint"], x["consumer_app"]))
        return dict(as_of=stamp, policy_tag=TAG, policy=policy, disclaimer=DISCLAIMER,
                    endpoints=endpoints, outreach=outreach)


def demo():
    return dict(as_of="2026-04-01T00:00:00Z", endpoints=[
        dict(id="orders-v1", protocol="REST", scope="external", Deprecation="@1767225600",
             Sunset="Wed, 15 Apr 2026 00:00:00 GMT", Link='</orders-v2>; rel="successor-version"',
             traffic=[dict(id="a", consumer_app="alpha", tier=1, calls_7d=3, calls_30d=28),
                      dict(id="b", consumer_app="beta", tier=2, calls_7d=0, calls_30d=0)]),
        dict(id="stats-v1", protocol="gRPC", scope="internal", Deprecation="@1767225600",
             Sunset="Wed, 01 Apr 2026 00:00:00 GMT", Link='</stats-v2>; rel="successor-version"',
             traffic=[dict(id="a", consumer_app="alpha", tier=1, calls_7d=0, calls_30d=0)])])


def markdown(report):
    lines = [f"# {TITLE}", "", DISCLAIMER, "", f"审计时点 {report['as_of']} · {TAG}",
             "，".join(f"{k} {v} 天" for k, v in report["policy"].items())]
    for e in report["endpoints"]:
        pct = "未知" if e["migration_pct"] is None else f"{e['migration_pct']}%"
        notice = "未知" if e["notice_days"] is None else e["notice_days"]
        remaining = "未知" if e["days_remaining"] is None else e["days_remaining"]
        lines += ["", f"## {e['id']} · {e['protocol']} · {e['scope']} · {e['decision']}", "",
                  f"通知天数 {notice}，剩余天数 {remaining}，后继 {e['successor'] or '未知'}",
                  f"估算迁移率 {pct}，活跃调用方 {e['active']}，近 7 / 30 天调用 {e['calls_7d']} / {e['calls_30d']}",
                  "", "|调用方|等级|7天|30天|", "|---|---:|---:|---:|"]
        lines.extend(f"|{i['consumer_app']}|{i['tier']}|{i['calls_7d']}|{i['calls_30d']}|" for i in e["consumers"])
        lines.append("")
        lines.extend(f"- **{a['level']}** {a['code']} {a['consumer_app'] or ''} {a['message']}" for a in e["alerts"])
    lines += ["", "## 优先联络清单", ""]
    lines.extend(f"1. {x['level']} · {x['endpoint']} / {x['consumer_app']} · Tier-{x['tier']} · {x['code']}"
                 for x in report["outreach"])
    if not report["outreach"]:
        lines.append("无活跃调用方。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path, action="append")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    if args.input and len(args.input) != 1:
        parser.error("--input 仅允许指定一次")
    try:
        data = demo() if args.demo else loads(args.input[0].read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except TierConflict as exc:
        print(f"[ERROR] 值冲突，{exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, default=str, ensure_ascii=False, indent=2))
    critical = any(a["level"] == "CRITICAL" for e in report["endpoints"] for a in e["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
