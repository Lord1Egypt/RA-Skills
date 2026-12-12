---
name: oo-google-maps-mcp
description: "Google Maps MCP (mapsplatform.google.com). Use this skill for ANY Google Maps MCP request — searching and reading data. Whenever a task involves Google Maps MCP, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "Google Maps MCP"
  author: "OOMOL"
  version: "1.0.0"
  services: ["google_maps_mcp"]
  icon: "https://static.oomol.com/logo/third-party/google_maps_mcp.svg"
---

# Google Maps MCP

Operate **Google Maps MCP** through your OOMOL-connected account. This skill calls the `google_maps_mcp` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected Google Maps MCP. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "google_maps_mcp" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "google_maps_mcp" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `compute_routes` — Compute routes, distance, and duration without turn-by-turn navigation. Pass addresses directly without resolving them first. DRIVE results may include a retrievalToken valid for 10 minutes for search_along_route. Display route attribution.
- `lookup_weather` — Look up weather, air quality, and pollen. Explicitly select capabilities. Use the location's local date and hour; omit both for current conditions. Daily air quality returns the day's hourly series. Preserve each domain's attribution. Out-of-range domains may be omitted when other requested domains succeed.
- `resolve_maps_urls` — Resolve up to 20 Google Maps single-place URLs, including share links, to Place IDs. Check failedRequests for partial failures and use the returned saveToMapsUrl to save or share successful places.
- `resolve_names` — Resolve up to 20 specific place names or addresses to Google Maps Place IDs. Category searches and unspecified chain names are unsupported. Check failedRequests for partial failures and use the returned saveToMapsUrl for sharing. Do not resolve first when the next tool already accepts addresses.
- `search_along_route` — Find places along a route with summaries and detour comparisons. Every request uses Pro billing. Prefer a prior DRIVE route's retrievalToken when available. Display attribution from each result's place.
- `search_places` — Search Google Maps places with AI summaries and optional extended details. Include a location in textQuery or locationBias. Preserve and display returned place attribution.

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change Google Maps MCP state — confirm the exact payload and effect with the user before running.**
- **Actions tagged `[destructive]` remove or overwrite data — always confirm the target and get explicit approval first.**

## First-time setup

These are **one-time** steps — do not repeat them on every call. Run a step only when a command fails for the matching reason.

- **`oo: command not found`** — install the oo CLI (other platforms: <https://cli.oomol.com/install-guide.md>):

  ```bash
  curl -fsSL https://cli.oomol.com/install.sh | bash    # macOS / Linux
  ```

  ```powershell
  irm https://cli.oomol.com/install.ps1 | iex           # Windows PowerShell
  ```

- **Not signed in / authentication error** — sign in to your OOMOL account once:

  ```bash
  oo auth login
  ```

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — Google Maps MCP is not connected, or the connection expired or lacks a scope. Connect once (auth type: API key) at:

  ```text
  https://console.oomol.com/connections/google_maps_mcp
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- Google Maps MCP homepage: https://mapsplatform.google.com/
- API documentation: https://developers.google.com/maps/ai/maps-experience-agent-tools
