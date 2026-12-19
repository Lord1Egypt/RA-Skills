---
name: tiktok-content-ideas
description: TikTok content idea generator grounded in real numbers. Fetches a set of TikTok videos from the user's niche (their own and competitors'), finds the ones that beat their creator's own baseline, and turns their topic, hook, format, length and sound into specific video ideas, each citing the source videos and the numbers behind it, plus an optional two-week posting plan. Use when the user asks for TikTok video ideas, content ideas, a TikTok content calendar or what to post next, and can share example video URLs. Data comes from the DataForTok TikTok API (datafortok.com), no TikTok login needed.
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

# TikTok content ideas from real numbers

Ideas built from what already worked in the niche, measured in this session. Every idea names the videos it comes from and their numbers. Never invent a source video, a number, or a forecast of plays for an idea.

## Data and cost

- **Data:** the [DataForTok](https://datafortok.com) TikTok API (100 free lookups (400 credits) on signup, no card). Use the MCP tools `tiktok_profile` and `tiktok_video` when they are connected; else run `python3 scripts/dft.py profile|video <inputs...>` with `DATAFORTOK_API_KEY` set. Neither? Stop and point the user to https://datafortok.com/signup (or a free `sk_test_` key for sample data). If a tool answers `status: running`, call `get_job` with its id later; never call the scraper again for the same input, that is a second charge.
- **Math:** `python3 scripts/metrics.py results.jsonl --thirds playsVsBaseline` computes each video's baseline ratio, rates and caption features, and the top third (no network, no credits). It reads `dft.py` output as is; with MCP, save each tool answer as one JSON line first. Without Python, use the formulas below and show the inputs next to each result.
- **Cost:** 4 credits per result. This skill: every video + one profile per creator. Example: the user's latest 10 videos + 3 competitors x 10 videos = 40 videos + 4 profiles = 44 results = 176 credits. Say the total before fetching; ask first above 25 results.

## Inputs

1. **10-60 video URLs** from the niche: ideally the user's own latest 5-15 videos plus the latest 5-15 of 2-5 accounts they see as competitors or role models. Latest videos in a row are better than hand-picked hits (they give each creator a real baseline).
2. The user's account (optional), what they sell or stand for, and their audience in one line.
3. How many ideas (default 10) and whether they want a two-week plan.

## Workflow

1. **Fetch all videos and one profile per creator.** Drop and list `unavailable` items.
2. **Compute per video:** plays vs the creator's baseline (median plays of their other videos in the list; needs 4+ videos per creator), engagement rate = (likes + comments + shares + saves) / plays, save rate, share rate, comment rate, plays as % of followers, hook (first caption line), format (`type`, `durationSeconds`, `music.original`), hashtags.
3. **Pick the proven videos:** those at 3x their creator's baseline or more. If fewer than 5, take the top third by plays vs baseline (or by plays as % of followers when creators have under 4 videos each). Say which rule you used and list the proven videos with their numbers.
4. **Read what each proven video offers:** the topic (from caption and hashtags: your reading, say so), the hook shape, the format, and its strongest reaction: high saves per play = reference value; high shares = send-to-a-friend; high comments = debate or question. Compare against the list's median for each rate.
5. **Write the ideas.** Each idea:
   - a working title and a draft hook line (first words of the caption or the first line spoken);
   - format: video or slideshow, target length from the source videos' lengths, original sound or the track the source used;
   - **source:** 1-3 proven videos with their plays-vs-baseline and the rate that stood out;
   - **adapt for the user:** how it fits their product or audience;
   - **watch after posting:** the one metric that tells if it worked (the rate that made the source stand out).
   Mark each idea **grounded** (same topic and format as proven videos) or **stretch** (combines patterns, or moves a proven format to a new topic). At least two thirds should be grounded.
6. **Two-week plan (if asked):** spread the ideas over the weekdays and UTC hours when the proven videos were posted, alternating formats. Say the posting times are where the sample's winners were posted, not proven best times.

## Output format

```markdown
# TikTok content ideas for <user / niche> (<fetched at, UTC>, DataForTok data)

**Built from:** <N> videos from <C> accounts; <k> proven videos (rule: <3x baseline / top third>).

## Proven videos
| Account | Video | Plays | Plays vs baseline | Standout rate | Hook | Format |
|---|---|---|---|---|---|---|

## Ideas
### 1. <title> (grounded)
- Hook: "<draft line>"
- Format: <video/slideshow>, ~<n> s, <sound>
- Source: <links>, <x>x baseline, saves <y>% of plays vs list median <z>%
- Adapt: ...
- Watch: <metric>

## Two-week plan
| Day | Idea | Format | Post at (UTC) |
|---|---|---|---|

## Limits
Ideas are drawn from <N> fetched videos; they show what worked for these accounts, not a forecast for yours. Topics are read from captions. DataForTok returns numbers and captions, not the footage: watch the source videos before you film. Cost: <credits> credits.
```

## Pitfalls

- Take the pattern (topic, hook shape, format), not the words: a reworded copy of a competitor's caption reads as a copy. Say what changes in "Adapt".
- A proven video's success may come from a sound or a moment that has passed: note its posted date and flag sources older than 90 days.
- With fewer than 10 videos or a single account, say the idea set is thin and suggest more URLs.
- `mode: "test"` results are made-up sample data: say so and give no ideas as grounded in them.
