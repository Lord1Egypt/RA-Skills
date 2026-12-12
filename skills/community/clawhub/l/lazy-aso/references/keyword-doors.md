
# App Store keyword doors

Most keyword advice ranks searches by popularity and difficulty scores. For a new app that is the wrong question. What decides whether you get in is **whether the search is still free as a name**. We call such a search a door.

## What the data says

Measured on 350,712 App Store searches in 87 countries, following 82,926 apps under six months old (March–October 2026), on everyday searches.

**1. A door works only through the name.** Engine verdict on the search, then a new app named with it vs not:

| Search | New app named with it: top 3 | Not named with it: top 3 |
|---|---|---|
| Door: nobody in the top 25 starts their name with it | **43%** | 5.6% |
| "Gap": weak top 10 (low median ratings, many weak apps) | 6% | 3.6% |
| Wall: several apps named with it | 12% | 3.4% |

The classic "gap" (find searches where the top 10 has few ratings) did no better than a wall. Popular tools still rank by it.

**2. Where the search sits in the name matters.** New apps with under 100 ratings in the top 25, everyday searches:

| Name | Top 3 | Top 10 |
|---|---|---|
| Exactly the search | 15.2% | 43% |
| Starts with the search, then more words | 9.1% | 36% |
| Search elsewhere in the name | 6.1% | 32% |
| "Brand: search" after a separator | 3.5% | 32% |
| Search not in the name | 2.9% | 27% |

**3. Competitors' ratings matter only once you have some.** Chance to reach the top 10, by the top-10 median ratings:

| Your app | median <30 | 30–99 | 100–999 | 1k+ |
|---|---|---|---|---|
| 0–9 ratings, not named with the search | 39% | 34% | 32% | 31% |
| 10–99 ratings, not named | 72% | 60% | 52% | 45% |
| 10–99 ratings, named | 97% | 90% | 82% | 77% |

So for a brand-new app, only the name moves the odds. For a live app with 10+ ratings, a low-median search is worth targeting in the subtitle and keyword field too.

## Demand comes first, and comes with winnability

Never show demand without winnability, or the reverse. Popularity 90 behind a wall of 40,000-rating apps is worth nothing. First place on a search nobody types is worth nothing too: call it a **position without traffic**.

Demand sources, best first:
1. Apple's official popularity (1–100) per country. Apple Ads shows it per keyword. **5 is the floor**: many searches with real traffic show 5. Treat 5 as "unknown", not "zero".
2. App Store autocomplete: proves a phrase exists, nothing about volume.

Say "no measurement" when there is none.

## Workflow

1. Read the project to learn what the app does.
2. List 10–20 searches a person would type for that job, in each target country's language. Plain, short phrases.
3. For each search and country, count apps that start their name with it and apps that have it mid-name:
   ```
   python3 <skill>/scripts/name_check.py "sky map" --country us
   ```
4. Get demand where you can (Apple Ads popularity, or the user's data).
5. Show the full table, one row per search and country:

| Search | Country | Demand | Named with it (top 25) | Mid-name | Top-10 median ratings | Results | Verdict |
|---|---|---|---|---|---|---|---|

   The verdict is one of: **door** (0 named), **narrow** (1–2 named), **wall** (3+ named), **no traffic** (door, but no demand).
6. Place them:
   - the best door goes **first in the name**;
   - the next in the subtitle;
   - the rest in the 100-character keyword field, without repeating words already in the name or subtitle.
7. A name taken in one country is often free in another. Suggest localizing the name per country, in every language that country uses.

## Rules

- Don't recommend a "Brand: keyword" title as a keyword play. It ranks like no keyword.
- Don't use other companies' brands in the name, subtitle or keywords (guideline 2.3.7).
- If the app is live, warn that renaming can lose positions it already holds.
- Results with only 2–3 apps ("#2 of 2") are empty rooms, not wins.

