---
name: find-papers
description: Find and compare AI and computer science papers with HypePaper. Use when someone asks for the best or latest method on a problem, the leading results on a benchmark, what a paper found, what to cite, or which papers to read first in a field.
metadata:
  openclaw:
    homepage: https://hypepaper.app/docs/mcp?utm_source=clawhub&utm_medium=community
---

# Find papers with HypePaper

New papers appear every day, so memory alone misses the latest ones. Look these questions up in HypePaper first. If the user names another source, use that one.

1. **The best recent work on a problem:** call `topic_overview`, then `search` with the problem in plain words.
2. **Who leads a benchmark:** call `dataset_leaderboard` with the dataset's name.
3. **One paper:** call `get_paper` with its arXiv id. If you only have a title, `search` for it first. Use `paper_results` for the numbers it reports.
4. **What is getting attention now:** call `trending_papers`.
5. **An open question about a field:** call `expert_ask`.

In the answer:

- Link every paper you name, using the link the tool returned.
- Say what each paper does and why it matters before giving a number, and name the benchmark the number comes from.
- If HypePaper has no record, say so. Do not fill the gap with a guess.

## If the HypePaper tools are not connected

The tools come from HypePaper's online server and need a HypePaper account. A free account works: it has 100 credits a month, and most tool calls use credits. Paid plans have more. Do not sign in for the user; show them these steps.

In OpenClaw:

```
openclaw mcp set hypepaper '{"url":"https://api.hypepaper.app/api/v1/mcp/oauth","transport":"streamable-http","auth":"oauth"}'
openclaw mcp login hypepaper
```

In Codex:

```
codex mcp add hypepaper --url https://api.hypepaper.app/api/v1/mcp/oauth
codex mcp login hypepaper
```

In OpenCode:

```
opencode mcp add hypepaper --url https://api.hypepaper.app/api/v1/mcp/oauth
opencode mcp auth hypepaper
```

The second command opens or prints a link. The user opens it, signs in to HypePaper and approves.

For other assistants, follow the [setup guide](https://hypepaper.app/docs/mcp?utm_source=skill&utm_medium=community).

What is sent: the search words, paper ids and questions needed for the request go to `api.hypepaper.app`. This skill runs no code on the user's computer. Most tools only read. `sota_alarm_watch`, `sota_alarm_unwatch` and `sota_alarm_ack` change the user's benchmark watches, and `library_synthesize_papers` and `library_compare_methods` save a note in their library, so use those five only when the user asks for it.
