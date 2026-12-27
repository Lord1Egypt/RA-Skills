[中文](README.md)

# kuaishou-search-api-pay — Pay per query

> **💡 In one line**: Pay CNY 0.20 with WeChat, once, and get public Kuaishou data as JSON. Find breakout topics, peer creators, or comment-section themes. No signup, and no login to a Kuaishou account. **Public data only.** **Without this skill, the assistant cannot fetch a public Kuaishou API snapshot.**

**About this skill**: Pay-per-query public Kuaishou data. Keyword search for videos, a creator's posts and follower counts, and video comments. About **CNY 0.20 + 10–20 seconds** each. Keywords: Kuaishou, kwai, search, comments, competitor analysis, pay per query, WeChat Pay.

**Version**: `1.0.0`. Changelog: `references/changelog.md` (Chinese). Needs Node.js 18+. Feedback: [快手搜索API·按次查询](https://www.guaikei.com).

Caps: search ≤30, posts ≤50, comments ≤60.

## ✨ Scenarios

| Goal | What to run | How much | About |
| --- | --- | --- | --- |
| Breakout topics | Search keyword, most liked | Up to 30 | search 0.2 + comments 0.2 ≈ **CNY 0.4** |
| One creator | Paste profile → posts | Up to 50; `limit 0` = counts only | from 0.2 |
| Comment pain points | Paste video → comments | Up to 60 | 0.2 |

## ⏱️ Start

```bash
node scripts/search-cli.js --keyword "具身智能" --sort 2 --limit 10
node scripts/search-cli.js --keyword "具身智能" --sort 2 --limit 10 --dry-run
```

First run returns `payment_required`. After WeChat Pay, rerun with the same flags plus `--out-trade-no`.

## Actions

- `ks_search` / `ks_post` / `ks_comment`
- X402: `POST /skillpay/invoke` → pay → same body + `X-Out-Trade-No` → `GET /skillpay/kuaishou/task`

See `SKILL.md` and `SECURITY.md` for the full contract.
