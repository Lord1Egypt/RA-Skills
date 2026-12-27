---
name: semcache-mcp
description: Use the official Semcache MCP server (@semcache/mcp) to look up cached answers, compute deterministic bundle_version fingerprints, compare answers across document revisions with cache_diff, inspect bundles/entries, and store verified answers safely with local AES-256-GCM encryption. Use when working with cached research, document Q&A, or cross-version diffs in MCP-enabled coding and AI agents.
---

# Using Semcache Over MCP (`@semcache/mcp`)

Use this workflow when the `semcache` MCP server (`npx -y @semcache/mcp`) is configured in your environment.

## Setup (if not configured yet)

```bash
# Claude Code
claude mcp add --transport stdio \
  -e SEMCACHE_API_KEY=semc_... \
  -e SEMCACHE_CACHE_ID=01960000-0000-7000-8000-000000000001 \
  semcache -- npx -y @semcache/mcp
```

Pass `--read-only` (or `SEMCACHE_READ_ONLY=true`) when the agent should only read, list, and diff cached answers without writing or deleting. For encrypted caches, set `SEMCACHE_ENCRYPTION_KEY` locally — keys never leave the MCP process.

## Rules for Reliable Tool Use

1. **Inspect runtime config first:** Read `semcache://config` if you need to confirm the active region, default `cache_id`, encryption status, or read-only mode.
2. **Check cache before expensive work:** Before re-reading large documents or running multi-step research over a known document set, call `cache_get` with `(bundle_id, bundle_version, question)`.
3. **Fingerprint document revisions deterministically:** Whenever source files change, call `compute_bundle_version` on the `(name, content)` pairs and query/store under the new `bundle_version`. Never overwrite answers for an older document revision in place.
4. **Compare revisions with `cache_diff`:** To see whether and how an answer changed between two versions of a document bundle, call `cache_diff` with `from_version` and `to_version` (or invoke the `compare-bundle-versions` prompt).
5. **Inspect without flooding context:** Start with `cache_list_bundles`, `cache_bundle_versions`, or `cache_list_entries` with metadata only (`include_answers: false`), and add a wildcard `match` pattern or `include_answers: true` only when needed.
6. **Store only verified, reusable answers:** Call `cache_set` with an explicit `expire_in_seconds` TTL unless a default TTL is configured. Never store credentials, unverified guesses, or user-private data in a shared bundle.
7. **Handle region errors cleanly:** If a tool returns `wrong_region`, stop and report the region/endpoint hint from the error instead of retrying blindly.
