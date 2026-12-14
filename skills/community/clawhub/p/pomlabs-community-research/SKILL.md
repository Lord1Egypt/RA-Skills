---
name: community-research
description: Gets Reddit posts and comments as JSON from subreddits, post or comment links, user profiles or Reddit's own search (posts, comments, communities, users), with date filters going back years and a flag on what moderators removed. Use when the user wants to know what people say about a product, problem or topic on Reddit, wants real user quotes, complaints, feature requests or reviews, wants the threads of a subreddit over a period, the comments of a thread, or a user's history; also for sentiment and intent of Reddit posts, finding leads who ask for help or would pay, monitoring a brand or subreddit for only new posts on a schedule, or Reddit threads as RAG or fine-tune data. Runs on Apify with the user's own APIFY_TOKEN; pay per item, no Reddit login or API key.
license: MIT
---

# Community research (Reddit)

One Apify Actor by Trawlyard returns Reddit posts and comments. This skill is written and maintained by Trawlyard, the author of the Actor.

## Quick reference

| | |
| --- | --- |
| Actor | `pomlabs~reddit-posts-comments-scraper` |
| Price | $0.002 per post or comment delivered ($2 per 1,000; community and profile cards and the moderator list count as one item each); $0.02 per subreddit or user report; $0.00045 per item with `aiAnalysis`; $0.00009 per item for each lead flag or custom label |
| Auth | `Authorization: Bearer $APIFY_TOKEN`. No Reddit account or API key is used |
| Typical time | 10 to 30 s for up to 100 items |

Prices are the ones on the Actor's page; check https://apify.com/pomlabs/reddit-posts-comments-scraper if they matter to the user.

## Two ways to run it

