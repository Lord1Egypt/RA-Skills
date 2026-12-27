# TypeScript & Vercel AI SDK Reference (`@semcache/sdk`)

## 1. Install

```bash
npm install @semcache/sdk
# or
pnpm add @semcache/sdk
```

`@semcache/sdk` has zero runtime dependencies and exports `@semcache/sdk`, `@semcache/sdk/ai-sdk`, and `@semcache/sdk/crypto`.

## 2. Vercel AI SDK Middleware (`@semcache/sdk/ai-sdk`)

Supports AI SDK v7 (`specificationVersion: "v4"`, default) and AI SDK v6 (`specificationVersion: "v3"`). Works with `generateText`, `streamText`, and structured outputs (`Output.object` / `generateObject`).

```ts
import { generateText, wrapLanguageModel } from "ai";
import { openai } from "@ai-sdk/openai";
import { SemcacheClient, bundleVersion } from "@semcache/sdk";
import { semcacheMiddleware } from "@semcache/sdk/ai-sdk";

// Create one shared client & cache handle at module/app scope:
const semcache = new SemcacheClient({
  apiKey: process.env.SEMCACHE_API_KEY,
  // Optional: followRegionRedirects: true,
});

const cache = semcache.cache(process.env.SEMCACHE_CACHE_ID!, {
  defaultExpireInSeconds: 86_400, // 24h default TTL
  mode: process.env.SEMCACHE_MODE === "active" ? "active" : "observe",
});

const cachedModel = wrapLanguageModel({
  model: openai("gpt-4o"),
  middleware: semcacheMiddleware({
    cache,
    // For AI SDK v6 (`@ai-sdk/provider` v3), pass: specificationVersion: "v3",
    onHit: (ev) => {
      console.info("[semcache] hit", {
        bundleId: ev.bundleId,
        matchedBy: ev.matchedBy,
        ms: ev.lookupLatencyMs,
      });
    },
    onObserve: (ev) => {
      console.info("[semcache] observe", {
        shadowHit: ev.hit,
        matchedBy: ev.matchedBy,
        ms: ev.lookupLatencyMs,
      });
    },
  }),
});

export async function answerDocumentQuestion(params: {
  docId: string;
  docText: string;
  question: string;
  isPrivateToUser?: boolean;
}) {
  const version = await bundleVersion([[params.docId, params.docText]]);

  const { text, providerMetadata } = await generateText({
    model: cachedModel,
    system: `Answer concisely using only this document:\n\n${params.docText}`,
    prompt: params.question,
    providerOptions: {
      semcache: {
        bundleId: params.docId,
        bundleVersion: version,
        // Pass `question` explicitly if `prompt` also embeds retrieved RAG chunks:
        question: params.question,
        cacheable: !params.isPrivateToUser,
      },
    },
  });

  return { text, cached: providerMetadata?.semcache?.hit === true };
}
```

### Next.js / Serverless Non-Blocking Shadowing (`waitUntil`)

Pass Next.js `after` (or Cloudflare `ctx.waitUntil`) to avoid waiting on post-miss writes or shadow callbacks while still guaranteeing they finish before the serverless function exits:

```ts
import { after } from "next/server";

const middleware = semcacheMiddleware({
  cache,
  waitUntil: (promise) => after(() => promise),
});
```

### Middleware Safety Guarantees

- **Missing `bundleId`:** bypasses Semcache cleanly (never creates a shared global bucket).
- **Tool loops & non-`stop` finish reasons:** skips caching tool calls, `length` truncations, `content-filter`, and errors.
- **Cancelled streams:** early stream cancellation never stores partial text.
- **Structured JSON outputs:** automatically isolates `responseFormat.type === "json"` from plain-text entries on the same bundle version.

## 3. Direct SDK Wrapping (`bundle.getOrSet`)

Use `bundle.getOrSet` directly for custom LLM clients, RAG pipelines, or tool handlers:

```ts
import { SemcacheClient, bundleVersion } from "@semcache/sdk";

const client = new SemcacheClient({ apiKey: process.env.SEMCACHE_API_KEY });
const cache = client.cache(process.env.SEMCACHE_CACHE_ID!, {
  defaultExpireInSeconds: 86_400,
});

const ver = await bundleVersion([["policy.md", policyMarkdown]]);
const result = await cache.bundle("policy", ver).getOrSet(question, async () => {
  const answer = await callYourModel(policyMarkdown, question);
  return { answer, cacheable: true };
});
```
