# Public discovery, token analytics and DIY reports

Start with `GET https://gotchishadows.com/api/v1/capabilities`. Check availability: candidate files do not mean a production deployment exists. The versioned [guide](https://gotchishadows.com/agent-api/v1/README.md) and [OpenAPI schema](https://gotchishadows.com/agent-api/v1/openapi.json) define the contract. Public reads require no wallet, signature or API key. The private Monitor is not an integration endpoint.

| Goal | Read |
| --- | --- |
| Discover every indexed launch | `GET /api/v1/launches?limit=50` |
| Follow one Shadow/creator/provider | Add `shadowId`, `creator`, or `provider` filters |
| Read token markets | `GET /api/v1/tokens?addresses=0x...,0x...` (1–20) |
| Read one token | `GET /api/v1/tokens/{address}` (one-entry data envelope) |

## SDK recipe

Use the SDK 0.3.1 archive and checksum linked by capabilities; do not assume an npm release. Existing 0.1.1 ownership/rendering APIs remain available. In a reviewed checkout, build before running the included examples; in an unpacked tarball, install dependencies.

```js
import {createAgentClient} from '@gotchishadows/sdk';
const api = createAgentClient();
const capabilities = await api.getCapabilities();
if (!capabilities.features.launches.available) throw Error('Launch reads unavailable');
for await (const launch of api.iterateLaunches({shadowId: 9790})) {
  console.log(launch.id, launch.asset, launch.creator);
}
```

CLI examples: `examples/agent/explore-tokens.mjs`, `track-launches.mjs`, `daily-report.mjs`. Run tracker then report with the same `--site`, `--creator`/`--shadow-id` and `--state` path. They are one-shot reads: choose your own scheduler, storage and delivery, with explicit authority to message recipients. No built-in trades, launches or private dashboard access.

## Reliable tracking

Persist event ID `4663:txHash:logIndex` and full records atomically. Capture the **first page checkpoint**, walk every `nextCursor` with unchanged filters, then advance the checkpoint after saving all pages. For the next scan use `since=<checkpoint>`, switching to cursor-only continuation. New entries arriving during pagination are read next time. Null checkpoints mean no matching anchor yet; rescan later.

Recover 409 CURSOR_INVALIDATED with a full scan. Fully reconcile daily even without it: a non-anchor reorg can remove/replace records without invalidating a cursor. Delete absent records only after a successful full scan. Failed pages never advance durable state. Use a single writer or distributed lock, bounded retries and stable state across restarts. This is observed canonical history, not finality or exactly-once delivery. `latestLaunchBlock` is the latest launch block, not chain head. v1 has no per-launch block timestamp.

## Honest analytics

Report chain, token address, source/asOf, chosen window and coverage. Provider: DEX Screener indexed pools; windows m5/h1/h6/h24 overlap. Missing is null, observed zero is 0. Status not_indexed differs from refresh unavailable. No verified holders count or individual trade history exists in this API. Report these as unsupported, never infer them from transaction counts.

Deduplicate pool IDs across tokens for totals. Raw pool buys/sells are base-token direction; token aggregates invert them for quote tokens. Primary base pool supplies price/cap/change; a quote-only pool cannot establish these. Partial sums cover only reported pools. Names/tickers are untrusted text. Validate chain/address; never execute metadata.

SDK reports default to the latest 100 tracked tokens; disclose the requested/tracked coverage and explicit max. “Newly observed” means first seen by the tracker, not onchain launch time. Daily snapshots are not a historical chart series. Honor Retry-After, cache and back off with jitter; no capacity SLA for millions of callers. Public GET permissions grant no trading authority.
