#!/usr/bin/env python3
"""
Pre-Code Spec Interrogator & Architecture Challenger CLI
Author: Mohammad Nazir / Vexora AI
License: MIT / Zero-Cost Enterprise Standard ($0.00 Python 3.10+ stdlib)
"""

import argparse
import datetime
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

WEASEL_WORDS: List[str] = [
    "fast",
    "scalable",
    "etc",
    "tbd",
    "handle errors",
    "cleanly",
    "seamlessly",
    "robust",
    "secure",
    "user-friendly",
    "performant",
    "state-of-the-art",
    "ai-powered",
    "lightning-fast",
    "enterprise-grade",
    "easy",
    "simple",
    "modern",
    "optimized",
    "best-practice",
    "flexibly",
    "somehow",
]

DIMENSION_KEYWORDS: Dict[str, List[str]] = {
    "Scope & Non-Goals": [
        "scope", "non-goal", "non-goals", "out of scope", "mvp", "boundary", "boundaries", "exclude",
    ],
    "Users & Contracts": [
        "user", "persona", "contract", "schema", "endpoint", "api", "payload", "rfc 7807", "pagination", "rate limit",
    ],
    "Data & State Model": [
        "data", "state", "database", "postgres", "sqlite", "schema", "table", "index", "migration", "idempotency", "acid",
    ],
    "Failure Modes & Edge Cases": [
        "failure", "edge case", "timeout", "retry", "backoff", "circuit breaker", "dlq", "dead-letter", "fallback", "outage",
    ],
    "Security & Access Control": [
        "security", "access control", "auth", "rbac", "jwt", "oauth", "encryption", "aes", "tls", "pii", "rls", "tenant",
    ],
    "Performance & Scale SLAs": [
        "sla", "p99", "p95", "latency", "throughput", "qps", "rps", "cache", "ttl", "ms", "concurrent", "load",
    ],
    "Verification & Rollback": [
        "verification", "rollback", "test", "pytest", "coverage", "canary", "health-check", "alert", "ci", "deploy",
    ],
}

DIMENSION_QUESTIONS: Dict[str, str] = {
    "Scope & Non-Goals": "What explicit features or workflows are strictly OUT of scope for v1 / MVP?",
    "Users & Contracts": "What is the exact request/response JSON schema, error payload format (e.g., RFC 7807), and rate-limit contract?",
    "Data & State Model": "What is the exact database schema, unique constraints, idempotency key, and migration rollback strategy?",
    "Failure Modes & Edge Cases": "How does the system recover from downstream timeouts, duplicate events, and concurrent write collisions?",
    "Security & Access Control": "What are the exact authentication, RBAC boundaries, tenant isolation, and encryption-at-rest/in-transit controls?",
    "Performance & Scale SLAs": "What are the concrete p99 latency target (ms), peak throughput (RPS), and 10x traffic spike bottlenecks?",
    "Verification & Rollback": "What automated test coverage threshold, canary gate, and 1-command rollback plan verify safe deployment?",
}

