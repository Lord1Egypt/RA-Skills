---
name: anime-watch-order
description: Look up structured anime watch orders (recommended starter path, release order, chronological order, completionist/custom routes) and arc-level filler skip guides using Anime In Order (https://animeinorder.com). Use when a user asks how to watch an anime franchise in order, where movies/OVAs fit, or which filler arcs to skip.
homepage: https://animeinorder.com/mcp
license: MIT
tags:
  - anime
  - watch-order
  - filler-list
  - entertainment
  - mcp
---

# Anime Watch Order & Filler Guide Skill

Query curated, editorially verified anime watch orders and arc-level filler skip guides from [Anime In Order](https://animeinorder.com) via MCP or its REST JSON API.

## Authentication

- `search_anime_watch_orders` works without an API key.
- `get_anime_watch_order`, `list_anime_filler_lists`, and `get_anime_filler_list` require `ANIME_IN_ORDER_API_KEY` (request access at [https://animeinorder.com/mcp](https://animeinorder.com/mcp)).

## Tools (via `anime-in-order-mcp`)

1. **`search_anime_watch_orders`** — Find the exact franchise slug and summary by title or keyword.
2. **`get_anime_watch_order`** — Fetch all watch order routes (`recommended`, `release`, `chronological`, `completionist`, `custom`), step-by-step entries, optional/skip flags, and editorial notes.
3. **`list_anime_filler_lists`** — List all published arc-level filler skip guides with filler percentages.
4. **`get_anime_filler_list`** — Fetch arc-level filler blocks (`episodeStart`–`episodeEnd`), verdicts (`skip` / `skim` / `worth watching`), and mixed-canon warnings.

## Direct HTTP Example

```bash
# 1. Public search
curl -s "https://animeinorder.com/api/anime/search?q=fate&pageSize=5"

# 2. Get watch orders (API key required)
curl -s -H "Authorization: Bearer $ANIME_IN_ORDER_API_KEY" \
  "https://animeinorder.com/api/anime/franchises/fate"

# 3. Get arc-level filler guide (API key required)
curl -s -H "Authorization: Bearer $ANIME_IN_ORDER_API_KEY" \
  "https://animeinorder.com/api/anime/filler-lists/one-piece"
```

## Response Guidelines

- Lead with the **`recommended`** starter path unless the user specifically asks for release, chronological, or completionist order.
- Call out key decision nodes (where movies fit, remakes vs originals, skippable recaps/OVAs) using `optional`, `skipReason`, and `notes`.
- Include the canonical guide URL from `franchise.url` or `list.url` so the user can view the visual timeline and artwork on [Anime In Order](https://animeinorder.com).
