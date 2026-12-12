# App Deployment, Idempotency Ledger, and Receipt Retention

Read this reference when installing or querying HarmonyOS packages, reconciling `unknown` mutating actions, or pruning Bridge receipt databases.

## Package queries and authorized deployment

- `harmony-pilot apps list --json` and `harmony-pilot apps info` provide read-only bundle discovery.
- `harmony-pilot apps install --package <path>` deploys an authorized package and requires a stable `--idempotency-key`. The legacy `--hap` flag remains accepted.
- Supported archive types cover HAP, application-internal HSP, and HarmonyOS APP archives.
- On API 22+ devices, a single APP archive is submitted intact. Earlier APIs and combined package inputs privately expand inner HAP and HSP modules during installation. Action parameters retain the original archive path and digest.
- AppGallery upload signing can cover the outer APP wrapper while the device installer requires signed inner modules.
- URL-based installation detects `.app` and `.hsp` URL paths. For opaque download URLs, download first with `harmony-pilot apps download --out <path.app>` to select the archive format explicitly.

## Idempotency ledger reconciliation

Preserve the same `--idempotency-key` and shared `--state-dir` for every retry of a logical mutating operation. Never invent a fresh key to bypass an uncertain outcome.

- `already_done` confirms previous completion (exit `0`).
- On `unknown`, halt submission retries and inspect the real device state via read-only reconciliation (`harmony-pilot ledger reconcile`) using the original action ID, idempotency key, and parameters.
- When a human confirms the side effect completed on device, record completion with `harmony-pilot ledger resolve --note "<reason>"`.
- Only after verifying that zero side effect occurred on device, clear a local record with local-only `harmony-pilot ledger release --note "<reason>"` to permit retrying with the original key.
- For composed actions (`ctx.call`), reconcile the child action first by its original action ID, key, and parameters, then verify and resolve the parent action.

## Bridge receipt retention

```bash
harmony-pilot receipts prune --database PRIVATE.sqlite3 --bridge-id WORKER --older-than-days N --json
```

- Archives acknowledged success payloads while retaining job tombstones so archived job IDs fail closed on redelivery.
- Pending and uncertain receipts stay available in the database. Keep the Broker's acknowledged result for later reconciliation.
