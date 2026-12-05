---
name: share-of-voice
description: Read a domain's AI share of voice from Rankwise and explain what moved. It reads the latest share of voice snapshot and its history, the competitor leaderboard, the per-question citations, and the citations won and lost in the last 30 days. Use it when the user asks how often AI engines mention their brand, how they compare with competitors in AI answers, or whether their AI visibility went up or down.
argument-hint: "[domain]"
---

# Share of voice

This skill explains a domain's AI share of voice from one Rankwise workspace. It uses the Rankwise MCP server from this plugin and needs a signed-in workspace. It only reads, unless the user asks for a fresh snapshot.

If the Rankwise tools (such as `get_workspace` or `check_ai_crawler_access`) are not available, the Rankwise MCP server is not connected. Tell the user to add `https://tryrankwise.com/api/mcp` as a remote MCP server and sign in with Rankwise, then stop.

## Ground rules

- Use only measured numbers from the tools. Never estimate a share for a competitor or an engine that Rankwise did not measure.
- A snapshot of `null` means share of voice was never measured. Say so. Never report it as 0%.
- If a tool answers `isError`, tell the user the reason and the link it gives.
- `refresh_share_of_voice` buys new data. Ask the user before you call it, and send a new UUID as its `idempotency_key` (the same key again on a retry).
- Write in short sentences, in the active voice. Do not use em dashes.

## Steps

1. Call `get_workspace`.
2. Call `list_domains`. If there is more than one domain, ask which one.
3. Call `get_share_of_voice` with its `domain_id`. Keep the share of voice, the brand's own citations and mentions, the capture date, the competitor leaderboard and the earlier snapshots.
4. Call `list_citations` with the `domain_id`. Count, per engine, the questions where the engine cites the brand. An engine that failed to answer is not a lost citation: leave it out.
5. Call `list_visibility_events` with the `domain_id` and `since` set to 30 days ago. Keep the citations won and lost.

## Write the readout

1. **The number.** The share of voice, the date it was captured, and the change since the earliest snapshot. With one snapshot, say there is no trend yet.
2. **Against competitors.** The top five on the leaderboard with their share, and where the brand sits.
3. **Per engine.** One line per engine: how many tracked questions cite the brand.
4. **What moved.** The citations won and lost in the last 30 days, each with its question and engine.
5. **Next.** At most three actions. For content gaps, offer the `content-plan` skill. For site problems, offer the `ai-visibility-audit` skill.

## Fresh snapshot (ask first)

`refresh_share_of_voice` uses no Rankwise credits, but it buys new data, so call it only when the user asks for a fresh number and agrees. When a snapshot is less than 12 hours old it returns that one instead, because the source index lags by days.
