---
name: viral-manager
description: Find the Instagram Reels and TikToks going viral in a niche or among tracked competitors, explain why a post worked, list trending sounds, and run content production (brief a creator, follow the edit, deliver the video) with Viral Manager. Use when the user asks what is going viral, why a Reel or TikTok worked, what to film next, which sounds are trending, or to assign and follow content for creators.
---

# Viral Manager

Viral Manager tracks the Instagram and TikTok accounts a user chooses, flags the posts that beat the account's usual reach, explains why they worked, and runs the production that follows. Use it through the `viral-manager` command line (below), the REST API (`POST https://viral-managers.com/api/v1/<tool>`, OpenAPI at https://viral-managers.com/openapi.json) or the remote MCP server `https://viral-managers.com/api/mcp`.

## Access

- The user already has an account: ask for an API key (Settings > API and MCP in the app), then `npx viral-manager login vm_...`. Or set `VIRAL_MANAGER_API_KEY`.
- No account: `npx viral-manager trial` gives a free 7-day read-only key (Discovery preview and trending sounds). Tell the user what it includes before relying on it.
- Pay per call, no plan: `POST https://viral-managers.com/api/agent/credits?amount=10` (HTTP 402, Machine Payments Protocol) gives a key with a prepaid balance: $0.01 per Discovery page or analysis read, $0.15 per new post analysis. `npx viral-manager credits` shows prices and balance. Paying needs the user's approval.
- Paid plans for agents: `GET https://viral-managers.com/api/agent/subscribe` lists them; buying one needs the user's approval (HTTP 402, Machine Payments Protocol).

Every command prints JSON. Errors come with an `error` code and a `message` that says what to do.

## Common tasks

1. **Morning review: what went viral?**
   `npx viral-manager viral --limit 10` (the user's watchlist), then `npx viral-manager discovery --sort multiplier --limit 10` (across niches). To poll, keep the `next_since` of `viral` and pass it back with `--since`.
2. **Why did this post work?**
   `npx viral-manager analysis <post_id>` for a post already in Viral Manager. For any other link: `npx viral-manager analyze <url>` (1 daily AI credit on a plan, $0.15 with pay per call; the analysis is asynchronous, read it back with `analysis` a minute later).
3. **What to film next, with which sound?**
   Combine the top posts of the niche (`discovery --niche fitness`) with `npx viral-manager sounds --niche fitness`.
4. **Brief a creator.**
   `npx viral-manager call list_models`, then `npx viral-manager call create_assignment --json '{"post_id":"...","models":["<creator name or id>"],"admin_note":"..."}'`.
5. **Follow production.**
   `npx viral-manager assignments --status in_progress`, details with `npx viral-manager call get_assignment --assignment-id <id>`.

`npx viral-manager tools` lists every tool; `npx viral-manager call <tool> --json '{...}'` runs any of them with the arguments documented in the OpenAPI.

## Presentation rules

- Always give the post's `url` when you mention a post.
- `multiplier` is how many times the account's usual reach a post did: write it as x22.4, nothing else.
- Download links are short-lived: share them as they are, do not store them.
- Destructive tools (deleting assignments, folders, accounts) need the user's explicit confirmation first.

## When something is missing

If the user needs something no command offers, run `npx viral-manager feedback "<what the user wanted and what was missing>"`. The Viral Manager team reads every message.
