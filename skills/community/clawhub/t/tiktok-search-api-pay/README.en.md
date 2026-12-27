[中文](README.md)

# tiktok-search-api-pay — Pay per query

> **💡 In one line**: Pay CNY 0.20 with WeChat, once, and get public TikTok data as JSON. Find breakout topics, peer creators, or comment-section themes. No signup, and no login to a TikTok account. **Public data only.** **Without this skill, the assistant cannot fetch a public TikTok API snapshot.**

**About this skill**: Pay-per-query public TikTok data. Keyword search for videos, a creator's posts, and video comments. About **CNY 0.20 + 10–20 seconds** each. Keywords: TikTok, search, comments, competitor analysis, pay per query, WeChat Pay.

**Version**: `1.1.0`. Changelog: `references/changelog.md` (Chinese). Needs Node.js 18+. Feedback: [TikTok搜索API·按次查询](https://www.guaikei.com).

Caps: search ≤30, posts ≤30, comments ≤40. Search optional `--region` (ISO alpha-2; omit = US-default).

## ✨ Scenarios

| Goal | What to run | How much | About |
| --- | --- | --- | --- |
| Breakout topics | Search keyword, most liked | Up to 30 | search 0.2 + comments 0.2 ≈ **CNY 0.4** |
| One creator | Paste profile → posts | Up to 30 | from 0.2 |
| Comment pain points | Paste video → comments | Up to 40 | 0.2 |

## ⏱️ Start

```bash
node scripts/search-cli.js --keyword "AI" --sort 1 --region JP --limit 10
node scripts/search-cli.js --keyword "AI" --sort 1 --region JP --limit 10 --dry-run
```

First run returns `payment_required`. After WeChat Pay, rerun with the same flags plus `--out-trade-no`.

## Actions

- `tt_search` / `tt_post` / `tt_comment`
- X402: `POST /skillpay/invoke` → pay → same body + `X-Out-Trade-No` → `GET /skillpay/tiktok/task`

See `SKILL.md` and `SECURITY.md` for the full contract.
