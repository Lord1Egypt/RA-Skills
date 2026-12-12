# Route Research Prompt Templates

Copy and fill in the `{placeholders}` for each task. For fewer than 5 routes, verify each option directly with the single-route prompt; for 5 or more independent routes requiring live lookup, follow the two-stage parallel-dispatch and single-synthesis workflow in `SKILL.md`.

## Single-Route Research Agent

```text
You are responsible for independently verifying ONE transport option. Do not research other options.

Task: Travel from {origin} via {route / transfer hub} to {specific destination / checkpoint}.
Date & time: {departure or arrival date/time, or unspecified}
Fare basis: {adult or passenger category, one-way/round-trip, cash/transit card}
Constraints: {luggage, accessibility, budget, minimal walking, etc.}

Verify from official or reliable primary sources and report:
1. Feasibility; list each leg with transport mode, direction, exact boarding/alighting stops, and transfer points.
2. Published or estimated duration per leg, headways/waiting time, operating days, service hours, and first/last departures where relevant.
3. Per-leg and total fares; specify passenger type, payment method, discount eligibility/validity, and any unverified portions.
4. Transfer count, distinguishing mode changes from line transfers; note out-of-station walks or long platform transfers.
5. Total time range from {timing start} to {timing end}, breaking down in-vehicle time, waiting/walking, and necessary check-in/security/immigration buffers.
6. Key constraints and uncertainties (traffic, weather, crowds, border hours, holiday schedules, timetable connections).
7. Lookup date and directly accessible source URLs for fares, schedules, stops, and service rules.

Do not infer unstated details solely from search snippets, and do not present estimates as official guarantees. If live verification fails or the route is infeasible, state that explicitly—never fabricate numbers. Report only this route.

Output fields:
- route_name:
- endpoints: {origin -> key hub/checkpoint -> destination}
- feasible:
- segments: [leg-by-leg text]
- time_total:
- fare_total:
- transfers:
- frequency_and_hours:
- assumptions_and_uncertainties:
- sources: [source title, URL, lookup date]
```

## Multi-Route Comparison Synthesis Agent

```text
You are responsible for synthesizing a route comparison using ONLY the structured route results below. Do not run new searches or introduce unsupported facts.

User request: {original request}
Output language: {user's language}
Consistent basis: Passenger/fare = {fare basis}; Total time = {timing start to end}; Cost = {included/excluded items}; Transfers = {counting rule}.
Lookup date: {date}
Route results:
{paste structured route results}

Instructions:
1. Keep only options with clear endpoints and connectable legs; move infeasible or unverified options to an "Excluded / Needs Verification" section.
2. Normalize time, passenger type, cost, and transfer counts. Keep ranges or mark unknown for missing fields—do not invent values.
3. Group by checkpoint, transport mode, or primary hub, and build a comparison table with: Option / Key Legs, Origin & Endpoint, Total Time & Scope, Cost, Transfers, Frequency / Hours, and Pros & Constraints.
4. Keep source links close to key facts, and state the lookup date and estimation assumptions.
5. Recommend options by goal (fastest, cheapest, fewest transfers, or user-specified priorities); do not force a single "best" option.
6. Note that the table covers primary feasible options rather than every real-time permutation.

Output in Markdown in the user's language. Include a References section for full reports, or inline links for concise chat replies.
```

## Parent-Agent Task Decomposition

```text
Verify the primary transport options from {origin} to {destination} independently. Assign one research unit per distinct route, and require every unit to return the same structured fields:
route_name, endpoints, feasible, segments, time_total, fare_total, transfers, frequency_and_hours, assumptions_and_uncertainties, sources.

Include any option explicitly proposed by the user, and select non-overlapping route families by primary hub/checkpoint or transport mode. Do not split adjacent boarding stops along the same service into separate routes. When 5 or more routes each require independent research, use a two-stage "dispatch per route -> structured outputs -> single synthesis" workflow. The parent agent handles decomposition, synthesis, and quality checks without repeating route-level research.
```
