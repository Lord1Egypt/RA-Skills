#!/usr/bin/env python3
"""
OpenTelemetry Tracing, Logging & PII-Redaction Auditor
Zero-dependency, 100% offline OTel config, cardinality & structured log PII auditor.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import tempfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple


PENALTIES = {
    "CRITICAL": 30,
    "HIGH": 18,
    "MEDIUM": 10,
}

HIGH_CARDINALITY_LABELS = {
    "user_id", "userid", "request_id", "requestid", "trace_id", "session_id",
    "email", "ip", "ip_address", "client_ip", "order_id", "uuid", "timestamp",
}

LOG_LEAK_PATTERNS = [
    ("BEARER_TOKEN", re.compile(r"\bBearer\s+[A-Za-z0-9\-_\.=]{16,}\b", re.IGNORECASE)),
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("CREDIT_CARD", re.compile(r"\b(?:\d{4}[- ]?){3}\d{4}\b")),
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")),
]


@dataclass
class OTelFinding:
    rule_id: str
    severity: str
    target: str
    title: str
    evidence: str
    remediation: str


def _ensure_safe_file(path: pathlib.Path) -> pathlib.Path:
    if path.is_symlink():
        raise ValueError(f"Refusing to access symlinked file: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"File not found: {resolved}")
    return resolved


def audit_observability(cfg: Dict[str, Any], log_lines: Optional[List[str]] = None) -> Dict[str, Any]:
    findings: List[OTelFinding] = []
    lines = [ln.strip() for ln in (log_lines or []) if ln.strip()]

    # OTEL-001: Unredacted PII or secrets inside log lines
    leak_hits: Dict[str, int] = {}
    for ln in lines:
        for label, pat in LOG_LEAK_PATTERNS:
            found = pat.findall(ln)
            if found:
                leak_hits[label] = leak_hits.get(label, 0) + len(found)
    if leak_hits:
        ev = ", ".join(f"{k}={v}" for k, v in sorted(leak_hits.items()))
        findings.append(
            OTelFinding(
                rule_id="OTEL-001",
                severity="CRITICAL",
                target="application_logs",
                title="Unredacted PII or auth tokens detected in application logs",
                evidence=ev,
                remediation="Add an OTel Collector transform/redaction processor or logger scrubber before emitting logs.",
            )
        )

    # OTEL-002: High-cardinality metric labels
    metric_labels = [str(lb).lower() for lb in (cfg.get("metric_labels", []) or [])]
    bad_labels = sorted({lb for lb in metric_labels if lb in HIGH_CARDINALITY_LABELS})
    if bad_labels:
        findings.append(
            OTelFinding(
                rule_id="OTEL-002",
                severity="CRITICAL",
                target="metric_labels",
                title="High-cardinality label(s) attached to metrics risk cardinality explosion",
                evidence=", ".join(bad_labels),
                remediation="Move unbounded IDs (user_id, request_id, email) out of metric labels into trace span attributes or logs.",
            )
        )

    # OTEL-003: W3C traceparent propagation
    if not bool(cfg.get("w3c_traceparent_enabled", False)):
        findings.append(
            OTelFinding(
                rule_id="OTEL-003",
                severity="HIGH",
                target="otel_config",
                title="W3C traceparent context propagation is disabled",
                evidence="w3c_traceparent_enabled=False",
                remediation="Enable W3C TraceContext propagator across HTTP/gRPC/queue boundaries for end-to-end traces.",
            )
        )

    # OTEL-004: Structured JSON logs + trace_id / span_id correlation
    if str(cfg.get("log_format", "")).lower() != "json":
        findings.append(
            OTelFinding(
                rule_id="OTEL-004",
                severity="HIGH",
                target="otel_config",
                title="Unstructured plain-text log_format configured",
                evidence=f"log_format='{cfg.get('log_format', '')}'",
                remediation="Switch application logging to structured JSON with trace_id, span_id, level, and timestamp.",
            )
        )
    elif lines:
        missing_corr = 0
        non_json = 0
        for ln in lines:
            try:
                obj = json.loads(ln)
                if not isinstance(obj, dict) or not obj.get("trace_id") or not obj.get("span_id"):
                    missing_corr += 1
            except json.JSONDecodeError:
                non_json += 1
        if non_json > 0 or missing_corr > 0:
            findings.append(
                OTelFinding(
                    rule_id="OTEL-004",
                    severity="HIGH",
                    target="application_logs",
                    title="Log lines missing JSON structure or trace_id/span_id correlation",
                    evidence=f"non_json={non_json}, missing_trace_span={missing_corr}",
                    remediation="Inject active OTel trace_id and span_id into every structured JSON log record.",
                )
            )

    # OTEL-005: Trace sampling ceiling
    sample_rate = float(cfg.get("trace_sample_rate", 1.0))
    tail_sampling = bool(cfg.get("tail_sampling_errors_enabled", False))
    if sample_rate > 0.25 and not tail_sampling:
        findings.append(
            OTelFinding(
                rule_id="OTEL-005",
                severity="MEDIUM",
                target="otel_config",
                title=f"High trace sampling rate ({sample_rate}) without tail-based error sampling",
                evidence=f"trace_sample_rate={sample_rate}, tail_sampling_errors_enabled={tail_sampling}",
                remediation="Cap head sampling <= 0.10-0.25 in production and enable tail sampling for 100% of error/slow traces.",
            )
        )

    # OTEL-006: Log retention & batch export processor
    ret_days = int(cfg.get("log_retention_days", 0))
    batch_proc = bool(cfg.get("batch_span_processor_enabled", False))
    if ret_days <= 0 or ret_days > 365 or not batch_proc:
        findings.append(
            OTelFinding(
                rule_id="OTEL-006",
                severity="MEDIUM",
                target="otel_config",
                title="Missing bounded log retention or OTel BatchSpanProcessor",
                evidence=f"log_retention_days={ret_days}, batch_span_processor_enabled={batch_proc}",
                remediation="Configure bounded log_retention_days (30-90d) and use BatchSpanProcessor (never SimpleSpanProcessor in prod).",
            )
        )

    score = 100
    crit_count = 0
    for f in findings:
        score -= PENALTIES.get(f.severity, 10)
        if f.severity == "CRITICAL":
            crit_count += 1
    score = max(0, min(100, score))

    if score >= 85 and crit_count == 0:
        verdict = "OBSERVABILITY_READY"
    elif score >= 60 and crit_count == 0:
        verdict = "TUNING_NEEDED"
    else:
        verdict = "PRIVACY_OR_COST_RISK"

    return {
        "service_name": cfg.get("service_name", "unnamed-service"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "log_lines_scanned": len(lines),
            "observability_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "findings": [asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        f"# OpenTelemetry Tracing, Logging & PII Audit: `{report['service_name']}`",
        "",
        f"- **Observability Score:** **{s['observability_score']} / 100** (`{s['verdict']}`)",
        f"- **Log Lines Scanned:** {s['log_lines_scanned']} | **Total Findings:** {s['total_findings']} (`{s['critical_findings']}` Critical)",
        "",
        "## Findings",
        "",
        "| Rule | Severity | Target | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | — | Clean OTel tracing, cardinality & zero log PII | 0 leaks | Production-ready observability configuration. |")
    else:
        for f in report["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | `{f['target']}` | {f['title']} | `{f['evidence']}` | {f['remediation']} |")
    return "\n".join(lines) + "\n"


def scaffold_demo(out_dir: pathlib.Path) -> Tuple[pathlib.Path, pathlib.Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    cfg = {
        "service_name": "payments-api",
        "w3c_traceparent_enabled": True,
        "log_format": "json",
        "metric_labels": ["service", "http_method", "http_status_class", "region"],
        "trace_sample_rate": 0.1,
        "tail_sampling_errors_enabled": True,
        "log_retention_days": 30,
        "batch_span_processor_enabled": True,
    }
    logs = [
        json.dumps({"ts": "2026-12-27T10:00:01Z", "level": "INFO", "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736", "span_id": "00f067aa0ba902b7", "msg": "Payment authorized", "status": 200}),
        json.dumps({"ts": "2026-12-27T10:00:02Z", "level": "INFO", "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736", "span_id": "00f067aa0ba902b8", "msg": "Receipt queued", "status": 202}),
    ]
    c_p = out_dir / "otel_config.json"
    l_p = out_dir / "sample_logs.jsonl"
    c_p.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    l_p.write_text("\n".join(logs) + "\n", encoding="utf-8")
    return c_p, l_p


def run_self_test() -> int:
    print("[-] Running OpenTelemetry Tracing, Logging & PII-Redaction Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Hardened OTel Config + Clean Correlated JSON Logs -> OBSERVABILITY_READY (100/100)
        c_p, l_p = scaffold_demo(tmp_dir / "clean")
        ok_rep = audit_observability(json.loads(c_p.read_text(encoding="utf-8")), l_p.read_text(encoding="utf-8").splitlines())
        assert ok_rep["summary"]["verdict"] == "OBSERVABILITY_READY" and ok_rep["summary"]["observability_score"] == 100
        print("  [1] Clean Correlated OTel Suite : PASS (Score: 100, Verdict: OBSERVABILITY_READY)")

        # Test 2: Leaky Logs + High-Cardinality Labels + Bad OTel Config -> PRIVACY_OR_COST_RISK
        bad_cfg = {
            "service_name": "noisy-api",
            "w3c_traceparent_enabled": False,
            "log_format": "json",
            "metric_labels": ["user_id", "request_id", "email"],
            "trace_sample_rate": 1.0,
            "tail_sampling_errors_enabled": False,
            "log_retention_days": 0,
            "batch_span_processor_enabled": False,
        }
        bad_logs = [
            json.dumps({"level": "INFO", "msg": "Login for alice@acme.example with Bearer abcdef1234567890xyz and SSN 123-45-6789"}),
        ]
        bad_rep = audit_observability(bad_cfg, bad_logs)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "PRIVACY_OR_COST_RISK"
        assert {"OTEL-001", "OTEL-002", "OTEL-003", "OTEL-004", "OTEL-005", "OTEL-006"}.issubset(rules)
        print(f"  [2] PII & Cardinality Risk Gate : PASS (Score: {bad_rep['summary']['observability_score']}, Rules: {sorted(rules)})")

        # Test 3: Plain-Text Log Format Detection
        txt_rep = audit_observability({"log_format": "text", "w3c_traceparent_enabled": True, "trace_sample_rate": 0.1, "log_retention_days": 30, "batch_span_processor_enabled": True})
        assert any(f["rule_id"] == "OTEL-004" for f in txt_rep["findings"])
        print("  [3] Plain-Text Log Detection    : PASS (OTEL-004 triggered cleanly)")

        # Test 4: Markdown Audit Report Rendering
        md = render_markdown(bad_rep)
        assert "OTEL-001" in md and "PRIVACY_OR_COST_RISK" in md
        print(f"  [4] Markdown Audit Report       : PASS ({len(md.splitlines())} lines)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(c_p).name == "otel_config.json"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="otel-pii-auditor",
        description="Zero-dependency offline OpenTelemetry Tracing, Logging & PII-Redaction Auditor.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-demo", help="Scaffold starter otel_config.json and sample_logs.jsonl")
    p_init.add_argument("--out", required=True, help="Output directory")

    p_aud = sub.add_parser("audit", help="Audit OTel config and optional JSONL application logs")
    p_aud.add_argument("--config", required=True, help="Path to otel_config.json")
    p_aud.add_argument("--logs", help="Optional path to sample_logs.jsonl")
    p_aud.add_argument("--out", help="Optional JSON report output path")
    p_aud.add_argument("--md", help="Optional Markdown report output path")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-demo":
        c_p, l_p = scaffold_demo(pathlib.Path(args.out).resolve())
        print(f"[+] Created OTel demo files: {c_p}, {l_p}")
        return 0

    if args.command == "audit":
        cfg = json.loads(_ensure_safe_file(pathlib.Path(args.config)).read_text(encoding="utf-8"))
        lines = _ensure_safe_file(pathlib.Path(args.logs)).read_text(encoding="utf-8").splitlines() if args.logs else []
        rep = audit_observability(cfg, lines)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "PRIVACY_OR_COST_RISK" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
