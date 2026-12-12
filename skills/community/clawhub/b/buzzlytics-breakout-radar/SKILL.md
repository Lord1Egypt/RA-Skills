---
name: breakout-radar
description: Scan a Buzzlytics project of competitors or creators to detect recent breakout posts outperforming their own creator's median views, inspect full transcripts, and propose formats to adapt early. Use when the user says "what is breaking out this week", "scan my competitors", "find rising formats", "run breakout radar", or "what is working in my niche right now".
---

# Breakout radar

Catch outlier posts across a tracked project while the format is still early, unpack why they spread, and turn them into concrete adaptations.

## Steps

1. Call `list_projects` and find the project the user named (or ask which project to scan if they have several).
2. Call `detect_breakouts` with `project_id`, `days: 14` (or the user's requested window, e.g. `7`), `min_multiple: 2.0`, `limit: 15`.
   - Note `staleAccountsCount`. If many accounts are stale, offer `refresh_project` (1 unlock per account) only if the user wants up-to-the-minute numbers.
3. Call `get_post_deep_dive` on the top 3 breakout posts to read their full auto-caption transcripts, captions, duration, music and share rates.
4. Present the breakout brief:
   - **Ranked breakout table:** creator, platform, views, multiple of their median, share rate, posted date and link.
   - **Top 3 teardowns:** exact opening hook, pacing/payoff structure from the full transcript, and why viewers shared or commented.
   - **3 adaptations to ship this week:** tailored to the user's product or voice before the format saturates.

## Guardrails

- Always report both raw views and `multipleOfMedian` so small-account breakouts are judged fairly.
- Cite the snapshot date (`snapshotAt`).
- Never spend unlocks without asking first.
