#!/usr/bin/env python3
"""离线审计单一日志流的归档、恢复窗口与副本回放。"""
import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "数据库备份加密完整性、WAL/Binlog 时间点恢复（PITR）断链与跨区复制延迟审计器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为元数据审计辅助工具，不构成最终审计结论，实际可恢复性须通过恢复演练验证。"
DAY = D("86400")
DEFAULTS = {
    "standard": dict(window_days=7, restore_days=30, rpo_seconds=60, max_lag_mb=64),
    "core": dict(window_days=30, restore_days=14, rpo_seconds=5, max_lag_mb=8),
}


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段不符，必填 {required or '无'}，可选 {optional or '无'}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", value):
        raise ValueError("标识符无效")
    return value


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,20}(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError(f"{key} 数值格式或精度无效")
    n = D(value)
    if not n.is_finite() or n < 0:
        raise ValueError(f"{key} 须为非负有限数")
    if key.endswith("lsn") and (n != n.to_integral_value() or n >= D(2) ** 64):
        raise ValueError(f"{key} 须为无符号 64 位整数")
    return n if n else D(0)


def fmt(n):
    return format(n.normalize(), "f") if n else "0"


def instant(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value):
        raise ValueError("时间须为 UTC 整秒")
    return datetime.fromisoformat(value[:-1])


def age(now, then):
    delta = now - then
    if delta.days < 0:
        raise ValueError("时间晚于审计时刻")
    return D(delta.days) * DAY + D(delta.seconds)


def audit(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return _audit(data)


def _audit(data):
    fields(data, "audit_at audit_lsn timeline tier last_restore_at backups segments replicas", "policy")
    now = instant(data["audit_at"])
    target = number(data["audit_lsn"], "audit_lsn")
    timeline = identifier(data["timeline"])
    tier = identifier(data["tier"])
    if tier not in DEFAULTS or not target:
        raise ValueError("tier 或审计终点无效")
    overrides = data.get("policy", {})
    fields(overrides, "", " ".join(DEFAULTS[tier]))
    limits = {k: number(overrides.get(k, v), k) for k, v in DEFAULTS[tier].items()}
    if not limits["window_days"] or not limits["restore_days"]:
        raise ValueError("天数必须为正")
    alerts, backups, segments, replicas = [], [], [], []
    seen = set()

    def alert(code, subject, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, subject=subject, message=message))

    def records(group, schema):
        rows = data[group]
        if not isinstance(rows, list):
            raise ValueError(f"{group} 须为数组")
        for row in rows:
            fields(row, "id " + schema)
            name = identifier(row["id"])
            if name in seen:
                raise ValueError("记录 ID 重复")
            seen.add(name)
            yield name, row

    def archives(group, extra):
        previous_end = D(0)
        previous_time = None
        schema = "start_lsn end_lsn timeline encrypted kms_key_id checksum_ok " + extra
        for name, row in records(group, schema):
            start = number(row["start_lsn"], "start_lsn")
            end = number(row["end_lsn"], "end_lsn")
            when = instant(row[extra])
            seconds = age(now, when)
            if not previous_end <= start < end <= target or (previous_time and when < previous_time):
                raise ValueError(f"{group} 范围越界、重叠或顺序错误")
            previous_end, previous_time = end, when
            if any(type(row[k]) is not bool for k in ("encrypted", "checksum_ok")):
                raise ValueError("加密状态和校验状态须为布尔值")
            if not row["encrypted"]:
                alert("UNENCRYPTED", name, "未启用静态加密")
            key = row["kms_key_id"]
            # Some controls count as whitespace to str.strip().
            if isinstance(key, str) and re.search(r"[\x00-\x1f\x7f-\x9f]", key):
                raise ValueError("KMS 标识符含控制字符")
            if key is None or (isinstance(key, str) and not key.strip()):
                alert("NO_KMS", name, "缺少 KMS 密钥标识")
            else:
                identifier(key)
            same = identifier(row["timeline"]) == timeline
            if not same:
                alert("TIMELINE", name, "时间线与审计目标不一致")
            if not row["checksum_ok"]:
                alert("CHECKSUM", name, "校验失败")
            yield name, start, end, seconds, same and row["checksum_ok"]

    bases = list(archives("backups", "completed_at"))
    logs = list(archives("segments", "archived_at"))
    if not bases:
        alert("NO_BASE", "backups", "没有基备份")
    # Only the contiguous, verified suffix reaching the target can support PITR.
    floor = bases[0][1] if bases else D(0)
    cursor = target
    suffix = target
    for name, start, end, _, valid in reversed(logs):
        segments.append(dict(id=name, start_lsn=fmt(start), end_lsn=fmt(end), valid=valid))
        if cursor > max(end, floor):
            alert("LSN_GAP", name, f"缺少日志 [{fmt(max(end, floor))}, {fmt(cursor)})")
        if valid and end == suffix:
            suffix = start
        cursor = start
    if cursor > floor:
        alert("LSN_GAP", "segments", f"缺少日志 [{fmt(floor)}, {fmt(cursor)})")
    span = D(0)
    for name, start, end, seconds, valid in bases:
        covered = start >= suffix
        if not covered:
            alert("PITR_GAP", name, "从基备份起点至审计终点无法连续回放")
        if valid and covered:
            span = max(span, seconds)
        backups.append(dict(id=name, start_lsn=fmt(start), end_lsn=fmt(end),
                            age_seconds=fmt(seconds), chain_ok=covered, valid=valid))
    if span < limits["window_days"] * DAY:
        alert("WINDOW", "backups", "连续恢复窗口不足")
    restore = data["last_restore_at"]
    elapsed = None if restore is None else age(now, instant(restore))
    if elapsed is None or elapsed > limits["restore_days"] * DAY:
        alert("RESTORE_TEST", "last_restore_at", "缺少已验证演练或演练已过期", "WARNING")
    for name, row in records("replicas", "mode lag_seconds lag_mb"):
        if row["mode"] not in ("sync", "async"):
            raise ValueError("复制模式无效")
        sec = number(row["lag_seconds"], "lag_seconds")
        mb = number(row["lag_mb"], "lag_mb")
        if sec > limits["rpo_seconds"]:
            alert("RPO", name, "回放延迟超过 RPO")
        if mb > limits["max_lag_mb"]:
            alert("BACKLOG", name, "回放积压超过 MB 上限")
        replicas.append(dict(id=name, mode=row["mode"], lag_seconds=fmt(sec), lag_mb=fmt(mb)))
    if not replicas:
        alert("NO_REPLICA", "replicas", "缺少副本观测", "WARNING")
    critical = any(a["level"] == "CRITICAL" for a in alerts)
    return dict(title=TITLE, disclaimer=NOTICE, policy_tag=TAG, tier=tier,
                policy={k: fmt(v) for k, v in limits.items()}, audit_at=data["audit_at"],
                audit_lsn=fmt(target), timeline=timeline, continuous_from_lsn=fmt(suffix),
                window_seconds=fmt(span), restore_age_seconds=None if elapsed is None else fmt(elapsed),
                backups=backups, segments=segments[::-1], replicas=replicas, alerts=alerts,
                status="CRITICAL" if critical else "WARNING" if alerts else "OK")


def demo():
    meta = dict(timeline="T1", encrypted=True, kms_key_id="key-A", checksum_ok=True)
    return dict(audit_at="2026-04-10T00:00:00Z", audit_lsn=500, timeline="T1", tier="standard",
                last_restore_at="2026-02-01T00:00:00Z",
                backups=[dict(meta, id="B1", start_lsn=100, end_lsn=200,
                              completed_at="2026-04-03T00:00:00Z")],
                segments=[dict(meta, id="W1", start_lsn=80, end_lsn=250,
                               archived_at="2026-04-04T00:00:00Z"),
                          dict(meta, id="W3", start_lsn=300, end_lsn=500, encrypted=False,
                               archived_at="2026-04-10T00:00:00Z")],
                replicas=[dict(id="R1", mode="sync", lag_seconds=0, lag_mb=0),
                          dict(id="R2", mode="async", lag_seconds=65, lag_mb=70)])


def markdown(r):
    p = r["policy"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"**{r['status']}**  {r['audit_at']}  时间线 {r['timeline']}",
             "", f"## 策略 {r['tier']}（{TAG}）", "",
             f"窗口 ≥ {p['window_days']} 天，演练间隔 ≤ {p['restore_days']} 天，"
             f"RPO ≤ {p['rpo_seconds']} 秒，积压 ≤ {p['max_lag_mb']} MB。",
             "", "## 恢复证据", "",
             f"连续日志 [{r['continuous_from_lsn']}, {r['audit_lsn']})，窗口 {r['window_seconds']} 秒，"
             f"上次验证距今（秒）{r['restore_age_seconds'] or '未知'}。", "",
             "|对象|LSN 区间|时间线与校验|基备份链覆盖|", "|---|---|---|---|"]
    for item in r["backups"] + r["segments"]:
        covered = ("是" if item["chain_ok"] else "否") if "chain_ok" in item else "—"
        lines.append(f"|{item['id']}|[{item['start_lsn']}, {item['end_lsn']})|"
                     f"{'通过' if item['valid'] else '失败'}|{covered}|")
    lines += ["", "## 跨区复制", "", "|副本|模式|延迟秒|积压 MB|", "|---|---|---:|---:|"]
    lines.extend(f"|{x['id']}|{x['mode']}|{x['lag_seconds']}|{x['lag_mb']}|" for x in r["replicas"])
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} · {a['subject']}　{a['message']}" for a in r["alerts"])
    return "\n".join(lines if r["alerts"] else lines + ["无预警。"])


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def literal(token):
    if not re.fullmatch(r"-?[0-9]{1,20}(?:\.[0-9]{1,6})?", token):
        raise ValueError("非法数字或指数记法")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path, action="append")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    if args.input and len(args.input) > 1:
        parser.error("--input 只能指定一次")
    try:
        data = demo() if args.demo else json.loads(
            args.input[0].read_text(encoding="utf-8-sig"), parse_int=literal, parse_float=literal,
            parse_constant=literal, object_pairs_hook=unique)
        report = audit(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
