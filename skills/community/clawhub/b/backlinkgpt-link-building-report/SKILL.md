---
name: link-building-report
description: Prepare a read-only report only for an explicit BacklinkGPT link-building report request or a scheduled BacklinkGPT link-building report. Compare backlinks, outreach, deal costs, search performance and AI visibility. Recommend a source mix without changing workspace state or budgets.
metadata:
  version: "3.2.0"
  updated: "2027-01-01"
---

# Link-building report

A report answers five questions in this order: what did we win and what did it cost, is the pipeline healthy, did any of it move search, did it move AI answers, and what changes next week. One screen, numbers first, no filler. Every page named in the report carries its full metrics (domain rating, site and page organic traffic, AI citations of that exact URL), or "not measured".

**Nothing there yet.** In a chat, when this workspace has no outreach at all, the honest answer is one line: nothing has been sent yet, so there are no numbers. No outreach means all three: no engagements or attempts in `get_workspace_status`, no thread in `list_message_threads`, and no pitch in the `setup` / `first-campaign` drafts that is `sent`, `handed over` or `unclear`. Emails from the user's own mailbox never count in the first one. If there are any, say so and look for the answer in that mailbox first (`write-link-pitch` → `references/own-mailbox.md`). With no outreach the same message ends with an offer: "Shall I find a site that fits and write the first email now? It's free." On a yes load `backlinkgpt-onboarding`. A scheduled run only reports it.

Default window: the last 7 days against the 7 before. Monthly: the last 28 days against the 28 before (Search Console works best on 28-day windows).

## 1. Gather

Reading your own data is free.

