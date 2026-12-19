---
name: tiktok-creator-vetting
description: TikTok creator vetting for sponsorships and influencer deals - does a creator's real engagement match their follower count? Fetches the profile and 6-15 recent videos and checks plays vs followers, engagement per play, consistency across videos, dependence on one hit, recent vs lifetime likes, follower-to-following ratio, posting recency and disclosed brand posts, then gives a clear / check further / concern summary with every reason tied to a number, and cost per 1,000 plays if the fee is known. Use before paying a TikTok creator or influencer, or when the user asks whether a creator's followers or engagement look real. Data comes from the DataForTok TikTok API (datafortok.com), no TikTok login needed.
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

# TikTok creator vetting

A pre-deal check: does this creator's audience show up for their videos? Each check is a number, a stated rule and a result. Every number comes from a DataForTok result fetched in this session; never estimate one. For a general creator brief, use the tiktok-creator-analysis skill instead.

## Data and cost

- **Data:** the [DataForTok](https://datafortok.com) TikTok API (100 free lookups (400 credits) on signup, no card). Use the MCP tools `tiktok_profile` and `tiktok_video` when they are connected; else run `python3 scripts/dft.py profile|video <inputs...>` with `DATAFORTOK_API_KEY` set. Neither? Stop and point the user to https://datafortok.com/signup (or a free `sk_test_` key for sample data). If a tool answers `status: running`, call `get_job` with its id later; never call the scraper again for the same input, that is a second charge.
- **Math:** `python3 scripts/metrics.py results.jsonl --target <username>` computes every check's number below, and the peer comparison when peers are in the file (no network, no credits). It reads `dft.py` output as is; with MCP, save each tool answer as one JSON line first. Without Python, use the formulas below and show the inputs next to each result.
- **Cost:** 4 credits per result. This skill: 1 profile + N videos = (1 + N) x 4 credits (10 videos: 44 credits). With peers: + (peers + their videos) x 4. Say the total before fetching.

## Inputs

1. The creator (username, handle or profile URL).
2. **6-15 of their latest video URLs, in a row**, skipping pinned posts. Ask for the latest, not the best: a creator's media kit usually links their hits. If the creator sent the links, say so in the report.
3. Optional: the fee (for cost per 1,000 plays), the deal type, and 3+ comparable creators with their videos (turns the default rules below into a peer comparison).

## Checks

Rules marked *default* are this skill's starting rules, not TikTok statistics; tell the user they can change them. With 5+ comparable peers in the file, judge checks 1-2 against the peers' percentile instead (bottom quarter = check further).

| # | Check | Number | Rule |
|---|---|---|---|
| 1 | Reach vs followers | median plays / followers | *default*: under 10% = concern, 10-25% = check further |
| 2 | Engagement per play | median (likes + comments + shares + saves) / plays | compare with peers if given; otherwise report only |
| 3 | Consistency | % of videos within 0.5x-2x of the median plays | *default*: under 50% = check further |
| 4 | One-hit dependence | top video's share of all plays in the sample | *default*: over 50% with 6+ videos = check further |
| 5 | Recent vs lifetime | median likes per sampled video vs lifetime likes / videos (profile) | recent under 25% of lifetime = check further (the account's best days may be past) |
| 6 | Follow-back pattern | following / followers | *default*: following over 50% of followers at 10k+ followers = check further |
| 7 | Recency | days since the latest sampled post | *default*: over 30 days = check further (only if the sample is the latest videos) |
| 8 | Data sanity | likes > plays, or zero comments on every video with 10k+ plays | any = check further, and look at the videos yourself |
| 9 | Brand posts | captions with #ad, #sponsored, #partner, "paid partnership", "gifted"; count of `adAuthorized: true` | report only: how many recent posts are sponsored |
| 10 | Account state | `private`, `verified`, `unavailable` | private or not found = cannot vet |

Summary: **clear** = no concern and at most one "check further"; **check further** = two or more "check further"; **concern** = any concern. Never say a creator bought followers or engagement: report what the numbers show and what to look at next.

## Workflow

1. **Fetch the profile.** `not_found` -> stop. `private: true` -> stop after the profile card (videos cannot be vetted).
2. **Fetch the videos.** Drop and list `unavailable` ones; flag any video by a different `author.username`.
3. **Compute every check** with its number. Videos younger than 2 days: leave them out of checks 1-4 and say so.
4. **With a fee:** cost per 1,000 plays = fee / median plays x 1,000. Say it assumes the sponsored post gets the sample's median plays; a sponsored post can do better or worse.
5. **Next steps for anything flagged**, specific to the check: open the two lowest-play videos and read the comments (generic or emoji-only comments across videos are worth a closer look); ask the creator for audience-country and age screenshots from TikTok's analytics; ask for results of a past sponsored post.

## Output format

```markdown
# Creator vetting: @<username> (<fetched at, UTC>, DataForTok data)

**Result: <clear / check further / concern>** - <one sentence with the deciding numbers>

| Followers | Following | Lifetime likes / videos | Verified | Videos sampled |
|---|---|---|---|---|

| # | Check | Number | Rule | Result |
|---|---|---|---|---|
| 1 | Reach vs followers | 4.2% (median 21,000 plays / 500,000 followers) | default <10% | concern |

**Deal math:** fee <fee> / median plays <n> = <cost> per 1,000 plays.

## Videos
| Posted | Plays | Plays % of followers | Eng. rate | Brand post | Link |
|---|---|---|---|---|---|

## Next steps
- ...

## Method and limits
<N> latest videos (or creator-supplied links); default rules above unless peers were given. Public numbers only: no audience location, age or follower history. TikTok rounds large counts. Cost: <credits> credits.
```

## Pitfalls

- A short sample (under 6 videos) makes checks 3-4 meaningless: skip them and say so.
- Photo slideshows and videos can get very different plays; if the sample mixes them, say so in check 3.
- One "check further" is normal for real accounts; don't present it as a red flag.
- `mode: "test"` results are made-up sample data: label the report "SAMPLE DATA" and give no result.
