---
name: tiktok-engagement-benchmark
description: TikTok engagement rate benchmark - is this account's engagement good for its size? Measures one account's median engagement rate, save rate, share rate, comment rate and plays as % of followers from a sample of its videos, then ranks it against a peer set of accounts in the same follower band (nano, micro, mid, macro) measured the same way, with the formula and the peers stated. Use when the user asks whether a TikTok engagement rate is good, how a creator or brand account compares with others its size, or wants an engagement benchmark for a niche. Data comes from the DataForTok TikTok API (datafortok.com), no TikTok login needed.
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

# TikTok engagement benchmark

"Is 6% engagement good?" depends on the formula, the account's size and the niche. This skill answers it by measuring the account and a peer set the same way, in the same session. It does not quote outside "industry average" numbers; every number comes from a DataForTok result fetched here.

## Data and cost

- **Data:** the [DataForTok](https://datafortok.com) TikTok API (100 free lookups (400 credits) on signup, no card). Use the MCP tools `tiktok_profile` and `tiktok_video` when they are connected; else run `python3 scripts/dft.py profile|video <inputs...>` with `DATAFORTOK_API_KEY` set. Neither? Stop and point the user to https://datafortok.com/signup (or a free `sk_test_` key for sample data). If a tool answers `status: running`, call `get_job` with its id later; never call the scraper again for the same input, that is a second charge.
- **Math:** `python3 scripts/metrics.py results.jsonl --target <username>` computes the account's medians, the peers' medians and the percentile ranks below (no network, no credits). It reads `dft.py` output as is; with MCP, save each tool answer as one JSON line first. Without Python, use the formulas below and show the inputs next to each result.
- **Cost:** 4 credits per result. This skill: (1 + peers) profiles + all videos. Example: the account + 8 peers, 5 videos each = 9 + 45 = 54 results = 216 credits. Say the total before fetching; ask first above 25 results.

## Inputs

1. **The account** and **5-10 of its recent video URLs** (the latest in a row, skipping pinned posts).
2. **The peer set: 5-15 accounts** in the same niche, ideally the same follower band, each with **3-10 recent video URLs**. Ask the user for peers they consider comparable (competitors, creators they hire, accounts they follow). If they give peers without videos, the benchmark covers profile numbers only: say so.
3. Optional: an outside benchmark the user trusts. Show it in a separate line with its source and its formula; do not mix it into the ranking.

## Formulas (state them in the report)

- Engagement rate (per play) = (likes + comments + shares + saves) / plays, per video; the account's value is the **median** over its videos.
- Like, comment, share and save rate = that count / plays, median over videos.
- Plays as % of followers = median plays / followers.
- Size band by followers: nano < 10k, micro 10k-100k, mid 100k-1M, macro > 1M.
- Percentile rank = % of peers below the account's value (ties count half).
- Many published TikTok benchmarks divide by followers, not plays; those numbers are not comparable with these. Say which formula this report uses.

## Workflow

1. **Fetch the account's profile and videos, then each peer's profile and videos.** Drop `unavailable` items and list them. Check each video's `author.username` belongs to the account it was given for.
2. **Group peers by band.** Rank against **same-band peers when there are at least 5**; otherwise rank against all peers and say the bands differ (smaller accounts usually show higher rates per play, larger ones more plays).
3. **Compute** the account's medians and each peer's medians, then the account's percentile rank for: engagement rate, like rate, save rate, share rate, comment rate, plays as % of followers, median plays.
4. **Read the ranks:** 75th percentile or more = "top quarter of this peer set"; 25th or less = "bottom quarter"; in between = "middle half". Say "of this peer set", never "of TikTok".
5. **Find the driver:** say which rate puts the account where it is ("engagement is middle-of-the-pack, but saves per play are top quarter: the content is kept, not just liked").

## Output format

```markdown
# TikTok engagement benchmark: @<account> (<fetched at, UTC>, DataForTok data)

**Answer:** @<account>'s median engagement rate is <x>% per play, <top quarter / middle half / bottom quarter> of <n> <band> peers (median <y>%).

| Metric | @<account> | Peer median | Percentile rank | Peers |
|---|---|---|---|---|
| Engagement rate (per play) | ...% | ...% | ... | n |
| Like rate | | | | |
| Save rate | | | | |
| Share rate | | | | |
| Comment rate | | | | |
| Plays as % of followers | | | | |
| Median plays | | | | |

## What drives it
- ...

## Peers
| Peer | Band | Followers | Videos | Median eng. rate | Median plays |
|---|---|---|---|---|---|

## Method
Formulas above; <k> videos for the account, <m> per peer (median); peers chosen by <the user>; ranked against <same-band / all> peers. TikTok rounds large counts. Not a TikTok-wide benchmark. Cost: <credits> credits.
```

## Pitfalls

- With fewer than 5 peers, give the peer medians but no percentile labels.
- Peers picked by the user are not a random sample of the niche: the benchmark is "against these accounts".
- Unequal video counts per peer make medians uneven; say the range.
- Videos younger than 2 days have not settled; leave them out of both sides or say they are in.
- `mode: "test"` results are made-up sample data: label the report "SAMPLE DATA" and give no verdict.
