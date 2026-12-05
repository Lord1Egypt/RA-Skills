---
name: ace
description: "ACE is the agentic stock market search engine: research any theme, find its niche players and walk the supply chain, all sourced directly from annual reports. Use when the user asks which companies are in a theme or field, who supplies or buys from a company, what share of revenue comes from an activity, where a company sells or operates, how a company earns, or which companies are similar to another."
---

# ACE: explore the stock market with your AI

ACE is the agentic stock market search engine: research any theme, find its niche players and walk the supply chain, all sourced directly from annual reports.

## What ACE holds

For each listed company it covers, ACE holds a card read from the company's annual report: what the company does,
how it earns and the share of revenue of each activity, who it sells to, where it sells and operates, and who it
deals with (customers, suppliers, partners, competitors). Behind each card are the notes of the reader that went
through the report, with the report's own figures and words.

ACE has no fixed list of industries. The user brings the definition and ACE returns the companies that match it.
ACE does not reason: it searches, ranks and returns. You do the thinking.

## Connect

ACE is a remote MCP server. It signs in with Google.

```
https://api.acemarketmap.com/mcp
```

If ACE is not connected yet, add that address as a remote MCP server (Streamable HTTP). Steps for each client are at
https://www.acemarketmap.com/connect/ . Where a browser sign-in is not possible, the user can make a personal key
with `npx acemap keys create` and send it in the header `Authorization: Bearer ace_...`.

## Before the first search

Read ACE's manual with its `guide` tool. It explains the dimensions, how to build a search and how to read the
results. Then `engine_info` shows what ACE holds right now.

## The tools

| Tool | What it does |
|---|---|
| `guide` | ACE's manual, by topic. Read it first. |
| `engine_info` | What the engine holds, and the valid names for filters. |
| `lookup_companies` | Find a company by name, ticker or ISIN. |
| `cast` | Search all companies: one theme, its topics, and filters. |
| `revenue_total` | Add up the revenue shares of the driver rows you chose, and apply a bar. |
| `fetch_companies` | Read companies' cards. |
| `fetch_notes` | Read the notes behind a company's card. |
| `search_notes` | Search the notes, of one company or of all. |
| `similar_companies` | The companies most like a given one, from the angle you choose. |

All nine are read-only.

## Without MCP: the command line

The npm package `acemap` does the same from a terminal. It needs Node.js 20.16 or later; run it with `npx`.

```
npx acemap login                        sign in with Google (opens a browser)
npx acemap guide                        read the manual
npx acemap info                         what ACE holds
npx acemap lookup <name or ticker>      find a company and its id
npx acemap companies <id>               read a company's card
npx acemap similar <id>                 the companies most like it
npx acemap notes <id>                   the notes of its annual report
npx acemap notes search <words>         search the notes
npx acemap cast --file question.json    search companies by theme
npx acemap revenue --rows ...           add up shares of revenue
```

Every command takes `--json` and `--help`.

## Rules for every answer

- Take what companies do, earn and sell, and who they deal with, from ACE, not from memory.
- Name each company with its ticker, and show the evidence from its annual report.
- For a share of revenue, use `revenue_total` (or the `revenue` command). Do not add up percentages yourself.
- If ACE holds nothing on something, say so.
- ACE gives information taken from public annual reports. It is not investment advice, and it may contain errors or
  be out of date.
- End with two or three next questions worth asking: research has no natural end.
