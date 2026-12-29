#!/usr/bin/env python3
"""向量索引迁移预算与切换窗口预审。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "向量库 Embedding 模型升级重算（Re-Indexing）成本、双写存储峰值与切换停机窗口测算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作规划辅助工具，不构成最终审计或零停机保证。"
ZERO = D(0)
GIB = D(2) ** 30
MILLION = D(1000000)
METHODS = ("api", "batch", "gpu")


def raw_number(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,17})(?:\.[0-9]{1,12})?", token):
        raise ValueError("仅支持普通十进制数，整数部分最多18位，小数最多12位")
    return D(token)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(source):
    return json.loads(source, parse_int=raw_number, parse_float=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique)


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"对象必须且仅包含 {keys}")


def number(obj, key, *, positive=False, integer=False):
    value = obj[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为数字")
    n = raw_number(format(value, "f") if isinstance(value, D) else str(value))
    if n < ZERO or (positive and not n) or (integer and n != n.to_integral_value()):
        raise ValueError(f"{key} 数值范围或整数约束不符")
    return n or ZERO


def count(obj, key):
    return number(obj, key, positive=True, integer=True)


def ceiling(a, b):
    return a // b + (D(1) if a % b else ZERO)


def display(n):
    rounded = n.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def corpus(rows, size):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError("corpus 需要 1 至 10000 组")
    seen = set()
    chunks = tokens = requests = ZERO
    for row in rows:
        fields(row, "id chunks tokens_per_chunk")
        key = row["id"]
        if (not isinstance(key, str) or not key.isprintable() or not key.strip()
                or key != key.strip() or len(key) > 128 or key in seen):
            raise ValueError("分组 ID 非法或重复")
        seen.add(key)
        amount = count(row, "chunks")
        chunks += amount
        tokens += amount * count(row, "tokens_per_chunk")
        requests += ceiling(amount, size)
    return chunks, tokens, requests


def schedule(data, result, alert):
    method = data["method"]
    if method not in METHODS:
        raise ValueError("method 仅支持 api、batch、gpu")
    chunks, tokens, requests = corpus(data["corpus"], count(data, "chunks_per_request"))
    result.update(method=method, chunks=display(chunks), tokens=display(tokens),
                  requests=display(requests), plans={})
    times = {}
    for name in METHODS:
        config = data[name]
        if name == "gpu":
            fields(config, "devices tokens_per_second_per_device usd_per_device_hour")
            devices = count(config, "devices")
            num = tokens
            den = devices * number(config, "tokens_per_second_per_device", positive=True) * D(3600)
            price = num * devices * number(config, "usd_per_device_hour") / den
            limit = "GPU"
        else:
            fields(config, "rpm tpm usd_per_million")
            rpm, tpm = count(config, "rpm"), count(config, "tpm")
            # Compare rational durations before division, including exact ties.
            diff = requests * tpm - tokens * rpm
            limit = "RPM" if diff > ZERO else "TPM" if diff < ZERO else "RPM+TPM"
            num, den = (requests, rpm * D(60)) if diff >= ZERO else (tokens, tpm * D(60))
            price = tokens * number(config, "usd_per_million") / MILLION
        times[name] = num, den
        result["plans"][name] = dict(hours=display(num / den), usd=display(price), bottleneck=limit)

    num, den = times[method]
    window = number(data, "window_hours", positive=True)
    result["window_hours"] = display(window)
    if num > window * den:
        alert("BACKFILL_WINDOW", "所选方案回填超窗，请提高吞吐或延长窗口")
    return chunks, num, den


def cutover(data, num, den, result, alert):
    config = data["cutover"]
    fields(config, "pending_per_hour sync_per_second switch_seconds max_seconds keep_old_live")
    pending = ceiling(num * number(config, "pending_per_hour"), den)
    speed = number(config, "sync_per_second", positive=True)
    switch = number(config, "switch_seconds")
    budget = number(config, "max_seconds")
    live = config["keep_old_live"]
    if type(live) is not bool:
        raise ValueError("keep_old_live 必须为布尔值")
    duration = pending + switch * speed
    result["cutover"] = dict(delta_chunks=display(pending), sync_seconds=display(pending / speed),
                             switch_seconds=display(switch), downtime_seconds=display(duration / speed),
                             max_seconds=display(budget), keep_old_live=live)
    if duration > budget * speed:
        alert("DOWNTIME", "停写时间超限，请在切换前预追平增量")
    if not live:
        alert("ROLLBACK", "切换后未保留持续更新的旧索引，无法直接回滚")


def capacity(data, chunks, result, alert):
    cluster = data["cluster"]
    fields(cluster, "ram_gib disk_gib headroom_pct ram_usd_per_gib_month disk_usd_per_gib_month")
    reserve = number(cluster, "headroom_pct")
    if reserve >= D(100):
        raise ValueError("headroom_pct 必须小于100")
    result["headroom_pct"] = display(reserve)
    totals = {"ram": ZERO, "disk": ZERO}
    monthly = {}
    for side in ("old", "new"):
        idx = data[side]
        fields(idx, "kind dimensions bytes_per_component copies ram_extra_bytes disk_extra_bytes")
        if idx["kind"] not in ("HNSW", "IVF"):
            raise ValueError("索引仅支持 HNSW、IVF")
        dimensions = count(idx, "dimensions")
        vector = dimensions * count(idx, "bytes_per_component")
        copies = count(idx, "copies")
        summary = dict(kind=idx["kind"], dimensions=display(dimensions))
        monthly[side] = ZERO
        for resource in totals:
            extra = number(idx, resource + "_extra_bytes")
            size = (vector + extra) * chunks * copies
            totals[resource] += size
            summary[resource + "_bytes"] = display(size)
            monthly[side] += size * number(cluster, resource + "_usd_per_gib_month") / GIB
        summary["monthly_usd"] = display(monthly[side])
        result[side] = summary

    result["monthly_delta_usd"] = display(monthly["new"] - monthly["old"])
    result["peak"] = {}
    for resource, used in totals.items():
        cap = number(cluster, resource + "_gib", positive=True) * GIB
        safe = cap * (D(100) - reserve) / D(100)
        result["peak"][resource] = dict(used_bytes=display(used), capacity_bytes=display(cap),
                                        safe_bytes=display(safe))
        if used >= cap:
            alert(resource.upper() + "_EXHAUSTED", f"双写期间 {resource.upper()} 容量耗尽，请扩容")
        elif used > safe:
            alert(resource.upper() + "_RESERVE", f"{resource.upper()} 剩余空间低于拟议预留", "WARNING")


def calculate(data):
    fields(data, "corpus chunks_per_request method api batch gpu window_hours old new cluster cutover")
    result = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, alerts=[])

    def alert(code, message, level="CRITICAL"):
        result["alerts"].append(dict(level=level, code=code, message=message))

    with localcontext() as ctx:
        ctx.prec = 256
        ctx.rounding = ROUND_HALF_UP
        chunks, num, den = schedule(data, result, alert)
        cutover(data, num, den, result, alert)
        capacity(data, chunks, result, alert)
    return result


def build_demo_data():
    return dict(
        corpus=[dict(id="手册", chunks=800000, tokens_per_chunk=500),
                dict(id="短文", chunks=200000, tokens_per_chunk=250)],
        chunks_per_request=50, method="api", window_hours=6,
        api=dict(rpm=100, tpm=1000000, usd_per_million="0.12"),
        batch=dict(rpm=200, tpm=2000000, usd_per_million="0.06"),
        gpu=dict(devices=2, tokens_per_second_per_device=24000, usd_per_device_hour="1.6"),
        old=dict(kind="HNSW", dimensions=768, bytes_per_component=4, copies=2,
                 ram_extra_bytes=256, disk_extra_bytes=320),
        new=dict(kind="IVF", dimensions=1536, bytes_per_component=4, copies=2,
                 ram_extra_bytes=64, disk_extra_bytes=128),
        cluster=dict(ram_gib=16, disk_gib=20, headroom_pct=15,
                     ram_usd_per_gib_month=5, disk_usd_per_gib_month="0.1"),
        cutover=dict(pending_per_hour=1200, sync_per_second=300, switch_seconds=2,
                     max_seconds=10, keep_old_live=True))


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, f"窗口及预留参数为 {POLICY}。", "", "## 风险提示", ""]
    for item in r["alerts"]:
        lines.append(f"- **{item['level']}** {item['code']}　{item['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 全量重算", "",
              f"{r['chunks']} 块，{r['tokens']} tokens，{r['requests']} 次请求。"
              f"选用 {r['method']}，回填窗口 {r['window_hours']} 小时。",
              "", "|方案|瓶颈|小时|美元|", "|---|---|---:|---:|"]
    for name, p in r["plans"].items():
        lines.append(f"|{name}|{p['bottleneck']}|{p['hours']}|{p['usd']}|")
    lines += ["", "## 双写峰值与稳态月费", "", "|索引|维度|内存 B|磁盘 B|美元/月|", "|---|---:|---:|---:|---:|"]
    for key, label in (("old", "旧"), ("new", "新")):
        s = r[key]
        lines.append(f"|{label} {s['kind']}|{s['dimensions']}|{s['ram_bytes']}|{s['disk_bytes']}|{s['monthly_usd']}|")
    lines += ["", f"新减旧每月 {r['monthly_delta_usd']} 美元，拟议预留 {r['headroom_pct']}%。", ""]
    for key, p in r["peak"].items():
        lines.append(f"- {key.upper()} 峰值 {p['used_bytes']} B，预留后上限 {p['safe_bytes']} B，容量 {p['capacity_bytes']} B")
    c = r["cutover"]
    rollback = "保留旧索引并持续同步" if c["keep_old_live"] else "未保留可直接回滚的旧索引"
    lines += ["", "## 切换与回滚", "",
              f"待追平 {c['delta_chunks']} 块，同步 {c['sync_seconds']} 秒，切换 {c['switch_seconds']} 秒，"
              f"合计停写 {c['downtime_seconds']} 秒，预算 {c['max_seconds']} 秒。{rollback}。"]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
