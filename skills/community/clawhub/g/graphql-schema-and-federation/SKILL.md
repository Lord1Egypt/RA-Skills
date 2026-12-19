---
name: graphql-schema-and-federation
description: >-
  Design, evolve, and debug GraphQL schemas and Federation v2 subgraphs (@key,
  @shareable, @external, @requires, @provides, @override, @interfaceObject),
  diagnose composition or resolvability errors, plan monolith decomposition, and
  diff query plans. Use when editing .graphql/.gql SDL files, fixing failed
  composition, or moving fields across subgraphs. Do not use for frontend client
  queries (use graphql-client-and-context) or CI publish pipelines (use
  cosmo-schema-ci).
license: Apache-2.0
compatibility: >-
  Works 100% offline with wg-skills >= 1.0.0 (built on graphql-go-tools/v2).
metadata:
  author: wundergraph
  version: "1.0.0"
  min-cli-version: "1.0.0"
---

# GraphQL Schema Design & Federation v2

Design clean GraphQL schemas, compose federated subgraphs locally, diagnose composition errors, and verify query-plan impact deterministically before pushing.

## Step 0: Preflight & Version Gate

Run once at the start of the task:

```sh
WG_SKILL=graphql-schema-and-federation wg-skills version --json
```

> **CLI fallback:** If `wg-skills` is not on `PATH`, run `<skill-dir>/scripts/wg.sh` or `npx -y @wundergraph/skills-cli@1.0.0`.

If this exits non-zero or reports a version below `1.0.0`, stop and show the printed install command. Do not guess flags or simulate composition by hand.

## Decision Tree

| Task | Primary Command | Load Reference Only If Needed |
| :--- | :--- | :--- |
| Compose & validate subgraphs | `wg-skills router compose --dir <dir> --json` | `references/federation-v2-pitfalls.md` when exit `3` reports `FED_*` rules |
| Lint schema design rules | `wg-skills schema lint --file <sdl> --relay-pagination --json` | — |
| Move fields / split monolith / inspect fetches | `wg-skills plan diff --dir <dir> --override <sg=file> --operation <op> --json` | `references/query-plan-and-monolith-splits.md` when designing staged `@override` |
| Check impact of deleting a subgraph | `wg-skills subgraph check --dir <dir> --delete <name> --json` | — |

## Workflow

1. **Inspect current ownership before editing:**
   ```sh
   WG_SKILL=graphql-schema-and-federation wg-skills graph owners --dir ./subgraphs --json
   ```
2. **Compose locally to establish baseline (or reproduce errors):**
   ```sh
   WG_SKILL=graphql-schema-and-federation wg-skills router compose --dir ./subgraphs --json
   ```
   - Exit `0`: composition succeeded; check `warnings[]` for silent hazards (`FED_UNUSED_SHAREABLE_VERSION_FLIP`, `FED_ENTITY_NULL_BUBBLE_RISK`).
   - Exit `3` (`COMPOSITION_FAILED`): read `error.diagnostics[]` (`subgraph`, `coordinate`, `rule`, `hint`). Never treat exit `3` as a tool crash.
   - Exit `2` (`UNKNOWN_FLAG` / `MISSING_REQUIRED_FLAG`): run `wg-skills schema router compose --json`.
3. **Apply minimal, targeted SDL fixes** in the owning subgraph file(s).
4. **Verify query-plan impact** whenever moving fields, changing `@key`/`@requires`, or splitting a monolith:
   ```sh
   WG_SKILL=graphql-schema-and-federation wg-skills plan diff --dir ./subgraphs --override orders=./orders-candidate.graphql --operation ./query.graphql --json
   ```
5. **Closed-loop verification gate (offline pre-check before `wgc`):**
   - Re-run `wg-skills router compose --dir ./subgraphs --json` (offline Federation v2 pre-check) and confirm exit `0` with zero errors.
   - Run `wg-skills schema lint --file <modified.graphql> --json` and confirm exit `0`.
   - For authoritative production router execution configs, follow up with `wgc router compose` or `wgc subgraph check`.
   - Report the exact subgraphs modified, rules resolved, and any heuristic fetch/hop delta from `plan diff`.

## High-Impact Pitfalls

- **Unused `@shareable` definition silently promotes Fed1 → Fed2:** Declaring `directive @shareable` in a Fed1 subgraph without using it flips the subgraph into Federation v2, breaking all unannotated duplicate fields. Either remove the unused directive definition or explicitly adopt `@link(url: "https://specs.apollo.dev/federation/v2.5", ...)` and annotate shared fields.
- **Shared `input` types intersect across subgraphs:** Optional input fields present in only one subgraph are silently dropped from the supergraph. Keep shared inputs identical across subgraphs or scope input names per subgraph.
- **`@requires` and `@provides` require matching `@external`:** Every field referenced in `@requires(fields: "...")` or `@provides(fields: "...")` must be declared `@external` on the target type in that subgraph.
- **Product-gap escalation:** If a graph depends on unsupported custom directive retention (e.g., `@composeDirective`), do not invent fake router flags — collect a redacted bundle via `wg-skills bundle create --redact --json` and escalate clearly.

## References (Load Conditionally, 1 Hop Only)

- Read [references/federation-v2-pitfalls.md](references/federation-v2-pitfalls.md) ONLY when diagnosing `FED_*` composition diagnostics or entity null-bubbling.
- Read [references/query-plan-and-monolith-splits.md](references/query-plan-and-monolith-splits.md) ONLY when planning monolith decomposition, staged `@override`, or fetch-count optimization.
- For live version-matched reference details: `wg-skills skills get --name graphql-schema-and-federation --json`.
