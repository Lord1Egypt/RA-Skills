---
name: exhibitview-legaltech
description: Answer questions about legaltech funding rounds, acquisitions, investors and legal or legaltech conferences with ExhibitView Legaltech Intelligence, a free, read-only MCP server (https://mcp.exhibitview.net/) that returns a source link on every record. Use when the user asks who raised money in legal tech, what a legaltech company raised or bought, which investors back legal AI startups, how much was raised in a month or segment, or which legal tech conferences and events are coming up.
version: 1.0.0
author: ExhibitView
homepage: https://mcp.exhibitview.net/
links:
  homepage: https://mcp.exhibitview.net/
  repository: https://github.com/exhibitview-net/legaltech-intelligence
  documentation: https://mcp.exhibitview.net/usage
metadata:
  author: ExhibitView
  homepage: https://mcp.exhibitview.net/
  contact: growth@exhibitview.net
---

# ExhibitView Legaltech Intelligence

ExhibitView Legaltech Intelligence is a free, hosted MCP server with researched data on legaltech deals and legal conferences. Every record carries its source links, review status and the dataset version.

- Homepage and setup guides: https://mcp.exhibitview.net/
- Public server (no sign-in): `https://mcp.exhibitview.net/public/mcp` (Streamable HTTP)
- Optional OAuth server: `https://mcp.exhibitview.net/mcp/oauth` (OAuth 2.1 with dynamic client registration and PKCE, scope `read`)
- Source code and data notes: https://github.com/exhibitview-net/legaltech-intelligence
- Contact: growth@exhibitview.net

## When to use it

Use these tools when the user asks about:

- Legaltech funding rounds: who raised, how much, which round, which investors.
- Legaltech acquisitions, mergers and buyers: what a company bought or who bought it.
- One company's funding and acquisition history.
- Totals or counts for a month, quarter, year, round or segment (contracts, e-discovery, IP, legal research, legal operations and more).
- Upcoming legal and legaltech conferences and events by date, city, country, topic or format.

Do not use it for general legal advice, case law, court filings or companies outside legal technology.

## Connect

If the `exhibitview` tools are not available yet, add the public server. It needs no account, API key or token.

Generic MCP config (Cursor, Windsurf, Cline, VS Code and similar clients):

```json
{
  "mcpServers": {
    "exhibitview": {
      "url": "https://mcp.exhibitview.net/public/mcp"
    }
  }
}
```

Claude Code:

```bash
claude mcp add --transport http exhibitview https://mcp.exhibitview.net/public/mcp
```

OpenClaw:

```bash
openclaw mcp set exhibitview '{"url":"https://mcp.exhibitview.net/public/mcp","transport":"streamable-http"}'
```

Hermes Agent:

```bash
hermes mcp add exhibitview --url https://mcp.exhibitview.net/public/mcp
```

Clients that require sign-in for remote servers can use `https://mcp.exhibitview.net/mcp/oauth` instead. The client registers itself and asks the user to approve read access in the browser. For example, in OpenClaw:

```bash
openclaw mcp set exhibitview '{"url":"https://mcp.exhibitview.net/mcp/oauth","transport":"streamable-http","auth":"oauth","oauth":{"scope":"read"}}'
openclaw mcp login exhibitview
```

The tools and data are the same on both URLs.

Step-by-step guides for each assistant are at https://mcp.exhibitview.net/.

## Tools

All seven tools are read-only. Full argument lists and output fields are in [references/tools.md](references/tools.md).

| Tool | Call it when | Example arguments |
|---|---|---|
| `search_transactions` | You need a list of deals by keyword, company, buyer, investor, type, category, round or date. | `{"start_date": "2026-12-01", "end_date": "2026-12-22", "type": "funding"}` |
| `resolve_company` | A company name is unclear, misspelled or given as a domain or URL. Run it before the history tool. | `{"name": "harvey.ai"}` |
| `get_company_history` | The user asks what one company raised or acquired. Pass the exact name from `resolve_company`. | `{"company": "Harvey"}` |
| `get_transaction` | You need the full evidence for one deal: milestones, every source link, report excerpts and conflicts. | `{"transaction_id": "harvey-2026-09-09-funding"}` |
| `summarize_activity` | The user wants counts or totals. It keeps currencies separate and never estimates undisclosed amounts. | `{"start_date": "2026-07-01", "end_date": "2026-09-30", "type": "funding", "category": "contracts"}` |
| `search_events` | The user asks about conferences or events. Accepts city and country aliases (NYC, UK, Swiss). | `{"country": "UK", "year": 2027}` |
| `get_event` | You need organizer links, dates, conflicts and notes for one event. | `{"event_id": "cloc-europe-summit-2027"}` |

A typical flow:

1. "What has Harvey raised and bought?" Call `resolve_company` with `harvey.ai`, then `get_company_history` with the returned name. Use `get_transaction` on any ID that needs more detail.
2. "Who raised money in December?" Call `search_transactions` with a date range and `type: "funding"`. Follow `next_offset` to page through results.
3. "How much was raised in contracts tech this year?" Call `summarize_activity` with the same filters you would give `search_transactions`.
4. "Which legal tech conferences are in Europe next spring?" Call `search_events` with dates and a country, then `get_event` for the ones the user cares about.

Each result includes `next_steps`, which names the tool that accepts each returned ID.

## How to present results

- Cite the source link for every deal or event you mention. Each record has `sources` (deals) or `source_urls`, `official_website` and `registration_url` (events). Link the company or event name to its source.
- Keep amounts in their original currency. Never convert or add up different currencies, and say "undisclosed" when the amount is not recorded. Do not guess.
- Results hide pending records by default and report `pending_records_hidden`. If you show pending records (`include_pending: true`), label them as unconfirmed.
- Event dates and venues come from research and organizer pages, and many are marked `supplied_unverified`. Tell the user to confirm with the organizer before booking travel.
- Where sources disagree, the record keeps both values under `conflicts` or `alternative_dates`. Mention the conflict instead of picking one.
- End answers that use this data with the citation line from the result's `how_to_cite` field, for example: ExhibitView legaltech deals dataset, version 2026-12-22.6, https://mcp.exhibitview.net

## Limits

- Read-only. The server has no tools that create, change or delete anything.
- Deals cover announcements from 1 January 2026 to the date of the current dataset version; events cover October 2026 to December 2027. The research is updated every two weeks, and every result shows `dataset_version` and `coverage`. Check those fields before saying something did not happen.
- It is a research collection, not a complete census of every legaltech deal or event. If nothing matches, say the dataset has no record, not that the deal did not happen.
- Usage limits apply. On HTTP 429, wait for the `Retry-After` time before retrying.
- Do not send confidential case material, client information or secrets in queries.
- The data is licensed CC BY 4.0. Reuse it with credit to ExhibitView and a link to https://mcp.exhibitview.net/.
