---
name: general-transport-planner
description: "Plan and compare point-to-point transport routes across public transit, walking, cycling, driving, taxi/ride-hailing, ferry, and cross-border options. Use when comparing feasible routes, travel time, fares, transfers, service frequency, accessibility, or luggage constraints with sourced, dated comparisons and recommendations."
license: MIT
metadata:
  author: cow chan
  repository: https://github.com/cowcfj/workhorse-ai-skills
---

# General Transport Planner

## Goal

Identify the primary feasible transport options from a specified origin to a clear destination, and compare travel time, cost, transfers, and service frequency on a consistent basis. Clearly separate source-verified facts from estimates, and state the lookup date and key uncertainties.

**Output language:** Always respond in the user's language, including table headers, labels, and recommendations.

### When NOT to Use
- Multi-day travel itineraries or sightseeing schedules.
- Booking, purchasing, or modifying tickets on the user's behalf.
- Live turn-by-turn navigation.

## Workflow

1. **Scope the trip.** Confirm origin, destination, departure or arrival date/time, passenger fare type, budget, and constraints (luggage, accessibility, late-night travel, minimal walking). If unspecified, default to an adult one-way trip during regular hours and state your assumptions; only ask clarifying questions when a missing detail would materially change the recommendation.
2. **Verify destination granularity.** Distinguish between cities, districts, transit hubs, border checkpoints, and exact street addresses. When only a broad area is given, list distinct hub/checkpoint options rather than presenting station-arrival time as door-to-door time. Separate local last-mile transport when needed.
3. **Enumerate primary options.** Compare genuinely connectable route families and include any option the user explicitly proposed. Merge duplicates that only differ by adjacent boarding stops along the same service. State that the list covers primary feasible options rather than every real-time permutation.
4. **Verify facts from primary sources.** Prioritize government transport authorities, transit operators, stations/checkpoints, and official journey planners. Verify direction, boarding/alighting stops, operating days, headways, first/last departures, fares, discounts, disruptions/diversions, and border procedures. Use the latest available data for dynamic details, and open source pages rather than relying solely on search snippets.
5. **Estimate end-to-end duration.** Break down in-vehicle/sailing time, waiting, transfer walking, check-in/security/immigration, and final walking before giving a total time range. Mark unpublished travel times as estimates. Apply the same timing boundaries and buffer assumptions across all options.
6. **Calculate total cost.** List per-leg and total fares with currency, passenger category, one-way/round-trip basis, payment method (cash/transit card), discount eligibility, and whether tolls, booking fees, parking, luggage fees, cross-border shuttles, or local last-mile transit are included. Apply discounts only after verifying eligibility and validity windows. Use ranges for dynamic or unverified prices—never invent exact numbers.
7. **Count transfers consistently.** Count every vehicle/mode change or service-line switch as 1 transfer (including rail-to-rail line transfers). Do not count in-station walking, fare gates, or border walkways as extra transfers, but note long or out-of-station walks. Split "mode changes" and "line transfers" if helpful.
8. **Compare and recommend.** Tailor recommendations to practical goals (fastest, cheapest, fewest transfers, most reliable, late-night, luggage/accessibility). Rank only options that share the same endpoint and timing basis; explain how live traffic, crowds, or headways can shift the outcome.
9. **Pre-delivery check.** Verify leg continuity and direction, hub/checkpoint names, fare arithmetic, transfer counts, operating days, what total time includes, and inline citations. Give concise answers in chat; deliver a structured Markdown report for complex multi-option comparisons.

## Data & Estimation Principles

- **Public transit:** Prioritize transport authorities and operator timetables, fare tables, route pages, and service alerts. Report headways or first/last departures and note weekday/weekend/holiday differences.
- **Road & walking:** Use mapping services for route comparisons, distances, and live-traffic estimates; note sensitivity to traffic, weather, walking pace, and closures. Check accessibility and sidewalk constraints for walking legs.
- **Cross-border:** Treat each border checkpoint as a distinct endpoint. Verify opening hours, passenger clearance location, crossing mode (e.g., co-located or separate immigration checkpoints, shuttle buses, through-trains, checkpoint feeders), and connections on both sides against official border/checkpoint notices. Never rely on outdated checkpoint status.
- **Air, long-distance rail, and ferry:** Separate scheduled transit duration from check-in, security, boarding, and terminal/pier transfer buffers.
- **Marking estimates:** Distinguish published travel times, routing-tool estimates, and added waiting/walking/queue buffers. State clearly what the total time covers, and avoid false precision (minute-exact totals that hide variance).
- **Citations:** Place source links near key facts (fares, schedules, stops, operating hours, service rules) and state the lookup date. When sources are missing or conflicting, preserve a range and explain why.
- **Fallback when live lookup fails:** If web access is unavailable or an official page cannot be fetched (e.g., SPA forms, anti-bot walls, or CAPTCHA), do not fabricate exact fares or headways. Mark affected fields as "unverified / live check required", link to the official lookup portal when known, and record the gap under uncertainties.

## Output Format

When comparing options, use this default table (translate headers into the user's language and adjust columns as needed):

| Option / Key Legs | Origin & Endpoint | Total Time & Scope | Cost | Transfers | Frequency / Hours | Pros & Constraints |
|---|---|---|---:|---:|---|---|

Group rows by checkpoint, hub, or mode when comparing multiple endpoints. Follow the table with brief goal-based recommendations. Place citations near relevant facts with the lookup date. For detailed reports, output Markdown with a `References` section; do not add unrequested formats.

## Multi-Route Research Orchestration

When comparing **5 or more** independent routes that each require live lookup and judgment, use a two-stage **parallel research → single synthesis** workflow:

1. **Dispatch per route:** Assign one independent research unit (e.g., parallel subagents) per route, returning the same structured fields: `route_name`, `endpoints`, `feasible`, `segments`, `time_total`, `fare_total`, `transfers`, `frequency_and_hours`, `assumptions_and_uncertainties`, and `sources`.
2. **Single synthesis:** Consolidate all structured outputs in one synthesis step to produce a consistent comparison table and recommendations.
3. **Separation of roles:** The parent agent handles decomposition, synthesis, and quality checks—do not duplicate route-level research already delegated to subagents. Handle fewer than 5 routes or purely mechanical calculations directly.

## Reference Files

- `references/source-and-estimation.md` — Source hierarchy, estimation rules, and transfer-counting conventions.
- `references/route-research-prompts.md` — Copyable prompts for single-route verification, multi-route synthesis, and parent-agent decomposition.
- `templates/route-comparison.md` — Markdown report template for detailed comparisons.

## Common Pitfalls

- Confusing administrative districts, stations, checkpoints, piers, airports, and final street addresses.
- Listing only in-vehicle time while omitting waiting, out-of-station transfers, check-in, immigration, or last-mile walking.
- Presenting waiting or border-clearance estimates as official guarantees.
- Deducting discounts without verifying eligibility or validity windows.
- Mixing unstated local transit or cross-border feeder fares into totals.
- Assuming "passes through station X" means a specific service stops there; verify direction, operating days, and first/last departures.

---

> Part of [Workhorse AI Skills（牛馬技能）](https://github.com/cowcfj/workhorse-ai-skills) by cow chan.
