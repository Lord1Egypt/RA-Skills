#!/usr/bin/env python3
"""
LogSleuth — Local Crash Log, Stack-Trace & Error Spike Root-Cause Analyzer
Zero-dependency Python 3 engine that parses application/server log files,
clusters normalized error signatures, detects HTTP 5xx & fatal crash spikes,
computes p50/p95 latency if timings exist, and outputs a 0-100 Service Stability Score.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


LEVEL_PATTERNS = {
    "FATAL": re.compile(r"\b(FATAL|CRITICAL|PANIC|EMERG|ALERT|OOMKilled|Segmentation fault)\b", re.IGNORECASE),
    "ERROR": re.compile(r"\b(ERROR|ERR|EXCEPTION|TRACEBACK|UNHANDLED|FAILURE|CRASH)\b", re.IGNORECASE),
    "WARN": re.compile(r"\b(WARN|WARNING|DEPRECATED|RETRY|TIMEOUT)\b", re.IGNORECASE),
}

HTTP_STATUS_RE = re.compile(r"(?:\bstatus[=:\s]+|\bHTTP/1\.[01]\"\s+|\bHTTP/2(?:\.0)?\"\s+)([1-5]\d{2})\b")
LATENCY_MS_RE = re.compile(r"(?:\blatency|\bduration|\btook|\btime|\belapsed)[=:\s]+(\d+(?:\.\d+)?)\s*ms\b|\b(\d+(?:\.\d+)?)\s*ms\b", re.IGNORECASE)
TIMESTAMP_HOUR_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2})")
STACK_FRAME_RE = re.compile(r"^\s*(?:at\s+.+\(.+\)|File\s+\".+\",\s+line\s+\d+|Caused by:|Traceback \(most recent call last\):)")

ROOT_CAUSE_RULES = [
    ("Database Connection / Pool Exhaustion", re.compile(r"(?:ECONNREFUSED|connection pool|too many clients|deadlock|ETIMEDOUT.*5432|MongoNetworkError|OperationalError.*database)", re.IGNORECASE), "Increase DB pool size, add connection retry backoff, and verify DB health/max_connections."),
    ("Out of Memory (OOM) / Heap Exhaustion", re.compile(r"(?:JavaScript heap out of memory|OutOfMemoryError|MemoryError|OOMKilled|Allocation failed)", re.IGNORECASE), "Profile memory leaks, cap in-memory batch sizes, and raise container memory limits."),
    ("Null / Undefined Reference Dereference", re.compile(r"(?:TypeError: Cannot read propert|NullPointerException|AttributeError: 'NoneType'|nil pointer dereference)", re.IGNORECASE), "Add defensive null/schema guards at API boundaries before accessing nested fields."),
    ("Upstream / External API Timeout", re.compile(r"(?:Gateway Timeout|504\b|socket hang up|ReadTimeout|ConnectTimeout|upstream timed out)", re.IGNORECASE), "Set explicit upstream timeouts, circuit breakers, and fallback caching."),
    ("Authentication / Permission Denied", re.compile(r"(?:401\b|403\b|Unauthorized|Forbidden|Invalid token|JWT expired|EACCES|PermissionError)", re.IGNORECASE), "Check token expiry/refresh flow, IAM scopes, and secret rotation."),
    ("Disk / File System Exhaustion", re.compile(r"(?:ENOSPC|No space left on device|EROFS|Disk quota exceeded)", re.IGNORECASE), "Rotate/compress logs, prune temp artifacts, and alert at 80% disk utilization."),
    ("Rate Limit / Throttling (429)", re.compile(r"(?:429\b|Too Many Requests|rate limit exceeded|ThrottlingException)", re.IGNORECASE), "Implement exponential backoff with jitter and request queueing."),
]


def normalize_signature(line: str) -> str:
    """Strip volatile tokens (timestamps, UUIDs, IPs, hex IDs, numbers) to cluster duplicate errors."""
    s = line.strip()
    s = re.sub(r"\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?", "<TS>", s)
    s = re.sub(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", "<UUID>", s, flags=re.IGNORECASE)
    s = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?\b", "<IP>", s)
    s = re.sub(r"\b0x[0-9a-f]+\b", "<HEX>", s, flags=re.IGNORECASE)
    s = re.sub(r"\b[0-9a-f]{16,}\b", "<HASH>", s, flags=re.IGNORECASE)
    s = re.sub(r"\b\d+(?:\.\d+)?\b", "<N>", s)
    s = re.sub(r"\s+", " ", s)
    return s[:160]


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    k = (len(sorted_vals) - 1) * (pct / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return round(sorted_vals[int(k)], 2)
    return round(sorted_vals[f] * (c - k) + sorted_vals[c] * (k - f), 2)


def analyze_logs(paths: list[Path]) -> dict[str, Any]:
    total_lines = 0
    counts = Counter({"FATAL": 0, "ERROR": 0, "WARN": 0, "HTTP_5XX": 0, "HTTP_4XX": 0})
    sig_counter: Counter[str] = Counter()
    sig_examples: dict[str, str] = {}
    minute_errors: Counter[str] = Counter()
    latencies_ms: list[float] = []
    root_causes: dict[str, dict[str, Any]] = {}
    stack_blocks = 0
    in_stack = False
    files_scanned = []

    for path in paths:
        if not path.is_file():
            continue
        files_scanned.append(str(path))
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        for raw_line in text.splitlines():
            total_lines += 1
            line = raw_line.strip()
            if not line:
                in_stack = False
                continue

            if STACK_FRAME_RE.match(raw_line):
                if not in_stack:
                    stack_blocks += 1
                    in_stack = True
                continue
            else:
                in_stack = False

            is_fatal = bool(LEVEL_PATTERNS["FATAL"].search(line))
            is_error = bool(LEVEL_PATTERNS["ERROR"].search(line))
            is_warn = bool(LEVEL_PATTERNS["WARN"].search(line))

            if is_fatal:
                counts["FATAL"] += 1
            elif is_error:
                counts["ERROR"] += 1
            elif is_warn:
                counts["WARN"] += 1

            status_m = HTTP_STATUS_RE.search(line)
            if status_m:
                code = int(status_m.group(1))
                if 500 <= code <= 599:
                    counts["HTTP_5XX"] += 1
                    is_error = True
                elif 400 <= code <= 499:
                    counts["HTTP_4XX"] += 1

            lat_m = LATENCY_MS_RE.search(line)
            if lat_m:
                raw_ms = lat_m.group(1) or lat_m.group(2)
                try:
                    val = float(raw_ms)
                    if 0 <= val <= 600000:
                        latencies_ms.append(val)
                except ValueError:
                    pass

            if is_fatal or is_error:
                sig = normalize_signature(line)
                sig_counter[sig] += 1
                if sig not in sig_examples:
                    sig_examples[sig] = line[:220]
                ts_m = TIMESTAMP_HOUR_RE.search(line)
                if ts_m:
                    minute_errors[ts_m.group(1)] += 1

                for rc_name, rc_re, rc_fix in ROOT_CAUSE_RULES:
                    if rc_re.search(line):
                        entry = root_causes.setdefault(rc_name, {"category": rc_name, "hits": 0, "remediation": rc_fix})
                        entry["hits"] += 1

    # Detect spike windows (minutes with >= 3 errors and >= 2x average)
    spikes = []
    if minute_errors:
        avg_per_min = sum(minute_errors.values()) / len(minute_errors)
        for minute, cnt in minute_errors.most_common(5):
            if cnt >= 3 and (len(minute_errors) == 1 or cnt >= max(3, avg_per_min * 1.8)):
                spikes.append({"window": minute, "error_count": cnt})

    # Compute 0-100 Service Stability Score
    score = 100
    if total_lines > 0:
        err_total = counts["FATAL"] + counts["ERROR"]
        err_rate = err_total / total_lines
        score -= min(40, counts["FATAL"] * 15)
        score -= min(30, int(err_rate * 120))
        score -= min(20, counts["HTTP_5XX"] * 4)
        score -= min(10, stack_blocks * 2)
        p95 = percentile(latencies_ms, 95)
        if p95 > 2000:
            score -= 10
        elif p95 > 1000:
            score -= 5
    else:
        p95 = 0.0

    score = max(0, min(100, score))
    if score >= 85:
        grade = "HEALTHY"
    elif score >= 60:
        grade = "DEGRADED"
    else:
        grade = "CRITICAL"

    top_clusters = [
        {
            "signature": sig,
            "count": cnt,
            "sample": sig_examples[sig],
        }
        for sig, cnt in sig_counter.most_common(10)
    ]

    return {
        "files_scanned": files_scanned,
        "total_lines": total_lines,
        "stability_score": score,
        "status": grade,
        "counts": dict(counts),
        "stack_trace_blocks": stack_blocks,
        "latency_ms": {
            "samples": len(latencies_ms),
            "p50": percentile(latencies_ms, 50),
            "p95": p95,
            "max": round(max(latencies_ms), 2) if latencies_ms else 0.0,
        },
        "error_spikes": spikes,
        "root_causes": sorted(root_causes.values(), key=lambda x: x["hits"], reverse=True),
        "top_error_clusters": top_clusters,
    }


def collect_targets(target: Path) -> list[Path]:
    if target.is_file():
        return [target]
    if target.is_dir():
        exts = {".log", ".txt", ".out", ".err"}
        return sorted(p for p in target.rglob("*") if p.is_file() and p.suffix.lower() in exts)
    return []


def format_markdown(report: dict[str, Any]) -> str:
    c = report["counts"]
    lat = report["latency_ms"]
    lines = [
        f"# LogSleuth Incident Audit — Score: {report['stability_score']}/100 ({report['status']})",
        "",
        f"- **Files scanned:** {len(report['files_scanned'])} | **Total lines:** {report['total_lines']}",
        f"- **Fatal/Critical:** {c['FATAL']} | **Errors:** {c['ERROR']} | **Warnings:** {c['WARN']}",
        f"- **HTTP 5xx:** {c['HTTP_5XX']} | **HTTP 4xx:** {c['HTTP_4XX']} | **Stack Traces:** {report['stack_trace_blocks']}",
    ]
    if lat["samples"] > 0:
        lines.append(f"- **Latency ({lat['samples']} samples):** p50={lat['p50']}ms | p95={lat['p95']}ms | max={lat['max']}ms")

    if report["root_causes"]:
        lines.append("\n## Likely Root Causes")
        for rc in report["root_causes"]:
            lines.append(f"- **{rc['category']}** ({rc['hits']} hits) — {rc['remediation']}")

    if report["error_spikes"]:
        lines.append("\n## Error Spike Windows")
        for sp in report["error_spikes"]:
            lines.append(f"- `{sp['window']}`: **{sp['error_count']}** errors")

    if report["top_error_clusters"]:
        lines.append("\n## Top Error Signatures")
        for idx, cl in enumerate(report["top_error_clusters"][:7], 1):
            lines.append(f"{idx}. **({cl['count']}x)** `{cl['signature']}`")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="LogSleuth local crash log & error spike analyzer")
    parser.add_argument("target", help="Path to a .log/.txt file or directory of logs")
    parser.add_argument("--json", action="store_true", help="Output structured JSON report")
    args = parser.parse_args()

    target = Path(args.target)
    files = collect_targets(target)
    if not files:
        print(json.dumps({"error": f"No readable log files found at {args.target}"}), file=sys.stderr)
        return 1

    report = analyze_logs(files)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