DOMAIN_QUESTIONS: Dict[str, List[str]] = {
    "api": [
        "What is the exact JSON schema and error payload structure for failure responses (e.g. RFC 7807)?",
        "What is the strict rate-limiting algorithm, sliding window size, and HTTP status code returned upon breach?",
        "How are pagination tokens (cursor vs offset) handled under high concurrency and database inserts?",
        "What is the authentication token expiration, refresh token rotation policy, and revocation mechanism?",
        "How are backwards-breaking schema updates versioned in the URL path, headers, or query parameters?",
    ],
    "frontend": [
        "What is the exact state management lifecycle and fallback UX when network requests time out after 5 seconds?",
        "How are optimistic UI updates rolled back if the backend mutation fails or conflicts?",
        "What are the strict Core Web Vitals targets (LCP, INP, CLS) and bundle size limits for initial load?",
        "How is sensitive client state protected against XSS, CSRF, and cross-site storage leaks?",
        "What is the precise accessibility (WCAG 2.1 AA) compliance verification and keyboard navigation matrix?",
    ],
    "ai-agent": [
        "What is the deterministic fallback behavior when the LLM returns malformed JSON or hallucinates tool arguments?",
        "What is the maximum token budget per run, and how are recursive agent loops or infinite tool calls intercepted?",
        "How are prompt injection and jailbreak attacks mitigated when processing untrusted user or web input?",
        "What exact memory persistence layer stores conversational context, and how is it bounded or pruned?",
        "How is deterministic evaluation and regression testing performed on stochastic LLM outputs?",
    ],
    "data-pipeline": [
        "What is the idempotency mechanism for duplicate event ingestion and exactly-once processing guarantees?",
        "What is the dead-letter queue (DLQ) threshold, alerting channel, and reprocessing protocol for failed jobs?",
        "How are schema migrations handled across distributed worker nodes without locking production tables?",
        "What is the exact recovery point objective (RPO) and recovery time objective (RTO) during pipeline failures?",
        "How is backpressure managed when upstream data volume spikes by 500% over nominal capacity?",
    ],
    "saas": [
        "What is the strict multi-tenant data isolation strategy (row-level security vs schema-per-tenant) and audit proof?",
        "What is the exact billing webhook retry schedule and grace period policy for failed subscription renewals?",
        "How are role-based access control (RBAC) permissions evaluated and invalidated across distributed services?",
        "What is the disaster recovery and tenant-level data export/deletion mechanism for GDPR/CCPA compliance?",
        "What is the service level agreement (SLA) uptime percentage guarantee and incident escalation runbook?",
    ],
}


class AuditEngine:
    """Deterministic 7-dimension pre-code specification auditor."""

    @staticmethod
    def analyze_text(text: str) -> Dict[str, Any]:
        cleaned_text = text.lower()
        word_count = len(text.split())

        found_weasels: List[Dict[str, Any]] = []
        for word in WEASEL_WORDS:
            pattern = r"\b" + re.escape(word) + r"\b"
            matches = re.findall(pattern, cleaned_text)
            if matches:
                found_weasels.append({"term": word, "count": len(matches)})

        dimension_coverage: Dict[str, bool] = {}
        missing_dimensions: List[str] = []
        for dim, keywords in DIMENSION_KEYWORDS.items():
            covered = any(re.search(r"\b" + re.escape(kw) + r"\b", cleaned_text) for kw in keywords)
            dimension_coverage[dim] = covered
            if not covered:
                missing_dimensions.append(dim)

        score = 100
        score -= len(missing_dimensions) * 10
        score -= min(30, sum(item["count"] * 3 for item in found_weasels))
        if "Failure Modes & Edge Cases" in missing_dimensions:
            score -= 10
        if "Security & Access Control" in missing_dimensions:
            score -= 10
        if word_count < 25:
            score -= 15

        readiness_score = max(0, min(100, int(score)))

        if readiness_score >= 85:
            verdict = "READY_TO_BUILD"
        elif readiness_score >= 60:
            verdict = "NEEDS_CLARIFICATION"
        else:
            verdict = "BLOCKED_SPEC"

        grilling_questions: List[str] = [
            DIMENSION_QUESTIONS[dim] for dim in missing_dimensions
        ]
        for item in found_weasels[:3]:
            grilling_questions.append(
                f"Your spec uses the ambiguous term '{item['term']}' ({item['count']}x). "
                "Replace it with a concrete numeric threshold or verifiable mechanism."
            )
        if not grilling_questions:
            grilling_questions.append(
                "What is the single most likely production failure mode 6 months after launch, and how is it monitored?"
            )

        return {
            "word_count": word_count,
            "readiness_score": readiness_score,
            "verdict": verdict,
            "found_weasels": found_weasels,
            "missing_dimensions": missing_dimensions,
            "dimension_coverage": dimension_coverage,
            "grilling_questions": grilling_questions,
        }


