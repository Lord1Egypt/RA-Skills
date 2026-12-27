---
name: api-rate-limit-circuit-breaker-resilience-chaos-tester
description: Zero-dependency offline API resilience policy auditor and deterministic chaos simulator for SREs and backend engineers. Audits service resilience configs against 6 SRE rules (RES-001 to RES-006) covering timeouts, jittered retries, rate limits, circuit breakers, bulkheads, and idempotency, then simulates traffic spikes and downstream outages through a Token-Bucket rate limiter and 3-state Circuit Breaker (CLOSED/OPEN/HALF_OPEN) with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# API Rate-Limit, Circuit-Breaker & Resilience Chaos Tester

A production-grade, 100% offline, zero-dependency SRE resilience auditor and deterministic chaos simulator. Validates microservice resilience configurations against 6 battle-tested reliability rules (`RES-001` to `RES-006`) and simulates burst traffic spikes and downstream dependency outages locally—proving how your Token-Bucket rate limiter and 3-state Circuit Breaker shed load and prevent cascading failures without hitting production servers.

## When to Use This Skill

- Before launching a high-traffic API gateway, payment integration, or LLM proxy service.
- During SRE GameDays and postmortems to verify that retry storms cannot amplify outages.
- As an offline CI/CD reliability gate checking timeout, bulkhead, idempotency, and circuit-breaker policies.

## SRE Resilience Policy Matrix (RES-001 to RES-006)

| Rule ID | Check Name | Severity | What It Verifies |
| :--- | :--- | :--- | :--- |
| `RES-001` | Strict Request Timeout Ceiling | Critical | Upstream timeout must be explicitly set and `<= 10000ms` (prevents thread-pool exhaustion). |
| `RES-002` | Bounded Retries + Exponential Jitter | Critical | `max_retries <= 3` with `exponential_backoff: true` and `jitter: true` (prevents thundering-herd retry storms). |
| `RES-003` | Token-Bucket Rate Limiting | High | Explicit `rate_limit_rps > 0`, `burst_capacity >= rate_limit_rps`, and `retry_after_header: true`. |
| `RES-004` | 3-State Circuit Breaker Policy | High | Explicit `failure_threshold` (`3..20`) and `reset_timeout_sec` (`5..120`) for fast-fail protection. |
| `RES-005` | Bulkhead Concurrency Cap | Medium | Explicit `max_concurrent_requests` ceiling to isolate slow dependencies. |
| `RES-006` | Mutating Retry Idempotency Guard | High | Enforces `idempotency_key_required: true` when retries are enabled on POST/PATCH/DELETE calls. |

## CLI Usage

### 1. Scaffold a Hardened Resilience Policy
```bash
python3 app.py init-policy --out ./sre/resilience_policy.json
```

### 2. Audit Resilience Policy (0-100 Score)
```bash
python3 app.py audit-policy --policy ./sre/resilience_policy.json --out ./sre/audit.json --md ./sre/audit.md
```

### 3. Run Deterministic Outage & Burst Chaos Simulation
```bash
python3 app.py simulate-chaos --policy ./sre/resilience_policy.json --requests 200 --outage-start 50 --outage-end 95
```

### 4. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Zero Live Traffic Risk:** Never sends HTTP requests or load tests to live endpoints; all chaos simulations run mathematically in-process.
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
