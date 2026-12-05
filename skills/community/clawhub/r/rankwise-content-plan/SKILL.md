---
name: content-plan
description: Build a content plan from a Rankwise workspace. It reads Search Console clicks and impressions, the ranked content opportunities (questions AI engines answer without citing the brand), the uncited tracked questions and the Content Planner, then proposes the next articles and adds them to the planner only after the user agrees. Use it when the user asks what to write next, how to get cited by AI engines more often, or to plan the next month of articles.
argument-hint: "[domain or topic]"
---

# Content plan

This skill turns measured gaps into a short list of articles, then puts the ones the user picks into the Rankwise Content Planner. It uses the Rankwise MCP server from this plugin and needs a signed-in Rankwise workspace. If the user has no workspace yet, run the `ai-visibility-audit` skill instead: its claim link opens a workspace with their domain already added.

If the Rankwise tools (such as `get_workspace` or `check_ai_crawler_access`) are not available, the Rankwise MCP server is not connected. Tell the user to add `https://tryrankwise.com/api/mcp` as a remote MCP server and sign in with Rankwise, then stop.

## Ground rules

- Every proposed article traces back to a measured gap: an opportunity, an uncited question, or a page that earns impressions. Never invent a search volume, a ranking, a difficulty score or a competitor claim.
- A value of `null` means Rankwise has not measured it. Say so. Never report it as 0.
- If a tool answers `isError`, tell the user the reason and the link it gives.
- Ask the user before you call any tool that changes the workspace or spends credits or a plan allowance. In this skill that means `add_keywords`, `create_brief`, `approve_brief`, `generate_article`, `refresh_opportunities` and `dismiss_opportunity`. Say what the call does and what it costs, then wait for a yes.
- A tool that spends needs an `idempotency_key`. Make a new UUID for each new action (run `uuidgen` if you have a shell), and send the same key again if you retry that action.
- Nothing in this skill publishes. Publishing is one explicit `publish_article` call per article, and only when the user asks for that article by name.
- Write in short sentences, in the active voice. Do not use em dashes.

## 1. Read the workspace

1. Call `get_workspace`, then `get_plan_and_credits`. Note the credit balance and what one approved brief costs.
2. Call `list_domains`. If there is more than one domain, ask which one.
3. Call `get_search_console_summary`. It gives the last 28 days of clicks and impressions and the best articles by clicks. If `connected` is false, tell the user that Search Console is not connected yet and carry on with the AI data. This summary has no per-query rows, so do not claim query-level findings from it.
4. Call `list_opportunities` with `limit: 10`. Each opportunity has a topic, its queries, and demand, gap and feasibility scores. Skip one that already has a brief or an article.
5. Call `list_questions` with the `domain_id`. Keep the questions marked `not_cited`.
6. Call `get_planner` and `list_keywords` so you do not propose a keyword that is already planned, being written or published.
7. Call `list_briefs` with `status: "draft"` so you do not draft a brief that already exists. Offer an existing draft instead of a new one.

## 2. Propose the plan

Show the user a short plan before you write anything to the workspace:

1. **Where traffic comes from today.** Clicks, impressions and the top articles from Search Console, if connected.
2. **The gaps.** The uncited questions and the top opportunities, each with its scores.
3. **Proposed articles.** At most eight, best first. For each: a working title, the target keyword, the article type (how_to, explainer, comparison, reference or listicle), and the gap it closes.
4. **Already covered.** Keywords in the planner that match a gap, so the user sees the plan is not a duplicate.

## 3. Write to the workspace (ask first)

Offer these steps one at a time and wait for a yes before each:

1. **Add to the planner.** `add_keywords` with the keywords the user picked, each with its `article_type`. It is free: Rankwise drafts each article when its planner day comes, under the workspace's own settings. Keywords already planned are skipped.
2. **Draft a brief.** `create_brief` with `title`, `topic`, `intent`, `target_queries` and `tracked_domain_id`. A draft brief costs nothing.
3. **Write now.** `approve_brief` or `generate_article` spend credits. Call `get_plan_and_credits` first, tell the user the cost (for `generate_article`: 1 credit for short, 2 for medium, 3 for long, 4 for comprehensive), and call it only when the user names the article to write. Send an `idempotency_key`.

`refresh_opportunities` uses paid search and AI data and runs at most once every 10 minutes per workspace. Call it only when the user asks for fresh opportunities.
