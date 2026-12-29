#!/usr/bin/env python3
"""离线审计同构 B-tree 索引目录与空间快照。"""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "数据库冗余索引、前缀被覆盖索引、表/索引膨胀率（Bloat）与写入放大成本审计器"
DISCLAIMER = ("仅为辅助工具，非最终审计结论。逻辑写入按每行及每个索引各一次估算，"
              "回收量为候选上限。变更前须复核依赖、统计重置与业务周期。")
ZERO = D("0")
ONE = D("1")
GB = D("1000000000")
HEAVY = D("10000")
WARN = D("30")
CRITICAL = D("50")
SIZE = "actual_bytes ideal_bytes"


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def count(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为非负整数")
    raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.0{1,12})?", raw) or D(raw) < ZERO:
        raise ValueError(f"{key} 须为最多 30 位的非负整数")
    # JSON 解码早于 calculate 的高精度上下文，普通 abs 会舍入长整数。
    return D(raw).copy_abs().to_integral_value(rounding=ROUND_HALF_UP)


def plain_token(raw):
    if "e" in raw or "E" in raw or raw in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止指数和非有限数")
    return count(raw, "JSON 数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 键重复")
    return obj


def decode(raw):
    return json.loads(raw, parse_int=plain_token, parse_float=plain_token,
                      parse_constant=plain_token, object_pairs_hook=unique_object)


def label(value, key, empty=False):
    if (not isinstance(value, str) or (not empty and not value)
            or value != value.strip() or not value.isprintable()):
        raise ValueError(f"{key} 含空值、首尾空白或不可打印字符")
    return value


def timestamp(value):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",
                        label(value, "时间")):
        raise ValueError("时间须为 UTC 整秒")
    return datetime.fromisoformat(value[:-1])


def fmt(n):
    raw = format(n, "f")
    return raw.rstrip("0").rstrip(".") if "." in raw else raw


def storage(obj, index_id, alerts):
    actual = count(obj["actual_bytes"], "actual_bytes")
    ideal = count(obj["ideal_bytes"], "ideal_bytes")
    if ideal > actual:
        raise ValueError("理想字节不能超过实际字节")
    excess = actual - ideal
    scaled = excess * D("100")
    if scaled > WARN * actual:
        level = "CRITICAL" if scaled > CRITICAL * actual else "WARN"
        action = "评估 REINDEX" if index_id is not None else "评估 VACUUM 与空间回收"
        alerts.append(dict(level=level, code="BLOAT", index_id=index_id,
                           covered_by=None, message=action))
    pct = (scaled / actual).quantize(D("0.000001"), rounding=ROUND_HALF_UP) if actual else None
    return dict(actual_bytes=fmt(actual), ideal_bytes=fmt(ideal), excess_bytes=fmt(excess),
                bloat_pct=fmt(pct) if pct is not None else None)


def read_index(row, alerts):
    fields(row, f"id columns unique constraint idx_scan resident_bytes {SIZE}", "predicate")
    name = label(row["id"], "索引 ID")
    if not isinstance(row["columns"], list) or not row["columns"]:
        raise ValueError("columns 须为非空数组")
    columns = tuple(label(c, "列名") for c in row["columns"])
    if len(columns) != len(set(columns)):
        raise ValueError("列名重复")
    if any(type(row[k]) is not bool for k in ("unique", "constraint")):
        raise ValueError("unique 和 constraint 须为布尔值")
    predicate = label(row.get("predicate", ""), "predicate", empty=True)
    size = storage(row, name, alerts)
    resident = count(row["resident_bytes"], "resident_bytes")
    if resident > D(size["actual_bytes"]):
        raise ValueError("驻留字节超过实际字节")
    scans = count(row["idx_scan"], "idx_scan")
    return dict(id=name, columns=columns, unique=row["unique"], constraint=row["constraint"],
                predicate=predicate, idx_scan=fmt(scans), resident_bytes=fmt(resident),
                candidate=False, **size)


def redundancy(indexes, alerts):
    # 每个签名优先保留约束索引，再按扫描量和 ID 选代表。
    groups = {}
    for row in indexes:
        key = (row["predicate"], row["unique"], row["columns"])
        groups.setdefault(key, []).append(row)
    representatives = []
    for group in groups.values():
        group.sort(key=lambda i: (not i["constraint"], -D(i["idx_scan"]), i["id"]))
        keep = group[0]
        for row in group[1:]:
            protected = row["unique"] or row["constraint"]
            alerts.append(dict(level="WARN" if protected else "CRITICAL", code="DUPLICATE",
                               index_id=row["id"], covered_by=keep["id"],
                               message="同键重复，复核约束依赖" if protected else "重复索引增加维护开销"))
        if not keep["unique"]:
            representatives.append(keep)

    # 每个谓词一棵前缀树。首次经过节点的代表最长，同长时 ID 最小。
    roots = {}
    for row in sorted(representatives, key=lambda i: (-len(i["columns"]), i["id"])):
        children = roots.setdefault(row["predicate"], {})
        for column in row["columns"]:
            match, children = children.setdefault(column, (row["id"], {}))
        # 同键已去重，末节点若属于其他代表，其键必定更长。
        if match != row["id"] and not row["constraint"]:
            alerts.append(dict(level="WARN", code="LEFT_PREFIX", index_id=row["id"],
                               covered_by=match, message="左前缀被覆盖，复核短索引查询收益"))


