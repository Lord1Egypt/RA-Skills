---
name: cosmo-feature-flags
description: >-
  Plan, validate, and operate progressive subgraph delivery with WunderGraph
  Cosmo feature flags: publish feature subgraphs in valid order, route canary
  traffic via headers or cookies, verify variant composition and query plans,
  compare responses, roll back instantly, and prune stale flags. Use when
  shipping risky subgraph changes behind a feature flag. Do not use for routine
  CI publish pipelines (use cosmo-schema-ci) or Apollo migration cutovers (use
  cosmo-migrate-from-apollo).
license: Apache-2.0
compatibility: >-
  Works offline with wg-skills >= 1.0.0 for feature-flag composition planning,
  query-plan diffs, and response parity checks.
metadata:
  author: wundergraph
  version: "1.0.0"
  min-cli-version: "1.0.0"
---

# Cosmo Feature Flags & Progressive Traffic Shifting

Ship risky subgraph changes safely behind feature flags with verified composition, controlled canary routing, response comparison, and disciplined flag cleanup.

## Step 0: Preflight & Plan-Limit Check

```sh
WG_SKILL=cosmo-feature-flags wg-skills version --json
```

> **CLI fallback:** If `wg-skills` is not on `PATH`, run `<skill-dir>/scripts/wg.sh` or `npx -y @wundergraph/skills-cli@1.0.0`.

Before creating new feature flags in production, check current active flag counts against organization limits and prune stale flags first.

## Workflow

1. **Validate feature-flag composition and rollout order offline:**
   ```sh
   WG_SKILL=cosmo-feature-flags wg-skills feature-flag plan --dir ./subgraphs --override orders=./orders-beta.graphql --flag orders-v2 --json
   ```
   - Pass `--base-published=false` if the base subgraph has never been published yet — the base subgraph **must** be published at least once before attaching a feature subgraph.
   - Exit `3` (`COMPOSITION_FAILED`): fix composition errors in the feature subgraph before creating the flag.
2. **Verify query-plan impact on the flagged variant:**
   ```sh
   WG_SKILL=cosmo-feature-flags wg-skills plan diff --dir ./subgraphs --override orders=./orders-beta.graphql --ops-dir ./operations --json
   ```
3. **Execute staged canary rollout:**
   - Publish the feature subgraph and attach it to the flag (`orders-v2`).
   - Route canary traffic via header (`X-Feature-Flag: orders-v2`), cookie, or load-balancer percentage split.
   - Compare responses against baseline (`wg-skills diff responses --left ./base-resp.json --right ./flag-resp.json --json`) and monitor error rates / latency.
4. **Promote or roll back instantly:**
   - On regression: disable the feature flag immediately (zero redeployment required).
   - On success: promote the schema to the base subgraph, then prune the retired feature flag so composition stays fast and within flag limits.

## High-Impact Pitfalls

- **Creating a feature flag before the initial base publish:** Cosmo requires at least one published base subgraph schema before a feature subgraph can attach cleanly.
- **Accumulating stale feature flags:** Unpruned flags bloat composition time and hit organization flag caps. Always include a cleanup step once a canary promotes.
- **Skipping query-plan diffing on flagged variants:** A schema change that composes cleanly can still double `entityHops`; run `plan diff` before enabling canary traffic.

## References (Load Conditionally, 1 Hop Only)

- Read [references/canary-and-cleanup.md](references/canary-and-cleanup.md) ONLY when setting up multi-header routing, response header observability, or bulk stale-flag cleanup.
- For version-matched guidance: `wg-skills skills get --name cosmo-feature-flags --json`.
