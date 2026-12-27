# Weekly analytics report

A short report on the last 7 days against the 7 days before, from the numbers Ampost stores. Report
only numbers the commands return; never estimate a missing one.

- **What has analytics:** Facebook Pages, Instagram, Threads, TikTok, Bluesky, YouTube and Pinterest accounts
  (YouTube and Pinterest only for posts published through Ampost), X accounts that opted in, and
  Telegram followers. LinkedIn and Discord have none. Exit code 4 with `ANALYTICS_NOT_ENABLED` means
  none of the matching accounts has analytics; `details.accounts` says why per account.
- Numbers are as fresh as `syncedAt`: Ampost reads them in the background, and Meta can lag a day or
  two. Say so when the latest days look low.

## Steps

1. **Pick the dates.** Days are UTC dates (`YYYY-MM-DD`), both ends included. This week: `--to` today,
   `--from` today minus 6 days. Last week: the 7 days before that. Use other ranges if the user asks.
   Narrow with `--platform`, `--platform-set` or `--account` if asked.
2. **Totals.** `ampost analytics overview --from 2026-11-16 --to 2026-11-22 --json`, then again for
   last week. Per account and in `totals`: `posts`, the `metrics` sums (views, reach, likes, comments,
   shares, saves) and followers with their change. The sums are each post's lifetime totals for posts
   published in the range. Keep `unavailableAccounts` with their reasons.
3. **Followers.** `ampost analytics followers --from ... --to ... --json` for the daily follower
   counts per account. A missing day means Ampost has no snapshot for it; do not fill it in.
4. **Top posts.** `ampost analytics posts --all --json` (newest first). Keep this week's posts by
   `publishedAt` and rank them by views, or by engagement = likes + comments + shares + saves where
   views are null. Take the top 3-5. Skip entries whose `analyticsStatus` says there are no metrics.
5. **Write the report:**
   - a one-line summary: the main change against last week;
   - a table per account: posts, views, reach, engagement, followers and their change, with the
     difference from last week in % ("n/a" when last week was 0 or null);
   - the top posts with platform, first line of text, views, engagement and `publishedUrl`;
   - accounts without data and why, and accounts whose `syncState` is `reconnect_required` (see
     [reconnect-accounts](reconnect-accounts.md));
   - one to three observations backed by the numbers. No advice the data does not support.
6. Offer to save the report as a Markdown file if the agent can write files.

## Edge cases

- **Null metrics:** platforms do not report every metric (`null`). Show "n/a" and leave it out of
  sums, rather than counting it as 0.
- **No posts this week:** report the follower change and say there were no posts.
- **X** analytics depend on the plan and are turned on per account; ask before turning them on.
