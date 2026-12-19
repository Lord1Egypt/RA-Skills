---
name: tiktok-creator-comparison
description: TikTok creator comparison from public data. Puts several TikTok accounts side by side (followers, lifetime likes per video, follower-to-following ratio and, with sample videos, median plays and engagement rate) and ranks them for a stated goal such as a sponsorship shortlist or competitor benchmark. Use when the user gives two or more TikTok accounts and asks which is bigger, better, more engaged, or a better fit. Data comes from the DataForTok TikTok API (datafortok.com), no TikTok login needed.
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

# Compare TikTok creators

## Inputs

1. 2-50 creators (usernames, handles or profile URLs).
2. The goal, in one line ("pick 3 for a skincare launch", "benchmark us against 4 competitors"). The ranking depends on it.
3. Optional, for engagement: 3-10 video URLs per creator. Without them, compare profiles only and say engagement was not measured.

State the cost first: creators x 4 credits, plus videos x 4 credits.

## Workflow

1. **Profiles:** `python3 scripts/dft.py profile <a> <b> <c> ...` (or MCP `tiktok_profile` per creator). Drop `not_found` accounts and list them. Keep private accounts but mark them: their videos cannot be fetched.
2. **Videos (if given):** `python3 scripts/dft.py video <urls...>`; group results by `author.username`.
3. **Per creator compute:** followers; likes per video (lifetime) = likes / videos; followers / following; and from videos: median plays, median engagement rate = (likes + comments + shares + saves) / plays, plays as % of followers.
4. **Rank for the goal.** Default weights, adjust to the goal and say what you used:
   - reach goal: followers 50%, median plays 50%;
   - engagement/sponsorship goal: median engagement rate 50%, plays as % of followers 30%, followers 20%;
   - competitor benchmark: no score, just the table sorted by followers, with the user's own account highlighted.
5. **Size bands:** label each creator nano (<10k), micro (10k-100k), mid (100k-1M), macro (>1M) followers, and compare engagement within a band before across bands.

## Output format

```markdown
# TikTok creator comparison: <goal> (<date>, DataForTok data)

| Rank | Creator | Band | Followers | Likes/video (lifetime) | Median plays | Median eng. rate | Plays % of followers | Notes |
|---|---|---|---|---|---|---|---|---|

**Recommendation:** <who and why, 2-3 sentences, tied to the goal>

**Method:** <weights used>; videos per creator: <n or "not measured">; TikTok rounds large counts; cost <credits> credits.
**Not found / private:** ...
```

## Pitfalls

- Lifetime likes per video favors older accounts with past hits; recent video samples are the better engagement signal.
- Unequal video samples (3 for one creator, 10 for another) make medians uneven: say so.
- If any result has `mode: "test"`, the data is made up: label the table "SAMPLE DATA" and do not rank.
