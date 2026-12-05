# AgentReady surfaces

Sizes were measured on 2026-11-29 and will drift. All are public GET requests with no key or account.

## Use these

| Surface | What it gives | Size |
|---|---|---|
| `/do/track.json?number=<n>` | Carrier guess and official tracking page | about 2.6 KB |
| `/do/weather.json?lat=<lat>&lon=<lon>&tz=<zone>` | Current conditions and a 4-day min/max table (MET Norway); `/do/weather.md` and `/do/weather` are the same action | about 2.3 KB |
| `/do/currency.json?from=<ISO>&to=<ISO>&amount=<n>` | ECB reference rate conversion | small |
| `/task/<id>.md` | Task guidance: Start here, Run it, then catalog leads | 5 to 6 KB |
| `/api/graph?task=<id>&depth=1&limit=10` | Tools listed on one task, as nodes and edges | about 3 KB |
| `/api/search?q=<words>&limit=3` | Ranked catalog rows. Filters: `has_mcp=true`, `free_tier=true`, `category=`, `jurisdiction=` | about 5 KB per tool |
| `/tools/<slug>.md` | One tool: access, pricing notes, docs links | about 4 KB |

`solves` edges in the graph mean "listed on the task page". They are not test results, ranking or execution order. Check `counts.truncated`; missing nodes do not prove no provider exists.

## Use only when the narrow paths fail

| Surface | Why to avoid | Size |
|---|---|---|
| `/task.md` | Full task index; the bundled `tasks.json` is the same list, dated | about 10.5 KB |
| `/llms.txt` | Site overview for agents with no skill | about 8 KB |
| `/graph.json` | Whole graph | about 184 KB |
| `/tools.json` | Whole catalog | about 585 KB |

## MCP

Endpoint `https://agentready-tools.com/mcp` (Streamable HTTP, no auth). Tools: `search_tools`, `get_tool`, `list_categories`, `related_tools`, `find_sites`, plus keyless `track_parcel`, `get_weather`, `convert_currency`. Use it only if it is already connected and authorized; do not install it just for one lookup.

## Helpers in this skill

- `scripts/get-route.mjs --find "<generic intent>"` is the default lookup (`--find` v2, 0.5.0). It runs offline: BM25 over tool names, slugs and descriptions in `references/route-index.json` (generated in CI by `scripts/build-route-index.mjs`, never edited by hand) is fused by reciprocal rank fusion (k=60) with the task matcher over `tasks.json` aliases and brands. Words such as "free" or "keyless" add a small boost and never drop a tool; "mcp" is never a filter. If no task matches, the task comes from the edges of the top tools. The answer is a card of about 500 bytes: `task`, two `alternates`, five `tools`. It does not fetch the task page; run `get-route.mjs <task.id>` for that. The card carries no fit score, so check that the task label matches your need; if it does not, use `search.mjs`. `--find-debug` adds matcher scores, the BM25 top tools and the hints that applied. `--find-legacy` runs the 0.4.13 ranker (fetches the top task's Start here block, `--include-leads` applies there only). If the route index is missing or invalid, `--find` falls back to the legacy ranker and says so in `find_note`. `scripts/get-route.mjs <task-id> [--include-leads | --graph]` still fetches one task page (or the bounded subgraph) when you already have a canonical ID or alias. On a miss it suggests the nearest IDs; do not guess an ID. A task marked `bundled_only` in tasks.json (currently `get-stock-quote`) has no live page yet: the helper uses the live page if it exists and otherwise the bundled Start here in `references/local-tasks/`, marked `evidence_status: bundled_dated_not_execution_verified`. A `match: "near"` result is a word-overlap guess with a hint; confirm it fits.
- `scripts/search.mjs <words> [--mcp] [--free-tier] [--limit 1-5]` calls `/api/search` and returns compact rows. `--mcp` limits the catalog to tools with an MCP server and adds a note that a local or no-MCP option may still be the first path (for browser automation, `get-route.mjs --find "browser automation"` leads with a local browser). `--free-tier` keeps that catalog filter, and when the query maps to a task it puts that task's no-key Start here sources first. It refuses input that looks like private data (emails, URLs, long numbers, tokens).
- Optional Python CLI from a clone: `python3 -m agentready_navigator discover "<generic intent>"`. It reads explicit negation and a few hard constraints (local only, no key, free, MCP), checks the bundled decision cards against them, and points at one next URL. It is a keyword tool, not a semantic classifier, so apply the validation rules to whatever it returns.

All helpers send `User-Agent: AgentReadyNavigator/0.5.0` by default, cap responses at 1 MB, refuse redirects and time out after 12 seconds. If `AGENTREADY_NAVIGATOR_INTERNAL=1` is set (our dogfood and harness runs only), they append ` (internal)` to that User-Agent. Real user installs leave the env var unset, so the User-Agent stays `AgentReadyNavigator/0.5.0`.
