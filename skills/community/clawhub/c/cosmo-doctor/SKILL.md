---
name: cosmo-doctor
description: >-
  Diagnose failing, hanging, or 401/403 CLI commands, verify SSO/OIDC/RBAC/API
  key permissions and org context, automatically bisect large failing GraphQL
  queries into minimal reproductions, and assemble secret-redacted support
  bundles. Strictly read-only: use when troubleshooting CLI errors, auth/WAF
  blocks, protobuf decode mismatches, or suspected product bugs. Do not use to
  edit schemas (use graphql-schema-and-federation) or change CI pipelines (use
  cosmo-schema-ci).
license: Apache-2.0
compatibility: >-
  Works 100% offline with wg-skills >= 1.0.0; strictly read-only diagnostics
  and redacted bundle generation.
metadata:
  author: wundergraph
  version: "1.0.0"
  min-cli-version: "1.0.0"
---

# Cosmo Doctor: Read-Only Triage, Query Bisection & Redacted Bundles

Isolate local, sandbox, auth/WAF, version-skew, and product-bug root causes without mutating the repository, bisect huge failing queries automatically, and assemble clean redacted support bundles.

## Step 0: Strictly Read-Only Rule & Environment Probe

Never edit user schemas, router configs, or CI files during diagnosis unless the user explicitly asks to switch to a repair workflow. Start with:

```sh
WG_SKILL=cosmo-doctor wg-skills doctor --json
WG_SKILL=cosmo-doctor wg-skills auth status --json
```

> **CLI fallback:** If `wg-skills` is not on `PATH`, run `<skill-dir>/scripts/wg.sh` or `npx -y @wundergraph/skills-cli@1.0.0`.

## Decision Tree

| Symptom | Diagnostic Command | Reference |
| :--- | :--- | :--- |
| CLI fails, hangs, or hits `EPERM` in container/sandbox | `wg-skills doctor --json` (check `homeWritable`, `tmpWritable`, `offlineMode`) | `references/wgc-failure-triage.md` |
| 401 / 403 / JWT scope failure | `wg-skills auth status --json` & `wg-skills auth test-token --token-env <ENV> --json` | `references/wgc-failure-triage.md` |
| Large production query fails or differs across routers | `wg-skills query bisect --operation <huge.graphql> --schema <sdl> --json` | `references/query-bisection-and-bundles.md` |
| Two router responses diverge | `wg-skills diff responses --left <a.json> --right <b.json> --json` | `references/query-bisection-and-bundles.md` |
| Suspected product bug or missing feature | `wg-skills bundle create --include <files> --redact --out ./support-bundle.json --json` | `references/query-bisection-and-bundles.md` |

## Workflow

1. **Collect environment & auth state:** Run `doctor --json` and `auth status --json`. Verify CLI version, `cwdWritable`, `homeWritable`, `offlineMode`, and credential env presence (never print raw token values).
2. **Isolate the failing layer:**
   - **Local/Container:** Read-only `$HOME` or Node runtime mismatch -> set `TMPDIR` / use static `wg-skills` binary / pin CLI version.
   - **Network/WAF vs. RBAC 403:** Inspect JWT claims offline with `wg-skills auth test-token --token-env MY_JWT --json` (never pass tokens on `argv`). Distinguish org/namespace RBAC denials from upstream WAF blocks.
   - **CLI vs. Control-Plane Version Skew:** Protobuf decode errors after a control-plane upgrade indicate a stale pinned CLI -> check `wg-skills upgrade --json`.
3. **Minimize failing queries automatically** instead of hand-editing thousands of lines:
   ```sh
   WG_SKILL=cosmo-doctor wg-skills query bisect --operation ./failing.graphql --schema ./schema.graphql --json
   ```
4. **Escalate confirmed product bugs cleanly:** When evidence points to a product bug or unsupported feature, stop improvising fragile workarounds and build a redacted support bundle:
   ```sh
   WG_SKILL=cosmo-doctor wg-skills bundle create --include ./config.yaml --redact --out ./support-bundle.json --json
   ```
5. **Verification gate:** Confirm the output report identifies (a) exact failing layer, (b) minimal reproducible evidence, (c) zero leaked secrets/tokens, and (d) exact next action or skill handoff.

## High-Impact Pitfalls

- **Passing secrets on `argv`:** Never run `--token <secret>` — tokens leak into shell history and agent transcripts. Use `--token-env <ENV_VAR>` or `--token-stdin`.
- **Sharing raw configs in support tickets:** Route configs through `wg-skills bundle create --redact` (which structurally scrubs YAML/JSON secrets, URL credentials, PEM blocks, Bearer tokens, JWTs, and emails and warns on any skipped files), then inspect the bundle once before sharing externally.
- **Improvising workarounds for confirmed product bugs:** Report the exact version, minimal query, and redacted bundle instead of hacking around platform limits.

## References (Load Conditionally, 1 Hop Only)

- Read [references/wgc-failure-triage.md](references/wgc-failure-triage.md) ONLY when triaging 403/WAF blocks, read-only container failures, or protobuf decode mismatches.
- Read [references/query-bisection-and-bundles.md](references/query-bisection-and-bundles.md) ONLY when bisecting large failing GraphQL operations or assembling support bundles.
- For version-matched guidance: `wg-skills skills get --name cosmo-doctor --json`.
