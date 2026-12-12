
# App niche check

Most app ideas die for a reason you can see in ten minutes: Apple rejects the category, nobody searches for it, the name is taken everywhere, or the "unique feature" is already in the top apps. Check all five before anyone writes code.

These gates come from building and launching a portfolio of apps. Each one exists because skipping it cost a whole app at least once.

## The gates, in order

Stop at the first gate that fails, and say which one.

### 1. App Review: is the category allowed at all?
Guideline 4.3(b) names categories Apple calls saturated: **dating, flashlight, sound effects, wallpaper, simple timers, fortune telling**. Fortune telling covers tarot, horoscopes, astrology readings, Korean saju and panchang. A new app here is likely to be rejected as spam however good it is, unless it is clearly something else, and that framing has to survive into the actual product and paywall, not just the plan. One minute, and it can kill the idea outright.

### 2. Demand: do people search for it?
- Best source: **Apple's official popularity** (1–100) for the search in that country. Apple Ads shows it per keyword. Its floor is 5, and many searches with real but modest traffic sit on that floor, so **a 5 is "unknown", not "dead"**.
- App Store autocomplete shows that a phrase exists. It does not show how often it's typed. Use it to list candidate searches, never as proof.
- Write "no measurement" when you have none. Don't turn missing data into "no demand".

### 3. A free name: is there a door?
A door is a search where **no app in the top 25 starts its name with it**. A new app named with that search lands in the top 3 far more often:

| Other apps already named with the search | New app in top 3 |
|---|---|
| 0 | 53% |
| 1 | 27% |
| 2 | 22% |
| 3–4 | 10% |
| 5+ | 3% |

A name taken in the US is often free in other countries and languages. Check several. `references/naming.md` covers the per-name check.

### 4. Difference: is your feature really missing?
Don't declare a differentiator; look for it. Run the scan with the feature words and read the counts:

```
python3 <skill>/scripts/niche_scan.py "habit tracker" --country us --feature widget --feature "apple watch"
```

If most of the top 25 already mention it, it isn't a difference. Find another, or drop the idea.

### 5. Do newcomers survive?
A weak top 10 (few ratings) means two different things: nobody serves the niche, or everyone who enters dies. The scan separates them: `entered_last_12_months` against `of_them_over_100_ratings` and `of_them_in_top10`.

- Many entries a year, almost none past 100 ratings → it's an equilibrium, not a vacuum. Small market or bad monetization.
- Few entries, a weak top 10 → a real opening.
- New apps do get in: in our scan, 28% of search results in 87 countries had an app under six months old in the top 10, and 67% of those had fewer than 10 ratings.

## Output

One table per country:

| Gate | Result | Evidence |
|---|---|---|
| 4.3(b) | pass / fail | category |
| Demand | number / no measurement | source |
| Door | free / 1–2 named / taken | count of apps starting with the search |
| Difference | real / already in N of 25 | feature counts |
| Newcomers | opening / equilibrium | entered vs past 100 ratings |

Then one line: **go**, **change** (what to change: name, country, feature) or **drop** (which gate).

## Rules

- Never call a niche "promising" when demand is unmeasured and only the name is free. A first place on a search nobody types is a position without traffic.
- Ratings count is not competitor strength. Gate 5 is.
- Don't use other companies' brands as searches to name after (guideline 2.3.7).

