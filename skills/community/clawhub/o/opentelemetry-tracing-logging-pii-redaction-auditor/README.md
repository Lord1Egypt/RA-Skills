# OpenTelemetry Tracing, Logging & PII-Redaction Auditor

A zero-dependency, 100% offline observability and log-privacy auditor. Audit OpenTelemetry configs and structured JSON logs against 6 rules (`OTEL-001` to `OTEL-006`) catching unredacted PII/tokens in logs, Prometheus/OTel high-cardinality label explosions, missing W3C `traceparent` propagation, missing `trace_id`/`span_id` correlation, and missing sampling/retention ceilings.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold starter OTel config & structured logs
python3 app.py init-demo --out ./otel_audit

# 3. Audit OTel config & logs and export Markdown report
python3 app.py audit --config ./otel_audit/otel_config.json --logs ./otel_audit/sample_logs.jsonl --md ./otel_audit/report.md
```
