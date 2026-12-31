#!/usr/bin/env python3
"""
Python & Node.js Memory-Leak, Event-Loop & GC Profiler
Zero-dependency, 100% offline Python 3.10+ runtime telemetry and static leak profiler
using exact Decimal math. Computes heap leak slope (MB/hr), Time-to-OOM forecasts,
p95 GC pauses, event-loop lag, and audits 6 stability rules (PERF-MEM-001 to PERF-MEM-006).
"""

from __future__ import annotations

import argparse
import dataclasses
import decimal
from decimal import Decimal, ROUND_HALF_UP
import json
import math
import pathlib
import re
import sys
import tempfile
from typing import Any, Dict, List, Optional

decimal.getcontext().prec = 28

ZERO = Decimal("0")
HUNDRED = Decimal("100")
SIXTY = Decimal("60")
CENT = Decimal("0.01")

BLOCKING_PATTERNS = (
    (r"\bfs\.(readFileSync|writeFileSync|existsSync)\b", "Synchronous Node.js fs.*Sync call blocks event loop"),
    (r"\bchild_process\.(execSync|spawnSync)\b|\bexecSync\(", "Synchronous execSync blocks event loop"),
    (r"async\s+def\b[\s\S]{0,200}\btime\.sleep\(", "Blocking time.sleep() inside Python async def coroutine"),
)

LEAK_PATTERNS = (
    (r"\bCACHE\s*=\s*\{\}|\bcache\s*=\s*new\s+Map\(\)", "Unbounded in-memory dict/Map cache without LRU/TTL cap"),
    (r"\.on\(['\"][a-zA-Z0-9_:-]+['\"]\s*,", "EventEmitter .on() listener registered without matching removeListener/once"),
)


def to_dec(val: Any, default: str = "0") -> Decimal:
    if val is None or val == "":
        return Decimal(default)
    return Decimal(str(val))


def q2(val: Decimal) -> Decimal:
    return val.quantize(CENT, rounding=ROUND_HALF_UP)


def percentile_p95(values: List[Decimal]) -> Decimal:
    if not values:
        return ZERO
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil(0.95 * len(ordered)) - 1))
    return q2(ordered[idx])


@dataclasses.dataclass
class Finding:
    rule_id: str
    severity: str
    penalty: int
    title: str
    detail: str
    recommendation: str


def build_sample_profile() -> Dict[str, Any]:
    return {
        "service_name": "realtime-order-gateway",
        "runtime": "nodejs",
        "memory_limit_mb": "512.0",
        "gc_pause_budget_ms": "50.0",
        "event_loop_lag_budget_ms": "40.0",
        "samples": [
            {"minute": 0, "rss_mb": "210.0", "heap_used_mb": "140.0", "gc_pause_ms": "22.0", "event_loop_lag_ms": "15.0", "open_fds": 80, "active_handles": 40},
            {"minute": 15, "rss_mb": "275.0", "heap_used_mb": "205.0", "gc_pause_ms": "38.0", "event_loop_lag_ms": "28.0", "open_fds": 105, "active_handles": 52},
            {"minute": 30, "rss_mb": "340.0", "heap_used_mb": "268.0", "gc_pause_ms": "55.0", "event_loop_lag_ms": "49.0", "open_fds": 135, "active_handles": 68},
            {"minute": 45, "rss_mb": "405.0", "heap_used_mb": "335.0", "gc_pause_ms": "78.0", "event_loop_lag_ms": "85.0", "open_fds": 165, "active_handles": 84},
            {"minute": 60, "rss_mb": "462.0", "heap_used_mb": "395.0", "gc_pause_ms": "112.0", "event_loop_lag_ms": "130.0", "open_fds": 195, "active_handles": 98},
        ],
        "source_snippets": [
            {
                "file": "src/handlers/orders.js",
                "code": "const cache = new Map();\nfunction handleReq(req) {\n  const cfg = fs.readFileSync('config.json');\n  bus.on('order', () => cache.set(req.id, cfg));\n}",
            }
        ],
    }


