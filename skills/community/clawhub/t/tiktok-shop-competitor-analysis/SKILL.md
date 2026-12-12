---
name: tiktok-shop-competitor-analysis
description: "TikTok Shop competitor analysis: give 3+ TikTok videos by ONE competitor or creator and get one creator benchmark report: what they post, how their videos open (hooks), their formats, how they sell or lead viewers on, and a playbook to try, every point backed by a quote checked word for word in the video. Use when a TikTok Shop seller, brand or affiliate studies a competitor's videos, wants to know how a creator's videos are built, or wants ideas for their own next videos from proven formats. Reads public videos only (speech, on-screen text, caption), no TikTok login; shop sales, GMV, product listings and view or like counts are not read. Report: 1 credit per started 10 videos, plus each new video's read (2 credits under a minute). Needs a LinkDigest API key (5 free credits on sign-up, no card)."
version: 1.0.1
homepage: https://linkdigest.dev/platforms/tiktok?ref=skill-tiktok-shop-competitor-analysis
metadata: {"openclaw":{"requires":{"anyBins":["python3"]},"primaryEnv":"LINKDIGEST_API_KEY","envVars":[{"name":"LINKDIGEST_API_KEY","required":true,"description":"LinkDigest API key (starts with ld_live_), from https://linkdigest.dev/signin?ref=skill-tiktok-shop-competitor-analysis&next=/app/keys — sign-up gives 5 free credits, no card"}],"homepage":"https://linkdigest.dev/platforms/tiktok"}}
required_environment_variables:
  - name: LINKDIGEST_API_KEY
    prompt: "LinkDigest API key (starts with ld_live_)"
    help: "https://linkdigest.dev/signin?ref=skill-tiktok-shop-competitor-analysis&next=/app/keys"
    required_for: "reading the TikTok videos and writing the report; sign-up gives 5 free credits, no card"
---

# TikTok Shop competitor analysis (creator benchmark report)

Sellers who study a competitor watch that account's videos one by one and take notes. This skill reads them all through LinkDigest (the speech, the words on screen, the caption and hashtags) and writes **one report about the creator**. When at least 3 links in a batch, and 70% or more of them, come from the same creator, LinkDigest writes a creator report instead of a plain comparison:

- **The numbers, counted by code:** videos read, the date range they were posted in, median length.
- **What they post, how their videos open, their formats,** and how they sell or lead viewers on when the videos do.
- **A playbook** you can try in your own videos.
- **Every point quotes the video it comes from** (#1, #2, …) and is checked word for word (✓ found, ✗ not found), with a count of how many of the videos share it (2/3).
- **What it could not judge,** said plainly instead of guessed.

## Run it

```bash
export LINKDIGEST_API_KEY=ld_live_...   # https://linkdigest.dev/signin?ref=skill-tiktok-shop-competitor-analysis&next=/app/keys — 5 free credits

# Three videos by one brand account (a cleaning-sponge brand) → one creator report
python3 {baseDir}/scripts/compare.py \
  https://www.tiktok.com/@scrubdaddy/video/7670279337764998431 \
  https://www.tiktok.com/@scrubdaddy/video/7653903770107055391 \
  https://www.tiktok.com/@scrubdaddy/video/7634220568027335967

# Your competitor: one link (or a whole share text) per line, 3 or more by the same account
python3 {baseDir}/scripts/compare.py --file links.txt --label "competitor A"
```

The report is Markdown on stdout, followed by each link and whether it was read; the last stderr line says the credits used. `--format json` returns the batch JSON instead (`synthesis` holds the report, `items` each link's status).

For the agent:
1. **Collect 3 or more links by the same account.** The user copies them from the competitor's profile (Share → Copy link, or the browser address); `vt.tiktok.com` share links work. Never make up a video id. Mixed accounts get a normal comparison instead.
2. **Run `compare.py`** and show the report as it comes. Do not rewrite the quotes; ✓ means the words were found in that video.
3. **Report the credits used** (last stderr line), and list any link that could not be read (it costs nothing).

## What it does not do

- It reads the videos, not the shop or the account: no sales, GMV, prices, product listings, ad data, followers, or view / like / comment counts (TikTok does not give them to us), so it cannot rank the videos by performance. It judges from what the videos say and show.
- Public videos only. TikTok declines to serve some posts to us (in our test, two from 2024 by the same account); those are listed as not read and cost nothing. If fewer than 3 by the creator read, the report is a plain comparison: add more links.
- It does not log in, post, comment or follow, and it never downloads or re-uploads videos.

## Cost

| Step | Credits |
| --- | --- |
| A link anyone has read before (cache) | 0 |
| A new video under 1 min / 3 min | 2 / 4 |
| The report | 1 per started 10 links |
| A link that can't be read | 0 |

Measured 2026-12-06 on the example above: all 3 read (one already cached, two new at 2 credits each) and the creator report took 1 credit, 5 credits in all; the report named the account's recurring 'Doctor Daddy' skit persona, the durability-challenge hook and the holiday posts, each with ✓ quotes. While the three are cached, running the example costs only the report: 1 credit. When credits run out a read answers 402 and nothing is charged; the smallest top-up is 50 credits for $1.50.

## Also

The same report for Douyin, Xiaohongshu, YouTube, Instagram and Lemon8 creators: the `creator-benchmark-report` skill. Remote MCP: `https://linkdigest.dev/mcp` (`compare_links`). Privacy: only the links go to linkdigest.dev; no TikTok account or cookie is asked for or used. https://linkdigest.dev/privacy · Support: support@linkdigest.dev
