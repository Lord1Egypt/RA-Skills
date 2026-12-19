---
name: tiktok-campaign-report
description: TikTok campaign report for influencer and brand campaigns. Fetches every post's current plays, likes, comments, shares and saves, totals and ranks them, computes engagement and cost per view if a budget is given, and flags deleted or private posts. Use when the user has a list of TikTok video URLs (a campaign, a creator brief, a content calendar) and wants a performance summary, a client report, or a CSV. Data comes from the DataForTok TikTok API (datafortok.com), no TikTok login needed.
compatibility: Needs the DataForTok MCP server or DATAFORTOK_API_KEY (see the datafortok-api skill). Scripts need Python 3.9+.
metadata:
  author: DataForTok
  version: "1.0"
  openclaw:
    requires:
      env:
        - DATAFORTOK_API_KEY
      bins:
        - python3
    primaryEnv: DATAFORTOK_API_KEY
    envVars:
      - name: DATAFORTOK_API_KEY
        required: true
        description: DataForTok API key (sk_live_ for real data, free sk_test_ for sample data). https://datafortok.com/dashboard/keys
      - name: DATAFORTOK_BASE_URL
        required: false
        description: Optional API base URL; defaults to https://api.datafortok.com
    homepage: https://datafortok.com
---

# TikTok campaign report

## Inputs

1. The post URLs (paste, CSV or spreadsheet column). Deduplicate them; short links and full URLs for the same post count once after fetching (same `id`).
2. Optional: fee per creator or total budget (for cost per 1,000 plays), campaign hashtag or brand mention to check, campaign dates.

Cost: one result per post (4 credits). Say the total before fetching.

## Workflow

1. Fetch all posts: `python3 scripts/dft.py video <url> <url> ...` (or MCP `tiktok_video` per URL). Keep the JSON lines.
2. Classify each: live (`ok`), gone (`unavailable not_found`: deleted, hidden or taken down), private (`unavailable private`), error (retry once later).
3. Per live post: plays, likes, comments, shares, saves, engagement rate = (likes + comments + shares + saves) / plays, posted date (`createdAt`), whether the caption (`description`) and `hashtags` / `mentions` contain the required campaign tag or brand handle, `adAuthorized` (the creator allowed the post to be used in ads).
4. Totals: posts live / gone / private; total plays, likes, comments, shares, saves; plays-weighted engagement rate = sum(interactions) / sum(plays); median plays.
5. With a budget: cost per 1,000 plays = budget / total plays x 1,000, overall and per creator if fees per creator are given.
6. Rank posts by plays and by engagement rate; name the top 3 and bottom 3.

## Output format

```markdown
# Campaign report: <name> (<fetched at, UTC>)

**Summary:** <N> posts, <live> live, <gone> gone, <private> private. <total plays> plays, <engagement>% engagement, <CPM if budget>.

| Creator | Post | Posted | Plays | Likes | Comments | Shares | Saves | Eng. rate | Tag/mention present | Status |
|---|---|---|---|---|---|---|---|---|---|---|

## Top posts
1. ...

## Needs attention
- Gone or private posts; posts missing the campaign tag or brand mention.

## Notes
Counts are as of the fetch time and rounded by TikTok when large. Re-run to update; for a time series use the tiktok-video-stats-tracker skill. Cost: <credits> credits.
```

Offer a CSV of the table when there are more than 10 posts.

## Pitfalls

- Plays are a snapshot, not a final number: date the report.
- A post that is `not_found` may be hidden in some regions only; say "not visible to DataForTok at <time>", not "deleted".
- Do not infer paid status from `adAuthorized`.
- `mode: "test"` results are made up: never deliver them as a client report.
