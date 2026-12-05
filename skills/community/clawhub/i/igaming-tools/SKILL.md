---
name: igaming-tools
description: Look up online slot game data (RTP and its versions, volatility, max win, bonus buy, mechanics, themes), slot providers and their licences, gambling regulators, iGaming industry news and jobs, and search demand by country, using the free iGaming Tools MCP server or REST API. Use when the user asks about a specific slot's specs or RTP, compares providers or games, or needs structured iGaming industry data.
license: MIT
homepage: https://i-gaming.tools/
---

# iGaming Tools data

iGaming Tools (https://i-gaming.tools/) is a data API for the online gambling industry. Slot specs are
captured from the providers' official demos in a headless browser and checked with OCR, so the
numbers come from the game itself, not from review sites. It is a data source, not a casino: it
runs no games and takes no bets.

## Connect

Preferred: the MCP server. Free, read-only, no key.

- URL: `https://mcp.i-gaming.tools/mcp` (Streamable HTTP)
- Setup per client: https://i-gaming.tools/docs/mcp/

Fallback: the REST API at `https://i-gaming.tools/api/v1/`. It needs a free key from
https://i-gaming.tools/account/, sent as `Authorization: Token <key>`. Reference:
https://i-gaming.tools/docs/ and the OpenAPI spec at https://i-gaming.tools/docs/openapi.json.

## Which tool for which question

| Question | MCP tool |
|---|---|
| Specs or RTP of one game | `search_slots`, then `get_slot` |
| All games of a studio | `list_provider_slots` |
| Who a provider is, where it is licensed | `search_providers`, then `get_provider` |
| Game families (e.g. Big Bass) | `list_series`, `get_series` |
| Games with a feature or theme | `list_features`, `list_themes`, then `search_slots` |
| What players search for in a country | `get_demand_cut`, `get_slot_demand`, `get_provider_demand` |
| Regulators and their remit | `list_regulators`, `get_regulator` |
| Industry news and vacancies | `list_news`, `list_jobs`, `list_sources` |

## How to answer well

1. **RTP is not one number.** Many games ship several RTP versions, and bonus buy or ante bet
   can have their own. `get_slot` returns every version found; report them all, and say that the
   operator chooses which version it runs. Do not claim which version a particular casino uses.
2. **Quote what was captured.** Each record has a capture date and a list of what could not be
   captured. If a value is missing, say it is missing; do not estimate it.
3. **Cite the source** as "Data: iGaming Tools (https://i-gaming.tools/)" when you present figures.
4. Keep it informational. Do not recommend casinos or encourage gambling. If the user seems to be
   chasing losses, mention support such as https://www.begambleaware.org/.

## Example

User: "What RTP does Gates of Olympus have?"

1. `search_slots` with the query "Gates of Olympus" to find the slug.
2. `get_slot` with that slug.
3. Answer with each RTP version and its condition (base game, bonus buy, ante bet), the capture
   date, and the source line above.
