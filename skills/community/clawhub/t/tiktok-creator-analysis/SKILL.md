---
name: tiktok-creator-analysis
description: TikTok creator and influencer analysis from public data. Reads a creator's profile and a sample of their videos for audience size, lifetime likes per video, engagement rate per video and what their best posts share (sound, hashtags, length, format), then gives a short verdict. Use when the user asks to research, vet, audit or summarize a TikTok creator or influencer, or asks "is this creator worth working with". Data comes from the DataForTok TikTok API (datafortok.com), no TikTok login needed.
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

# TikTok creator analysis

Turn one creator's public numbers into a short, sourced brief. Every number in the brief comes from a DataForTok result fetched in this session; never estimate a number you did not fetch.

## Inputs to collect

1. The creator: username, `@handle` or profile URL.
2. **Video URLs to analyze (3-20).** This skill fetches videos by URL. Ask the user to paste URLs (from the profile page, a campaign report, a spreadsheet). If they have none, do the profile-only version and say what the video step would add.
3. Optional: the purpose (sponsorship vetting, competitor research, content ideas) and a niche baseline the user trusts.

Before fetching, state the cost: 1 profile + N videos = (1 + N) x 4 credits.

## Workflow

1. **Fetch the profile.** MCP `tiktok_profile`, or `python3 scripts/dft.py profile <handle>`.
   - `unavailable not_found` -> stop and tell the user the account does not exist or is banned.
   - `private: true` -> report the public card only; its videos cannot be fetched.
   - Results with `mode: "test"` are sample data: label the whole brief "SAMPLE DATA".
2. **Fetch each video.** MCP `tiktok_video`, or `python3 scripts/dft.py video <url> <url> ...`. Skip and list any `unavailable` ones. Check `author.username` matches the creator; flag videos that belong to someone else.
3. **Compute per video:** like rate = likes / plays; engagement rate = (likes + comments + shares + saves) / plays; days since posted (from `createdAt`); plays per day.
4. **Compute for the creator:** median plays, median engagement rate, best and worst video by engagement rate, likes per video (profile `likes / videos`, lifetime), followers / following.
5. **Look for patterns across the top third vs the bottom third** of the sample by engagement rate: original sound vs library track (`music.original`), length (`durationSeconds`), photo vs video (`type`), shared hashtags, posting weekday/hour (UTC). Only claim a pattern when at least 3 videos show it; otherwise say "no clear pattern in this sample".
6. **Flags** (report, do not judge): plays far below followers on every sampled video; engagement driven by one outlier; `verified` status; very high following count; sampled videos all older than 90 days.

## Output format

```markdown
# @<username>: creator brief (<date>, DataForTok data)

**Verdict:** <2 sentences: who they are, how their content performs, fit for the user's purpose>

| Metric | Value |
|---|---|
| Followers / following | ... |
| Lifetime likes / videos | ... (... likes per video) |
| Videos sampled | N (posted <first date> to <last date>) |
| Median plays | ... |
| Median engagement rate | ...% |

## Videos
| Posted | Plays | Likes | Comments | Shares | Saves | Eng. rate | Sound | Link |
|---|---|---|---|---|---|---|---|---|

## What the best posts share
- ...

## Flags
- ...

## Method and limits
Sampled N videos chosen by the user, not a random sample. TikTok rounds large counts. Cost: X credits.
```

## Pitfalls

- A user-picked sample is biased (often their hits). Say so in "Method and limits".
- Lifetime likes per video is not current performance; the video sample is.
- Do not compare engagement rates across very different follower sizes without saying so: small accounts usually have higher rates.
- Never present sample (`mode: test`) data as real.