def analyze_profile(data: Dict[str, Any]) -> Dict[str, Any]:
    svc = str(data.get("service_name", "Unnamed Service"))
    runtime = str(data.get("runtime", "nodejs")).lower().strip()
    mem_limit = max(Decimal("1"), to_dec(data.get("memory_limit_mb", "512")))
    gc_budget = to_dec(data.get("gc_pause_budget_ms", "50"))
    lag_budget = to_dec(data.get("event_loop_lag_budget_ms", "40"))

    samples: List[Dict[str, Any]] = sorted(data.get("samples", []), key=lambda x: to_dec(x.get("minute", 0)))
    snippets: List[Dict[str, Any]] = data.get("source_snippets", [])

    rss_vals = [to_dec(s.get("rss_mb", "0")) for s in samples]
    heap_vals = [to_dec(s.get("heap_used_mb", "0")) for s in samples]
    gc_vals = [to_dec(s.get("gc_pause_ms", "0")) for s in samples]
    lag_vals = [to_dec(s.get("event_loop_lag_ms", "0")) for s in samples]
    fd_vals = [int(s.get("open_fds") or 0) for s in samples]
    handle_vals = [int(s.get("active_handles") or 0) for s in samples]

    peak_rss = q2(max(rss_vals)) if rss_vals else ZERO
    peak_rss_pct = q2((peak_rss / mem_limit) * HUNDRED)
    p95_gc = percentile_p95(gc_vals)
    p95_lag = percentile_p95(lag_vals)

    # Heap growth slope (MB/hr) & monotonic ratio
    heap_slope_hr = ZERO
    monotonic_pct = ZERO
    hours_to_oom: Optional[str] = None

    if len(samples) >= 2:
        t0 = to_dec(samples[0].get("minute", "0"))
        t1 = to_dec(samples[-1].get("minute", "0"))
        elapsed_hr = (t1 - t0) / SIXTY
        if elapsed_hr > ZERO:
            heap_slope_hr = q2((heap_vals[-1] - heap_vals[0]) / elapsed_hr)
        inc_steps = sum(1 for i in range(1, len(heap_vals)) if heap_vals[i] > heap_vals[i - 1])
        monotonic_pct = q2((Decimal(inc_steps) / Decimal(len(heap_vals) - 1)) * HUNDRED)

        if heap_slope_hr > ZERO:
            headroom_mb = max(ZERO, mem_limit - rss_vals[-1])
            hours_to_oom = str(q2(headroom_mb / heap_slope_hr))

    # FD / Handle growth check
    fd_growth_pct = ZERO
    handle_growth_pct = ZERO
    if len(samples) >= 2:
        if fd_vals[0] > 0:
            fd_growth_pct = q2(((Decimal(fd_vals[-1] - fd_vals[0])) / Decimal(fd_vals[0])) * HUNDRED)
        if handle_vals[0] > 0:
            handle_growth_pct = q2(((Decimal(handle_vals[-1] - handle_vals[0])) / Decimal(handle_vals[0])) * HUNDRED)

    # Static snippet scanning
    blocking_hits: List[str] = []
    leak_hits: List[str] = []
    for sn in snippets:
        fname = str(sn.get("file", "snippet"))
        code = str(sn.get("code", ""))
        for pat, desc in BLOCKING_PATTERNS:
            if re.search(pat, code):
                blocking_hits.append(f"{fname}: {desc}")
        for pat, desc in LEAK_PATTERNS:
            if re.search(pat, code):
                if "removeListener" in code or "once(" in code or "maxSize" in code or "lru_cache" in code:
                    continue
                leak_hits.append(f"{fname}: {desc}")

    # 6 Runtime Stability Rules (PERF-MEM-001 to PERF-MEM-006)
    findings: List[Finding] = []

    is_leak = heap_slope_hr >= Decimal("5.00") and monotonic_pct >= Decimal("75.00")
    is_oom_near = peak_rss_pct >= Decimal("85.00")
    if is_leak or is_oom_near:
        parts = []
        if is_leak:
            parts.append(f"monotonic heap growth of +{heap_slope_hr} MB/hr ({monotonic_pct}% rising intervals)")
        if is_oom_near:
            parts.append(f"peak RSS reached {peak_rss} MB ({peak_rss_pct}% of {q2(mem_limit)} MB limit)")
        if hours_to_oom is not None:
            parts.append(f"est. Time-to-OOM: {hours_to_oom}h")
        findings.append(
            Finding(
                rule_id="PERF-MEM-001",
                severity="CRITICAL",
                penalty=25,
                title="Confirmed Memory Leak or Imminent OOMKill",
                detail="; ".join(parts).capitalize() + ".",
                recommendation="Capture two heap snapshots (v8.writeHeapSnapshot / tracemalloc) 15 minutes apart, diff retained objects, and cap in-memory buffers.",
            )
        )

    if p95_lag > lag_budget or blocking_hits:
        parts = []
        if p95_lag > lag_budget:
            parts.append(f"p95 event-loop lag is {p95_lag}ms (budget <= {q2(lag_budget)}ms)")
        if blocking_hits:
            parts.append(f"blocking sync code: {', '.join(blocking_hits)}")
        findings.append(
            Finding(
                rule_id="PERF-MEM-002",
                severity="HIGH",
                penalty=15,
                title="Event-Loop Starvation / Blocking Synchronous I/O",
                detail="; ".join(parts).capitalize() + ".",
                recommendation="Replace synchronous fs/exec/sleep calls with async equivalents and offload CPU-heavy work to worker threads/processes.",
            )
        )

    if p95_gc > gc_budget:
        findings.append(
            Finding(
                rule_id="PERF-MEM-003",
                severity="HIGH",
                penalty=15,
                title="GC Stop-the-World Pause Thrashing",
                detail=f"p95 GC pause reached {p95_gc}ms (budget <= {q2(gc_budget)}ms).",
                recommendation="Reduce short-lived object churn in hot loops, reuse buffers/pools, and tune heap/generation sizing.",
            )
        )

    if fd_growth_pct >= Decimal("50.00") or handle_growth_pct >= Decimal("50.00"):
        findings.append(
            Finding(
                rule_id="PERF-MEM-004",
                severity="MEDIUM",
                penalty=10,
                title="File Descriptor or Active Handle Leak",
                detail=f"Open FDs grew {fd_growth_pct}% and active handles grew {handle_growth_pct}% across the window.",
                recommendation="Ensure every DB connection, HTTP keep-alive socket, and file handle is closed in finally/context-manager blocks.",
            )
        )

    if leak_hits:
        findings.append(
            Finding(
                rule_id="PERF-MEM-005",
                severity="MEDIUM",
                penalty=10,
                title="Unbounded Cache or Event-Listener Leak Pattern in Code",
                detail=f"Static scan flagged: {', '.join(leak_hits)}.",
                recommendation="Replace unbounded Maps/dicts with bounded LRU+TTL caches and clean up listeners via once()/removeListener().",
            )
        )

    if len(samples) < 5:
        findings.append(
            Finding(
                rule_id="PERF-MEM-006",
                severity="LOW",
                penalty=5,
                title="Insufficient Telemetry Sample Window (<5 Snapshots)",
                detail=f"Only {len(samples)} runtime snapshots supplied (minimum recommended: 5+ over >=30 minutes).",
                recommendation="Collect at least 5-12 periodic snapshots after warmup to distinguish real leaks from normal sawtooth GC.",
            )
        )

    score = max(0, 100 - sum(f.penalty for f in findings))
    if score >= 90:
        grade = "A (Healthy Runtime Memory & Event Loop)"
    elif score >= 75:
        grade = "B (Stable — Minor Profiling Polish Needed)"
    elif score >= 55:
        grade = "C (Degraded Latency & Resource Creep)"
    else:
        grade = "D (Critical Memory Leak & OOM Risk)"

    return {
        "service_name": svc,
        "runtime": runtime,
        "stability_score": score,
        "grade": grade,
        "metrics": {
            "samples_analyzed": len(samples),
            "memory_limit_mb": str(q2(mem_limit)),
            "peak_rss_mb": str(peak_rss),
            "peak_rss_pct": str(peak_rss_pct),
            "heap_growth_mb_per_hr": str(heap_slope_hr),
            "monotonic_rise_pct": str(monotonic_pct),
            "est_hours_to_oom": hours_to_oom or "STABLE",
            "p95_gc_pause_ms": str(p95_gc),
            "p95_event_loop_lag_ms": str(p95_lag),
            "fd_growth_pct": str(fd_growth_pct),
            "handle_growth_pct": str(handle_growth_pct),
        },
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    m = report["metrics"]
    lines: List[str] = [
        f"# Python & Node.js Memory-Leak, Event-Loop & GC Audit — {report['service_name']}",
        "",
        f"**Runtime:** `{report['runtime'].upper()}` | **Runtime Stability Score:** `{report['stability_score']}/100` — **{report['grade']}**",
        "",
        "## 1. Runtime Telemetry & Time-to-OOM Summary",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Snapshots Analyzed | {m['samples_analyzed']} |",
        f"| Peak RSS / Limit | {m['peak_rss_mb']} MB / {m['memory_limit_mb']} MB ({m['peak_rss_pct']}%) |",
        f"| Heap Growth Slope | {m['heap_growth_mb_per_hr']} MB/hr ({m['monotonic_rise_pct']}% rising) |",
        f"| Estimated Time-to-OOM | **{m['est_hours_to_oom']}** |",
        f"| p95 GC Stop-the-World Pause | {m['p95_gc_pause_ms']} ms |",
        f"| p95 Event-Loop Lag | {m['p95_event_loop_lag_ms']} ms |",
        f"| Open FD / Active Handle Growth | {m['fd_growth_pct']}% / {m['handle_growth_pct']}% |",
        "",
        "## 2. Performance & Leak Findings (`PERF-MEM-001` to `PERF-MEM-006`)",
    ]
    if not report["findings"]:
        lines.append("- **PASS:** Zero memory-leak, event-loop starvation, or GC thrashing issues detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for Python & Node.js Memory-Leak, Event-Loop & GC Profiler...")
    passed = 0

    # Test 1: Healthy sawtooth GC service -> 100/100
    t1 = {
        "service_name": "healthy-fastapi-worker",
        "runtime": "python",
        "memory_limit_mb": "512.0",
        "gc_pause_budget_ms": "50.0",
        "event_loop_lag_budget_ms": "40.0",
        "samples": [
            {"minute": 0, "rss_mb": "180.0", "heap_used_mb": "120.0", "gc_pause_ms": "12.0", "event_loop_lag_ms": "8.0", "open_fds": 50, "active_handles": 20},
            {"minute": 15, "rss_mb": "190.0", "heap_used_mb": "132.0", "gc_pause_ms": "14.0", "event_loop_lag_ms": "10.0", "open_fds": 52, "active_handles": 21},
            {"minute": 30, "rss_mb": "182.0", "heap_used_mb": "122.0", "gc_pause_ms": "11.0", "event_loop_lag_ms": "9.0", "open_fds": 51, "active_handles": 20},
            {"minute": 45, "rss_mb": "188.0", "heap_used_mb": "129.0", "gc_pause_ms": "13.0", "event_loop_lag_ms": "11.0", "open_fds": 52, "active_handles": 21},
            {"minute": 60, "rss_mb": "181.0", "heap_used_mb": "121.0", "gc_pause_ms": "12.0", "event_loop_lag_ms": "8.0", "open_fds": 50, "active_handles": 20},
        ],
        "source_snippets": [],
    }
    r1 = analyze_profile(t1)
    assert r1["stability_score"] == 100, f"Expected 100, got {r1['stability_score']} ({r1['findings']})"
    assert r1["metrics"]["heap_growth_mb_per_hr"] == "1.00"
    passed += 1
    print("  [PASS] Test 1: Healthy sawtooth GC Python service scores 100/100")

    # Test 2: Sample leaky Node.js service catches PERF-MEM-001 through PERF-MEM-005
    r2 = analyze_profile(build_sample_profile())
    rules2 = {f["rule_id"] for f in r2["findings"]}
    assert {"PERF-MEM-001", "PERF-MEM-002", "PERF-MEM-003", "PERF-MEM-004", "PERF-MEM-005"} == rules2, f"Got {rules2}"
    assert r2["metrics"]["heap_growth_mb_per_hr"] == "255.00"
    passed += 1
    print("  [PASS] Test 2: Leaky Node.js service triggers PERF-MEM-001..005 (+255.00 MB/hr slope)")

    # Test 3: Short telemetry window triggers PERF-MEM-006
    t3 = build_sample_profile()
    t3["samples"] = t3["samples"][:3]
    r3 = analyze_profile(t3)
    assert "PERF-MEM-006" in {f["rule_id"] for f in r3["findings"]}
    passed += 1
    print("  [PASS] Test 3: Short telemetry window (<5 snapshots) triggers PERF-MEM-006")

    # Test 4: Exact Decimal Time-to-OOM calculation (headroom 50 MB / 255 MB/hr = 0.20h)
    assert r2["metrics"]["est_hours_to_oom"] == "0.20"
    passed += 1
    print("  [PASS] Test 4: Exact Decimal Time-to-OOM forecast (0.20h) verified")

    # Test 5: Isolated TemporaryDirectory Markdown & JSON export
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "memory_gc_audit.md"
        js_p = tmp / "memory_gc_audit.json"
        md_p.write_text(render_markdown(r2), encoding="utf-8")
        js_p.write_text(json.dumps(r2, indent=2), encoding="utf-8")
        assert md_p.exists() and "realtime-order-gateway" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["stability_score"] == r2["stability_score"]
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown & JSON profiling report exports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Python & Node.js Memory-Leak, Event-Loop & GC Profiler (100% Offline, Exact Decimal Math)"
    )
    parser.add_argument("--input", type=str, help="Path to input runtime profile JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample runtime profile JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_profile(), indent=2), encoding="utf-8")
        print(f"Sample runtime profile written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = analyze_profile(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not args.output_md and not args.output_json:
        print(md_text)
    else:
        print(
            f"Memory & GC audit complete: {report['service_name']} | Stability Score: {report['stability_score']}/100 | Time-to-OOM: {report['metrics']['est_hours_to_oom']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
