#!/usr/bin/env python3
"""三类消防物联网快照及事件审计。"""
import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "消防火警/消火栓水压/电气火灾三类监测告警闭环、维保封停超期与隐患整改率审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助筛查，不构成最终审计结论，不能替代现场核验。"
# 拟议 / PENDING_POLICY_PARAM，按系统和工况分别设置。
DEFAULTS = {
    "hydrant_static_min": "0.1", "hydrant_static_max": "1",
    "hydrant_dynamic_min": "0.25", "hydrant_dynamic_max": "0.5",
    "sprinkler_static_min": "0.1", "sprinkler_static_max": "1.2",
    "sprinkler_dynamic_min": "0.05", "sprinkler_dynamic_max": "0.8",
    "current_max_ma": "300", "temp_max_c": "70",
    "mute_hours": "24", "verify_minutes": "3",
}
LABELS = {"online": "设备在线率", "verification": "告警按时核实率", "closure": "隐患整改闭环率"}


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段不符，必填 {required or '无'}，可选 {optional or '无'}")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,9})?", value):
        raise ValueError(f"{key} 数字格式错误")
    n = D(value)
    if not n.is_finite() or n < 0 or n >= D("1000000000") or n.as_tuple().exponent < -9:
        raise ValueError(f"{key} 需要非负有限数，整数和小数各最多九位")
    return n if n else D(0)


def fixed(n):
    return format(n.normalize(), "f") if n else "0"


def thresholds(overrides):
    fields(overrides, "", " ".join(DEFAULTS))
    p = {k: number(overrides.get(k, v), k) for k, v in DEFAULTS.items()}
    for k, v in p.items():
        if k.endswith("_min"):
            if v > p[k[:-4] + "_max"]:
                raise ValueError(f"{k} 超过对应上限")
        elif not v:
            raise ValueError(f"{k} 须大于零")
    return p


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", value):
        raise ValueError("编号格式错误")
    return value


def timestamp(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        raise ValueError("时间须为 UTC 秒级时间戳")
    try:
        return datetime.fromisoformat(value[:-1])
    except ValueError:
        raise ValueError("日期或时间无效") from None


def elapsed(row, start, end, cutoff):
    begin = timestamp(row[start])
    finish = cutoff if row[end] is None else timestamp(row[end])
    if not begin <= finish <= cutoff:
        raise ValueError(f"须满足 {start} ≤ {end} ≤ as_of")
    delta = finish - begin
    return D(delta.days) * D(86400) + D(delta.seconds)


def records(data, key):
    rows = data[key]
    if not isinstance(rows, list) or (key == "devices" and not rows):
        raise ValueError(f"{key} 需要数组，设备不能为空")
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError(f"{key} 记录须为对象")
        uid = identifier(row.get("id"))
        if uid in seen:
            raise ValueError(f"{key} 编号重复 {uid}")
        seen.add(uid)
        yield uid, row


def metric(count, total):
    pct = (count * D(100) / D(total)).quantize(D("0.01"), rounding=ROUND_HALF_UP) if total else None
    return dict(count=int(count), total=total, pct=format(pct, "f") if total else None)


def check_device(row, p, cutoff, emit):
    kind = row.get("kind")
    if kind in ("hydrant", "sprinkler"):
        extra = "static_mpa dynamic_mpa"
    elif kind == "electrical":
        extra = "current_ma temp_c"
    elif kind in ("detector", "zone"):
        extra = ""
    else:
        raise ValueError("设备类型错误")
    fields(row, "id kind online " + extra, "shield")
    if type(row["online"]) is not bool:
        raise ValueError("online 须为布尔值")
    uid = row["id"]
    if not row["online"]:
        emit(uid, "OFFLINE", "设备离线", "WARNING")
    for key in extra.split():
        n = number(row[key], key)
        if key.endswith("_mpa"):
            prefix = kind + "_" + key.split("_")[0]
            low, high = p[prefix + "_min"], p[prefix + "_max"]
        else:
            low, high = D(0), p[key.replace("_", "_max_")]
        if not low <= n <= high:
            emit(uid, key.upper(), f"{kind} {key} 实测 {fixed(n)}，范围 [{fixed(low)}, {fixed(high)}]")
    if "shield" in row:
        shield = row["shield"]
        fields(shield, "start end", "permit")
        seconds = elapsed(shield, "start", "end", cutoff)
        permit = shield.get("permit")
        if permit is None or (isinstance(permit, str) and not permit.strip()):
            emit(uid, "NO_PERMIT", "封停缺少许可编号")
        else:
            identifier(permit)
        if seconds > p["mute_hours"] * D(3600):
            emit(uid, "MUTE_EXPIRED", f"封停 {fixed(seconds)} 秒，超过 {fixed(p['mute_hours'])} 小时")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "as_of devices alarms hazards", "policy")
    cutoff = timestamp(data["as_of"])
    p = thresholds(data.get("policy", {}))
    alerts = []

    def emit(uid, code, message, level="CRITICAL"):
        alerts.append(dict(id=uid, level=level, code=code, message=message))

    devices = set()
    online = timely = closed = D(0)
    for uid, row in records(data, "devices"):
        check_device(row, p, cutoff, emit)
        devices.add(uid)
        if row["online"]:
            online += D(1)

    for uid, row in records(data, "alarms"):
        fields(row, "id device_id raised verified")
        if identifier(row["device_id"]) not in devices:
            raise ValueError("告警引用未知设备")
        seconds = elapsed(row, "raised", "verified", cutoff)
        if seconds > p["verify_minutes"] * D(60):
            status = "仍未核实" if row["verified"] is None else "已核实"
            emit(uid, "VERIFY_LATE", f"{row['device_id']} 核实超时，{fixed(seconds)} 秒，{status}", "WARNING")
        elif row["verified"] is None:
            emit(uid, "VERIFY_PENDING", f"{row['device_id']} 待核实", "WARNING")
        else:
            timely += D(1)

    for uid, row in records(data, "hazards"):
        fields(row, "id opened closed")
        elapsed(row, "opened", "closed", cutoff)
        if row["closed"] is None:
            emit(uid, "HAZARD_OPEN", "隐患未闭环", "WARNING")
        else:
            closed += D(1)

    return dict(title=TITLE, as_of=data["as_of"], policy_status=POLICY, disclaimer=NOTICE,
                policy={k: fixed(v) for k, v in p.items()},
                online=metric(online, len(devices)), verification=metric(timely, len(data["alarms"])),
                closure=metric(closed, len(data["hazards"])), alerts=alerts)


