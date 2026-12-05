# Research playbook

Open the section you are on. Two jobs: read what X says, then measure what the niche does.

## Creator guidance

Where it lives, newest first:

- X's Creator Academy: the creator menu in the X app and web (Creator Studio, Tools, "Creator Academy"). It has a Tools tab and a Monetization tab. The app view needs a signed-in account the agent may not have, so work from the public posts and articles below.
- @XCreators posts and the articles they link. Fetch an article post with `get_posts_by_id` and `post.fields` including `article` and `public_metrics`; the guide text is in `article.plain_text`.
- X Help Center pages for the feature in question.
- Reporting on a launch is a secondary source. Label it so, and prefer the X post it quotes.

For each source record: title, URL, date, impressions if shown, and **what it covers**. The Creator Academy's writing and growth advice sits in its Articles guide. It is about long-form Articles, not posts. Apply it to posts only by analogy and say so. Monetization guides (payout programs, subscriptions) are not client-acquisition advice: leave them out unless the goal is payouts.

Write each piece of guidance as a pair: what X says, and how the calendar uses it. If you cannot show how it is used, it does not belong in the deliverable.

Ranking code: X published its For You ranking at `github.com/xai-org/x-algorithm`. The weights are in `home-mixer/params/param.rs`. Read the file in the session before quoting a number. The weights multiply a viewer's predicted chance of an action, not raw counts, and the file's own comments say not to read them as count equivalents. Third-party summaries drift, so check them against the file.

## Niche pull

Goal: the top-engaging recent posts from people the owner's buyers and peers follow, plus what offer posts earned.

1. Pick 6 to 10 accounts whose posts the audience sees: the well-known voices in the niche, a few mid-size builders, and peers at the owner's size. Resolve handles with `get_users_by_usernames`.
2. For each, `get_users_posts` with `exclude: [replies, retweets]`, `start_time` 30 days back, `max_results: 100`, `post.fields` created_at, public_metrics, attachments, text, note_post, and `expansions` author_id, attachments.media_keys, with `media.fields` type, duration_ms.
3. Add 3 to 5 keyword searches with `search_posts_all` (same fields), for example: the niche terms, the buyer's pain ("agent-written PRs"), and offer wording ("taking clients", "DM me"). Do not trust `min_faves:` or `min_likes:` to filter results. Filter by metrics yourself.
4. Save every raw response to a file. Run `python scripts/analyze_posts.py <files> --min-likes <n>` and keep its output with the deliverable's notes. Pick `--min-likes` so about a third of the sample qualifies.
5. Read the full text of the top 10 and of the best post from a small account. Note what the first line does, what follows, whether media is attached, where the link sits, and how it ends.
6. Reply strategy: X search can show replies under a high-engagement post (`conversation_id:`). Read a few for what earns replies from the author and from others. Note it as a pattern, not data.

Fill this table for the findings:

| Pattern | Evidence (counts, account sizes, link) | How the calendar uses it |
| --- | --- | --- |

## Limits to state in the deliverable

- Inspiration (X's top posts by engagement view) is inside the app and has no API. The pull above is a stand-in.
- The sample is the accounts you chose. Large accounts earn engagement from who they are, so use them for format and hook signals, not for reach expectations.
- Counts from one month are not seasonal truth. Say the dates.
- Posting-time advice comes from nowhere official. Report the hours you measured and tell the owner to test slots in X Analytics.
- Engagement bait (roll-call and follow-train posts) draws peers, not buyers. Measure it, then leave it out.
