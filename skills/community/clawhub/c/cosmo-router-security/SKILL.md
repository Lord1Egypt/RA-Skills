---
name: cosmo-router-security
description: >-
  Configure and audit Cosmo Router security: JWT/JWKS authentication,
  @authenticated and @requiresScopes field authorization, per-subgraph header
  propagation with anti-spoofing rules, CORS, persisted operations allowlists
  and staged enforcement, and cost/complexity/rate limits. Use when hardening a
  router or debugging 401/403 and header leaks. Do not use for MCP Gateway
  OAuth (use cosmo-mcp-and-agent-gateway) or tracing/caching ops (use
  cosmo-router-ops).
license: Apache-2.0
compatibility: >-
  Works 100% offline with wg-skills >= 1.0.0 for router config security audits,
  auth scope coverage, JWT inspection, and persisted operation hashing.
metadata:
  author: wundergraph
  version: "1.0.0"
  min-cli-version: "1.0.0"
---

# Cosmo Router Security: Auth, Headers, Persisted Ops & Demand Control

Harden internet-facing and internal federated graphs deterministically with verified JWT/scope coverage, spoof-proof header rules, and staged persisted-operation enforcement.

## Step 0: Preflight Check

```sh
WG_SKILL=cosmo-router-security wg-skills version --json
```

> **CLI fallback:** If `wg-skills` is not on `PATH`, run `<skill-dir>/scripts/wg.sh` or `npx -y @wundergraph/skills-cli@1.0.0`.

## Decision Tree

| Task | Command | Reference (Load Only If Needed) |
| :--- | :--- | :--- |
| Audit router config for header spoofing & hardcoded secrets | `wg-skills router config validate --file ./config.yaml --json` | `references/auth-and-headers.md` |
| Audit `@authenticated` / `@requiresScopes` coverage & unprotected mutations | `wg-skills auth scopes --schema ./schema.graphql --require-mutation-auth --json` | `references/auth-and-headers.md` |
| Decode JWT header/claims/scopes offline | `wg-skills auth test-token --token-env TEST_JWT --json` | `references/auth-and-headers.md` |
| Hash client operations / convert Apollo PQ manifest | `wg-skills operations hash --ops-dir ./operations --json` | `references/persisted-ops-and-demand-control.md` |

## Workflow

1. **Audit schema authorization coverage:**
   ```sh
   WG_SKILL=cosmo-router-security wg-skills auth scopes --schema ./client.graphql --require-mutation-auth --json
   ```
   - Exit `3` (`AUTH_COVERAGE_FAILED`): inspect `error.diagnostics[]` for every unprotected `Mutation` root field and add `@authenticated` or `@requiresScopes`.
2. **Validate router YAML security rules (headers, CORS, JWKS, secrets):**
   ```sh
   WG_SKILL=cosmo-router-security wg-skills router config validate --file ./config.yaml --json
   ```
   - Exit `3` (`ROUTER_CONFIG_INVALID`): immediately fix `ROUTER_HEADER_SPOOFING_RISK` (never propagate wildcard `.*` or client-supplied `x-internal-*`/`x-user-*` headers) and `ROUTER_HARDCODED_EXPORTER_SECRET`.
3. **Generate & verify persisted operation allowlists:**
   ```sh
   WG_SKILL=cosmo-router-security wg-skills operations validate --schema ./client.graphql --ops-dir ./operations --json
   WG_SKILL=cosmo-router-security wg-skills operations hash --ops-dir ./operations --json
   ```
   Roll out persisted operations per client in stages: `log_unknown` first -> monitor misses -> switch to strict enforcement (`security.block_non_persisted_operations.enabled: true`).
4. **Closed-loop verification gate:** Confirm `router config validate --json`, `auth scopes --require-mutation-auth --json`, and `operations validate --json` all exit `0`.

## High-Impact Pitfalls

- **Propagating internal headers directly from untrusted clients:** Rules like `op: propagate, matching: ".*"` or `named: "x-user-id"` allow callers to spoof identity headers. Always allowlist safe client headers explicitly and set trusted identity headers from verified JWT claims (`op: set`).
- **Assuming persisted operation hashes alone stop scraping:** Knowing a hash still lets an attacker execute that allowlisted operation; combine persisted operations with short-lived client tokens, rate limits, and cost controls on public graphs.
- **Passing raw tokens on CLI flags:** Always pass JWTs via `--token-env <ENV_VAR>` or `--token-stdin`.

## References (Load Conditionally, 1 Hop Only)

- Read [references/auth-and-headers.md](references/auth-and-headers.md) ONLY when configuring JWKS/JWK `use` checks, per-subgraph header allowlists, or CORS rules.
- Read [references/persisted-ops-and-demand-control.md](references/persisted-ops-and-demand-control.md) ONLY when planning staged persisted-operation enforcement or cost/complexity rate limits.
- For version-matched guidance: `wg-skills skills get --name cosmo-router-security --json`.
