---
name: creator-cpm-optimizer
description: Audit a Buzzlytics video dashboard's creator payouts by effective cost per 1,000 views (CPM), split the roster into keep/coach/replace tiers, and discover underpriced hidden-gem replacement creators. Use when the user says "optimize my creator roster", "which creators are worth the money", "audit campaign CPM", "who should I cut or renew", or "find better UGC creators for this campaign".
---

# Creator CPM optimizer

Reallocate creator and clipping spend based on real delivered views per dollar, then source high-outlier replacements from Buzzlytics' creator index.

## Steps

1. Call `list_video_dashboards` and locate the campaign/dashboard the user named.
2. Call `get_video_dashboard_report` and `get_creator_payouts` for that dashboard.
3. Compute effective CPM (amount owed / views * 1,000) and post consistency for every creator on the roster.
4. Split creators into three clear actions:
   - **Scale / Renew:** lowest CPM and highest consistent views.
   - **Coach:** mid-tier creators with upside (call `diagnose_content` on 1 to 2 of them to identify which hook or length worked best).
   - **Pause / Replace:** bottom 20% on effective CPM or missed deliverables.
5. Call `discover_creators` (`sort: "outlier"`, `ugc_only: true`, `brand_safe_only: true`, `has_contact_email: true`, plus matching `platform`, `niche` and `max_followers` for budget fit) to surface 5 underpriced replacement candidates.
6. Deliver a crisp reallocation table (keep, coach, replace) with exact CPMs and the 5 replacement picks (handle, followers, recent median views, outlier score, contact email if available).

## Guardrails

- Never invent deal rates or CPM targets; use the numbers returned by `get_creator_payouts` or supplied by the user.
- Buzzlytics calculates payout amounts; it never sends money.
- Cite snapshot dates and flag stale dashboards before finalizing cuts.
