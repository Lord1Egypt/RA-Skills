---
name: get-started
description: The first job after Rankwise is connected. It reads the workspace, the site's Google Search Console results and its AI visibility, then names the 3 articles the site should publish first and offers to add them to the content plan. Use it right after the user connects Rankwise, or when they ask what Rankwise can do for their site.
---

# Get started with Rankwise

This skill shows the user what Rankwise does with their own data, in one short session. It reads first and changes nothing until the user says yes.

If the Rankwise tools (such as `get_workspace` or `check_ai_crawler_access`) are not available, the Rankwise MCP server is not connected. Tell the user to add `https://tryrankwise.com/api/mcp` as a remote MCP server and sign in with Rankwise, then stop.

## Ground rules

- Use only what the tools return. Never invent a search volume, a ranking, a click count or a citation.
- A value of `null` means Rankwise has not measured it. Say so. Never report it as 0.
- If a tool answers `isError`, tell the user the reason and give the link it returns.
- Ask before any tool that changes the workspace or spends credits. In this skill that is `add_domain` and `add_keywords`. Both are free, but they change the workspace.
- Write in short sentences, in the active voice. Do not use em dashes.

## 1. Read the workspace

1. Call `get_workspace`. Note the workspace name, the user's role and the scopes of this connection.
2. Call `list_domains`. If there is no domain, ask the user for their site, then add it with `add_domain` after they agree. If there is more than one, ask which one.

## 2. Read the results

1. Call `get_search_console_status`. If Search Console is not connected, say so once, give the connect link from the result, and go on with the AI data.
2. If it is connected, call `get_search_performance` for the last 28 days. Keep the clicks, the impressions and the pages that earn them.
3. Call `get_scorecard` with the `domain_id`. Keep the composite score and the two weakest dimensions.
4. Call `list_citations` with the `domain_id`. Keep the questions no AI engine cites the site for, and the sites the engines cite instead.
5. Call `get_planner`, so you do not suggest a topic that is already planned or written.

## 3. Name the first 3 articles

Pick 3 topics. Each one comes from a measured gap:

- a query where the site already shows in Search Console but outside the top 10,
- a question AI answers do not cite the site for, or
- a topic a competitor wins in the citations.

For each topic, call `find_competing_pages` with its main query. Drop a topic when a page of the site already ranks for it, and suggest improving that page instead.

Show the user one line per article: a working title, the target keyword and the gap it closes.

## 4. Offer the next step

Offer to add the 3 keywords to the content plan with `add_keywords`. It is free. Rankwise writes each article on its planner day, with the workspace's own writing settings. Call it only after the user says yes.

Then tell the user what else they can ask for: a full content plan (the `content-plan` skill), an AI visibility audit (`ai-visibility-audit`), or a share of voice readout (`share-of-voice`).
