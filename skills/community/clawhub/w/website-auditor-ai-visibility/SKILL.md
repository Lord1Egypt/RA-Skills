---
name: website-auditor-ai-visibility
description: Check whether ChatGPT, Claude, Gemini, Perplexity, Microsoft Copilot and Google AI Overviews recommend a business, who they name instead, and what to fix first. Uses the Website Auditor MCP server. Use it when the user asks whether AI assistants recommend their business or website, why an assistant names a competitor and not them, or for an AI visibility (GEO or AEO) audit of their own site.
version: 1.0.0
argument-hint: "[domain]"
metadata:
  openclaw:
    homepage: https://website-auditor.io
    envVars:
      - name: WA_API_KEY
        required: false
        description: Website Auditor API key. Only the local npx install reads it. The hosted server uses sign-in and needs no key.
---

# Website Auditor: AI visibility audit

This skill checks whether AI assistants recommend a business. It uses the MCP server of [Website Auditor](https://website-auditor.io), which puts the questions a real customer would ask to ChatGPT, Claude, Gemini, Perplexity, Microsoft Copilot and Google AI Overviews, and reports which businesses the answers name. It also audits the site's security headers, broken links, performance, crawlability and markup.

It is for questions about the user's own website or business. It does not answer a consumer's request for a recommendation: "best caterer in Seattle" is the kind of question it measures, not one it answers.

## Connect the server

If the Website Auditor tools (such as `get_sample_audit` or `get_ai_visibility`) are not available, the server is not connected. Tell the user to add it one of these two ways, then stop.

- Hosted, with sign-in: add `https://claude-mcp.website-auditor.io/mcp` as a remote MCP server (streamable HTTP). The first protected tool call starts the sign-in.
- Local, with an API key: run `npx -y website-auditor-mcp` as a stdio MCP server with `WA_API_KEY` set to the user's key.

Setup, the tool list and the REST API are documented at [website-auditor.io/api](https://website-auditor.io/api). The server's source is at [github.com/SpikeyCoder/website-auditor-mcp](https://github.com/SpikeyCoder/website-auditor-mcp).

## Ground rules

- Use only what the tools return. Never invent a score, a competitor, a cited source or a price.
- A missing or null value means it was not measured. Say so. Never report it as 0.
- When a reply says a tool is not in the account's plan, relay its `summary` and the link it gives. Do not work around it.
- Ask before a call that uses the account's allowance or changes it. `run_audit` uses one audit of the daily quota. `compare_competitors` uses one audit for each competitor that has no recent audit. `track_site` uses a monitoring slot, and `untrack_site` removes one.
- `confirm_facts` records that the site's owner confirmed their business facts. Call it only after the owner has read the facts and said yes. Never confirm on their behalf.
- Never ask the user to paste a password or an API key into the chat.

## 1. See the shape of a report (no account)

Call `get_sample_audit`. It needs no account, no key and no network, and returns a complete report for `example.com` in the shape a real audit returns. Use it to show the user what they will get. Say plainly that it is a sample and not their site.

## 2. Check the user's own site

Ask for the domain if the user did not give one. A business name and a location are optional. They decide which customer question the check asks, so pass them when the user gives them.

1. Call `get_ai_visibility` with the domain. Keep the overall score (0 to 100), the result for each assistant, and the competitor named in the user's place.
2. If the reply has `sources`, read it. These are the pages the assistants read before answering, ranked by how many assistants agree on them. Rows marked `third_party` are directories and articles where a listing would put the business into the same answers. Rows marked `competitor` are a rival's own pages: context, not a place to get listed. If `sources` is absent, say the audit recorded no citation evidence. Do not say nothing cites the business.
3. For the technical side, ask, then call `run_audit`. Keep the category scores, the top issues and the report link.
4. Call `get_recommendations` for the ranked fixes.
5. If the user names competitors, ask, then call `compare_competitors` with their domains. If it had to skip some for quota, name the ones it skipped.

## 3. Ready-made fixes and monitoring

- `list_fixes` lists the fixes prepared for a tracked site. `get_fix_facts`, `confirm_facts`, `get_fix` and `check_fix` take the owner through one fix: show the facts, let the owner confirm them, hand over the finished block with its paste steps, then check the live site once it is added. Website Auditor does not change the site. The user or their developer applies each fix.
- `track_site` starts weekly monitoring. `get_changes` reports what moved between two checks that asked the same question. `get_monitoring_status` and `list_tracked_sites` show every tracked site.

## 4. Write the answer

1. **Do AI assistants recommend the business?** The overall score, then one line for each assistant: named or not named.
2. **Who is named instead.** The top competitor, and where they appear that the user does not.
3. **What the assistants read.** The top few `third_party` sources, when the reply has them.
4. **Site health.** The category scores and the top issues, when an audit ran.
5. **Fix first.** At most five actions, most impact first.

Give the report link when a tool returns one.

## Cost

`get_sample_audit` is free and needs no account. The other tools need a Website Auditor account, and most of them a paid plan: Pro is $49 a month as of December 2026. `check_upgrade_status` reports the account's current plan and uses no quota. If a tool's reply gives a different price or terms, the reply is right: relay it with its link.
