# Four added capabilities and hard boundaries

| Capability | Command | Output | Hard boundary |
|---|---|---|---|
| Occupancy diagnosis and timing advice | `scan` | Turns, role shares, window share, low-relevance share, recommendation | Read-only, no daemon, never rewrites the conversation; credentials pass through |
| Two-stage dry-run preview | `preview` -> `slim` | Estimated savings, omitted ranges, confirmation block, slim output | Source MD5 unchanged; preview is never written as output |
| Three-field handoff card | `handoff` | Where it stopped / next line pointer / uncovered dependencies | Never rewrites history; verbatim [Lline] pointers |
| Pre-compaction snapshot manifest | `snapshot` | Source MD5 + line mapping + slim-output MD5 | No version-store service; manifest matches the real package |

Out of scope: upstream interception, always-on hooks or proxies, long-term memory stores, daemon file slimming, output-side terseness, semantic caching and model-weight changes.