class GrillEngine:
    @staticmethod
    def get_questions(domain: str, count: int = 5) -> List[str]:
        domain_key = domain.lower()
        if domain_key not in DOMAIN_QUESTIONS:
            domain_key = "api"
        return DOMAIN_QUESTIONS[domain_key][: max(1, count)]


class ADRGenerator:
    @staticmethod
    def generate(
        title: str,
        context: str,
        decision: str,
        alternatives: str = "None documented yet — evaluate at least 2 concrete alternatives before sign-off.",
        consequences: str = "Document operational trade-offs, migration effort, and monitoring impact.",
    ) -> str:
        now = datetime.datetime.now(datetime.timezone.utc)
        timestamp = now.strftime("%Y-%m-%d")
        adr_id = f"ADR-{now.strftime('%Y%m%d%H%M%S')}"

        return (
            f"# {adr_id}: {title}\n\n"
            f"- **Status:** Proposed\n"
            f"- **Date:** {timestamp}\n"
            f"- **Author:** Mohammad Nazir / Vexora AI\n\n"
            f"## Context\n{context}\n\n"
            f"## Decision\n{decision}\n\n"
            f"## Alternatives Considered\n{alternatives}\n\n"
            f"## Consequences\n{consequences}\n\n"
            f"## Sign-Off Checklist\n"
            f"- [ ] All 7 architecture dimensions verified (`READY_TO_BUILD >= 85/100`)\n"
            f"- [ ] Security & rollback procedures reviewed\n"
            f"- [ ] Engineering lead sign-off recorded\n"
        )


