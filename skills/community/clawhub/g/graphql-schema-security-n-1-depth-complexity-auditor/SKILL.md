---
name: graphql-schema-security-n-1-depth-complexity-auditor
description: Zero-dependency offline GraphQL schema security, nesting-depth, N+1 pagination, and query-complexity DoS auditor. Scans GraphQL SDL schemas, sample queries, and server configs against 6 deterministic rules (GQL-001 to GQL-006) detecting production introspection, unbounded query depth, unpaginated list fields, missing complexity/batching caps, unauthenticated mutations, and missing DataLoader guards, generating Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# GraphQL Schema Security, N+1 Depth & Complexity Auditor

A production-grade, 100% offline, zero-dependency security and performance auditor for GraphQL APIs (Apollo, Yoga, Strawberry, Hasura, GraphQL-Go). Scans `.graphql` SDL schemas, sample queries, and server configuration files locally to catch nested query DoS attacks, unpaginated list fields (N+1/OOM risk), production introspection leaks, and unauthenticated mutations before deployment.

## When to Use This Skill

- Before exposing any GraphQL API to public web, mobile, or partner clients.
- During API security reviews to enforce query depth limits (`<= 6`), query cost caps, batching ceilings, and DataLoader batching.
- As a deterministic CI/CD gate blocking unpaginated list fields and unauthenticated `Mutation` fields in `.graphql` schema PRs.

## GraphQL Security & Performance Matrix (GQL-001 to GQL-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `GQL-001` | Production Introspection Leak | Critical | `introspection_enabled: true` in production exposes the entire internal API graph to attackers. |
| `GQL-002` | Unbounded Query Nesting Depth | Critical | Server `max_depth` missing or `> 6`, or an audited query nesting deeper than `6` levels (circular DoS vector). |
| `GQL-003` | Unpaginated List Fields (N+1 / OOM Risk) | High | SDL `Query` or object list fields (`[Item!]!`) lacking pagination args (`first`, `limit`, `after`, `offset`). |
| `GQL-004` | Missing Complexity & Batching Ceilings | High | Missing `max_complexity` (`<= 1000`) or `max_batch_size` (`<= 10`), enabling alias/batch amplification attacks. |
| `GQL-005` | Unauthenticated Sensitive Mutations | High | Sensitive `Mutation` fields (`delete*`, `update*`, `admin*`, `transfer*`) missing `@auth`, `@requiresAuth`, or `@hasRole` directives. |
| `GQL-006` | Missing DataLoader or Debug Errors Enabled | Medium | `dataloader_enabled: false` (N+1 DB query storms) or `debug_errors_enabled: true` leaking stack traces. |

## CLI Usage

### 1. Scaffold a Hardened GraphQL Demo Schema & Server Config
```bash
python3 app.py init-demo --out ./gql_audit
```

### 2. Audit GraphQL Schema, Config & Optional Query (0-100 Score)
```bash
python3 app.py audit \
  --schema ./gql_audit/schema.graphql \
  --config ./gql_audit/server_config.json \
  --query ./gql_audit/sample_query.graphql \
  --out ./gql_audit/report.json \
  --md ./gql_audit/report.md
```

### 3. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Read-Only Static Analysis:** Never queries live GraphQL endpoints and never reads `.env`, tokens, or symlinks.
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
