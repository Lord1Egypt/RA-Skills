# Event-Driven Kafka, SQS & Outbox-Pattern Contract Auditor

A zero-dependency, 100% offline distributed-messaging reliability auditor for Apache Kafka, Amazon SQS, and RabbitMQ architectures. Catch dual-write data loss (missing Transactional Outbox), non-idempotent consumers, missing Dead-Letter Queues, unversioned schemas, missing partition ordering keys, and unsafe visibility timeouts (`EVT-001` to `EVT-006`).

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold a hardened event-driven contract
python3 app.py init-contract --out ./events_audit/events_contract.json

# 3. Audit contract & export Markdown report
python3 app.py audit --contract ./events_audit/events_contract.json --md ./events_audit/report.md
```
