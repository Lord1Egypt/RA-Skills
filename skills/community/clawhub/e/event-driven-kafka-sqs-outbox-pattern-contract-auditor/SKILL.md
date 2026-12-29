---
name: event-driven-kafka-sqs-outbox-pattern-contract-auditor
description: Zero-dependency offline event-driven architecture auditor for Apache Kafka, Amazon SQS, and RabbitMQ pipelines. Validates topic and consumer contracts against 6 deterministic reliability rules (EVT-001 to EVT-006) checking transactional outbox pattern, idempotent consumer deduplication, Dead-Letter Queues and poison-pill limits, schema versioning, partition ordering keys, and visibility timeout or consumer-lag ceilings, generating Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Event-Driven Kafka, SQS & Outbox-Pattern Contract Auditor

A production-grade, 100% offline, zero-dependency distributed-systems reliability auditor for Apache Kafka, Amazon SQS, RabbitMQ, and cloud queue architectures. Audits event topic and consumer contracts locally against 6 battle-tested reliability rules (`EVT-001` to `EVT-006`)—catching dual-write data loss, duplicate-processing bugs, poison-pill retry loops, and out-of-order state corruption before deployment.

## When to Use This Skill

- Before launching microservices that coordinate billing, orders, notifications, or inventory via Kafka, SQS, or Pub/Sub.
- During architecture reviews to enforce the Transactional Outbox Pattern, idempotent consumers, and bounded Dead-Letter Queues (DLQs).
- As a deterministic CI/CD contract gate verifying schema versioning, partition keys, and visibility-timeout margins.

## Event-Driven Reliability Matrix (EVT-001 to EVT-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `EVT-001` | Dual-Write Bug (Missing Transactional Outbox) | Critical | Service writes to DB and publishes events without `transactional_outbox_enabled: true` (risks silent lost events). |
| `EVT-002` | Non-Idempotent Consumer | Critical | Consumer lacks `idempotent_consumer_enabled: true` or `dedupe_store_ttl_hours < 24` under at-least-once delivery. |
| `EVT-003` | Missing Dead-Letter Queue / Poison-Pill Cap | Critical | Missing `dlq_enabled: true` or unbounded `max_receive_count` (`> 10`), causing infinite poison-pill retry loops. |
| `EVT-004` | Missing Schema Versioning & Envelope Fields | High | Event lacks `schema_version`, `event_id`, or `occurred_at` envelope fields or schema-registry compatibility checks. |
| `EVT-005` | Missing Partition / Ordering Key | High | Ordered domain topic lacks a deterministic `partition_key_field` (e.g., `order_id`, `tenant_id`). |
| `EVT-006` | Unsafe Visibility Timeout or Missing Lag Alert | Medium | `visibility_timeout_sec < processing_p99_sec * 2` (premature redelivery) or missing `max_consumer_lag_alert`. |

## CLI Usage

### 1. Scaffold a Hardened Event-Architecture Contract
```bash
python3 app.py init-contract --out ./events_audit/events_contract.json
```

### 2. Audit Event Topics & Consumers (0-100 Score)
```bash
python3 app.py audit \
  --contract ./events_audit/events_contract.json \
  --out ./events_audit/report.json \
  --md ./events_audit/report.md
```

### 3. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Zero Broker Connections:** Never connects to live Kafka clusters, AWS SQS, or RabbitMQ brokers and never reads `.env` credentials.
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