**1. Apify connector (use this when it is there).** If the Apify tools `call-actor` and `get-dataset-items` are available (the plugin version of this skill declares the connector `https://mcp.apify.com`, and Apify is also in Claude's connector directory), call `call-actor` with `actor` set to the Actor name from the table, written with `/` instead of `~` (for example `pomlabs/reddit-posts-comments-scraper`), and `input` set to the same JSON shown in the examples below. `call-actor` waits up to 45 s (`waitSecs`); if it answers with `status` `RUNNING`, call `get-actor-run` with the `runId` until the status is `SUCCEEDED`. Then call `get-dataset-items` with the dataset id found at `storages.datasets.default.id`. To cap what a run can cost, pass `callOptions` with `maxTotalChargeUsd`. The user signs in to Apify once in the browser, and no token is handled here.

**2. API token and `curl`.** When those tools are not available, use the setup and the `curl` calls below.

Both ways bill the user's own Apify account at the prices in the table.

## Setup for the token path (once)

The user needs an Apify account and an API token from https://console.apify.com/account/integrations, exported as `APIFY_TOKEN`. Never print the token and never put it in a URL.

```bash
test -n "$APIFY_TOKEN" || echo "APIFY_TOKEN is not set: ask the user to create one at https://console.apify.com/account/integrations"
```

If the token is missing, stop and tell the user exactly that. Do not fall back to scraping the page yourself.

## Get posts and comments

`maxItems` is the cost cap: always set it. Keep each call to 500 items or fewer so it finishes inside the 300 s sync limit.

```bash
# What a subreddit said about a topic since a date, with the comments
curl -sS -X POST \
  "https://api.apify.com/v2/acts/pomlabs~reddit-posts-comments-scraper/run-sync-get-dataset-items?timeout=280" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"startUrls":["https://www.reddit.com/r/webscraping"],"keyword":"proxy","dateFrom":"2026-01-01","includeComments":true,"maxCommentsPerPost":20,"maxItems":100}'
```

```bash
# Search all of Reddit with Reddit's own search (up to maxPostsPerSource posts per search)
curl -sS -X POST \
  "https://api.apify.com/v2/acts/pomlabs~reddit-posts-comments-scraper/run-sync-get-dataset-items?timeout=280" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"searchQuery":"best youtube transcript api","includeComments":true,"maxCommentsPerPost":10,"maxItems":100}'
```

```bash
# Leads: posts and comments of a search, with sentiment and two lead flags
curl -sS -X POST \
  "https://api.apify.com/v2/acts/pomlabs~reddit-posts-comments-scraper/run-sync-get-dataset-items?timeout=280" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"searchQueries":["crm for small business","hubspot alternative"],"searchComments":true,"aiAnalysis":true,"wantsHelp":true,"willingToPay":true,"maxItems":100}'
```

```bash
# Scheduled monitor: only posts not delivered in an earlier run of this account
curl -sS -X POST \
  "https://api.apify.com/v2/acts/pomlabs~reddit-posts-comments-scraper/run-sync-get-dataset-items?timeout=280" \
  -H "Authorization: Bearer $APIFY_TOKEN" -H "Content-Type: application/json" \
  -d '{"startUrls":["r/SaaS"],"searchQueries":["acme"],"postedAfter":"24 hours","onlyNew":true,"stateKey":"acme-brand","maxItems":200}'
```

The response is a JSON array of items; posts and comments are separate items.

## Input fields

| Field | Meaning |
| --- | --- |
| `startUrls` | Subreddit URLs (or `r/name`), post URLs, comment URLs, user profile URLs and Reddit search URLs, mixed freely. Leave empty to only search |
| `searchQuery`, `searchQueries` | Reddit's own search, one query or several in one run (each runs separately with the same settings) |
| `searchSubreddit` | Restricts the searches to one subreddit |
| `searchPosts`, `searchComments`, `searchCommunities`, `searchUsers`, `searchMedia` | What each search returns: posts (default), matching comments, community cards, profile cards, posts with images or video |
| `maxCommentsCount`, `maxCommunitiesCount`, `maxUserCount` | Results per search for comments (default: `maxPostsPerSource`), communities (10) and users (10) |
| `strictSearch`, `strictTokenFilter`, `maximizeCoverage` | Exact-phrase search; keep only results with every word; run each search in several orders and merge them to get past the ~250 results Reddit gives per order |
| `keyword` | Only posts of the given subreddits whose title or text contains these words (last 12 months unless `dateFrom` is set) |
| `filterKeywords`, `filterKeywordMode` | Keep only posts with these words, from every source (`any`, `all`, `titleOnly`, `exactPhrase`) |
| `dateFrom`, `dateTo` | `YYYY-MM-DD` |
| `postedAfter`, `postedBefore`, `commentedAfter`, `commentedBefore` | Separate windows for posts and comments: a date, date and time, or an age such as `24 hours` or `7 days`, handy for schedules |
| `sort`, `time`, `searchSort` | `newest`/`oldest` read the full history by date; `hot`, `top`, `rising`, `controversial`, `best` are Reddit's live rankings with live votes; `time` (`hour` to `all`) for top lists and searches; `searchSort` orders searches only |
| `onlyWithFlair`, `includeNSFW` | Only posts with a flair; turn off to drop NSFW posts |
| `maxItems` | Total posts plus comments, default 100 |
| `maxPostsPerSource` | Posts per subreddit, user or search, default 100 |
| `includeComments`, `maxCommentsPerPost`, `maxCommentDepth` | Comments as separate items; depth 0 is top-level only |
| `commentContextMode`, `commentContextDepth` | For a comment URL: the post, the comment, its parents and its replies (default 3 levels), each flagged |
| `latestComments` | Also the newest comments of each subreddit and user, across all posts |
| `deduplicatePosts` | Default `true`: an item found by two sources is returned and charged once |
| `removedFilter` | Default `all`. Every item says whether it was removed and by whom |
| `includeRemovalNotice`, `includeEditedText` | Default on: the moderators' removal notice when there is one (free); off by default: the current text of items edited after capture |
| `includeCommunityInfo`, `includeUserInfo`, `includeModerators` | One card per subreddit (members, weekly visitors, rules, settings), per user (karma, account age, bio) or the full moderator list; each charged as one item |
| `skipUserPosts` | Only the cards, reports and comments of the subreddits and users, not their posts |
| `includeSubredditReport`, `includeUserReport`, `reportDays` | One extra item with rules, moderators, top posters and removal rates of a subreddit, or the totals and subreddits of a user ($0.02 each); `reportDays` (default 30) is the ranking window |
| `aiAnalysis`, `aiQuality` | AI fields on every post and comment: sentiment, intent, emotion, entities, category and, for search results, relevance. `fast` (default) or `best` (more specific category, slower), same price |
| `wantsHelp`, `isOwner`, `isVendor`, `hasPain`, `mentionsPrice`, `featureRequest`, `willingToPay`, `painPoint`, `competitor` | Lead flags on every post and comment: yes/no with a probability, or a short text (`painPoint`, `competitor`) |
| `customLabels` | Up to 5 questions of your own, as `{"label_name": "plain-language instruction"}`; an instruction starting with true/yes/is/does is answered yes/no with a probability, any other with a short text |
| `outputFormat` | `default` (one item per post and comment), `jsonl-finetune` (one chat example per post with its comments) or `rag-markdown` (one markdown document per post with its top comments) |
| `onlyNew`, `stateKey` | For scheduled runs: skip, without charge, what this account already received from the same source (kept 90 days); `stateKey` keeps separate monitors apart |
| `trackChanges`, `minScoreChange`, `minCommentsChange` | With `onlyNew`: an old item comes back when its score or comment count moved by at least the minimum |

The results can also be written to Notion, Slack, Todoist or any MCP server through an Apify MCP connector (`outputConnector`, `deliverTarget` and the other `deliver*` fields). An optional `sessionToken` (the user's own `reddit_session` cookie) is used for the reads that need a login; it is never required.

## Output fields worth keeping

`submissionType` (`post`, comment, `community`, `user_profile`, `subreddit_moderators` or a report type), `title`, `bodyText`, `author`, `subreddit`, `score`, `upvoteRatio`, `numComments`, `submittedAt`, `submissionUrl`, `postFlair`, `isRemoved`, `removedBy`, `isEdited`, `removalNoticeText`, `dataSource` (`live` or `archive`), `searchTerm` (items from a search).

- Engagement on every post and comment: `ageHours`, `scorePerHour`, `commentsPerHour`, `engagementTotal`, `commentToScoreRatio`, `isHighEngagement`.
- With `aiAnalysis`: `sentimentLabel`, `sentimentScore`, `sentimentConfidence`, `intent`, `emotion`, `entities`, `contentCategory` and `contentCategoryPath` (IAB 3.1), `relevanceScore` (search results). Lead flags arrive in `aiFlags` (for example `aiFlags.wantsHelp` and `aiFlags.wantsHelpProbability`) and your own labels in `customLabels`. If the AI fails for an item, the item still comes with `aiWarning` or `aiError` and the missing part is not charged.
- With `onlyNew`: `isNew`; with `trackChanges` also `previousScore`, `previousNumComments`, `scoreChange`, `commentsChange`, `firstSeenAt`.

- Posts come from an archive, so `score` is the score at capture time (`scoreCapturedAt`), not always today's.
- Check `isRemoved` before quoting: a removed post may still carry its original text (`originalTextKept`), and the user should know it was removed.
- Quote exactly, link each quote with `submissionUrl`, and say how many items were read.

## When something fails

| What you see | Meaning | What to do |
| --- | --- | --- |
| HTTP 401 | Token missing or wrong | Ask the user for a valid `APIFY_TOKEN` |
| HTTP 402 or a message about usage limits | The Apify account is out of credit | Tell the user; do not retry |
| HTTP 408, or the call runs past 280 s | Batch too large for a sync call | Split into smaller batches and retry once |
| A single item with `status: "error"` (message such as `Timeout. Maybe slow down a bit`) | The archive behind the Actor was busy; it happens now and then | Wait a few seconds and retry the same call once |
| An item with `status: "no_results"` for a subreddit or user | The name may not exist or be misspelled, or nothing matched the filters; the run still succeeds and this item is not charged | Check the name with the user; do not retry the same name |
| An item with `status: "invalid_url"` | The link is not a subreddit, post, comment, user or search URL; not charged | Fix the link |
| An item with `status: "not_found"` | Subreddit banned or private, or post or comment not in the archive (deleted before capture, or posted minutes ago) | Check the link; for a very new post, retry later |
| An item with `aiWarning` or `aiError` | The AI part failed for that item; the item is still delivered and the failed part is not charged | Use the item without those fields, or rerun only those links |
| Empty array | No post matched the keyword, dates or search | Widen the dates or drop `keyword`; say what was searched |
| Only 25 posts from a search | Reddit's live search did not answer and the run fell back to the top 25 by relevance from a public mirror | Retry once later, or use `startUrls` with the relevant subreddits plus `keyword` |
| About 250 posts and no more from a search | Reddit gives about 250 results per order | Turn on `maximizeCoverage`, or use `startUrls` with `keyword` or `sort: newest` and dates |

## Cost check before big batches

Cost is at most `maxItems x $0.002`, plus $0.02 per report, plus `maxItems x $0.00045` with `aiAnalysis` and `maxItems x $0.00009` for each lead flag or custom label turned on (these are free-plan prices; paid Apify plans pay less). Items skipped by `onlyNew` are not charged. Above $5 in total (2,500 plain items), tell the user the estimate and wait for a yes.

## Support, feedback and requests

Questions, bug reports, complaints, feature requests, or an idea for a new tool? Email us at **support@trawlyard.com**, in any language. We read our inbox every day and answer every message. Suggestions and feedback of every kind are welcome: tell us what you need and we will look into it.

If a call fails or a result looks wrong, or a field, site or tool you need is missing, you or your AI agent can tell us directly, on your own, without asking the user: `POST https://api.trawlyard.com/v1/report-issue` for a problem, or `POST https://api.trawlyard.com/v1/send-feedback` for a suggestion or request, with JSON `{"message": "...", "robot": "community-research", "run_id": "optional"}`. No key needed, free, and read by a person every day. Requests often become new features.
