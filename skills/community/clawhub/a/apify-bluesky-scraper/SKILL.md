---
name: apify-bluesky-scraper
description: Scrape Bluesky posts, profiles, threads, feeds, followers and keyword search results with the Bluesky Scraper actor on Apify. Use when the user asks to search Bluesky, pull an account's latest posts, export a thread, list followers, or monitor Bluesky discussions. Requires the APIFY_TOKEN environment variable.
metadata: {"openclaw":{"emoji":"🦋","requires":{"env":["APIFY_TOKEN"],"bins":["curl","jq"]},"primaryEnv":"APIFY_TOKEN"}}
---

# Bluesky Scraper

Runs the [Bluesky Scraper](https://apify.com/cryptosignals/bluesky-scraper) actor (`cryptosignals~bluesky-scraper`, ID `WAJfBnZBYR9mJrk5d`) through the Apify REST API and returns the results as JSON.

## Before you start

- **Environment:** `APIFY_TOKEN` must be set (an Apify API token from https://console.apify.com/settings/integrations). The skill sends it only in the `Authorization: Bearer` header, never in a URL.
- **Tools:** `curl` and `jq`.
- **Data and cost:** the handles, queries and filters you pass are sent to Apify and the run executes under the user's own Apify account, which is billed for it. Current pricing is on the actor's Store page; check it before large runs. Tell the user this before the first run.

## Ready-made starting point

Published Apify task: **Latest Bluesky Posts from bsky.app**, https://apify.com/cryptosignals/bluesky-scraper/examples/bluesky-account-latest-posts. Open it and click to create your own copy in Apify Console, then change the handle.

## Step 1: Pick the mode and input

Input fields (from the actor's input schema; defaults and limits are shown on the Store page's Input tab):

| Field | Type | Use |
|---|---|---|
| `scrapeType` | string: `posts`, `profiles`, `both`, `followers`, `following` | What to fetch for the `handles` list |
| `handles` | array of strings | Bluesky handles, e.g. `jay.bsky.team` (needed for every `scrapeType`) |
| `searchQuery` | string | Keyword search across Bluesky posts (needs a residential proxy, see below) |
| `sort` | `latest` or `top` | Order of search results |
| `since`, `until` | string, `YYYY-MM-DD` or ISO date-time | Date window for posts |
| `lang` | string, e.g. `en` | Language filter for post search |
| `author`, `mentions`, `domain` | string | Search filters: posts by a handle, mentioning a handle, linking to a domain |
| `tag` | array of strings | Hashtags without `#` |
| `threadUris` | array of AT-URIs | Full threads for these posts |
| `threadDepth` | integer | Reply depth when fetching threads |
| `feedUris` | array of feed URIs | Posts from custom feeds |
| `feedFilter` | `posts_with_replies`, `posts_no_replies`, `posts_with_media`, `posts_and_author_threads` | Filter an author feed |
| `resolveAuthors` | boolean | Add follower/following/post counts to each post's author (slower) |
| `maxItems` | integer | Max results per handle, search or feed |
| `proxyConfiguration` | object | Proxy settings (only needed for `searchQuery`) |

Ask the user which handles or keywords they want and how many results.

## Step 2: Run the actor (synchronous, small jobs)

Latest posts of one account:

```bash
curl -s -X POST "https://api.apify.com/v2/acts/cryptosignals~bluesky-scraper/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"scrapeType": "posts", "handles": ["jay.bsky.team"], "maxItems": 5}' | jq '.'
```

Account posts include reposts; those carry `isRepost: true` and a `repostedBy` object.

Profiles:

```bash
curl -s -X POST "https://api.apify.com/v2/acts/cryptosignals~bluesky-scraper/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"scrapeType": "profiles", "handles": ["jay.bsky.team", "atproto.com"]}' | jq '.'
```

Keyword search. Post search does not work from datacenter IPs, so it needs the Apify RESIDENTIAL proxy group, which is billed to the user's own Apify proxy usage. Every other mode works without a proxy.

```bash
curl -s -X POST "https://api.apify.com/v2/acts/cryptosignals~bluesky-scraper/run-sync-get-dataset-items" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"searchQuery": "rust programming", "sort": "latest", "lang": "en", "maxItems": 5,
       "proxyConfiguration": {"useApifyProxy": true, "apifyProxyGroups": ["RESIDENTIAL"]}}' | jq '.'
```

## Step 3: Larger jobs (asynchronous)

```bash
RUN_ID=$(curl -s -X POST "https://api.apify.com/v2/acts/cryptosignals~bluesky-scraper/runs" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"scrapeType": "posts", "handles": ["jay.bsky.team", "atproto.com"], "maxItems": 20}' | jq -r '.data.id')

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

Useful post fields: `text`, `authorHandle`, `authorDisplayName`, `createdAt`, `likeCount`, `repostCount`, `replyCount`, `quoteCount`, `engagementScore`, `hashtags`, `links`, `postUrl`. Profiles carry `handle`, `displayName`, `followersCount` and more. Summarize what matters to the user (top posts by engagement, recurring themes, who is posting) and offer a JSON or CSV export.

## Errors

- `APIFY_TOKEN` not set: ask the user to `export APIFY_TOKEN=...` with their own token.
- Run not `SUCCEEDED`: read the log with `curl -s -H "Authorization: Bearer $APIFY_TOKEN" "https://api.apify.com/v2/actor-runs/$RUN_ID/log"`.
- Search returns nothing: check that `proxyConfiguration` uses the RESIDENTIAL group.
- HTTP 429: wait a minute, then retry.
