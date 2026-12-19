---
name: graphql-client-and-context
description: >-
  Discover GraphQL types, fields, and subgraph owners via bounded schema slices,
  author and validate client operations (queries, mutations, fragments, @defer),
  configure typed codegen (GraphQL Codegen, Relay, Apollo Client, urql), and
  fix overfetching or waterfalls. Use when writing client GraphQL operations or
  exploring a large supergraph. Do not use for server subgraph editing (use
  graphql-schema-and-federation) or MCP Gateway setup (use
  cosmo-mcp-and-agent-gateway).
license: Apache-2.0
compatibility: >-
  Works 100% offline with wg-skills >= 1.0.0 (built on graphql-go-tools/v2).
metadata:
  author: wundergraph
  version: "1.0.0"
  min-cli-version: "1.0.0"
---

# GraphQL Client Authoring & Bounded Graph Context

Explore large federated graphs without overflowing context windows, write validated client operations, prevent custom-scalar and enum runtime bugs, and set up typed codegen.

## Step 0: Preflight & Never Dump Full Supergraphs

```sh
WG_SKILL=graphql-client-and-context wg-skills version --json
```

> **CLI fallback:** If `wg-skills` is not on `PATH`, run `<skill-dir>/scripts/wg.sh` or `npx -y @wundergraph/skills-cli@1.0.0`.

**Critical Context Rule:** Never read or dump an entire multi-subgraph supergraph SDL into context. Always search first, then fetch a bounded BFS slice (`--depth 2`).

## Decision Tree

| Task | Command | Reference (Load Only If Needed) |
| :--- | :--- | :--- |
| Find whether a type/field exists & who owns it | `wg-skills graph search --dir <dir> --query <term> --limit 25 --json` | — |
| Pull compact schema context around 1–3 types | `wg-skills schema fetch --dir <dir> --type <Type> --depth 2 --json` | — |
| Validate client query + variables JSON | `wg-skills query validate --dir <dir> --operation <op> --variables <vars> --json` | `references/client-codegen-and-safety.md` |
| Batch-validate all client operations | `wg-skills operations validate --dir <dir> --ops-dir <dir> --json` | — |
| Compute persisted operation SHA-256 hashes | `wg-skills operations hash --ops-dir <dir> --json` | — |
| Adopt `@defer` or cut waterfall queries | `wg-skills plan --dir <dir> --operation <op> --json` | `references/defer-and-query-efficiency.md` |

## Workflow

1. **Search the graph (bounded):**
   ```sh
   WG_SKILL=graphql-client-and-context wg-skills graph search --dir ./subgraphs --query order --limit 25 --json
   ```
2. **Fetch a bounded type slice (`--depth 2`):**
   ```sh
   WG_SKILL=graphql-client-and-context wg-skills schema fetch --dir ./subgraphs --type Query --type Order --depth 2 --json
   ```
   Review `data.owners` to see which subgraph owns each type if a needed field is missing (hand off schema additions to `graphql-schema-and-federation` or `cosmo-governance-and-hub`).
3. **Author the operation** with explicit operation names, typed variables, fragments on interfaces/unions (always selecting `__typename`), and minimal fields needed by the UI.
4. **Closed-loop validation gate (mandatory before finishing):**
   ```sh
   WG_SKILL=graphql-client-and-context wg-skills query validate --dir ./subgraphs --operation ./get-order.graphql --variables ./vars.json --json
   ```
   - Exit `0`: valid operation + variables; returns deterministic `operationHash` and `usesDefer`.
   - Exit `3` (`OPERATION_VALIDATION_FAILED`): fix every diagnostic (missing fields, `SCALAR_VARIABLE_MISMATCH`, `VARIABLES_VALIDATION_FAILED`) and re-run until exit `0`.

## High-Impact Pitfalls

- **`String` variable passed to custom scalar (`DateTime`, `UUID`, `Decimal`):** Strict GraphQL validation rejects `$since: String` when an argument expects `DateTime`. Always declare the exact custom scalar type on the operation variable.
- **Exhaustive client enum switches break on enum additions:** Adding a GraphQL enum value is common; configure client codegen to include a fallback/unknown branch instead of failing deserialization.
- **Disabled router introspection in local dev/staging:** Generate client types against a committed/fetched client SDL file (`wg-skills router compose --dir ./subgraphs --out-client-sdl ./client.graphql`) rather than relying on live introspection endpoints.
- **Union/interface selections missing `__typename`:** Always request `__typename` alongside inline fragments (`... on ConcreteType`) so client caches and type guards narrow safely.

## References (Load Conditionally, 1 Hop Only)

- Read [references/client-codegen-and-safety.md](references/client-codegen-and-safety.md) ONLY when setting up client codegen, handling unknown enum values, or working with disabled introspection / feature-flagged schemas.
- Read [references/defer-and-query-efficiency.md](references/defer-and-query-efficiency.md) ONLY when adopting `@defer`, debugging multipart responses, or consolidating waterfall client queries.
- For version-matched rules: `wg-skills skills get --name graphql-client-and-context --json`.
