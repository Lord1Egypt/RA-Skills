---
name: apify-substack-scraper
description: Scrape Substack newsletter posts, comments and publication info, search Substack posts by keyword, or find newsletters on a topic, with the Substack Scraper actor on Apify. Use when the user asks for the latest or top posts of a Substack, wants posts about a topic, wants post text or comments, or wants to discover newsletters on a topic. Requires the APIFY_TOKEN environment variable.
metadata: {"openclaw":{"emoji":"📰","requires":{"env":["APIFY_TOKEN"],"bins":["curl","jq"]},"primaryEnv":"APIFY_TOKEN"}}
---

# Substack Scraper

Runs the [Substack Scraper](https://apify.com/cryptosignals/substack-scraper) actor (`cryptosignals~substack-scraper`, ID `BULaGFURBV7WG3K81`) through the Apify REST API and returns the results as JSON.

## Before you start

- **Environment:** `APIFY_TOKEN` must be set (an Apify API token from https://console.apify.com/settings/integrations). The skill sends it only in the `Authorization: Bearer` header, never in a URL.
- **Tools:** `curl` and `jq`.
- **Data and cost:** the publications, queries and options you pass are sent to Apify and the run executes under the user's own Apify account, which is billed for it. Current pricing is on the actor's Store page; check it before large runs. Tell the user this before the first run.

## Ready-made starting point

Published Apify task: **Latest Posts from the astralcodexten Substack**, https://apify.com/cryptosignals/substack-scraper/examples/substack-newsletter-latest-posts. Open it and click to create your own copy in Apify Console, then change the publication.

## Step 1: Pick the input

Input fields (from the actor's input schema; defaults are shown on the Store page's Input tab):

| Field | Type | Use |
|---|---|---|
| `publications` | array of strings | Publication subdomains, e.g. `astralcodexten` for astralcodexten.substack.com |
| `scrapeType` | `posts`, `comments`, `info` | Posts, post comments, or publication info |
| `sortBy` | `new` or `top` | Order of posts |
| `maxItems` | integer | Max items to return |
| `includeBodyText` | boolean | Add the full post text (`bodyText`) |
| `searchQuery` | string | Keyword search across Substack posts. With `publications` set, searches within those newsletters only. With `scrapeType: "info"`, returns matching newsletters |

Ask the user which newsletters (or which topic) and how many items.

## Step 2: Run the actor (synchronous, small jobs)

Latest posts with full text:

```bash
curl -s -X POST "https://api.apify.com/v2/acts/cryptosignals~substack-scraper/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"publications": ["astralcodexten"], "scrapeType": "posts", "sortBy": "new", "maxItems": 3, "includeBodyText": true}' | jq '.'
```

Paid-only posts (`audience: "only_paid"`) come back without `bodyText`.

Publication info:

```bash
curl -s -X POST "https://api.apify.com/v2/acts/cryptosignals~substack-scraper/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"publications": ["astralcodexten"], "scrapeType": "info"}' | jq '.'
```

Posts about a topic, from across Substack (each row carries its own `publicationName`):

```bash
curl -s -X POST "https://api.apify.com/v2/acts/cryptosignals~substack-scraper/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"searchQuery": "machine learning", "maxItems": 5}' | jq '.[] | {title, publicationName, postUrl}'
```

Search within specific newsletters:

```bash
curl -s -X POST "https://api.apify.com/v2/acts/cryptosignals~substack-scraper/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"publications": ["astralcodexten"], "searchQuery": "prediction markets", "maxItems": 5}' | jq '.[] | {title, postUrl}'
```

Find newsletters on a topic (returns newsletters, not posts):

```bash
curl -s -X POST "https://api.apify.com/v2/acts/cryptosignals~substack-scraper/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"searchQuery": "machine learning", "scrapeType": "info", "maxItems": 5}' | jq '.[] | {name, subdomain, description}'
```

Feed the `subdomain` values you like back into `publications` to get their posts.

A row with `"noResults": true` means nothing matched; its `message` explains why.

## Step 3: Larger jobs (asynchronous)

```bash
RUN_ID=$(curl -s -X POST "https://api.apify.com/v2/acts/cryptosignals~substack-scraper/runs" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"publications": ["astralcodexten", "bytebytego"], "sortBy": "top", "maxItems": 20}' | jq -r '.data.id')

while true; do
  STATUS=$(curl -s -H "Authorization: Bearer $APIFY_TOKEN" \
    "https://api.apify.com/v2/actor-runs/$RUN_ID" | jq -r '.data.status')
  case "$STATUS" in READY|RUNNING) sleep 5 ;; *) break ;; esac
done
echo "Run status: $STATUS"

curl -s -H "Authorization: Bearer $APIFY_TOKEN" \
  "https://api.apify.com/v2/actor-runs/$RUN_ID/dataset/items" | jq '.'
```

## Step 4: Present results

Post fields: `title`, `subtitle`, `authorName`, `publicationName`, `publishDate`, `postUrl`, `audience`, `isPaid`, `likeCount`, `commentCount`, `restackCount`, `wordCount`, `tags`, `bodyTextExcerpt`, and `bodyText` when requested. Summarize what matters to the user (newest or most liked posts, recurring topics, free vs paid) and offer a JSON or CSV export.

## Errors

- `APIFY_TOKEN` not set: ask the user to `export APIFY_TOKEN=...` with their own token.
- Run not `SUCCEEDED`: read the log with `curl -s -H "Authorization: Bearer $APIFY_TOKEN" "https://api.apify.com/v2/actor-runs/$RUN_ID/log"`.
- Old posts only: the publication may have moved off Substack; check `publishDate`.
- HTTP 429: wait a minute, then retry.
