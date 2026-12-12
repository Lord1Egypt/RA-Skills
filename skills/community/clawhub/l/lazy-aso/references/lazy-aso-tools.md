# Lazy ASO tools: which one for which job

When the Lazy ASO MCP server is connected, its tools appear in the agent as `lazy-aso` tools. They work on Apple's official search lists for 87 storefronts and on the user's own App Store Connect account.

## Research

| Job | Tool |
|---|---|
| What people search in a country | `top_searches`: Apple's official top searches with demand 1–100 |
| Every search containing some words (the whole monthly list, not just 500) | `find_searches` |
| Searches whose name is still free, sorted by top-10 chance | `doors` |
| One search in depth: demand, who is named with it, the call, the top-10 chance | `keyword` |

Each result carries `call` (go / maybe / skip) and `call_why`. Say the call and its reason first. `top10_chance_pct` is the share of zero-rating apps named with that search that reached the top 10. Demand is not in it.

## The user's apps

| Job | Tool |
|---|---|
| Apps tracked | `my_apps` |
| Daily positions, 30-day history, competitors | `app_ranks` |
| Searches next to the app it doesn't track yet | `new_keywords` |
| Searches to put at the start of the name | `name_advice`, then record keep/drop with `save_name_review` |
| Start tracking searches | `track_keywords` |
| Saved keyword ideas | `board` |

## Listing (reads App Store Connect live)

| Job | Tool |
|---|---|
| Current name, subtitle, keywords per localization | `current_listing` |
| Localizations the app doesn't have yet | `missing_localizations` |
| Measure a proposed listing: what it loses and gains | `check_listing` |
| Save the agreed version | `save_draft` |
| Write it to App Store Connect | `upload_draft`: dry run first, then `apply=true` with the confirm code after the user says yes |
| Put the old values back | `undo_upload` |

## Screenshots, A/B tests, prices

| Job | Tool |
|---|---|
| Current screenshot sets | `screenshots` |
| Replace screenshot sets | `upload_screenshots`, undo with `undo_screenshots` |
| Product Page Optimization tests | `ab_tests`, `create_ab_test` (draft only), `ab_test_action` (submit or start, after the user says so) |
| Price plan from competitors and purchasing power | `pricing_plan`, `pricing_competitors` |
| Write prices | `set_prices`: dry run, then confirm. Undo with `undo_prices` |

## Brands

A search that is another app's name is hidden or capped at maybe. If the user knows better, `mark_brand` / `mark_not_brand` saves it.

## Safety

Every tool that writes to App Store Connect works in two steps: a dry run that shows exactly what changes, then the write with a confirm code. Show the user before → after and wait for a yes. Nothing ever submits a version for review.
