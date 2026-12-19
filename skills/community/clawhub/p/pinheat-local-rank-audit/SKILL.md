---
name: local-rank-audit
description: Audit where a local business ranks on Google Maps with PinHeat. Use when the user asks how a business shows up on Google Maps, why it doesn't rank in part of town, who beats it on the map, or wants a local SEO check for a keyword such as "dentist" or "plumber near me".
---

# Local rank audit with PinHeat

A Google Maps rank depends on where the searcher stands. PinHeat runs the same search from a grid of points around
the business and records the rank at each point, so the answer is a map, not one number. Explicit instructions from
the user take priority over this skill.

## 1. Find the business (free)

Call `find_business` with the name and city, plus the street for a chain, and the two-letter country code.

- One match: use it.
- Several matches: show them (title and address) and ask which one. Never guess between branches.
- No match: ask for the exact name on the Google Maps listing.

## 2. Agree the scan before spending

`run_scan` spends points: one per grid point. Say the cost and wait for a yes.

- Keyword: the search a customer types, without the city ("dentist", not "dentist Austin"). Ask if unclear.
- Grid: 3x3 (9 points) for a first look, 5x5 (25) or 7x7 (49) for a real audit.
- Spacing: 1 km for a city business, 0.5 km in a dense centre, 3 to 5 km for a service area. For a service-area
  business with no storefront, pass `center` at the middle of the area it serves.
- Pass the `find_business` match to `run_scan` unchanged.

## 3. Read the result

Results take 1 to 5 minutes. Call `get_scan` with the id; if `status` is still `running`, wait and call it again.

Report, in this order:

1. **Top-3 share**: points where the business ranks 1 to 3, out of all points. The map pack shows 3 businesses, so
   this is the number that brings calls.
2. **Where it is weak**: read `ranks` (rows north to south, each west to east; `null` = not in the top 100) and
   name the directions with poor or missing ranks, for example "drops below #10 east of the centre".
3. **Who wins instead**: the first competitors in the list, with how often they hold the top 3.
4. **The report link**, so the user can see the heatmap.

Don't promise causes. Distance from the searcher, the listing's category, reviews and the website all play a part.

## 4. Optional next checks

Offer these only when they fit the question, and say their cost first (`get_pricing` lists it):

- `check_review_pace`, then `get_review_pace`: reviews a month for the business against the businesses holding the top 3.
- `check_ai_answers`, then `get_ai_answers`: whether ChatGPT and Gemini name the business for "best <keyword> in <city>".
- For a rank check over time, run the same keyword, grid and spacing again later. Different settings can't be compared.

## Without an account

`get_scan` and `get_pricing` work without signing in, so anyone can read a shared scan by its id or
`pinheat.com/s/` link. Every other tool asks the user to connect a PinHeat account; new accounts get 100 free points.

## Links

- PinHeat: https://pinheat.com
- MCP server and setup: https://pinheat.com/docs/api#mcp
- Free 3x3 rank check, no account: https://pinheat.com/free-google-maps-rank-checker
- Pricing: https://pinheat.com/pricing
