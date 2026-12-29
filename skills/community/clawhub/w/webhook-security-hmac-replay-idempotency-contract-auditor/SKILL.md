---
name: webhook-security-hmac-replay-idempotency-contract-auditor
description: Zero-dependency offline webhook security, HMAC-SHA256 replay-protection, SSRF, and idempotency contract auditor. Audits webhook producer and consumer configs against 6 deterministic security rules (WHK-001 to WHK-006), verifies HMAC-SHA256 signatures with constant-time comparison and 300-second replay windows, blocks private-IP SSRF targets, and generates audit-ready Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Webhook Security, HMAC Replay & Idempotency Contract Auditor

A production-grade, 100% offline, zero-dependency security auditor and cryptographic verifier for webhook emitters and receivers (Stripe-style billing webhooks, GitHub/Linear integrations, SaaS event buses). Validates webhook contracts against 6 deterministic security rules (`WHK-001` to `WHK-006`) and tests live `HMAC-SHA256` signature generation and replay-window enforcement using Python's `hmac.compare_digest()`.

## When to Use This Skill

- Before shipping payment, billing, authentication, or third-party integration webhook receivers.
- When designing outbound SaaS webhook emitters to prevent SSRF attacks against internal RFC1918/cloud-metadata IPs.
- To verify constant-time HMAC signature validation, 5-minute replay windows, dual-secret rotation, and idempotency deduplication in CI.

## Webhook Security Rule Matrix (WHK-001 to WHK-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `WHK-001` | HMAC-SHA256 & Constant-Time Compare | Critical | Missing `HMAC-SHA256`/`Ed25519` signing or non-constant-time signature comparison (timing attack risk). |
| `WHK-002` | Timestamp Replay Window (`<= 300s`) | Critical | Missing or overly permissive replay tolerance (`> 300` seconds), enabling captured webhook replay attacks. |
| `WHK-003` | HTTPS-Only & SSRF Private-IP Block | Critical | Non-HTTPS endpoint URL, target pointing to loopback/RFC1918/metadata IP (`169.254.169.254`), or missing SSRF egress filter. |
| `WHK-004` | Idempotency Event Deduplication | High | Missing event-ID deduplication store (`dedupe_ttl_hours < 24`), risking duplicate charges or state corruption on retries. |
| `WHK-005` | Bounded Exponential Retries & DLQ | High | Unbounded retries or missing Dead-Letter Queue (DLQ) for permanently failing endpoints. |
| `WHK-006` | Dual-Secret Rotation & Payload Cap | Medium | Missing zero-downtime dual-secret rotation support or missing `max_payload_kb` (`<= 1024` KB) guard. |

## CLI Usage

### 1. Scaffold a Hardened Webhook Contract
```bash
python3 app.py init-contract --out ./webhook_audit/contract.json
```

### 2. Audit Webhook Security Contract (0-100 Score)
```bash
python3 app.py audit-contract \
  --contract ./webhook_audit/contract.json \
  --out ./webhook_audit/report.json \
  --md ./webhook_audit/report.md
```

### 3. Verify an HMAC-SHA256 Signature & Replay Window
```bash
python3 app.py verify-signature \
  --payload '{"event":"invoice.paid","id":"evt_123"}' \
  --timestamp 1766820000 \
  --signature <hex_hmac> \
  --secret <signing_secret> \
  --now 1766820045
```

### 4. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Local Verification:** Never sends outbound HTTP webhooks, never probes live URLs, and never reads `.env` or credential stores.
- **Constant-Time Crypto:** Uses `hmac.compare_digest()` exclusively for signature checks.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
