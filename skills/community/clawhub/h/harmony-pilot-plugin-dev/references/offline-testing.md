# Offline Testing, Redacted Fixtures, and MockBroker

Read this reference when writing offline plugin contract tests, capturing sanitized device fixtures, or verifying Pull Bridge integration.

## Public testing helpers (`moyu_harmony_pilot.testing`)

- Uses only the Python 3.11+ standard library and synthetic device transports so plugin tests stay 100% offline.
- Reuse `OfflineTestCase`, `offline_guard`, `FakeClickTarget`, `make_layout`, `assert_readonly`, and mutating contract helpers modeled in `examples/plugin-template/tests/`.
- Module imports and plugin constructors must perform zero device or network I/O.
- Always run `python -m tests` after editing plugin code or schemas, plus `plugins describe` and `plugins validate` for each declared action ID.

## Redacted candidate fixtures

```bash
harmony-pilot fixture capture --out PRIVATE.json --json
```

- Emits a redacted layout candidate marked with `manual_review_required=true`.
- Manually inspect every string, package identifier, and bound for private or sensitive data before committing a fixture to a test repository.

## In-memory Bridge testing and config checks

- `moyu_harmony_pilot.testing.broker.MockBroker` implements and validates all four Pull Bridge HTTP endpoints (`heartbeat`, `claim`, `lease`, `complete`) entirely in memory and injects directly into `HttpBridgeClient` as its opener.
- Verify real worker configurations offline before starting a daemon:

```bash
harmony-pilot serve --config PRIVATE_CONFIG --check --json
```

- Maintain receipt retention on deployed workers with:

```bash
harmony-pilot receipts prune --database PRIVATE.sqlite3 --bridge-id WORKER --older-than-days N --json
```

Archived job IDs retain tombstones and fail closed on redelivery, while pending and uncertain receipts stay intact. Keep the Broker's acknowledged result for later reconciliation.
