# Webhook Security, HMAC Replay & Idempotency Contract Auditor

A zero-dependency, 100% offline security auditor and constant-time HMAC-SHA256 verifier for webhook producers and consumers. Audits signing algorithms, 300-second replay windows, HTTPS + SSRF private-IP blocks, idempotency deduplication, Dead-Letter Queues, and dual-secret rotation (`WHK-001` to `WHK-006`).

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold a hardened webhook contract
python3 app.py init-contract --out ./webhook_audit/contract.json

# 3. Audit contract and export Markdown report
python3 app.py audit-contract --contract ./webhook_audit/contract.json --md ./webhook_audit/report.md
```
