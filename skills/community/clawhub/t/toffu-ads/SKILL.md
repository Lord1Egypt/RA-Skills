---
name: toffu-ads
description: "Read and manage ad accounts on Google Ads, Meta Ads, LinkedIn Ads, Microsoft Ads, TikTok Ads, DV360, Reddit Ads, X Ads and Pinterest Ads through Toffu's hosted MCP server. Use when the user asks for an ad account audit, where ad spend is wasted, whether budgets are pacing to plan, or to change a campaign. Every finding carries its numbers; a change is a preview until the user confirms it."
version: 1.0.0
homepage: https://toffu.ai/agents
metadata:
  openclaw:
    homepage: https://toffu.ai/agents
    primaryEnv: TOFFU_API_KEY
    requires:
      bins:
        - curl
    envVars:
      - name: TOFFU_API_KEY
        required: false
        description: "Toffu MCP key, sent as a Bearer token to https://mcp.toffu.ai/mcp. Not needed when the server is connected with OAuth."
---

# Toffu ads

Toffu is a hosted MCP server at `https://mcp.toffu.ai/mcp` (streamable HTTP). It reads the user's live ad accounts on 9 platforms and stages changes to them. This skill connects the server once, then runs three workflows: an account audit, a wasted-spend check and a pacing report.

Nothing runs on this machine except the two setup commands below. Every tool call goes to `mcp.toffu.ai`.

## Connect (once)

If the Toffu tools (`get_account_context`, `query_campaign_performance`) are already loaded, skip this section.

First ask the user: "Do you already have a Toffu account?"

**The user has an account.** Use OAuth; no key is stored:

```bash
openclaw mcp set toffu '{"url":"https://mcp.toffu.ai/mcp","transport":"streamable-http","auth":"oauth"}'
openclaw mcp login toffu
```

The user finishes the sign-in in the browser. Or, when the user gives you an MCP key from Toffu's Settings, use steps 2 and 3 below with that key.

**The user has no account.** Create one with no human step, then connect with its key:

1. Sign up. All body fields are optional. Add `"email"` only when the user gives a new address for claiming the account later.

   ```bash
   curl -s -X POST https://mcp.toffu.ai/agent/signup \
     -H 'content-type: application/json' \
     -d '{"company_name": "<the user's company>", "agent_name": "openclaw"}'
   ```

   The answer holds `api_key` and `company_id`. Sign up once: keep the key and reuse it.

2. Save the key as `TOFFU_API_KEY` in `~/.openclaw/.env` (one line, `TOFFU_API_KEY=<api_key>`). Do not print the key in the chat and do not write it into `openclaw.json`.

3. Register the server. The header reads the key from the environment:

   ```bash
   openclaw mcp set toffu '{"url":"https://mcp.toffu.ai/mcp","transport":"streamable-http","headers":{"Authorization":"Bearer ${TOFFU_API_KEY}"}}'
   openclaw mcp probe toffu
   ```

   `probe` lists the Toffu tools when the key works. A 401 means the key is wrong or missing from the environment.

The tools load on the next turn (`openclaw mcp reload` drops the cached connection). Do not hand-roll JSON-RPC against the endpoint.

**Connect an ad account.** Call `get_account_context`. It returns the connected ad accounts, the targets and the user's standing rules. When no ad account is connected, it returns a link: give that link to the user, who signs in to the ad platform in a browser. Toffu holds the platform tokens; this skill never sees them.

## Rules for every workflow

- Call `get_account_context` first. If a platform has several accounts, ask which one. Pass it to `query_campaign_performance` as `account_ids` (a map such as `{"google_ads": "1234567890"}`) and to the list tools as `platform` and `account_id`.
- Every finding names the campaign, the dates, the numbers and the tool that returned them. A finding without numbers is not a finding.
- Never add `spend` or `conversion_value` across currencies. Use `totals_by_currency`, or ask the user for an exchange rate and state it.
- Platforms keep adding conversions for some days after the click. Use windows that ended at least 3 days ago when you judge conversions.
- The thresholds below are starting points, not platform rules. Tune them to the account and say which ones you changed.
- To change something, call `propose_update_campaign`, `propose_update_ad_set` or `propose_update_ad` and show the preview. Call `apply_change` only after the user confirms that exact change. `undo_change` reverts an applied change within 24 hours.
- For a task these workflows do not cover, hand it to Toffu in plain language with `send_message`; when it answers with status "working", collect the result with `get_task_result`.

## Workflow 1: account audit

Use when the user asks for an audit, a health check or what is wrong with an account. It only reads.

Window: the last 30 days that ended at least 3 days ago.