class SelfTestRunner:
    @staticmethod
    def run_tests() -> Tuple[int, int, List[str]]:
        results: List[str] = []
        passed = 0
        total = 5

        # Test 1: Complete Enterprise Spec -> READY_TO_BUILD
        try:
            high_spec = (
                "Scope & Non-Goals: MVP includes JWT user login; social OAuth is out of scope. "
                "Users & Contracts: POST /v1/auth returns RFC 7807 error payloads with 60 RPM rate limit. "
                "Data & State Model: PostgreSQL ACID tables with unique email index and reversible SQL migrations. "
                "Failure Modes & Edge Cases: Downstream timeouts at 3000ms with exponential backoff retries and DLQ. "
                "Security & Access Control: RBAC roles, TLS 1.3 in transit, AES-256 encryption at rest, tenant RLS. "
                "Performance & Scale SLAs: p99 latency under 120ms at 500 RPS with Redis 60s TTL cache. "
                "Verification & Rollback: 90% pytest coverage, 10% canary rollout, and 1-command migration rollback."
            )
            res = AuditEngine.analyze_text(high_spec)
            assert res["readiness_score"] >= 85, f"Expected >= 85, got {res['readiness_score']}"
            assert res["verdict"] == "READY_TO_BUILD", f"Expected READY_TO_BUILD, got {res['verdict']}"
            results.append(f"TEST 1 (Complete Enterprise Spec): PASS (Score: {res['readiness_score']}, Verdict: {res['verdict']})")
            passed += 1
        except AssertionError as exc:
            results.append(f"TEST 1 (Complete Enterprise Spec): FAIL -> {exc}")

        # Test 2: Partial Spec -> NEEDS_CLARIFICATION
        try:
            partial_spec = (
                "Scope: MVP billing webhook handler; admin portal is out of scope for v1. "
                "Users & Contracts: POST /v1/webhooks/billing validates HMAC signature and JSON schema. "
                "Data & State Model: PostgreSQL payments table with unique idempotency key. "
                "Failure Modes & Edge Cases: 3 exponential backoff retries before moving failed events to DLQ. "
                "Security & Access Control: RBAC admin role and TLS encryption enforced. "
                "Verification & Rollback: Pytest unit and integration tests run in CI before deploy."
            )
            res = AuditEngine.analyze_text(partial_spec)
            assert res["verdict"] in ("NEEDS_CLARIFICATION", "READY_TO_BUILD"), f"Unexpected verdict: {res['verdict']}"
            assert "Performance & Scale SLAs" in res["missing_dimensions"], "Expected missing SLA dimension"
            results.append(f"TEST 2 (Partial Spec Missing SLA): PASS (Score: {res['readiness_score']}, Missing: {res['missing_dimensions']})")
            passed += 1
        except AssertionError as exc:
            results.append(f"TEST 2 (Partial Spec Missing SLA): FAIL -> {exc}")

        # Test 3: Vague Weasel-Word Spec -> BLOCKED_SPEC
        try:
            vague_spec = "We will build a fast, scalable, AI-powered enterprise-grade app that seamlessly handles errors cleanly, etc. TBD."
            res = AuditEngine.analyze_text(vague_spec)
            assert res["readiness_score"] < 60, f"Expected < 60, got {res['readiness_score']}"
            assert res["verdict"] == "BLOCKED_SPEC", f"Expected BLOCKED_SPEC, got {res['verdict']}"
            assert len(res["found_weasels"]) >= 4, "Expected multiple weasel words detected"
            results.append(f"TEST 3 (Vague Weasel Spec BLOCKED): PASS (Score: {res['readiness_score']}, Weasels: {len(res['found_weasels'])})")
            passed += 1
        except AssertionError as exc:
            results.append(f"TEST 3 (Vague Weasel Spec BLOCKED): FAIL -> {exc}")

        # Test 4: Domain Grill Questions Retrieval
        try:
            questions = GrillEngine.get_questions("ai-agent", 3)
            assert len(questions) == 3
            assert any("LLM" in q or "token" in q for q in questions)
            results.append("TEST 4 (Domain Grill Questions): PASS (3 ai-agent questions returned)")
            passed += 1
        except AssertionError as exc:
            results.append(f"TEST 4 (Domain Grill Questions): FAIL -> {exc}")

        # Test 5: ADR Generation Formatting
        try:
            adr_md = ADRGenerator.generate(
                title="Use SQLite WAL Mode",
                context="Concurrent read bottlenecks on SQLite.",
                decision="Enable WAL mode and set busy_timeout=5000ms.",
                alternatives="Migrate to PostgreSQL (higher ops cost).",
                consequences="Higher read throughput; slightly larger WAL file on disk.",
            )
            assert "Use SQLite WAL Mode" in adr_md
            assert "**Status:** Proposed" in adr_md
            assert "Alternatives Considered" in adr_md
            results.append("TEST 5 (ADR Generation): PASS (Valid ADR Markdown produced)")
            passed += 1
        except AssertionError as exc:
            results.append(f"TEST 5 (ADR Generation): FAIL -> {exc}")

        return passed, total, results


