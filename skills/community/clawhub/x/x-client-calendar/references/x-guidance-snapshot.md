# X guidance snapshot, read 2026-12-04

Re-read before relying on any line. Sources change and a snapshot is not a source.

## Creator Academy

- Launched by @XCreators on 2026-10-22 (https://x.com/XCreators/status/2113269139657875719), reachable from Creator Studio. Two tabs: Tools (Articles, Live Studio, Grok Imagine images, Grok Imagine videos) and Monetization (payout and subscription programs, contest winners).
- The guides are earlier X articles gathered in one place. The one with writing and growth advice is "The ultimate guide to Articles on X", published 2026-01-16 (https://x.com/XCreators/status/2011957172821737574).

## The Articles guide, in short (about long-form Articles)

- Start from a purpose: what the reader should think, feel or do, and who it is for.
- A specific, curiosity-driven title and a strong first line. X's example: "Why 95% of Productivity Advice Fails" beats "Tips for Better Productivity in 2026".
- Skimmable: paragraphs of 2 to 4 lines, subheadings every 3 to 5 paragraphs, lists over walls of text, one idea per paragraph.
- A natural voice, with "you" and "your". Too professional reads as boring.
- Show, don't tell: follow a claim with evidence.
- Cut 20 to 30 percent and remove filler.
- Visuals: images, screenshots, charts, embedded posts.
- End with a takeaway, a question or a call to action.
- Grow it: tease before publishing, pin a new Article for 24 to 72 hours, split excerpts into posts that link back, reply to early readers, reshare evergreen pieces.
- Articles need a qualifying paid plan. Check the plan before suggesting one.

## For You ranking (xai-org/x-algorithm, home-mixer/params/param.rs, read 2026-12-04)

Default weights multiply a viewer's predicted chance of each action:

| Action | Weight |
| --- | --- |
| reply | 5.0 (plus 15.0 on an original post from someone who follows the viewer back) |
| quote | 5.0 |
| share via DM | 5.0 |
| follow author | 4.0 |
| share | 2.118 |
| repost | 1.0 |
| like | 0.708 |
| click | 0.274 |
| open link | 0.2 |
| video open, video quality view | 0.0 |
| report | -234.0 |
| mute author | -58.8 |
| not interested | -55.72 |
| block author | -31.2 |

The README also lists three adjustments: a decaying factor on an author's later posts in a feed, a discount for posts from accounts the viewer does not follow, and a boost for authors with few impressions. A third-party summary says the copy-link share weight was set to 0 on 2026-11-13, while the file read here still showed 20.0: treat that weight as unknown.

What it supports: write for replies and forwards, never run reply or DM spam, keep a steady cadence from a small account. What it does not support: a link penalty, a video bonus, or any promise of impressions.
