# Staged Persisted Operations & Demand Control

## 1. Per-Client Staged Rollout
1. Extract and validate all client operations (`wg-skills operations validate` + `wg-skills operations hash`, or `operations manifest` for Apollo manifests).
2. Publish persisted operation manifests per client version (`web`, `ios-v3`, `android-v3`).
3. Enable `log_unknown` mode first and observe telemetry until unknown operation counts reach zero across active mobile/web releases.
4. Enable strict enforcement (block non-persisted operations) and periodically prune retired app versions.

## 2. Calibrating Cost & Complexity Limits
- Measure real operation complexity across your production operation collection before turning on blocking thresholds.
- Roll out complexity limits in observe/log mode first, then enforce per-client rate limits on mutations and high-cost queries.
