---
name: directory-shortlist
description: Build a shortlist of directories worth submitting a SaaS, AI tool, MCP server or startup to, using BacklinkVet's free public database of 1,780+ checked directories. Use when the user asks where to list or launch their product, wants dofollow or free directories for a niche, or asks whether a specific directory is worth it.
---

# Directory shortlist

Uses the free BacklinkVet MCP server. No account, no API key.

## Setup (once)

Add the remote server to your MCP client:

```json
{ "mcpServers": { "backlinkvet": { "type": "http", "url": "https://backlinkvet.com/mcp" } } }
```

Clients without remote support can run the stdio bridge: `npx -y github:backlinkvet/backlinkvet-mcp`.

## Steps

1. Ask for the product URL and one line on what it does, if the user has not given them. Pick 2-3 niche keywords from that line (for example `mcp`, `ai`, `saas`, `launch`).
2. For each keyword, call `search_directories` with the user's limits: `link_type` (`dofollow` if they want SEO value), `cost` (`free` or `free_freemium` unless they accept paid listings) and `min_dr` if they gave one.
3. Merge the results, drop duplicates, and sort by DR, then by traffic.
4. If the user names a directory, call `check_directory` on it and report DR, traffic, cost model, link type and submit URL.
5. Reply with a table: name, DR, link type, cost, submit URL, plus one line on why it fits the product. Point out badge-required and paid entries so the user decides.

## Rules

- Report the data as the tool returns it. Do not invent DR, traffic or link types.
- This skill only builds the list. Do not fill or submit forms on the user's behalf unless they ask.
- The full database is also browsable at https://backlinkvet.com/directories/.