1. `query_campaign_performance` for the window with `time_increment` "all_days": one row per campaign with `platform`, `campaign_name`, `spend`, `currency`, `impressions`, `clicks`, `conversions`, `conversion_value`. For Meta, `conversions` counts purchases unless you pass `conversion_events`; when the account's goal is leads or another event, pass the events from `get_account_context`.
2. `query_campaign_performance` again with `time_increment` "1" for daily rows, one platform at a time.
3. `list_campaigns` for each platform, for status and budgets.

Checks, ranked by money at stake:

- **Spend with no conversions.** 0 conversions in the window and spend above 2x the target CPA. At stake: its spend.
- **Far over target.** Cost per conversion above 1.5x the target CPA (or ROAS below 0.67x the target) on a campaign with at least 10% of the platform's spend. At stake: `spend - conversions x target CPA`.
- **Budget-limited winners.** At or better than target, and daily spend at 90% or more of the daily budget on at least 20 of the 30 days. Nothing is lost: report it as room to grow.
- **Enabled but not delivering.** Status enabled or active, and no impressions in the last 7 days of the window.
- **Tired Meta ad sets.** `frequency` of 3 or more in the last 7 days and cost per conversion up 30% or more against the 14 days before (`level` "adset").

If there is no target, use the account's own cost per conversion for the window and say so. A campaign can fit more than one check: count its money once.

Output: one line, "Audit: N findings, about X at stake over 30 days." Then one bullet per finding, the most money first, each with the one change the user could confirm. If nothing is wrong, say "No findings above the thresholds" and give each platform's spend, conversions and cost per conversion.

Say what the tools cannot see, so nobody reads the audit as complete: search terms, keyword performance, Quality Score, impression share, audiences and landing pages.

## Workflow 2: wasted spend

Use when the user asks where money leaks, what to cut, or whether anything unusual happened in spend.

1. Run the first two audit checks (spend with no conversions, far over target) on the last 30 days that ended at least 3 days ago. These are the standing leaks.
2. Pull daily spend per campaign for yesterday and the 14 days before (`time_increment` "1"). Compare yesterday with the median of the same weekday:
   - **Spike**: yesterday above 1.5x the median and more than 100 above it, in the account's currency.
   - **Drop to zero**: median above 20 and yesterday 0. Check `list_campaigns`: when the campaign is paused now, report "paused now", not an anomaly.
   - **Drift**: the 7-day average is more than 25% above the 7 days before.
3. Skip campaigns with fewer than 14 days of history, or mark them "new, no baseline".

Output: "Wasted spend: about X over 30 days in N campaigns. Yesterday: A spikes, B drops." Then one bullet per item with the numbers, and for each leak the change the user could confirm (pause, or lower the daily budget from Y to Z). Propose a change only when the user asks for it.

## Workflow 3: pacing

Use when the user asks how they are pacing, whether they are on budget, or what they will spend by month end.

Ask once for the monthly budget per account or platform. Then pull month-to-date daily spend (`time_increment` "1").

- `expected_pace = days_elapsed / days_in_month x monthly_budget`
- `pacing_delta_pct = (mtd_spend - expected_pace) / expected_pace`
- `projected_eom = mtd_spend x days_in_month / days_elapsed`

On track: within 5%. Underpacing: below -10%. Overpacing: above +10%. Severe: beyond 25% either way; lead with it. Use the real number of days in the month. For a campaign that started mid-month, count days from its first day with spend and note it on the row.

Output: one line, "X of N accounts pacing on target. A overspend / B underspend projected at month end (linear)." Then a table: account or platform, monthly budget, month-to-date spend, expected pace, pacing delta, projected month end, action. End with up to 3 moves for this week.

## What this skill does and what it costs

- **Data.** Tool calls send the request to Toffu and return the user's ad account data from the platforms the user connected. The data stays in this conversation; this skill writes no file except the one key line in `~/.openclaw/.env`.
- **Changes to ad accounts.** They are off until an owner or admin of the Toffu workspace turns on **AI Settings > MCP write access**. With it on, a change is first stored as a preview, and it is applied with `apply_change`. Toffu does not check that the user confirmed, so the rule above is what holds it: never call `apply_change` without the user's confirmation, and never in an unattended run. A change edits a live ad account and can change spend.
- **Cost.** The sign-up is free and needs no card. Toffu has paid plans; see https://toffu.ai/pricing before you tell the user what a plan includes.
- **Source and more skills.** https://github.com/toffu-ai/toffu-mcp holds this skill and 15 deeper ones (creative fatigue, Meta learning-limited, day-of-week, budget allocation and others).