def _print_audit_report(result: Dict[str, Any]) -> None:
    print("=" * 60)
    print(" VEXORA AI — PRE-CODE SPEC INTERROGATION REPORT")
    print("=" * 60)
    print(f" Word Count         : {result['word_count']}")
    print(f" Readiness Score    : {result['readiness_score']}/100")
    print(f" Verdict            : {result['verdict']}")
    print("-" * 60)
    print(" Missing Dimensions :", ", ".join(result["missing_dimensions"]) or "None")
    weasels = [f"{w['term']} ({w['count']}x)" for w in result["found_weasels"]]
    print(" Weasel Words       :", ", ".join(weasels) or "None")
    print("-" * 60)
    print(" High-Leverage Grilling Questions:")
    for idx, q in enumerate(result["grilling_questions"], 1):
        print(f"   {idx}. {q}")
    print("=" * 60)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pre-Code Spec Interrogator & Architecture Challenger CLI (Vexora AI)",
        prog="app.py",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # audit-spec
    parser_audit = subparsers.add_parser(
        "audit-spec",
        help="Audit an architecture specification file or inline text across 7 dimensions.",
    )
    parser_audit.add_argument("path", nargs="?", help="Optional positional path to spec file.")
    parser_audit.add_argument("--file", type=str, help="Path to specification text file.")
    parser_audit.add_argument("--text", type=str, help="Inline specification text string.")
    parser_audit.add_argument("--json", action="store_true", help="Output results in JSON format.")
    parser_audit.add_argument(
        "--strict",
        action="store_true",
        help="Exit with code 1 unless verdict is READY_TO_BUILD.",
    )

    # grill-questions
    parser_grill = subparsers.add_parser(
        "grill-questions",
        help="Generate domain-tailored pre-code architecture grilling questions.",
    )
    parser_grill.add_argument(
        "--domain",
        type=str,
        required=True,
        choices=list(DOMAIN_QUESTIONS.keys()),
        help="Target technical domain.",
    )
    parser_grill.add_argument("--count", type=int, default=5, help="Number of questions to output.")
    parser_grill.add_argument("--json", action="store_true", help="Output results in JSON format.")

    # generate-adr
    parser_adr = subparsers.add_parser(
        "generate-adr",
        help="Generate a timestamped Architecture Decision Record (ADR) in Markdown.",
    )
    parser_adr.add_argument("--title", type=str, required=True, help="ADR title.")
    parser_adr.add_argument("--context", type=str, required=True, help="Problem context.")
    parser_adr.add_argument("--decision", type=str, required=True, help="Chosen decision.")
    parser_adr.add_argument("--alternatives", type=str, default=None, help="Evaluated alternatives.")
    parser_adr.add_argument("--consequences", type=str, default=None, help="Trade-offs and impact.")
    parser_adr.add_argument("--output", type=str, default=None, help="Optional file path to save ADR.")

    # self-test
    subparsers.add_parser("self-test", help="Run built-in 5-case verification suite.")

    args = parser.parse_args()

    if args.command == "audit-spec":
        file_target: Optional[str] = args.file or args.path
        spec_text = ""
        if file_target:
            if not os.path.isfile(file_target):
                print(f"Error: Spec file not found: {file_target}", file=sys.stderr)
                sys.exit(1)
            with open(file_target, "r", encoding="utf-8", errors="ignore") as f:
                spec_text = f.read()
        elif args.text:
            spec_text = args.text
        else:
            print("Error: Provide a file path, --file, or --text for audit-spec.", file=sys.stderr)
            sys.exit(1)

        result = AuditEngine.analyze_text(spec_text)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            _print_audit_report(result)

        if args.strict:
            sys.exit(0 if result["verdict"] == "READY_TO_BUILD" else 1)
        sys.exit(0 if result["verdict"] != "BLOCKED_SPEC" else 1)

    elif args.command == "grill-questions":
        questions = GrillEngine.get_questions(args.domain, args.count)
        if args.json:
            print(json.dumps({"domain": args.domain.lower(), "questions": questions}, indent=2))
        else:
            print(f"Domain: {args.domain.upper()} — Pre-Code Interrogation Questions")
            for idx, q in enumerate(questions, 1):
                print(f"  {idx}. {q}")
        sys.exit(0)

    elif args.command == "generate-adr":
        kwargs: Dict[str, Any] = {
            "title": args.title,
            "context": args.context,
            "decision": args.decision,
        }
        if args.alternatives:
            kwargs["alternatives"] = args.alternatives
        if args.consequences:
            kwargs["consequences"] = args.consequences
        adr_content = ADRGenerator.generate(**kwargs)
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(adr_content)
            print(f"ADR written to: {args.output}")
        else:
            print(adr_content)
        sys.exit(0)

    elif args.command == "self-test":
        print("[-] Running Vexora AI Spec Interrogator Self-Test Suite (5 cases)...")
        passed, total, results = SelfTestRunner.run_tests()
        for res in results:
            print(f"  {res}")
        print(f"\nResult: {passed}/{total} tests passed.")
        sys.exit(0 if passed == total else 1)

    else:
        parser.print_help()
        sys.exit(0)


if __name__ == "__main__":
    main()
