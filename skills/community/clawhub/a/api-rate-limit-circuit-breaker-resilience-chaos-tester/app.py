#!/usr/bin/env python3
"""
API Rate-Limit, Circuit-Breaker & Resilience Chaos Tester
Zero-dependency, 100% offline SRE policy auditor and deterministic Token-Bucket
+ 3-State Circuit Breaker chaos simulator.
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


@dataclass
class ResilienceFinding:
    rule_id: str
    severity: str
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


def audit_policy(policy: Dict[str, Any]) -> Dict[str, Any]:
    findings: List[ResilienceFinding] = []

    # RES-001: Timeout ceiling
    timeout_ms = policy.get("timeout_ms")
    if timeout_ms is None or int(timeout_ms) <= 0 or int(timeout_ms) > 10000:
        findings.append(
            ResilienceFinding(
                rule_id="RES-001",
                severity="CRITICAL",
                title="Missing or excessive upstream request timeout",
                evidence=f"timeout_ms={timeout_ms}",
                remediation="Set explicit timeout_ms between 500 and 10000 to prevent worker thread starvation.",
            )
        )

    # RES-002: Bounded retries + exponential backoff + jitter
    retry = policy.get("retry", {}) or {}
    max_retries = int(retry.get("max_retries", 0))
    if max_retries > 3 or (max_retries > 0 and (not retry.get("exponential_backoff") or not retry.get("jitter"))):
        findings.append(
            ResilienceFinding(
                rule_id="RES-002",
                severity="CRITICAL",
                title="Unsafe retry policy risks retry-storm amplification",
                evidence=f"max_retries={max_retries}, exponential_backoff={retry.get('exponential_backoff')}, jitter={retry.get('jitter')}",
                remediation="Cap max_retries <= 3 and enable both exponential_backoff and randomized jitter.",
            )
        )

    # RES-003: Token-bucket rate limiting
    rl = policy.get("rate_limit", {}) or {}
    rps = float(rl.get("requests_per_sec", 0))
    burst = float(rl.get("burst_capacity", 0))
    if rps <= 0 or burst < rps or not rl.get("retry_after_header", False):
        findings.append(
            ResilienceFinding(
                rule_id="RES-003",
                severity="HIGH",
                title="Incomplete or missing Token-Bucket rate-limit guard",
                evidence=f"rps={rps}, burst={burst}, retry_after_header={rl.get('retry_after_header')}",
                remediation="Configure positive requests_per_sec, burst_capacity >= rps, and emit HTTP 429 Retry-After headers.",
            )
        )

    # RES-004: Circuit breaker configuration
    cb = policy.get("circuit_breaker", {}) or {}
    fail_thresh = int(cb.get("failure_threshold", 0))
    reset_sec = int(cb.get("reset_timeout_sec", 0))
    if not (2 <= fail_thresh <= 20) or not (5 <= reset_sec <= 120):
        findings.append(
            ResilienceFinding(
                rule_id="RES-004",
                severity="HIGH",
                title="Missing or misconfigured 3-state Circuit Breaker",
                evidence=f"failure_threshold={fail_thresh}, reset_timeout_sec={reset_sec}",
                remediation="Set failure_threshold in [2..20] and reset_timeout_sec in [5..120] for fast-fail recovery.",
            )
        )

    # RES-005: Bulkhead concurrency limit
    max_conc = int(policy.get("max_concurrent_requests", 0))
    if max_conc <= 0:
        findings.append(
            ResilienceFinding(
                rule_id="RES-005",
                severity="MEDIUM",
                title="Missing bulkhead max_concurrent_requests ceiling",
                evidence=f"max_concurrent_requests={max_conc}",
                remediation="Enforce a per-dependency semaphore/bulkhead cap to isolate slow downstream services.",
            )
        )

    # RES-006: Idempotency guard for mutating retries
    if max_retries > 0 and not policy.get("idempotency_key_required", False):
        findings.append(
            ResilienceFinding(
                rule_id="RES-006",
                severity="HIGH",
                title="Retries enabled without idempotency_key_required protection",
                evidence="idempotency_key_required=False with max_retries>0",
                remediation="Require Idempotency-Key headers on mutating endpoints before allowing automatic retries.",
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
        verdict = "PRODUCTION_RESILIENT"
    elif score >= 60 and crit_count == 0:
        verdict = "DEGRADATION_RISK"
    else:
        verdict = "CASCADE_FAILURE_RISK"

    return {
        "service_name": policy.get("service_name", "unnamed-service"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "resilience_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "findings": [asdict(f) for f in findings],
    }


def simulate_chaos(
    policy: Dict[str, Any],
    total_requests: int = 200,
    outage_start: int = 50,
    outage_end: int = 95,
    arrival_rps: float = 10.0,
) -> Dict[str, Any]:
    """Deterministic discrete-tick Token-Bucket + 3-State Circuit Breaker simulation."""
    rl = policy.get("rate_limit", {}) or {}
    cb = policy.get("circuit_breaker", {}) or {}

    refill_rps = max(1.0, float(rl.get("requests_per_sec", 20.0)))
    burst_cap = max(refill_rps, float(rl.get("burst_capacity", 30.0)))
    fail_thresh = max(1, int(cb.get("failure_threshold", 5)))
    reset_ticks = max(1, int(cb.get("reset_timeout_sec", 15)))

    tokens = burst_cap
    state = "CLOSED"  # CLOSED | OPEN | HALF_OPEN
    consec_failures = 0
    opened_at_tick = -1

    succeeded = 0
    rate_limited = 0
    short_circuited = 0
    downstream_errors = 0
    transitions: List[str] = []

    dt = 1.0 / max(0.1, arrival_rps)

    for tick in range(1, total_requests + 1):
        # Refill token bucket
        tokens = min(burst_cap, tokens + refill_rps * dt)
        if tokens < 1.0:
            rate_limited += 1
            continue
        tokens -= 1.0

        # Check circuit breaker state
        if state == "OPEN":
            if (tick - opened_at_tick) >= reset_ticks:
                state = "HALF_OPEN"
                transitions.append(f"t={tick}:OPEN->HALF_OPEN")
            else:
                short_circuited += 1
                continue

        # Downstream health check for this tick
        is_outage = outage_start <= tick <= outage_end
        if is_outage:
            downstream_errors += 1
            consec_failures += 1
            if state == "HALF_OPEN" or consec_failures >= fail_thresh:
                prev = state
                state = "OPEN"
                opened_at_tick = tick
                transitions.append(f"t={tick}:{prev}->OPEN")
        else:
            succeeded += 1
            if state == "HALF_OPEN":
                state = "CLOSED"
                consec_failures = 0
                transitions.append(f"t={tick}:HALF_OPEN->CLOSED")
            else:
                consec_failures = 0

    outage_attempts = downstream_errors + short_circuited
    load_shed_pct = round((short_circuited / outage_attempts) * 100.0, 2) if outage_attempts else 0.0

    return {
        "service_name": policy.get("service_name", "unnamed-service"),
        "total_requests": total_requests,
        "outage_window": [outage_start, outage_end],
        "final_breaker_state": state,
        "metrics": {
            "succeeded": succeeded,
            "rate_limited_429": rate_limited,
            "circuit_short_circuited": short_circuited,
            "downstream_errors": downstream_errors,
            "outage_load_shed_pct": load_shed_pct,
        },
        "state_transitions": transitions,
    }


def render_markdown(audit_rep: Dict[str, Any], sim_rep: Optional[Dict[str, Any]] = None) -> str:
    s = audit_rep["summary"]
    lines = [
        f"# API Resilience & Chaos Report: `{audit_rep['service_name']}`",
        "",
        f"- **Resilience Score:** **{s['resilience_score']} / 100** (`{s['verdict']}`)",
        f"- **Total Findings:** {s['total_findings']} (`{s['critical_findings']}` Critical)",
        "",
        "## Policy Audit Findings",
        "",
        "| Rule | Severity | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- |",
    ]
    if not audit_rep["findings"]:
        lines.append("| — | — | All resilience controls verified | Clean policy | Production-ready timeout, retry, rate-limit, and breaker config. |")
    else:
        for f in audit_rep["findings"]:
            lines.append(f"| `{f['rule_id']}` | {f['severity']} | {f['title']} | `{f['evidence']}` | {f['remediation']} |")

    if sim_rep:
        m = sim_rep["metrics"]
        lines.extend([
            "",
            "## Deterministic Chaos Simulation Summary",
            "",
            f"- **Requests Simulated:** {sim_rep['total_requests']} (Outage Window: ticks `{sim_rep['outage_window'][0]}..{sim_rep['outage_window'][1]}`)",
            f"- **Succeeded:** {m['succeeded']} | **Rate-Limited (429):** {m['rate_limited_429']} | **Circuit Short-Circuited:** {m['circuit_short_circuited']} | **Downstream Errors:** {m['downstream_errors']}",
            f"- **Outage Load Shedding:** **{m['outage_load_shed_pct']}%** | **Final State:** `{sim_rep['final_breaker_state']}`",
        ])

    return "\n".join(lines) + "\n"


def build_hardened_policy() -> Dict[str, Any]:
    return {
        "service_name": "checkout-payments-gateway",
        "timeout_ms": 3000,
        "max_concurrent_requests": 200,
        "idempotency_key_required": True,
        "retry": {
            "max_retries": 3,
            "exponential_backoff": True,
            "jitter": True,
        },
        "rate_limit": {
            "requests_per_sec": 20,
            "burst_capacity": 30,
            "retry_after_header": True,
        },
        "circuit_breaker": {
            "failure_threshold": 5,
            "reset_timeout_sec": 15,
        },
    }


def run_self_test() -> int:
    print("[-] Running API Rate-Limit, Circuit-Breaker & Chaos Tester Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Hardened Resilience Policy -> PRODUCTION_RESILIENT (100/100)
        good_policy = build_hardened_policy()
        p_file = tmp_dir / "policy.json"
        p_file.write_text(json.dumps(good_policy, indent=2), encoding="utf-8")
        good_rep = audit_policy(good_policy)
        assert good_rep["summary"]["verdict"] == "PRODUCTION_RESILIENT" and good_rep["summary"]["resilience_score"] == 100
        print("  [1] Hardened Resilience Policy  : PASS (Score: 100, Verdict: PRODUCTION_RESILIENT)")

        # Test 2: Unsafe Policy -> CASCADE_FAILURE_RISK triggering RES-001..RES-006
        bad_policy = {
            "service_name": "fragile-api",
            "timeout_ms": 60000,
            "max_concurrent_requests": 0,
            "idempotency_key_required": False,
            "retry": {"max_retries": 10, "exponential_backoff": False, "jitter": False},
            "rate_limit": {"requests_per_sec": 0, "burst_capacity": 0, "retry_after_header": False},
            "circuit_breaker": {"failure_threshold": 0, "reset_timeout_sec": 0},
        }
        bad_rep = audit_policy(bad_policy)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "CASCADE_FAILURE_RISK"
        assert {"RES-001", "RES-002", "RES-003", "RES-004", "RES-005", "RES-006"}.issubset(rules)
        print(f"  [2] Fragile Policy Audit Gate   : PASS (Score: {bad_rep['summary']['resilience_score']}, Rules: {sorted(rules)})")

        # Test 3: Outage Chaos Simulation (Breaker trips OPEN, sheds >70% load, auto-recovers CLOSED)
        sim = simulate_chaos(good_policy, total_requests=180, outage_start=40, outage_end=90, arrival_rps=10.0)
        assert sim["final_breaker_state"] == "CLOSED"
        assert sim["metrics"]["outage_load_shed_pct"] >= 70.0
        print(f"  [3] Circuit-Breaker Chaos Sim   : PASS (Shed: {sim['metrics']['outage_load_shed_pct']}%, Final: {sim['final_breaker_state']})")

        # Test 4: Burst Traffic Spike Rate-Limit Proof (429 throttling active)
        burst_sim = simulate_chaos(good_policy, total_requests=100, outage_start=999, outage_end=999, arrival_rps=100.0)
        assert burst_sim["metrics"]["rate_limited_429"] > 30
        print(f"  [4] Token-Bucket Burst Throttle : PASS (429s: {burst_sim['metrics']['rate_limited_429']}, Succeeded: {burst_sim['metrics']['succeeded']})")

        # Test 5: Markdown Report & Path Safety
        md = render_markdown(good_rep, sim)
        assert "Outage Load Shedding" in md and _ensure_safe_file(p_file).name == "policy.json"
        print(f"  [5] Markdown & Path Safety      : PASS ({len(md.splitlines())} lines, zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="resilience-chaos-tester",
        description="Zero-dependency offline API Rate-Limit, Circuit-Breaker & Resilience Chaos Tester.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-policy", help="Scaffold a hardened resilience_policy.json")
    p_init.add_argument("--out", required=True, help="Output JSON file path")

    p_aud = sub.add_parser("audit-policy", help="Audit a resilience policy JSON against RES-001..RES-006")
    p_aud.add_argument("--policy", required=True, help="Path to resilience_policy.json")
    p_aud.add_argument("--out", help="Optional JSON report output path")
    p_aud.add_argument("--md", help="Optional Markdown report output path")

    p_sim = sub.add_parser("simulate-chaos", help="Run deterministic Token-Bucket + Circuit-Breaker chaos simulation")
    p_sim.add_argument("--policy", required=True, help="Path to resilience_policy.json")
    p_sim.add_argument("--requests", type=int, default=200, help="Total simulated requests")
    p_sim.add_argument("--outage-start", type=int, default=50, help="Tick when downstream outage begins")
    p_sim.add_argument("--outage-end", type=int, default=95, help="Tick when downstream recovers")
    p_sim.add_argument("--arrival-rps", type=float, default=10.0, help="Simulated incoming RPS")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-policy":
        out_p = pathlib.Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(build_hardened_policy(), indent=2), encoding="utf-8")
        print(f"[+] Created hardened resilience policy: {out_p}")
        return 0

    if args.command == "audit-policy":
        pol = json.loads(_ensure_safe_file(pathlib.Path(args.policy)).read_text(encoding="utf-8"))
        rep = audit_policy(pol)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "CASCADE_FAILURE_RISK" else 1

    if args.command == "simulate-chaos":
        pol = json.loads(_ensure_safe_file(pathlib.Path(args.policy)).read_text(encoding="utf-8"))
        sim = simulate_chaos(pol, args.requests, args.outage_start, args.outage_end, args.arrival_rps)
        print(json.dumps(sim, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
