---
name: clipping-payouts
description: Calculate what each clipper or creator in a Buzzlytics project earned over a period at a per-1,000-views rate, rank the leaderboard, and prepare a payout sheet. Use when the user says things like "who do I owe for July", "run clipper payouts at $1.50 per 1k", "clipping leaderboard this week", "payout report for my clip campaign", or "how much did each clipper make".
---

# Clipping payouts

Prepare a payout report from tracked views. Buzzlytics calculates amounts; it does not send money. The user pays through their own bank, payroll or payment provider.

## Before you start

- The project. Call `list_projects` and match the name. Ask if it is ambiguous.
- The window. Ask for the payout period (for example "July 1 to July 31"). Do not assume one for a payout.
- The rate per 1,000 views. Only use a rate the user states. If they have tiers, caps or minimums, write them down and apply them after the report, showing your math.

## Steps

1. Call `get_payout_report` with `project_id`, `start_date`, `end_date` and `rate_per_1k`.
2. Call `get_leaderboard` for the same window to rank accounts by views gained.
3. If the user asks about specific clips, call `get_top_posts` for that account (`sort: "recent"` or `"views"`).
4. Present:
   - A table: account, platform, views gained in the window, amount owed.
   - The total owed and the rate and window used.
   - Anything that needs a human check: accounts with 0 tracked videos, very large jumps, accounts added mid-period.
5. If the user applies caps, minimums or bonuses, show the adjusted table next to the raw one.
6. Offer a live leaderboard link. If the user wants it, call `share_project_dashboard` and tell them first that anyone with the link can view it.
7. End with the dashboard `url` on its own line, or with the table ready to paste into a spreadsheet if the user did not want a link.

## Guardrails

- State the window, rate and data timing: amounts are based on public view counts Buzzlytics recorded for tracked videos in the window.
- Never initiate, schedule or promise a payment. Never ask for bank or card details.
- Never invent a rate, bonus, cap or cut-off. Use only what the user gives you.
- Round money to 2 decimals and say whether you rounded per account or on the total.
- If views look inflated (sudden spikes on one clip), flag them for review. Do not accuse anyone of fraud.
- End with the shareable link or the paste-ready table.
