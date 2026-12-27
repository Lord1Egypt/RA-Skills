# Observe-Only Rollout & Observability (Langfuse, Helicone, Braintrust)

## 1. Zero-Risk Shadow Rollout Pattern

Roll Semcache out to a production B2B SaaS route in two steps without rewriting code:

1. Deploy with `SEMCACHE_MODE=observe` on one high-volume document Q&A route (Free tier includes 10,000 semantic lookups/mo; exact hits and writes are free).
2. Review real hit rate, top repeated questions/bundles, and projected savings in the Semcache Console — plus spot-check `ev.cachedAnswer` vs. `ev.liveAnswer` in your existing tracing tool.
3. Flip `SEMCACHE_MODE=active` to serve verified hits directly in under 100 ms and cut LLM token spend.

In `"observe"` mode:
- Your live LLM always runs and its response is always returned to the user.
- Shadow lookup failures (even `401` or `503`) and callback errors are isolated so they never fail a live request.

## 2. Langfuse (OpenTelemetry SDK v4+ TS / v4+ Python)

### TypeScript (`@langfuse/tracing`)

```ts
import { updateActiveObservation } from "@langfuse/tracing";
import { semcacheMiddleware } from "@semcache/sdk/ai-sdk";

const middleware = semcacheMiddleware({
  cache,
  mode: process.env.SEMCACHE_MODE === "active" ? "active" : "observe",
  onHit: (ev) => {
    updateActiveObservation({
      metadata: {
        semcache_hit: true,
        semcache_bundle_id: ev.bundleId,
        semcache_matched_by: ev.matchedBy,
        semcache_lookup_ms: ev.lookupLatencyMs,
      },
    });
  },
  onObserve: (ev) => {
    updateActiveObservation({
      metadata: {
        semcache_mode: "observe",
        semcache_shadow_hit: ev.hit,
        semcache_bundle_id: ev.bundleId,
        semcache_matched_by: ev.matchedBy ?? null,
        semcache_lookup_ms: ev.lookupLatencyMs ?? null,
      },
    });
  },
});
```

### Python (`langfuse` v4+ `get_client()`)

```python
from langfuse import get_client
from semcache_sdk import ObserveEvent

def record_semcache_observe(ev: ObserveEvent) -> None:
    langfuse = get_client()
    langfuse.update_current_span(
        metadata={
            "semcache_mode": "observe",
            "semcache_shadow_hit": ev.hit,
            "semcache_bundle_id": ev.bundle_id,
            "semcache_matched_by": ev.matched_by,
            "semcache_lookup_ms": ev.lookup_latency_ms,
        }
    )
```

## 3. Braintrust (`currentSpan` / `current_span`)

### TypeScript

```ts
import { currentSpan } from "braintrust";

const onHit = (ev: { bundleId: string; matchedBy: string; lookupLatencyMs: number }) => {
  currentSpan().log({
    metadata: {
      semcache_hit: true,
      semcache_bundle_id: ev.bundleId,
      semcache_matched_by: ev.matchedBy,
      semcache_lookup_ms: ev.lookupLatencyMs,
    },
  });
};
```

### Python

```python
from braintrust import current_span
from semcache_sdk import ObserveEvent

def record_braintrust_observe(ev: ObserveEvent) -> None:
    current_span().log(
        metadata={
            "semcache_mode": "observe",
            "semcache_shadow_hit": ev.hit,
            "semcache_bundle_id": ev.bundle_id,
            "semcache_matched_by": ev.matched_by,
            "semcache_lookup_ms": ev.lookup_latency_ms,
        }
    )
```

## 4. Helicone (Custom Properties / Async Logging)

Keep Semcache in front of your Helicone-logged provider call so verified hits avoid both the model bill and round-trip latency, and tag misses with bundle metadata using Helicone's `Helicone-Property-*` headers:

```ts
const openaiWithHelicone = createOpenAI({
  apiKey: process.env.OPENAI_API_KEY,
  baseURL: "https://oai.helicone.ai/v1",
  headers: {
    "Helicone-Auth": `Bearer ${process.env.HELICONE_API_KEY}`,
    "Helicone-Property-Semcache-Mode": process.env.SEMCACHE_MODE ?? "observe",
  },
});
```

On active hits, `semcacheMiddleware` skips the upstream model call completely; on misses, Helicone receives the request tagged with your custom properties.
