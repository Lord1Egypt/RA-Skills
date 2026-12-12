# Gotchas: reddit-brand-monitor

Cost guardrails, limits and fixes. Read this when estimating a run or when a result looks wrong.

## Cost guardrails

`batscrape/reddit-scraper` is pay per event. Prices checked on 2026-12-10:

| Event | Price |
|---|---|
| Actor start | $0.0005 per run |
| Result (one post or comment) delivered | $0.00089 each ($0.89 per 1,000) |

- **Confirm the current prices:**
  `curl -s -H "User-Agent: batscrape-skills/reddit-brand-monitor" https://api.apify.com/v2/actors/batscrape~reddit-scraper`
  returns them in the last entry of `data.pricingInfos`. No token is needed. The start event is
  priced per GB of memory, minimum one, and this Actor's memory is fixed at 256 MB, so each run is
  charged one start event. After the first run, compare the settled cost in Console with your
  estimate.
- **The cost ceiling is `$0.0005 + maxItems × $0.00089`.** A post or comment found twice in a run
  is charged once.
- **`maxItems` is the only cap on the whole run.** `maxItemsPerQuery` applies per keyword, so always
  set `maxItems`.
- **REST API:** also pass `maxTotalChargeUsd` as a hard stop. The Actor checks each result against
  it before storing, so the run ends cleanly.
- **Apify CLI:** it has no charge-limit flag, so `maxItems` is your cap.
- **No free allowance:** every delivered result is charged. A keyword with no matches costs nothing
  beyond the start.
- **Free plan:** one request only, which is the first page of results for the first keyword.

## What each cap bounds

| Cap | Bounds | Notes |
|---|---|---|
| `maxItems` | Results in the whole run, and so its result charges | `0` or empty means unlimited, and the ceiling becomes keywords × the per-keyword cap. |
| `maxItemsPerQuery` | Results per keyword | Empty means 100, and `0` means up to 5,000. Post search stops near 250 per keyword and sort order. |
| Number of `keywords` | Searches in the run | Up to 1,000; the rest are skipped. |
| `maxTotalChargeUsd` (REST) | The run's total charge in USD | The CLI has no such flag. |
| Run timeout | The run's duration | 300 seconds by default (checked on 2026-12-10). |

Worked ceilings without `maxItems`: 10 keywords with `maxItemsPerQuery` empty stop at 1,000 results
($0.89). With `maxItemsPerQuery: 0`, the same 10 keywords can reach about 2,500 posts ($2.23) or
50,000 comments ($44.50). Never send `maxItems` as `0` or empty without the user's explicit consent.

## The traps

1. **One type per run.** `searchType` picks posts or comments. For both, run twice, each with its
   own cap.
2. **Exact field names only.** A cap under another name, such as `maxResults` or `limit`, caps
   nothing. Copy the names from [input.md](input.md).
3. **`timeframe` and `sort: "comments"` are for posts.** Comment search ignores the time filter, and
   falls back from `comments` to `relevance` with a warning in the log. Use `sort: "new"` for recent
   comments.
4. **No custom date range.** `timeframe` is a rolling window. For exact dates, filter `createDate`
   after fetching; the rows you drop are still charged.
5. **About 250 posts per keyword and sort order.** That is Reddit's own limit, not a partial result,
   and some of those repeat. For more, add specific related keywords to the same run, or run other
   `sort` and `timeframe` values.
6. **Dedup covers one run.** The documented dedup works across one run's keywords and pages. Treat
   separate runs, such as one per `sort` value or a schedule, as able to deliver and charge the
   same post again, and dedupe on `id` when you merge them.
7. **No hashtags, and operators are untested.** Use plain keywords. `subreddit:` and `author:` have
   not been tested with the Actor; to focus on one community, filter on `subreddit.name`.
8. **No full threads.** Comment search returns only the comments that match a keyword, each with
   its parent post. It does not fetch the rest of a post's comments.
9. **Not in Reddit search results:** upvote ratio, awards, flair, thumbnails and subreddit
   subscriber counts.
10. **No media files.** Posts carry no media fields. Comment `images` are signed links that expire,
    so download them right away if the user needs them.
11. **`customMapFunction` must not filter.** Filter the items after you fetch them.
12. **`createDate` is a UTC date.** Convert it before you say "yesterday" in another time zone.

## Symptoms and fixes

| Symptom | Likely cause | Fix |
|---|---|---|
| Input rejected at start | No `keywords`, or a `searchType`, `sort` or `timeframe` value outside the schema | Use the fields and values in [input.md](input.md). |
| 0 items, status SUCCEEDED | Narrow or long keywords, keywords over 200 characters, or a short `timeframe` on a rare term | Use broader, shorter keywords and a wider `timeframe`. |
| Far fewer results than expected | Post search's limit per keyword and sort order, a keyword that stopped early, dedup against an earlier keyword, or the free plan | Read the log line that ends each keyword, add related keywords or other sorts, and check the plan. |
| A warning about `sort` in the log | `sort: "comments"` with comment search | Use `relevance`, `new` or `top` for comments. |
| Skipped keywords in the log | More than 1,000 keywords, or one over 200 characters | Split the list across runs, and shorten long keywords. |
| Status TIMED-OUT | The run needed more than the 300-second default | Fetch what it stored, then rerun asynchronously with a longer timeout or fewer keywords. |
| HTTP 401 or 403 | The token is missing or wrong | Run `apify login`, or export `APIFY_TOKEN`. |
| HTTP 408 from run-sync | The run took longer than 300 seconds | Run it asynchronously and poll. |
| Run ended at the budget | It reached `maxTotalChargeUsd` | Raise the limit with the user's consent, or narrow the input. |
