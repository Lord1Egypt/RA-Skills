---
name: opentelemetry-tracing-logging-pii-redaction-auditor
description: Zero-dependency offline OpenTelemetry tracing, structured logging, cardinality, and log PII-redaction auditor. Audits OTel configs and JSON application logs against 6 deterministic observability rules (OTEL-001 to OTEL-006) catching missing W3C traceparent propagation, missing trace_id/span_id log correlation, high-cardinality metric labels, unredacted PII/tokens in logs, missing sampling ceilings, and missing log retention policies, generating Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# OpenTelemetry Tracing, Logging & PII-Redaction Auditor

A production-grade, 100% offline, zero-dependency observability and log-privacy auditor for SREs, backend engineers, and platform teams. Audits OpenTelemetry instrumentation configs and structured JSON log samples locally to catch unredacted PII/tokens in logs, Prometheus/OTel high-cardinality label explosions, missing `trace_id` correlation, and runaway observability billing before deployment.

## When to Use This Skill

- Before rolling out OpenTelemetry (`@vercel/otel`, Python/Go/Node OTel SDKs) to production services.
- When diagnosing sudden Datadog, Honeycomb, Grafana Cloud, or New Relic bill spikes caused by high-cardinality metric tags (`user_id`, `request_id`, `email`).
- As a deterministic CI/CD privacy gate ensuring structured JSON logs never leak Bearer tokens, emails, SSNs, or credit cards.

## Observability & Privacy Rule Matrix (OTEL-001 to OTEL-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `OTEL-001` | Unredacted PII or Secrets in Logs | Critical | Raw emails, SSNs, credit cards, or `Bearer <token>` / `api_key=` strings inside application log samples. |
| `OTEL-002` | High-Cardinality Metric Label Explosion | Critical | Unbounded labels (`user_id`, `request_id`, `session_id`, `email`, `ip_address`) attached to OTel/Prometheus metrics. |
| `OTEL-003` | Missing W3C Trace Context Propagation | High | `w3c_traceparent_enabled: false`, breaking distributed traces across microservices. |
| `OTEL-004` | Missing Structured JSON & `trace_id` Correlation | High | Non-JSON plain-text logs or structured log lines missing `trace_id` / `span_id` fields. |
| `OTEL-005` | Missing Sampling Rate Ceiling | Medium | `trace_sample_rate` unset or `> 0.25` in high-traffic production without tail-based error sampling. |
| `OTEL-006` | Missing Log Retention & Export Timeout | Medium | Missing `log_retention_days` (`<= 365`) or missing OTLP exporter timeout/batch processor. |

## CLI Usage

### 1. Scaffold a Hardened OTel Config & Sample Structured Logs
```bash
python3 app.py init-demo --out ./otel_audit
```

### 2. Audit OTel Config & Application Logs (0-100 Score)
```bash
python3 app.py audit \
  --config ./otel_audit/otel_config.json \
  --logs ./otel_audit/sample_logs.jsonl \
  --out ./otel_audit/report.json \
  --md ./otel_audit/report.md
```

### 3. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Local Inspection:** Never connects to OTLP collectors, Datadog, or Grafana endpoints and never reads `.env` or credential stores.
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