def audit_table(table):
    fields(table, f"id inserts updates deletes indexes {SIZE}")
    name = label(table["id"], "表 ID")
    churn = sum((count(table[k], k) for k in ("inserts", "updates", "deletes")), ZERO)
    alerts = []
    size = storage(table, None, alerts)
    if not isinstance(table["indexes"], list):
        raise ValueError("indexes 须为数组")
    indexes = [read_index(i, alerts) for i in table["indexes"]]
    if len({i["id"] for i in indexes}) != len(indexes):
        raise ValueError("同表索引 ID 重复")
    redundancy(indexes, alerts)
    disk = ram = saved = ZERO
    for row in indexes:
        if (not row["unique"] and not row["constraint"] and row["idx_scan"] == "0"
                and churn >= HEAVY):
            row["candidate"] = True
            disk += D(row["actual_bytes"])
            ram += D(row["resident_bytes"])
            saved += ONE
            alerts.append(dict(level="WARN", code="UNUSED", index_id=row["id"],
                               covered_by=None, message="高写入窗口零扫描，复核低频用途"))
        row["columns"] = list(row["columns"])
    multiplier = ONE + D(len(indexes))
    return dict(id=name, **size, churn=fmt(churn), write_multiplier=fmt(multiplier),
                projected_multiplier=fmt(multiplier - saved), logical_writes=fmt(churn * multiplier),
                avoidable_writes=fmt(churn * saved), reclaim_disk_gb=fmt(disk / GB),
                reclaim_ram_gb=fmt(ram / GB), indexes=indexes, alerts=alerts)


def calculate(data):
    fields(data, "start end tables")
    if timestamp(data["start"]) >= timestamp(data["end"]):
        raise ValueError("窗口结束须晚于开始")
    if not isinstance(data["tables"], list) or not data["tables"]:
        raise ValueError("tables 须为非空数组")
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        tables = [audit_table(t) for t in data["tables"]]
        if len({t["id"] for t in tables}) != len(tables):
            raise ValueError("表 ID 重复")
        levels = {a["level"] for t in tables for a in t["alerts"]}
        status = "CRITICAL" if "CRITICAL" in levels else "WARN" if levels else "OK"
        return dict(title=TITLE, disclaimer=DISCLAIMER, status=status,
                    policy=dict(tag="拟议 / PENDING_POLICY_PARAM", heavy_churn=fmt(HEAVY),
                                warn_pct=fmt(WARN), critical_pct=fmt(CRITICAL)),
                    start=data["start"], end=data["end"], tables=tables)


def escape(value):
    return re.sub(r"([\\|<>*_~\[\]&#\x60])", r"\\\1", value)


def render_markdown(report):
    p = report["policy"]
    lines = [f"# {TITLE}", "", DISCLAIMER, "",
             f"窗口 {report['start']} 至 {report['end']}，结论 **{report['status']}**。",
             f"{p['tag']}，高写入 ≥ {p['heavy_churn']} 行次，膨胀率 > {p['warn_pct']}% WARN，"
             f"> {p['critical_pct']}% CRITICAL。"]
    for t in report["tables"]:
        lines += ["", f"## 表 {escape(t['id'])}", "",
                  f"写入 {t['churn']} 行次，逻辑写入 {t['logical_writes']} 次，"
                  f"放大 {t['write_multiplier']} 倍，移除全部候选后预计 {t['projected_multiplier']} 倍。",
                  f"预计少写 {t['avoidable_writes']} 次，磁盘可回收 {t['reclaim_disk_gb']} GB，"
                  f"缓冲池可释放 {t['reclaim_ram_gb']} GB。", "",
                  "|对象|实际 B|理想 B|膨胀率 %|扫描次数|回收候选|", "|---|---:|---:|---:|---:|---|"]
        for obj in [t, *t["indexes"]]:
            kind = "表" if obj is t else "索引 " + escape(obj["id"])
            candidate = "是" if obj.get("candidate") else "否"
            lines.append(f"|{kind}|{obj['actual_bytes']}|{obj['ideal_bytes']}|"
                         f"{obj['bloat_pct'] or '无基数'}|{obj.get('idx_scan', '—')}|{candidate}|")
        lines.append("")
        for a in t["alerts"]:
            target = "表" if a["index_id"] is None else "索引 " + escape(a["index_id"])
            if a["covered_by"]:
                target += " → " + escape(a["covered_by"])
            lines.append(f"- **{a['level']}** {a['code']}　{target}，{a['message']}。")
        if not t["alerts"]:
            lines.append("无预警。")
    return "\n".join(lines)


def build_demo_data():
    def index(name, columns, scans, ideal):
        return dict(id=name, columns=columns, idx_scan=scans, unique=False, constraint=False,
                    actual_bytes=GB, ideal_bytes=ideal, resident_bytes=250000000)
    return dict(start="2026-01-01T00:00:00Z", end="2026-02-01T00:00:00Z",
                tables=[dict(id="events", inserts=9000, updates=4000, deletes=300,
                             actual_bytes=5000000000, ideal_bytes=3000000000,
                             indexes=[index("by_key", ["k"], 8, GB),
                                      index("copy_key", ["k"], 0, 400000000),
                                      index("by_pair", ["k", "ts"], 600, GB)])])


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
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
