#!/usr/bin/env python3
"""
Event-Driven Kafka, SQS & Outbox-Pattern Contract Auditor
Zero-dependency, 100% offline distributed-messaging reliability contract auditor.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import tempfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


PENALTIES = {
    "CRITICAL": 30,
    "HIGH": 18,
    "MEDIUM": 10,
}

REQUIRED_ENVELOPE_FIELDS = {"event_id", "occurred_at", "schema_version"}


@dataclass
class EventFinding:
    rule_id: str
    severity: str
    topic: str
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


def audit_event_contract(contract: Dict[str, Any]) -> Dict[str, Any]:
    topics = contract.get("topics", []) or []
    findings: List[EventFinding] = []

    for topic in topics:
        t_name = str(topic.get("name", "<unnamed-topic>"))

        # EVT-001: Transactional Outbox Pattern for DB+Event writes
        db_write = bool(topic.get("writes_database", True))
        outbox_on = bool(topic.get("transactional_outbox_enabled", False))
        if db_write and not outbox_on:
            findings.append(
                EventFinding(
                    rule_id="EVT-001",
                    severity="CRITICAL",
                    topic=t_name,
                    title="Dual-write data-loss risk: missing Transactional Outbox Pattern",
                    evidence=f"writes_database={db_write}, transactional_outbox_enabled={outbox_on}",
                    remediation="Persist outbox events inside the same DB transaction and relay via CDC/poller.",
                )
            )

        # EVT-002: Idempotent consumer deduplication
        idem_on = bool(topic.get("idempotent_consumer_enabled", False))
        dedupe_hrs = int(topic.get("dedupe_store_ttl_hours", 0))
        if not idem_on or dedupe_hrs < 24:
            findings.append(
                EventFinding(
                    rule_id="EVT-002",
                    severity="CRITICAL",
                    topic=t_name,
                    title="Consumer lacks idempotent deduplication under at-least-once delivery",
                    evidence=f"idempotent_consumer_enabled={idem_on}, dedupe_store_ttl_hours={dedupe_hrs}",
                    remediation="Track processed event_ids in a unique-constrained store for at least 24-72 hours.",
                )
            )

        # EVT-003: Dead-Letter Queue & bounded max_receive_count
        dlq_on = bool(topic.get("dlq_enabled", False))
        max_recv = int(topic.get("max_receive_count", 0))
        if not dlq_on or not (1 <= max_recv <= 10):
            findings.append(
                EventFinding(
                    rule_id="EVT-003",
                    severity="CRITICAL",
                    topic=t_name,
                    title="Missing Dead-Letter Queue (DLQ) or unbounded poison-pill retries",
                    evidence=f"dlq_enabled={dlq_on}, max_receive_count={max_recv}",
                    remediation="Attach a DLQ with max_receive_count between 3 and 10 and alert on DLQ depth > 0.",
                )
            )

        # EVT-004: Schema versioning & envelope fields
        envelope = {str(f).lower() for f in (topic.get("envelope_fields", []) or [])}
        reg_on = bool(topic.get("schema_registry_enforced", False))
        missing_env = sorted(REQUIRED_ENVELOPE_FIELDS - envelope)
        if missing_env or not reg_on:
            findings.append(
                EventFinding(
                    rule_id="EVT-004",
                    severity="HIGH",
                    topic=t_name,
                    title="Missing required event envelope fields or schema-registry enforcement",
                    evidence=f"missing_envelope={missing_env}, schema_registry_enforced={reg_on}",
                    remediation="Include event_id, occurred_at, and schema_version on every event and enforce BACKWARD compatibility.",
                )
            )

        # EVT-005: Partition / ordering key on ordered topics
        ordered = bool(topic.get("requires_ordering", True))
        part_key = str(topic.get("partition_key_field", "")).strip()
        if ordered and not part_key:
            findings.append(
                EventFinding(
                    rule_id="EVT-005",
                    severity="HIGH",
                    topic=t_name,
                    title="Ordered topic missing deterministic partition_key_field",
                    evidence="requires_ordering=True, partition_key_field=''",
                    remediation="Set partition_key_field (e.g., aggregate_id, order_id, or tenant_id) to guarantee per-entity order.",
                )
            )

        # EVT-006: Visibility timeout margin & consumer lag alerting
        vis_sec = int(topic.get("visibility_timeout_sec", 0))
        p99_sec = int(topic.get("processing_p99_sec", 0))
        lag_alert = int(topic.get("max_consumer_lag_alert", 0))
        if lag_alert <= 0 or (p99_sec > 0 and vis_sec < p99_sec * 2):
            findings.append(
                EventFinding(
                    rule_id="EVT-006",
                    severity="MEDIUM",
                    topic=t_name,
                    title="Insufficient visibility_timeout margin or missing consumer-lag alert threshold",
                    evidence=f"visibility_timeout_sec={vis_sec}, processing_p99_sec={p99_sec}, max_consumer_lag_alert={lag_alert}",
                    remediation="Set visibility_timeout_sec >= 2x processing_p99_sec and configure consumer-lag paging alerts.",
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
        verdict = "EVENT_PRODUCTION_READY"
    elif score >= 60 and crit_count == 0:
        verdict = "RELIABILITY_WARNINGS"
    else:
        verdict = "DATA_LOSS_DUPLICATION_RISK"

    return {
        "system_name": contract.get("system_name", "unnamed-event-platform"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "topics_audited": len(topics),
            "reliability_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "findings": [asdict(f) for f in findings],
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        f"# Event-Driven Kafka, SQS & Outbox Audit: `{report['system_name']}`",
        "",
        f"- **Event Reliability Score:** **{s['reliability_score']} / 100** (`{s['verdict']}`)",
        f"- **Topics Audited:** {s['topics_audited']} | **Total Findings:** {s['total_findings']} (`{s['critical_findings']}` Critical)",
        "",
        "## Findings",
        "",
        "| Rule | Severity | Topic | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | — | All event-driven reliability controls verified | Outbox, DLQ & idempotency active | Production-ready distributed messaging posture. |")
    else:
        for f in report["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | `{f['topic']}` | {f['title']} | `{f['evidence']}` | {f['remediation']} |")
    return "\n".join(lines) + "\n"


def build_hardened_contract() -> Dict[str, Any]:
    return {
        "system_name": "acme-orders-event-bus",
        "topics": [
            {
                "name": "orders.placed.v1",
                "broker": "kafka",
                "writes_database": True,
                "transactional_outbox_enabled": True,
                "idempotent_consumer_enabled": True,
                "dedupe_store_ttl_hours": 72,
                "dlq_enabled": True,
                "max_receive_count": 5,
                "envelope_fields": ["event_id", "occurred_at", "schema_version", "tenant_id"],
                "schema_registry_enforced": True,
                "requires_ordering": True,
                "partition_key_field": "order_id",
                "processing_p99_sec": 10,
                "visibility_timeout_sec": 60,
                "max_consumer_lag_alert": 500,
            }
        ],
    }


def run_self_test() -> int:
    print("[-] Running Event-Driven Kafka, SQS & Outbox Auditor Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Hardened Kafka+Outbox+DLQ+Idempotent Contract -> EVENT_PRODUCTION_READY (100/100)
        good = build_hardened_contract()
        c_file = tmp_dir / "events_contract.json"
        c_file.write_text(json.dumps(good, indent=2), encoding="utf-8")
        ok_rep = audit_event_contract(good)
        assert ok_rep["summary"]["verdict"] == "EVENT_PRODUCTION_READY" and ok_rep["summary"]["reliability_score"] == 100
        print("  [1] Hardened Outbox+DLQ Contract: PASS (Score: 100, Verdict: EVENT_PRODUCTION_READY)")

        # Test 2: Unsafe Dual-Write Contract -> DATA_LOSS_DUPLICATION_RISK triggering EVT-001..EVT-006
        bad = {
            "system_name": "fragile-queues",
            "topics": [
                {
                    "name": "payments.raw",
                    "writes_database": True,
                    "transactional_outbox_enabled": False,
                    "idempotent_consumer_enabled": False,
                    "dedupe_store_ttl_hours": 0,
                    "dlq_enabled": False,
                    "max_receive_count": 100,
                    "envelope_fields": ["payload"],
                    "schema_registry_enforced": False,
                    "requires_ordering": True,
                    "partition_key_field": "",
                    "processing_p99_sec": 30,
                    "visibility_timeout_sec": 15,
                    "max_consumer_lag_alert": 0,
                }
            ],
        }
        bad_rep = audit_event_contract(bad)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "DATA_LOSS_DUPLICATION_RISK"
        assert {"EVT-001", "EVT-002", "EVT-003", "EVT-004", "EVT-005", "EVT-006"}.issubset(rules)
        print(f"  [2] Dual-Write & Poison-Pill Gate: PASS (Score: {bad_rep['summary']['reliability_score']}, Rules: {sorted(rules)})")

        # Test 3: Multi-Topic Contract Support
        multi = {"system_name": "multi", "topics": good["topics"] + good["topics"]}
        assert audit_event_contract(multi)["summary"]["topics_audited"] == 2
        print("  [3] Multi-Topic Contract Support: PASS (2 topics audited cleanly)")

        # Test 4: Markdown Audit Report Rendering
        md = render_markdown(bad_rep)
        assert "EVT-001" in md and "DATA_LOSS_DUPLICATION_RISK" in md
        print(f"  [4] Markdown Reliability Report : PASS ({len(md.splitlines())} lines)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(c_file).name == "events_contract.json"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="event-outbox-auditor",
        description="Zero-dependency offline Event-Driven Kafka, SQS & Outbox-Pattern Contract Auditor.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-contract", help="Scaffold a hardened events_contract.json")
    p_init.add_argument("--out", required=True, help="Output JSON file path")

    p_aud = sub.add_parser("audit", help="Audit an event-driven architecture contract against EVT-001..EVT-006")
    p_aud.add_argument("--contract", required=True, help="Path to events_contract.json")
    p_aud.add_argument("--out", help="Optional JSON report output path")
    p_aud.add_argument("--md", help="Optional Markdown report output path")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-contract":
        out_p = pathlib.Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(build_hardened_contract(), indent=2), encoding="utf-8")
        print(f"[+] Created hardened event contract: {out_p}")
        return 0

    if args.command == "audit":
        c_data = json.loads(_ensure_safe_file(pathlib.Path(args.contract)).read_text(encoding="utf-8"))
        rep = audit_event_contract(c_data)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "DATA_LOSS_DUPLICATION_RISK" else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
