---
name: weekly-content-optimizer
description: Run a weekly content optimization loop on a TikTok, Instagram Reels or YouTube Shorts account using Buzzlytics data. Compares winners vs flops, reads full transcripts on breakouts, checks comment questions, and drafts next week's hooks and scripts. Use when the user says "optimize my content", "what should I post next week", "why are my views down", "diagnose @account", or "reverse-engineer my best posts".
---

# Weekly content optimizer

Turn an account's recent performance into a concrete next-week content plan backed by winners-vs-flops data, full spoken scripts and real audience questions.

## Steps

1. Call `whoami` once to confirm the connected workspace and remaining unlocks.
2. Call `diagnose_content` for the target account (`handle` and `platform`, `window_posts: 30`, `count: 5`).
   - If the account is missing or `stale` is true, tell the user and offer `refresh_creator` (1 unlock) before drawing conclusions.
3. Call `get_post_deep_dive` on the top 2 to 3 winning `post_id`s from `diagnose_content` (and 1 flop if helpful) to read the full spoken transcripts, captions, duration, saves and share rates.
4. Call `get_comments_report` for the creator to see existing audience questions, objections and talking points. If no report exists, mention `analyze_comments` and its unlock cost (do not run it without approval).
5. If the user named 1 to 3 niche competitors, call `diagnose_content` on them to compare winning lengths, timing and opening hooks.
6. Deliver a tight weekly optimization brief:
   - **Baseline & delta:** median views, breakout count (>=2x median), flop count (<=0.5x median), and snapshot date.
   - **Winners vs flops:** exact differences in median length, share rate, comment rate, posting day/UTC hour and opening hook structure.
   - **3 things to stop doing:** each backed by a specific flop post and its numbers.
   - **5 ready-to-shoot hooks & concepts for next week:** each tied to a proven winner pattern or real comment question, with target length and opening line.

## Guardrails

- Cite the snapshot date (`snapshotAt`) next to numbers.
- Public metrics measure attention, not revenue or conversions.
- Frame every recommendation as a hypothesis to test next week, never a guaranteed view count.
- Never spend unlocks without asking first.
