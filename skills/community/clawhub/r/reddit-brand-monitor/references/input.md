# Input: batscrape/reddit-scraper

Checked on 2026-12-10 against the Actor's input schema (build 0.0.3). If a field is rejected, fetch
the live schema with
`apify actors info batscrape/reddit-scraper --input --json --user-agent batscrape-skills/reddit-brand-monitor 2>/dev/null`,
or without a token from `data.inputSchema`, a JSON string, in the output of
`curl -s -H "User-Agent: batscrape-skills/reddit-brand-monitor" https://api.apify.com/v2/actors/batscrape~reddit-scraper/builds/default`.

| Field | Type | Applies to | Meaning |
|---|---|---|---|
| `searchType` | `"posts"` or `"comments"` | the run | What to search: posts (threads), the default, or individual comments. One run searches one type. Comment results carry their parent post. |
| `keywords` | string[], required | the run | Search terms, at least one. Each runs a separate Reddit search across all subreddits. Use plain terms, without `#`. A run takes up to 1,000; the rest, and any keyword over 200 characters, are skipped with a warning. |
| `sort` | `"relevance"`, `"new"`, `"top"` or `"comments"` | the run | Result order: relevance (the default), newest, top (most upvoted) or most comments. `comments` is for post search only; comment search falls back to `relevance`, with a warning in the log. |
| `timeframe` | `"all"`, `"day"`, `"week"`, `"month"` or `"year"` | posts | Only posts from the past 24 hours, week, month or year. `all`, the default, means all time. Comment search ignores it. |
| `maxItemsPerQuery` | integer ≥ 0 | each keyword | The cap per keyword. Empty means 100; `0` removes it, up to 5,000. It is a ceiling, not a target. Post search ends at about 250 results per keyword and sort order. |
| `maxItems` | integer ≥ 0 | whole run | The overall cap across all keywords. `0` or empty means unlimited, so always set it. |
| `customMapFunction` | string (JavaScript) or `null` | every item | An optional `(object) => object` that reshapes each item. Leave it out to store items unchanged. Never use it to filter: the input form warns that accounts doing so may be banned. |

The Console form pre-fills `maxItemsPerQuery: 100`, `maxItems: 1000` and a map function that
returns each item unchanged. Pre-fills are form values only: a CLI or API call gets just the fields
you send. The schema sets defaults only for `searchType`, `sort` and `timeframe`.

## How a run works

- Each keyword runs its own Reddit search. The Actor walks the result pages and stops at
  `maxItemsPerQuery`, at `maxItems`, at the charge budget, when Reddit has no more results, or when
  the last pages keep adding few new ones.
- Post search reaches about 250 results per keyword and sort order, Reddit's own limit, and some of
  those repeat: one measured walk to the end of a busy keyword gave 215 unique posts. Comment search
  has no stated depth.
- A post or comment found by several keywords, or on several pages, is stored and charged once. It
  is credited to the first keyword that found it.
- Every result is checked against the run's charge budget before it is stored, so a run with
  `maxTotalChargeUsd` stops cleanly at the limit.
- The log ends each keyword with a line that says which limit stopped it.
- The default run timeout is 300 seconds (checked on 2026-12-10).

## Recipes

A small sample, to inspect the output first:

```json
{ "searchType": "posts", "keywords": ["home espresso"], "maxItemsPerQuery": 10, "maxItems": 10 }
```

The most discussed posts of the past month:

```json
{
  "searchType": "posts",
  "keywords": ["home espresso"],
  "sort": "comments",
  "timeframe": "month",
  "maxItemsPerQuery": 100,
  "maxItems": 100
}
```

The newest comments that mention a brand, under its common spellings:

```json
{
  "searchType": "comments",
  "keywords": ["example brand", "examplebrand"],
  "sort": "new",
  "maxItemsPerQuery": 100,
  "maxItems": 200
}
```

Fresh posts for a daily schedule:

```json
{
  "searchType": "posts",
  "keywords": ["example brand", "example product"],
  "sort": "new",
  "timeframe": "day",
  "maxItemsPerQuery": 100,
  "maxItems": 200
}
```

Deeper coverage of one topic in one run: related keywords share the dedup, and `maxItems` still
caps the total:

```json
{
  "searchType": "posts",
  "keywords": ["home espresso", "espresso grinder", "espresso machine"],
  "sort": "top",
  "timeframe": "year",
  "maxItemsPerQuery": 0,
  "maxItems": 500
}
```

A label added to every item:

```json
{ "keywords": ["home espresso"], "maxItems": 20, "customMapFunction": "(object) => ({ ...object, source: \"reddit\" })" }
```

## Turning a request into input

- **"This week", "past month":** for posts, use `timeframe` (`week`, `month`). It is a rolling
  window back from now, not calendar dates. For an exact range, or for comments, use `sort: "new"`
  and filter `createDate` after fetching. The rows you drop are still charged.
- **Brand monitoring:** send the brand name, its product names and their common misspellings as
  separate keywords. Search comments for passing mentions, and posts for threads about the brand.
- **"What does r/ExampleCommunity think?":** no input limits a search to one subreddit. Search by
  keyword and keep the items whose `subreddit.name` matches. Every other result is still charged,
  so keep the caps small. The `subreddit:` operator has not been tested with the Actor.
- **A long or rare phrase:** it returns few results. Try broader keywords.
- **"Everything a user posted" or "a whole subreddit":** this is not available. Offer a keyword
  search, grouped by `authorMeta.name` or `subreddit.name`.
- **Posts and comments:** run twice, once per `searchType`, each with its own `maxItems`.