def markdown(r):
    lines = [f"# {TITLE}", "", f"审计时点 {r['as_of']}。{NOTICE}", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} \x60{a['id']}\x60 {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 运行指标", "", "|指标|达成数|总数|比例|", "|---|---:|---:|---:|"]
    for key, label in LABELS.items():
        item = r[key]
        rate = item["pct"] + "%" if item["pct"] is not None else "无样本"
        lines.append(f"|{label}|{item['count']}|{item['total']}|{rate}|")
    lines += ["", f"## 阈值（{POLICY}）", "", "水压单位 MPa，电流 mA，温度 ℃，封停按小时、核实按分钟。", ""]
    lines.extend(f"- {k} = {v}" for k, v in r["policy"].items())
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def numeric_token(token):
    return number(token, "JSON")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请参阅 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 读取标准输入")
    parser.add_argument("--format", choices=("md", "json"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            raw = DEMO
        elif args.input == "-":
            raw = sys.stdin.buffer.read().decode("utf-8-sig")
        else:
            raw = Path(args.input).read_text(encoding="utf-8-sig")
        report = calculate(json.loads(raw, parse_int=numeric_token, parse_float=numeric_token,
                                      parse_constant=numeric_token, object_pairs_hook=unique))
    except (OSError, UnicodeError, DecimalException, RecursionError):
        print("[ERROR] 无法读取或解析输入", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


DEMO = """{
  "as_of": "2026-04-02T12:00:00Z",
  "policy": {"verify_minutes": 3},
  "devices": [
    {"id":"F","kind":"detector","online":true},
    {"id":"Z","kind":"zone","online":false,
     "shield":{"start":"2026-04-01T11:00:00Z","end":null,"permit":null}},
    {"id":"H","kind":"hydrant","online":true,"static_mpa":"0.6","dynamic_mpa":"0.2"},
    {"id":"S","kind":"sprinkler","online":true,"static_mpa":"0.7","dynamic_mpa":"0.3"},
    {"id":"E","kind":"electrical","online":true,"current_ma":320,"temp_c":65}
  ],
  "alarms": [
    {"id":"A","device_id":"F","raised":"2026-04-02T10:00:00Z","verified":"2026-04-02T10:03:00Z"},
    {"id":"B","device_id":"E","raised":"2026-04-02T11:50:00Z","verified":null}
  ],
  "hazards": [
    {"id":"R","opened":"2026-04-01T10:00:00Z","closed":"2026-04-02T09:00:00Z"},
    {"id":"U","opened":"2026-04-02T11:51:00Z","closed":null}
  ]
}"""


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