- `get_workspace_status`: the prospect pool and links won. `get_balance`: current balance only. For scheduled routine spend, page through `list_agent_state_keys` with `namespace: "routine"` and `prefix: "run:"`. Read each distinct in-window `run:<YYYY-MM-DD>:<mode>:<HHmm>` key for every scheduled slot. Include legacy `run:<YYYY-MM-DD>:<mode>` records only for nonoverlapping runs. Read values with `get_agent_state` in that namespace. Sum numeric USD `spend` from completed runs only. If coverage is uncertain, a scheduled run is missing, unfinished or lacks a known charge, report "unmeasured". This excludes manual activity and other workspace spending.
- `get_outreach_kpis` twice, once per window: messages sent, prospects contacted, replies, reply rate, bounces, engagements started, links won. LinkedIn adds invites sent and accepted; quote the accept rate as given.
- `list_backlinks` with `view: "won"` and `sinceDays`: links won in the window; with `view: "won"` alone, every won link for the totals (DR, followed share, target page, price where recorded). Without a view it is the whole backlink profile, links the crawler found included.
- `get_authority_growth`: domain rating, referring domains and organic traffic over the window, with the days won links went live.
- Use the latest stored verification from `list_backlinks`. Mark missing or stale checks as unverified. Never run metered checks or infer a lost link from an unreachable page.
- Read `get_source_report` with `days: 30` for context only. Compare tagged prospects in section 3.
- `list_inbox_items` with the `inbox` view: anything still unanswered, with how long it has waited.
- `list_deals`: every deal and its stage (negotiating, agreed, invoice received, paid, awaiting placement, live), with the agreed and paid amounts. Spend comes from here, never from summing stored backlink costs (they can be empty or placeholders). `unpaidOnly` and `placementPending` give what is owed each way.
- With a sender connected: `list_engagements` for live sequences, and `get_outreach_history` for what went out.
- Pitches sent from the user's own mailbox and logged have no engagement, so no KPI, history or source comparison counts them. Read them with `list_inbox_items`, `mailbox: "sent"` (rows without an `engagementId`) and report them on their own line. Never read a zero in the KPIs as "nothing was sent" without this check.
- Search Console and Bing, from the tools below (or an export the user shares when they aren't connected). Without either, leave the Search section out and say why.
- The Search Console and Bing tools (free). Only the site as a whole compares two windows: `get_search_console_overview` and `get_bing_overview` with `days` set to the window return it and the window before (the default window ends on the last day Search Console has finalized, `finalThrough`, or on Bing's newest stored day, since both run a few days behind; a Search Console site without recent impressions reads zeros, not an old busy period, and when the Bing overview has a `note`, pass it on: Bing has reported nothing for weeks). Pages come as their current numbers only: `list_search_console_pages` with `pageUrl` per target page (the stored last 28 days) and `list_bing_pages`. `list_search_console_queries` and `list_bing_queries` are the site's queries, not split by page: never present them as a target page's queries or a page's trend. The one per-page before and after is `list_search_console_link_impacts`, for what each won link did to its target page. Quote its `reading` as given: `measured` and `baseline_clipped` (a shorter baseline that won't fill in) are settled, `partial` will still move, and `low_volume`, `not_enough_data`, `no_search_data`, `before_history`, `not_tracked` and `too_early` are not results. Not connected: they say so in `connection.message` or `note`; pass it on.
- AI visibility, when set up: `get_ai_visibility_overview` for both windows (share of answers naming the brand, per engine, competitors' share), and `list_ai_visibility_link_impacts` for what won links did to the answers citing their pages. Quote its `reading` as given; `too_early` and `low_volume` are not results. Answers without a live web search are reported apart.

## 2. Read the numbers honestly

- **Reply rate** is per prospect contacted, counted once however many messages follow. Compare windows of equal length.
- **Search impact** lags. A new link usually shows in Search Console after 2 to 8 weeks, if at all. Report movement on the pages that won links, never claim a link caused it, and name other likely causes (a content update, seasonality, a Google update) when you know them.
- **One week is noisy.** With fewer than 20 prospects contacted, say the sample is small instead of drawing conclusions.
- **Lost links**: a link that disappears within weeks of a paid placement is a deal problem, not an SEO one. Flag it for the user with the thread, and whether payment went out.

## 3. Compare sources

Use `get_source_report` for context only. The stored source can group several methods or predate an agent's verdict.

1. Start with distinct `prospectUrl` values from `list_engagements` with a sent touch in the last 30 days. Look up only those pages using `list_prospects` with `query` set to the URL (use the domain for URLs over 120 characters and page to an exact URL match). Skip missing URLs and report coverage gaps. Group by recognized leading rationale tags from `find-link-targets` across all stored sources (for example `serp`, `competitor_intersection` or `search_console`). Show missing or ambiguous tags as unattributed by stored source, separate from rankings. Never infer a tag from source type alone.
2. Reuse those engagements and use engagement or conversation IDs for `list_deals`. Count distinct prospects contacted in the last 30 days, those with subsequent replies and those with verified wins in that window. Use dated histories and won backlinks to confirm outcomes. A paid deal alone does not establish a win. Do not guess from a domain match or double-count multiple contacts.
3. Flag tags with 20 or more contacts and no replies. Do not rank incomplete samples or tags with fewer than 10 contacts. Report cost per win only with attributable spend and actual wins. Mark unknowns unmeasured. Recommend changes without updating allocations.

## 4. Write the report

```markdown
# Link building, <site>: week of <date>

**Won**: <n> links (<n> followed), <n> live in total. **Replies**: <n> (<rate>% of <n> contacted, <up/down> from <rate>%). **Spent**: <links paid> on links, <USD or unmeasured> on scheduled routine data.

## Wins
| Page | DR | Site/mo | Page/mo | AI citations | Target page | Followed | How (paid, swap, earned) | Price |
| ... |

## Pipeline
- Contacted: <n> new prospects, <n> follow-ups sent, <n> bounced
- Replies waiting: <n> (oldest <hours> h)
- Deals: <n> negotiating, <n> agreed, <n> awaiting placement, <n> paid and not live

## Search
Site: <clicks> clicks (<vs prev>), <impressions> impressions, average position <position>, <dates> (Search Console); Bing <clicks> clicks (<vs prev>).

| Target page | Clicks, last 28 days | Impressions | Avg position | Links won (all time) | Link impact (reading) |
| ... |
<one sentence on what moved, with the lag caveat when relevant>

## AI answers
Brand named in <x>% of answers (<vs prev>), <engines>. Links with an AI reading: <page: reading, lift>.

## What worked
<the source comparison in two lines>

## Needs you
- <payments to make, institutions or fees to decide, lost paid links, competitors to classify>

## Next week
- <sourcing mix, target pages to push, anything to change in the workspace profile>
```

Keep it under a page. Leave a section out when it has nothing in it. Numbers as they come from the tools, rounded sensibly; no estimates presented as data.

## 5. Deliver

Return the report in the current private chat by default. For scheduled reports, use only the private destination the user explicitly approved for that job (chat, Slack DM, Telegram DM or email to the user). If the recipient or permission is unclear, hold delivery and ask. Never send to third parties or shared channels. Leave agent state, report dates and budgets unchanged.
