---
name: cosmo-governance-and-hub
description: >-
  Manage GraphQL schema governance with Cosmo and WunderGraph Hub: author
  consumer-driven dream queries and proposals, sync Hub with Git, enforce lint
  rules (Relay pagination, deprecation reasons), build @tag schema contracts,
  and safely prune deprecated fields. Use when governing shared graphs or
  defining contracts. Do not use for CI publish pipelines (use cosmo-schema-ci)
  or Federation composition bugs (use graphql-schema-and-federation).
license: Apache-2.0
compatibility: >-
  Works offline with wg-skills >= 1.0.0 for schema linting, contract
  composition, dream-query validation, and delete-impact checks.
metadata:
  author: wundergraph
  version: "1.0.0"
  min-cli-version: "1.0.0"
---

# Cosmo Governance, Schema Contracts & WunderGraph Hub

Enforce consistent API standards across teams with automated linting, tag-based audience contracts, consumer-driven proposals, Hub Git sync, and safe deprecation pruning.

## Step 0: Preflight & Entitlement Awareness

```sh
WG_SKILL=cosmo-governance-and-hub wg-skills version --json
```

> **CLI fallback:** If `wg-skills` is not on `PATH`, run `<skill-dir>/scripts/wg.sh` or `npx -y @wundergraph/skills-cli@1.0.0`.

Before recommending plan-gated controls (such as custom check-extension webhooks or extended traffic retention windows), confirm the organization's plan tier instead of assuming enterprise features are active.

## Decision Tree

| Task | Command | Reference (Load Only If Needed) |
| :--- | :--- | :--- |
| Validate a consumer "dream query" & locate missing fields | `wg-skills query validate --dir ./subgraphs --operation ./dream.graphql --json` | `references/proposals-and-hub-sync.md` |
| Enforce house schema lint rules (Relay pagination, naming, deprecations) | `wg-skills schema lint --file <sdl> --relay-pagination --json` | `references/proposals-and-hub-sync.md` |
| Compose & verify a tag-based audience contract | `wg-skills router compose --dir ./subgraphs --tag-exclude internal --out-client-sdl ./public.graphql --json` | `references/contracts-and-pruning.md` |
| Check safe deletion of a subgraph | `wg-skills subgraph check --dir ./subgraphs --delete <subgraph> --json` | `references/contracts-and-pruning.md` |
| Verify deprecation / removal PR safety | `wg-skills schema check --base <v1> --candidate <v2> --json` | `references/contracts-and-pruning.md` |

## Workflow

1. **Consumer-driven schema proposal loop:**
   - Validate the consumer's dream query (`wg-skills query validate --dir ./subgraphs --operation ./dream.graphql --json`) to identify exact missing fields.
   - Look up the owning subgraph (`wg-skills graph owners --dir ./subgraphs --coordinate <Type> --json`).
   - Draft the minimal SDL addition in the owning subgraph and verify both `schema lint` and `router compose` exit `0`.
2. **Audience contracts (`@tag` filtering):**
   - Tag internal or partner-scoped fields with `@tag(name: "internal")` / `@tag(name: "partner")`.
   - Run an offline contract pre-check:
     ```sh
     WG_SKILL=cosmo-governance-and-hub wg-skills router compose --dir ./subgraphs --tag-exclude internal --json
     ```
   - Inspect `data.excludedFields[]` and `data.clientSdl` to verify tagged types and fields are excluded before creating the production contract via `wgc contract create`.
3. **Deprecation & graph pruning lifecycle:**
   - First PR: annotate target fields with `@deprecated(reason: "Use <newField>; scheduled removal YYYY-MM")` and confirm `schema lint` passes.
   - Removal PR: confirm zero usage across the full retention window, run `wg-skills subgraph check --dir ./subgraphs --delete <sg>` (or `schema check`), and open the cleanup PR only after traffic verification.
4. **Closed-loop verification gate:** Confirm `schema lint --json` and `router compose --json` both exit `0` with zero unexpected excluded-field leaks.

## High-Impact Pitfalls

- **Deleting a subgraph without checking cross-subgraph `@external` dependencies:** Always simulate removal with `wg-skills subgraph check --dir ./subgraphs --delete <name> --json` first; removing the sole owner of an `@external` field breaks composition (`FED_EXTERNAL_WITHOUT_OWNER`).
- **Missing `@deprecated(reason: ...)`:** Always include a migration replacement and timeline so consumers and automated pruning tools know when removal is safe.
- **Unbounded list fields on root `Query`:** Enforce Relay cursor pagination (`first`/`after` + `Connection`/`Edge`/`PageInfo`) with `--relay-pagination`.

## References (Load Conditionally, 1 Hop Only)

- Read [references/proposals-and-hub-sync.md](references/proposals-and-hub-sync.md) ONLY when structuring Hub Git sync, proposal-to-PR workflows, or check extensions.
- Read [references/contracts-and-pruning.md](references/contracts-and-pruning.md) ONLY when designing multi-audience tag contracts or automated unused-field removal PRs.
- For version-matched guidance: `wg-skills skills get --name cosmo-governance-and-hub --json`.
