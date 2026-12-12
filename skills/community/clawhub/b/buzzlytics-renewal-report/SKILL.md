---
name: renewal-report
description: Write a client renewal or monthly performance report from a Buzzlytics project, comparing this period with the previous one, and share a live dashboard link. Use when the user says things like "renewal report for <client>", "how did the campaign do this month", "month over month for my roster", "QBR for <client>", "what changed since last month", or "send the client a report".
---

# Renewal report

Turn a tracked Buzzlytics project into a clear period-over-period report the user can send before a renewal conversation.

## Before you start

- Find the project. Call `list_projects` and match the user's words to a project name. If more than one could match, ask.
- Agree the window. Default to the last 30 days. `get_project_report` compares the chosen window with the previous window of equal length.

## Steps

1. Call `get_project_report` with `project_id` and, if the user gave dates, `start_date` / `end_date` (YYYY-MM-DD).
2. Call `get_leaderboard` for the same window (`limit: 10`) to name the top accounts.
3. Call `get_project_roster` when you need follower counts, engagement rates or snapshot dates per account.
4. For the top 1 to 3 accounts, call `get_top_posts` (`sort: "views"`, `limit: 5`) so the report can point to specific posts.
5. Write the report in chat:
   - Headline: total views gained this window vs the previous window and the change in percent (`changePct`). State both date ranges.
   - Winners and laggards: accounts with the biggest gains and drops, with their numbers.
   - Content that worked: the top posts, with a link and view count.
   - What to do next period: 3 concrete recommendations tied to the numbers.
6. Offer a live link. If the user wants one, call `share_project_dashboard` with `project_id` (and `title` if given). Tell the user first that this makes the dashboard viewable by anyone with the link.
7. End with the dashboard `url` on its own line.

## Guardrails

- Cite the window and snapshot dates. Say "views gained between <from> and <to>". Account-level stats come from snapshots taken at `snapshotAt`.
- Views gained is the growth in public view counts on tracked videos in the window. It is not reach, impressions, sales or revenue. Never present it as ROI or return on spend.
- If `changePct` is null or the previous window has no data (new project), say that there is no baseline yet instead of showing a percentage.
- Never invent budgets, CPMs, rates or campaign costs. If the user supplies spend, you may divide by views to show cost per 1,000 views, and label it as their input.
- If `videosCounted` is 0 for an account, call it out as "no tracked videos in the window" rather than "0 views".
- End with the shareable link, or explain why none was created.
