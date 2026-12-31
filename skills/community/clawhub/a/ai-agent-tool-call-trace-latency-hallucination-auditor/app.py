#!/usr/bin/env python3
"""
AI Agent Tool-Call Trace, Latency & Hallucination Auditor
Zero-dependency, 100% offline Python 3.10+ multi-step AI agent trace debugger using exact Decimal math.
Audits LLM & tool-call spans against 6 reliability rules (TRACE-001 to TRACE-006) catching
runaway retry loops, ungrounded numeric hallucinations, SLA breaches, and latency bottlenecks.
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
from typing import Any, Dict, List, Optional, Set

decimal.getcontext().prec = 28

ZERO = Decimal("0")
HUNDRED = Decimal("100")
CENT = Decimal("0.01")

CLAIM_NUM_RE = re.compile(r"(?:\$\d[\d,]*(?:\.\d+)?|\b\d+(?:\.\d+)?%)")


def to_dec(val: Any, default: str = "0") -> Decimal:
    if val is None or val == "":
        return Decimal(default)
    return Decimal(str(val))


def q2(val: Decimal) -> Decimal:
    return val.quantize(CENT, rounding=ROUND_HALF_UP)


def p95_dec(values: List[Decimal]) -> Decimal:
    if not values:
        return ZERO
    s = sorted(values)
    idx = max(0, min(len(s) - 1, math.ceil(0.95 * len(s)) - 1))
    return q2(s[idx])


@dataclasses.dataclass
class Finding:
    rule_id: str
    severity: str
    penalty: int
    title: str
    detail: str
    recommendation: str


def build_sample_trace() -> Dict[str, Any]:
    return {
        "trace_id": "trc_20261230_0094",
        "agent_name": "Enterprise Billing Copilot",
        "latency_sla_ms": 8000,
        "max_tool_retries": 2,
        "grounded_facts": ["$49.00", "15%"],
        "final_answer": "Your Pro plan is $49.00/mo with a 15% annual discount, saving you $142.50 per year.",
        "spans": [
            {"span_id": "s1", "type": "llm", "name": "plan_step", "latency_ms": 1200, "status": "ok", "input_tokens": 12000, "output_tokens": 600, "error_msg": "", "tool_output_summary": ""},
            {"span_id": "s2", "type": "tool", "name": "fetch_invoice", "latency_ms": 2100, "status": "timeout", "input_tokens": 0, "output_tokens": 0, "error_msg": "upstream timeout", "tool_output_summary": ""},
            {"span_id": "s3", "type": "tool", "name": "fetch_invoice", "latency_ms": 2100, "status": "error", "input_tokens": 0, "output_tokens": 0, "error_msg": "502 bad gateway", "tool_output_summary": ""},
            {"span_id": "s4", "type": "tool", "name": "fetch_invoice", "latency_ms": 400, "status": "ok", "input_tokens": 0, "output_tokens": 0, "error_msg": "", "tool_output_summary": "Plan $49.00 with 15% discount"},
            {"span_id": "s5", "type": "llm", "name": "synthesize_final", "latency_ms": 9500, "status": "ok", "input_tokens": 28000, "output_tokens": 900, "error_msg": "", "tool_output_summary": ""},
        ],
    }


def audit_trace(data: Dict[str, Any]) -> Dict[str, Any]:
    trace_id = str(data.get("trace_id", "unknown_trace"))
    agent_name = str(data.get("agent_name", "Unnamed Agent"))
    sla_ms = to_dec(data.get("latency_sla_ms", "10000"))
    max_retries = max(1, int(data.get("max_tool_retries") or 2))
    grounded_facts = [str(f).strip() for f in data.get("grounded_facts", []) if str(f).strip()]
    final_answer = str(data.get("final_answer", ""))
    spans: List[Dict[str, Any]] = data.get("spans", [])

    total_latency = ZERO
    llm_latency = ZERO
    tool_latency = ZERO
    total_tokens = 0
    span_latencies: List[Decimal] = []
    tool_errors: List[str] = []
    tool_evidence_blobs: List[str] = list(grounded_facts)

    # Detect consecutive identical tool calls (retry loops)
    prev_tool: Optional[str] = None
    consec_count = 0
    loop_tools: Set[str] = set()
    tool_failure_counts: Dict[str, int] = {}

    slowest_span_name = "none"
    slowest_span_ms = ZERO

    for sp in spans:
        sp_type = str(sp.get("type", "tool")).lower().strip()
        sp_name = str(sp.get("name", "span")).strip()
        lat = to_dec(sp.get("latency_ms", "0"))
        status = str(sp.get("status", "ok")).lower().strip()
        in_tok = int(sp.get("input_tokens") or 0)
        out_tok = int(sp.get("output_tokens") or 0)
        err = str(sp.get("error_msg", "")).strip()
        t_out = str(sp.get("tool_output_summary", "")).strip()

        total_latency += lat
        span_latencies.append(lat)
        total_tokens += in_tok + out_tok
        if lat > slowest_span_ms:
            slowest_span_ms = lat
            slowest_span_name = f"{sp_type}:{sp_name}"

        if sp_type == "llm":
            llm_latency += lat
            prev_tool = None
            consec_count = 0
        else:
            tool_latency += lat
            if t_out:
                tool_evidence_blobs.append(t_out)
            if sp_name == prev_tool:
                consec_count += 1
            else:
                prev_tool = sp_name
                consec_count = 1
            if consec_count >= 3:
                loop_tools.add(f"{sp_name} ({consec_count}x consecutive)")
            if status in ("error", "timeout"):
                tool_failure_counts[sp_name] = tool_failure_counts.get(sp_name, 0) + 1
                tool_errors.append(f"{sp_name} ({status}: {err or 'unspecified'})")

    for tname, fcnt in tool_failure_counts.items():
        if fcnt > max_retries:
            loop_tools.add(f"{tname} ({fcnt} failed retries > max {max_retries})")

    # Groundedness check for numeric claims ($ / %)
    evidence_corpus = " ".join(tool_evidence_blobs)
    answer_claims = sorted(set(CLAIM_NUM_RE.findall(final_answer)))
    ungrounded_claims = [c for c in answer_claims if c not in evidence_corpus]

    p95_lat = p95_dec(span_latencies)
    llm_share_pct = q2((llm_latency / total_latency) * HUNDRED) if total_latency > ZERO else ZERO
    tool_share_pct = q2((tool_latency / total_latency) * HUNDRED) if total_latency > ZERO else ZERO
    slowest_share_pct = q2((slowest_span_ms / total_latency) * HUNDRED) if total_latency > ZERO else ZERO
    error_rate_pct = q2((Decimal(len(tool_errors)) / Decimal(len(spans))) * HUNDRED) if spans else ZERO

    findings: List[Finding] = []

    if loop_tools:
        findings.append(
            Finding(
                rule_id="TRACE-001",
                severity="CRITICAL",
                penalty=25,
                title="Runaway Tool-Call Retry Loop Detected",
                detail=f"Repeated identical tool calls or excessive retries: {', '.join(sorted(loop_tools))}.",
                recommendation="Enforce a strict per-tool retry circuit breaker (<=2 retries with backoff) and return a structured fallback error to the planner.",
            )
        )

    if ungrounded_claims:
        findings.append(
            Finding(
                rule_id="TRACE-002",
                severity="HIGH",
                penalty=15,
                title="Ungrounded Numeric Hallucination in Final Answer",
                detail=f"Final answer states numeric values absent from tool outputs/facts: {', '.join(ungrounded_claims)}.",
                recommendation="Require deterministic tool calculation for all monetary/percentage claims and add an output grounding assertion.",
            )
        )

    if total_latency > sla_ms:
        findings.append(
            Finding(
                rule_id="TRACE-003",
                severity="HIGH",
                penalty=15,
                title="End-to-End Agent Latency SLA Breached",
                detail=f"Total trace latency is {q2(total_latency)}ms vs SLA budget of {q2(sla_ms)}ms.",
                recommendation="Parallelize independent tool calls, trim prompt tokens, and route simple steps to faster models.",
            )
        )

    if tool_errors:
        findings.append(
            Finding(
                rule_id="TRACE-004",
                severity="MEDIUM",
                penalty=10,
                title="Tool Timeout or Execution Error Encountered",
                detail=f"Failed tool spans: {', '.join(tool_errors)}.",
                recommendation="Set explicit tool timeouts, validate arguments against strict JSON Schema before dispatch, and add graceful fallbacks.",
            )
        )

    if slowest_share_pct > Decimal("60.00") and len(spans) > 1:
        findings.append(
            Finding(
                rule_id="TRACE-005",
                severity="MEDIUM",
                penalty=10,
                title="Single-Span Latency Bottleneck (>60% of Trace)",
                detail=f"Span '{slowest_span_name}' took {q2(slowest_span_ms)}ms ({slowest_share_pct}% of total latency).",
                recommendation="Profile and optimize the dominant span via prompt caching, streaming, or query indexing.",
            )
        )

    if total_tokens > 40000:
        findings.append(
            Finding(
                rule_id="TRACE-006",
                severity="LOW",
                penalty=5,
                title="Excessive Per-Trace Token Consumption (>40k Tokens)",
                detail=f"Trace consumed {total_tokens:,} tokens across {len(spans)} spans.",
                recommendation="Enable context compaction, truncate verbose tool payloads, and cache static system prompts.",
            )
        )

    score = max(0, 100 - sum(f.penalty for f in findings))
    if score >= 90:
        grade = "A (Fast, Grounded & Reliable Agent Trace)"
    elif score >= 75:
        grade = "B (Healthy Trace — Minor Optimization Available)"
    elif score >= 55:
        grade = "C (Latency / Groundedness Reliability Gaps)"
    else:
        grade = "D (Critical Retry-Loop & Hallucination Risk)"

    return {
        "trace_id": trace_id,
        "agent_name": agent_name,
        "reliability_score": score,
        "grade": grade,
        "metrics": {
            "total_spans": len(spans),
            "total_latency_ms": str(q2(total_latency)),
            "latency_sla_ms": str(q2(sla_ms)),
            "p95_span_latency_ms": str(p95_lat),
            "llm_latency_share_pct": str(llm_share_pct),
            "tool_latency_share_pct": str(tool_share_pct),
            "slowest_span": slowest_span_name,
            "slowest_span_share_pct": str(slowest_share_pct),
            "total_tokens": total_tokens,
            "span_error_rate_pct": str(error_rate_pct),
            "ungrounded_claims": ungrounded_claims,
        },
        "findings": [dataclasses.asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    m = report["metrics"]
    lines: List[str] = [
        f"# AI Agent Tool-Call Trace & Hallucination Audit — {report['agent_name']} (`{report['trace_id']}`)",
        "",
        f"**Trace Reliability Score:** `{report['reliability_score']}/100` — **{report['grade']}**",
        "",
        "## 1. Execution Telemetry Summary",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Total Spans | {m['total_spans']} |",
        f"| Total Latency / SLA | {m['total_latency_ms']} ms / {m['latency_sla_ms']} ms |",
        f"| p95 Span Latency | {m['p95_span_latency_ms']} ms |",
        f"| LLM vs. Tool Latency Share | {m['llm_latency_share_pct']}% / {m['tool_latency_share_pct']}% |",
        f"| Dominant Bottleneck Span | `{m['slowest_span']}` ({m['slowest_span_share_pct']}%) |",
        f"| Total Tokens Consumed | {m['total_tokens']:,} |",
        f"| Span Error Rate | {m['span_error_rate_pct']}% |",
        f"| Ungrounded Numeric Claims | {', '.join(m['ungrounded_claims']) if m['ungrounded_claims'] else 'NONE (Grounded)'} |",
        "",
        "## 2. Root-Cause Findings (`TRACE-001` to `TRACE-006`)",
    ]
    if not report["findings"]:
        lines.append("- **PASS:** Zero retry loops, latency SLA breaches, or numeric hallucinations detected (`100/100`).")
    else:
        for f in report["findings"]:
            lines.append(
                f"- **[{f['rule_id']}] {f['severity']} (-{f['penalty']} pts) — {f['title']}:** "
                f"{f['detail']} *Action:* {f['recommendation']}"
            )
    return "\n".join(lines) + "\n"


def run_self_tests() -> int:
    print("Running 5 isolated self-tests for AI Agent Tool-Call Trace, Latency & Hallucination Auditor...")
    passed = 0

    # Test 1: Fast, grounded, clean trace -> 100/100
    t1 = {
        "trace_id": "trc_clean_01",
        "agent_name": "Order Lookup Agent",
        "latency_sla_ms": 5000,
        "max_tool_retries": 2,
        "grounded_facts": ["$89.50"],
        "final_answer": "Your order total is $89.50 and has shipped.",
        "spans": [
            {"span_id": "s1", "type": "llm", "name": "route", "latency_ms": 900, "status": "ok", "input_tokens": 2000, "output_tokens": 200, "error_msg": "", "tool_output_summary": ""},
            {"span_id": "s2", "type": "tool", "name": "get_order", "latency_ms": 800, "status": "ok", "input_tokens": 0, "output_tokens": 0, "error_msg": "", "tool_output_summary": "total=$89.50"},
            {"span_id": "s3", "type": "llm", "name": "respond", "latency_ms": 900, "status": "ok", "input_tokens": 2500, "output_tokens": 250, "error_msg": "", "tool_output_summary": ""},
        ],
    }
    r1 = audit_trace(t1)
    assert r1["reliability_score"] == 100, f"Expected 100, got {r1['reliability_score']} ({r1['findings']})"
    assert r1["metrics"]["ungrounded_claims"] == []
    passed += 1
    print("  [PASS] Test 1: Fast, grounded agent trace scores 100/100")

    # Test 2: Sample trace triggers all 6 rules (TRACE-001 to TRACE-006)
    r2 = audit_trace(build_sample_trace())
    rules2 = {f["rule_id"] for f in r2["findings"]}
    expected_all = {"TRACE-001", "TRACE-002", "TRACE-003", "TRACE-004", "TRACE-005", "TRACE-006"}
    assert expected_all == rules2, f"Expected {expected_all}, got {rules2}"
    assert r2["reliability_score"] == 20
    passed += 1
    print("  [PASS] Test 2: All 6 agent trace rules (TRACE-001 to TRACE-006) detected accurately")

    # Test 3: Ungrounded numeric hallucination ($142.50) caught while grounded ($49.00, 15%) pass
    assert r2["metrics"]["ungrounded_claims"] == ["$142.50"]
    passed += 1
    print("  [PASS] Test 3: Ungrounded numeric claim ($142.50) isolated from grounded facts ($49.00, 15%)")

    # Test 4: Dominant span share exact math (9500 / 15300 = 62.09%)
    assert r2["metrics"]["slowest_span_share_pct"] == "62.09"
    passed += 1
    print("  [PASS] Test 4: Exact Decimal bottleneck span share (62.09%) verified")

    # Test 5: Isolated TemporaryDirectory Markdown & JSON export
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = pathlib.Path(tmpdir)
        md_p = tmp / "agent_trace_audit.md"
        js_p = tmp / "agent_trace_audit.json"
        md_p.write_text(render_markdown(r2), encoding="utf-8")
        js_p.write_text(json.dumps(r2, indent=2), encoding="utf-8")
        assert md_p.exists() and "Enterprise Billing Copilot" in md_p.read_text(encoding="utf-8")
        assert json.loads(js_p.read_text(encoding="utf-8"))["reliability_score"] == 20
    passed += 1
    print("  [PASS] Test 5: Isolated Markdown & JSON trace audit exports verified")

    print(f"\nALL {passed}/5 SELF-TESTS PASSED.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="AI Agent Tool-Call Trace, Latency & Hallucination Auditor (100% Offline, Exact Decimal Math)"
    )
    parser.add_argument("--input", type=str, help="Path to input agent execution trace JSON file")
    parser.add_argument("--output-md", type=str, help="Optional path to write Markdown report")
    parser.add_argument("--output-json", type=str, help="Optional path to write JSON report")
    parser.add_argument("--init-sample", type=str, help="Write a sample agent trace JSON file")
    parser.add_argument("--self-test", action="store_true", help="Run 5 isolated built-in self-tests")

    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_tests()

    if args.init_sample:
        out_p = pathlib.Path(args.init_sample)
        out_p.write_text(json.dumps(build_sample_trace(), indent=2), encoding="utf-8")
        print(f"Sample agent trace written to {out_p}")
        return 0

    if not args.input:
        parser.print_help()
        return 1

    in_p = pathlib.Path(args.input)
    if not in_p.exists():
        print(f"Error: Input file not found: {in_p}", file=sys.stderr)
        return 1

    data = json.loads(in_p.read_text(encoding="utf-8"))
    report = audit_trace(data)
    md_text = render_markdown(report)

    if args.output_md:
        pathlib.Path(args.output_md).write_text(md_text, encoding="utf-8")
    if args.output_json:
        pathlib.Path(args.output_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not args.output_md and not args.output_json:
        print(md_text)
    else:
        print(
            f"Agent trace audit complete: {report['agent_name']} | Score: {report['reliability_score']}/100 | Latency: {report['metrics']['total_latency_ms']}ms"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
