# Router Observability (OTel) & Caching / Plan Warmup

## 1. Dual Trace Exporters (Vendor + Studio)
- Configure parallel OTLP exporters (e.g., vendor gRPC/HTTP + Cosmo OTLP) under `telemetry.tracing.exporters[]`.
- Always reference tokens via `${ENV_VAR}` placeholders in headers; verify with `wg-skills router config validate --file ./config.yaml --json`.
- Remember that Studio tracing analytics bind to the router's graph token; when one router (e.g., a contract router) lacks Studio traces, diff its telemetry config and graph token against a working sibling with `wg-skills router config diff`.

## 2. Entity/Response Caching & Plan Cache Warmup
- **Entity/Response Caching:** Include per-client/auth-scope discriminators in cache keys so personalized data never leaks across users; pair TTLs with explicit tag or event-driven invalidation.
- **Plan Cache Warmup:** Pre-warm top production operations (including persisted operation IDs) on startup and schema reload so traffic spikes do not trigger cold planning latency.
