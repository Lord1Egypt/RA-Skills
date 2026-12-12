
# App name check

Most apps that launch to zero downloads are named after an idea. People search for what an app does. Your job: find a search that fits the app, is free as a name, and put it first.

## The rules

Measured on 350,712 App Store searches in 87 countries, following 82,926 apps under six months old. Shares are of new apps in the top 25 with under 100 ratings, on everyday searches. Full research: https://lazyaso.com/research/new-app-names

| Name | Top 3 | Top 10 |
|---|---|---|
| Exactly the search | 15.2% | 43% |
| Starts with the search, then more words | 9.1% | 36% |
| Search elsewhere in the name | 6.1% | 32% |
| "Brand: search", after a separator | 3.5% | 32% |
| Search not in the name | 2.9% | 27% |

1. **Put the search first.** `Sky Map - Star Tracker`, not `Stellar: Sky Map`. "Brand: keyword" does about as much as no keyword.
2. **Pick a name nobody else starts with.** Top 3 by other apps named with it: 0 → 53%, 1 → 27%, 2 → 22%, 3–4 → 10%, 5+ → 3%.
3. **Watch apps with it mid-name.** On a free name, new apps with 0–9 ratings: 0 such apps → 64.8% top 3, 1 → 49.2%, 2+ → 22.6%.
4. **Ratings aren't the gate.** 67% of new apps in a top 10 had fewer than 10 ratings, 39% had none.
5. **Don't spend time on screenshot count or update frequency to climb.** Neither moved position. Make screenshots to sell the install.
6. **Go to other countries.** A name taken in the US is often free elsewhere. Translate the name for each, in every language that country uses.

## Workflow

1. Read the project to learn what the app really does. Don't ask if you can find it.
2. Write 5 to 10 searches a person would type for that job, in the language of each target country. Short, plain phrases.
3. Check each with the script, per country:
   ```
   python3 <skill>/scripts/name_check.py "sky map" --country us
   ```
   It returns `starts_with_it`, `mid_name`, `call` and the apps it found. It reads Apple's public iTunes Search API, top 25 results.
4. Drop what has 3+ apps starting with it. Keep names with 1–2 as lower-odds options. Rank the rest by how well they describe the app.
5. Write the listing:
   - **Name, 30 characters:** the search first, reading like a name.
   - **Subtitle, 30 characters:** the next most important phrase.
   - **Keywords, 100 characters:** comma separated, no words already in the name or subtitle.
   - **Description, up to 4,000 characters:** what it is, who it's for and what only it does, in plain sentences. AI assistants retell it when they recommend apps.
6. Don't use other companies' brands (App Review guideline 2.3.7).
7. If the app is live, warn the user that a rename can lose positions they already hold.

