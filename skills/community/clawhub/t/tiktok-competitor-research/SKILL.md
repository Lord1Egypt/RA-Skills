---
name: tiktok-competitor-research
description: TikTok competitor content research across several accounts. Fetches each competitor's profile and a list of their recent video URLs, then maps what each one posts (format, length, original sound vs trending track, hashtags, posting days and hours, caption style), which of their videos beat their own baseline, and the openings no competitor covers well. Use when the user names competitor or peer TikTok accounts and asks what they post, what works for them, how often they post, or how to position against them on TikTok. Data comes from the DataForTok TikTok API (datafortok.com), no TikTok login needed.
compatibility: Needs the DataForTok MCP server or DATAFORTOK_API_KEY (see the datafortok-api skill). Scripts need Python 3.9+.
metadata:
  author: DataForTok
  version: "1.0"
  homepage: https://datafortok.com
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

# TikTok competitor content research

Map what competitors post and what works for each of them, from profiles and videos fetched in this session. This is about content; to rank creators by size and engagement for a goal, use the tiktok-creator-comparison skill. Never estimate a number you did not fetch.

## Data and cost

- **Data:** the [DataForTok](https://datafortok.com) TikTok API (100 free lookups (400 credits) on signup, no card). Use the MCP tools `tiktok_profile` and `tiktok_video` when they are connected; else run `python3 scripts/dft.py profile|video <inputs...>` with `DATAFORTOK_API_KEY` set. Neither? Stop and point the user to https://datafortok.com/signup (or a free `sk_test_` key for sample data). If a tool answers `status: running`, call `get_job` with its id later; never call the scraper again for the same input, that is a second charge.
- **Math:** `python3 scripts/metrics.py results.jsonl` computes every per-account median, mix and baseline below (no network, no credits); add `--target <your username>` to put the user's own account against the competitors. It reads `dft.py` output as is; with MCP, save each tool answer as one JSON line first. Without Python, use the definitions below and show the inputs next to each result.
- **Cost:** 4 credits per result. This skill: one profile per account + every video. Example: 4 competitors with 10 videos each = 44 results = 176 credits; adding the user's own account with 10 videos = 55 results = 220 credits. Say the total before fetching; ask first above 25 results.

## Inputs

1. **2-10 competitor accounts** (usernames, handles or profile URLs).
2. **5-20 recent video URLs per competitor: their latest videos in a row**, copied from the profile grid, skipping pinned posts. A run of latest videos gives the posting cadence and an honest baseline; a hand-picked set gives neither. If the user cannot get URLs, do the profile-only version and say what the videos would add.
3. Optional: the user's own account and videos, the user's product or audience, and the question ("what should we post that they don't").

## Workflow

1. **Fetch the profiles, then the videos.** Drop `unavailable` items and list them; check each video's `author.username` matches the account it was given for. A private account: profile card only.
2. **Per account, compute:**
   - size: followers, following, lifetime likes per video (`likes / videos`, lifetime), band (nano < 10k, micro 10k-100k, mid 100k-1M, macro > 1M);
   - performance in the sample: median plays, median engagement rate = (likes + comments + shares + saves) / plays, median save and share rate, median plays as % of followers;
   - content mix: % photo slideshows (`type`), median length (`durationSeconds`), % original sound (`music.original`) and the library tracks used (`music.title`), most used hashtags, median caption words, most common hook features (question, number, POV, how-to, you-language);
   - cadence (only when the videos are the latest in a row): videos / days between the first and last post, posting weekdays and hours (UTC);
   - their own best videos: plays vs the median of their other videos in the list (needs 4+ videos), top 2 per account with the hook quoted.
3. **Across accounts:** hashtags used by 2+ competitors; formats or lengths that beat their account's baseline for 2+ competitors; what each account does that the others do not.
4. **Openings for the user:** formats, topics (read from captions and hashtags) or posting slots that are rare among the competitors, or that one competitor does well and the others skip. Each opening cites the videos and numbers behind it, and says whether it is "shown to work" (a competitor's outlier) or "untested" (nobody does it). Do not predict plays for the user.
5. With the user's account included, add a row for it in every table and say where it stands.

## Output format

```markdown
# TikTok competitor research: <accounts> (<fetched at, UTC>, DataForTok data)

**Summary:** <3 sentences: who is biggest, who performs best for their size, the clearest opening>

## Overview
| Account | Band | Followers | Videos in sample | Median plays | Median eng. rate | Plays % of followers | Posts/week* |
|---|---|---|---|---|---|---|---|

## Content mix
| Account | Photo % | Median length | Original sound % | Top hashtags | Median caption words | Common hook style |
|---|---|---|---|---|---|---|

## What works for each
### @<competitor>
- Best: "<hook>" (<plays>, <x>x their baseline, <format>, <length>) <link>
- ...

## Patterns across competitors
- ...

## Openings for you
1. <opening> - <shown to work / untested>; evidence: <videos and numbers>

## Method
Latest <n> videos per account (or user-picked: say so). *Posts/week only for runs of latest videos. Baseline = median plays of the account's other videos in the sample. Counts rounded by TikTok once large. Cost: <credits> credits.
```

Offer a CSV of every video (`metrics.py --csv competitors.csv`) when there are more than 20.

## Pitfalls

- Big accounts get more plays on everything; compare formats within an account (vs its own baseline), not raw plays across accounts.
- Topic labels read from captions are your reading, not data: say "from captions".
- Posting hours are UTC; convert only if the user names a time zone.
- Videos younger than 2 days are still climbing: mark them "early" in the best-video lists.
- `mode: "test"` results are made-up sample data: label the report "SAMPLE DATA" and draw no conclusions.
