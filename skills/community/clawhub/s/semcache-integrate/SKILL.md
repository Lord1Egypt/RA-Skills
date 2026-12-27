---
name: semcache-integrate
description: Integrate Semcache semantic and exact caching into TypeScript (Vercel AI SDK, Node.js, Next.js) or Python (OpenAI, Anthropic, LangGraph, LlamaIndex, custom RAG) production apps with versioned document bundles, observe-only shadow rollout, client-side AES-256-GCM encryption, and Langfuse/Helicone/Braintrust telemetry. Use whenever adding LLM/RAG response caching, cutting repeated document Q&A costs, or configuring Semcache SDKs.
---

# Integrating Semcache into Production Apps

Semcache caches verified answers strictly scoped to `(cache_id, bundle_id, bundle_version, question)`. Reuse answers across exact and rephrased questions in under 100 ms while returning an honest miss when a question asks something different.

## Step 1: Detect the Stack & Install the Exact Official Package

Never guess package names — in Python, `pip install semcache` is an **unrelated third-party package**.

| Stack | Install Command | Import |
|---|---|---|
| TypeScript / Node.js (>= 22) / Next.js / Vercel AI SDK | `npm install @semcache/sdk` (or `pnpm add @semcache/sdk`) | `@semcache/sdk`, `@semcache/sdk/ai-sdk`, `@semcache/sdk/crypto` |
| Python (>= 3.11) / OpenAI / Anthropic / LangGraph / LlamaIndex | `uv add semcache-sdk` or `pip install semcache-sdk` | `semcache_sdk`, `semcache_sdk.integrations` |
| Rust | `cargo add semcache-sdk` | `semcache_sdk` |
| Go | `go get github.com/semcache-io/semcache-go@latest` | `github.com/semcache-io/semcache-go` |

## Step 2: Read Environment Variables Safely

Never hardcode secrets or ship API keys into browser bundles. Read from server environment variables:

- `SEMCACHE_API_KEY` (required; `semc_*` scoped key with `write` permission for `getOrSet`, or `read` for lookup-only services)
- `SEMCACHE_CACHE_ID` (required; cache UUID from the Semcache Console)
- `SEMCACHE_MODE` (optional; `"observe"` for shadow rollout or `"active"` for live caching, default `"active"`)
- `SEMCACHE_REGION` (optional; e.g. `eu-central-1` — mutually exclusive with custom `endpoint`)
- `SEMCACHE_ENCRYPTION_KEY` (optional; base64 32-byte AES-256 key for zero-knowledge client-side encryption)

## Step 3: Load the Matching Stack Reference

Read the reference file matching the target codebase before writing code:

- **TypeScript / Vercel AI SDK / Next.js:** read [references/typescript-vercel-ai.md](references/typescript-vercel-ai.md)
- **Python / OpenAI / Anthropic / LangGraph / LlamaIndex:** read [references/python-integrations.md](references/python-integrations.md)
- **Zero-risk shadow rollout & Langfuse / Helicone / Braintrust tracing:** read [references/observe-only-rollout.md](references/observe-only-rollout.md)
- **Multi-tenant isolation, AES-256-GCM encryption, TTLs & pitfalls:** read [references/security-and-pitfalls.md](references/security-and-pitfalls.md)

## Step 4: Enforce Core Integration Invariants

1. **Always scope by `(bundle_id, bundle_version)`:**
   - Compute a deterministic `bundleVersion` / `bundle_version` from `(name, content)` pairs whenever source documents change — never overwrite entries for an older document revision in place.
   - Keep `question` focused on the user's question (not 20 KB of stuffed RAG chunks).
2. **Enforce tenant authorization before querying Semcache:**
   - Versions separate document revisions, not users. Use separate caches + scoped API keys for distinct tenant security boundaries, or pass `cacheable: false` for user-private or live volatile outputs.
3. **Start with observe-only (`mode: "observe"`) on sensitive production routes:**
   - In `"observe"` mode, the live LLM always runs and its answer is always served to the user, while Semcache measures real hit rate and reports `{ hit, cachedAnswer, liveAnswer }` to `onObserve`.
   - Switch to `"active"` with a single env/flag change once hit rate and quality are verified.
4. **Never cache unsafe outputs:**
   - Return `cacheable: false` for errors, fallback text, side-effecting tool calls, truncated outputs, or user-private data.
   - Always pass either `defaultExpireInSeconds` / `expireInSeconds` or `expireAt` (never both).
5. **Respect error boundaries:**
   - `getOrSet` / `semcacheMiddleware` fails open on transient lookup errors (`unavailable`, `rate_limited`, `deadline_exceeded`).
   - Do not swallow `unauthorized` (`401`), `forbidden` (`403`), or `wrong_region` (`421`) in `"active"` mode; fix credentials or region routing instead (or opt in to `followRegionRedirects: true` when routing through `https://api.semcache.io`).

## Step 5: Verify Before Finishing

Add or update unit tests covering:
1. Active cache miss + store followed by rephrased cache hit skipping the LLM.
2. Observe-only mode returning the live answer on both misses and shadow hits.
3. `cacheable: false` bypassing writes.
4. Transient cache error (`503` / timeout) degrading cleanly to the live LLM.
5. Run the project's full test suite and typechecker.
