---
name: apify-hn-scraper
description: Scrape Hacker News stories, comments and author profiles with the Hacker News Scraper actor on Apify. Use when the user asks for HN top, new, best, Ask HN, Show HN or job posts, wants to search HN by keyword, or wants story comment threads. Requires the APIFY_TOKEN environment variable.
metadata: {"openclaw":{"emoji":"🟧","requires":{"env":["APIFY_TOKEN"],"bins":["curl","jq"]},"primaryEnv":"APIFY_TOKEN"}}
---

# Hacker News Scraper

Runs the [Hacker News Scraper](https://apify.com/cryptosignals/hackernews-scraper) actor (`cryptosignals~hackernews-scraper`, ID `0UDODOnpTkxY3Oc90`) through the Apify REST API and returns the results as JSON.

## Before you start

- **Environment:** `APIFY_TOKEN` must be set (an Apify API token from https://console.apify.com/settings/integrations). The skill sends it only in the `Authorization: Bearer` header, never in a URL.
- **Tools:** `curl` and `jq`.
- **Data and cost:** the category, query and options you pass are sent to Apify and the run executes under the user's own Apify account, which is billed for it. Current pricing is on the actor's Store page; check it before large runs. Tell the user this before the first run.

## Ready-made starting point

Published Apify task: **Hacker News Top Stories**, https://apify.com/cryptosignals/hackernews-scraper/examples/hacker-news-top-stories. Open it and click to create your own copy in Apify Console, then switch the category.

## Step 1: Pick the input

Input fields (from the actor's input schema; defaults are shown on the Store page's Input tab):

| Field | Type | Use |
|---|---|---|
| `category` | `top`, `new`, `best`, `ask`, `show`, `jobs`, `search` | Which HN list to read; `search` searches by keyword |
| `searchQuery` | string | Keyword, used only when `category` is `search` |
| `maxItems` | integer | Max stories (or users) to return |
| `includeComments` | boolean | Fetch each story's comment tree (slower) |
| `maxCommentsPerStory` | integer | Comment cap per story when `includeComments` is on |
| `scrapeType` | `stories`, `users`, `both` | Stories, the profiles of their authors, or both |

Ask the user which list or keyword they want and how many stories.

## Step 2: Run the actor (synchronous, small jobs)

Keyword search:

```bash
curl -s -X POST "https://api.apify.com/v2/acts/cryptosignals~hackernews-scraper/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"category": "search", "searchQuery": "sqlite", "maxItems": 5}' | jq '.'
```

Show HN with a few comments per story:

```bash
curl -s -X POST "https://api.apify.com/v2/acts/cryptosignals~hackernews-scraper/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"category": "show", "maxItems": 3, "includeComments": true, "maxCommentsPerStory": 3}' | jq '.'
```

## Step 3: Larger jobs (asynchronous)

```bash
RUN_ID=$(curl -s -X POST "https://api.apify.com/v2/acts/cryptosignals~hackernews-scraper/runs" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"category": "best", "maxItems": 20, "scrapeType": "both"}' | jq -r '.data.id')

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

Story fields: `title`, `url`, `hnUrl`, `author`, `score`, `commentCount`, `storyType`, `createdAt`, `text`, and `comments` (each with `author`, `text`, `createdAt`, `parentId`) when comments are on. Summarize what matters to the user (top stories by score, most discussed, recurring domains or themes) and offer a JSON or CSV export.

## Errors

- `APIFY_TOKEN` not set: ask the user to `export APIFY_TOKEN=...` with their own token.
- Run not `SUCCEEDED`: read the log with `curl -s -H "Authorization: Bearer $APIFY_TOKEN" "https://api.apify.com/v2/actor-runs/$RUN_ID/log"`.
- `searchQuery` ignored: it only applies when `category` is `search`.
- HTTP 429: wait a minute, then retry.
