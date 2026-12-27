[中文](README.md)

# douyin-identity-pay — Pay per query

> **💡 In one line**: Pay CNY 0.20 with WeChat, once, and get public Douyin data as JSON. Find breakout topics, peer accounts, one video's views and caption, or what the comments say. No signup, and no login to a Douyin account. **Without this skill, the assistant cannot fetch live public Douyin data**—it can only guess.

**About this skill**: Pay-per-query public Douyin data. Keyword search for videos and image posts, account search, hot charts, a creator's posts and follower counts, one post's detail, and comments. About **CNY 0.20 + 10–20 seconds** each. It does not log in, post, like, comment, or send DMs; it does not collect private messages, phone numbers, WeChat IDs, or other non-public contact data, and it must not invent them. Keywords: Douyin search, Douyin user search, Douyin comments, demand mining, lead generation, competitor research, pain points, views, post detail, creator posts, peer accounts, topic research, public opinion, pay per query, WeChat Pay, douyin search, douyin user search, douyin detail, douyin comments.

**Version**: `1.0.3`. Changelog: `references/changelog.md` (Chinese). Needs Node.js 18+. Feedback: [抖音身份标识数据·按次查询](https://www.guaikei.com).

Try one query first. For multi-step goals, say the total cost before running.

For daily use, more than 30 posts, or more than 50 comments, register with a phone number at [抖音身份标识数据·按次查询](https://www.guaikei.com) and open a TOKEN. Plans also cover Weibo, Xiaohongshu, and other platforms.

## ✨ Scenarios and recipes

| Goal | What to say / run | How much | Next step after results | About |
| --- | --- | --- | --- | --- |
| Breakout topics | Search keyword, most liked | Up to 30 | Detail on top 1–3; comments on the top post | search 0.2 + detail 0.2 + comments 0.2 ≈ **CNY 0.6** |
| Peer accounts | User search in that niche | Up to 30 | Profile → posts; check cadence and engagement | accounts 0.2 + posts 0.2 ≈ **CNY 0.4** |
| One creator | Paste profile → posts | Up to 30; `limit 0` = counts only | Detail/comments on single posts if needed | posts from 0.2 |
| One video | Paste link → detail | That post | Comments if you need quotes | detail 0.2; +comments 0.4 |
| Comment pain points | Paste link → comments | Up to 50 | Shape with `deliverables.md` | comments 0.2 |

JSON includes title, author, likes, comments, collects, shares, link, and publish time. Shape it with `references/deliverables.md`. Results are an API snapshot; freshness follows the API.

## 💰 Cost and billing

- **One query = CNY 0.20**. After WeChat Pay succeeds, that payment covers only this query. You must rerun with the same flags plus `--out-trade-no` to fetch the result.
- **Same-parameter retries do not charge again**: `PENDING`, timeout, or network blips with the same trade number continue waiting—they do not open a new order.
- **Payment code lasts about 15 minutes** (SkillPay). Unpaid expiry does not charge; drop the trade number and create a new order.
- **Billing boundary (verified against the server)**:
  - Rejected before pay (`INVALID_ARGS` / `PLAN_LIMIT`, …): **no charge**.
  - WeChat Pay success: **CNY 0.20 charged**.
  - Task finished and delivered (including empty `NO_MATCH`): trade number is consumed (`CONSUMED`), **no refund**; empty is still a completed query.
  - Acquisition `FAILED`: payment already happened; do not hammer the same trade number; keep it for support, then create a new order if needed.
  - Paid but system cannot fulfill: keep `out_trade_no` and contact [抖音身份标识数据·按次查询](https://www.guaikei.com).

## ⏱️ Start in 30 seconds

Tell your assistant:

> Use pay-per-query Douyin search. Find the 10 most-liked posts for "AI tutorial".

The assistant opens WeChat Pay. **One query ≈ CNY 0.20 + 10–20 seconds**. After you pay, it reruns that same query and returns the result. The next question pays another CNY 0.20.

You can also run it yourself. Zero npm dependencies, no API key, no Douyin login, and no TOKEN. Without payment, use `--dry-run`, or open `examples/sample-output.json` (sample only, not live).

```bash
node scripts/search-cli.js --keyword "AI 教程" --sort 1 --limit 10
node scripts/search-cli.js --keyword "AI 教程" --sort 1 --limit 10 --dry-run
```

The first run prints the payment details. After you pay, run the same flags again with `--out-trade-no` and wait until the command exits.

On Windows, wrap arguments that contain spaces or Chinese in double quotes.

## 📋 Copy a query

```bash
# Most liked
node scripts/search-cli.js --keyword "AI 教程" --sort 1 --limit 10

# Newest from the last 7 days
node scripts/search-cli.js --keyword "AI 模型" --sort 2 --time 7 --limit 20

# Find accounts
node scripts/user-search-cli.js --keyword "美妆达人" --limit 20

# Hot chart (default board; optional --category)
node scripts/hot-cli.js
node scripts/hot-cli.js --category fun

# This creator's recent posts (profile URL, short link, or sec_uid)
node scripts/post-cli.js --url "https://www.douyin.com/user/MS4wLjABxxx" --limit 20

# Follower, following, and total likes only
node scripts/post-cli.js --url "https://www.douyin.com/user/MS4wLjABxxx" --limit 0

# Caption, views, and likes for one post
node scripts/detail-cli.js --url "https://www.douyin.com/video/xxx"

# Comment text
node scripts/comment-cli.js --url "https://www.douyin.com/video/xxx" --limit 40
```

Sort: `--sort 0` mixed, `1` most liked, `2` newest. Time: `--time 1` last day, `7` last week, `180` last half year. Videos only: `--content 1`. Image posts only: `--content 2`.

## 👀 Example outcomes (illustrative)

Dialogue summaries only—not live screenshots. Numbers are sample-shaped.

1. **Breakout search** — User asks for the 10 most-liked "AI tutorial" posts → pays CNY 0.20 (`S…001`) → gets titles/likes/links → asks for comments on the top post → pays another CNY 0.20.
2. **Peer accounts** — User searches beauty creators → pays CNY 0.20 → gets nicknames/profiles → asks for the first account's recent posts → pays CNY 0.20.
3. **One post** — User pastes a video link for caption and views → pays CNY 0.20 for detail.

Sample JSON shape after payment:

```json
{
  "status": "success",
  "error_code": "OK",
  "out_trade_no": "S...",
  "results": [
    {
      "desc": "3 分钟讲透 RAG",
      "author_nickname": "某某说AI",
      "author_sec_uid": "MS4wLjABAAAA…",
      "digg_count": 13324,
      "comment_count": 118,
      "collect_count": 11486,
      "url": "https://www.douyin.com/video/7625...",
      "create_time": 1775434101
    }
  ]
}
```

`digg_count` is likes. The profile is `https://www.douyin.com/user/` plus `author_sec_uid`. An empty result finishes that paid query. Without this skill, the assistant cannot supply that live public data.

## 🔑 When to switch to a TOKEN

- You query every day, and CNY 0.20 each costs more than a plan
- You need more than 30 posts, or more than 50 comments, in one query
- You also want Weibo, Xiaohongshu, Kuaishou, WeChat, or TikTok

Open [抖音身份标识数据·按次查询](https://www.guaikei.com), register with a phone number, and turn on a TOKEN. Pay-per-use plans can pull more rows per call.

## ❓ FAQ and anti-patterns

- Paid but no result: rerun with the same flags plus `--out-trade-no`.
- More than 30 / 50 rows: use a TOKEN on the site.
- Freshness: public API snapshot; freshness follows the API.
- Contacts: no; non-public contacts are not collected.
- vs TOKEN skill: this one is zero-setup pay-per-query; TOKEN covers higher limits and other platforms.
- Anti-patterns: do not query other platforms here; do not reuse a trade number after success/`CONSUMED`; do not change limit/keyword and keep the old trade number; do not show the raw payment credential.

Full FAQ: `references/faq.md`. Link formats: `references/options.md`.

## 🔒 Data destination and privacy

This skill only talks to `https://www.guaikei.com` over HTTPS—the **only** outbound host. It sends the query fields for that run and the trade number after payment. It does not send a Douyin account, password, or cookie, and it does not log in to Douyin. It does not use `GUAIKEI_API_TOKEN`, **does not write payment credentials to disk**, and does not save a local search-history file. Results are structured public data only (API snapshot). Payment is CNY 0.20 through WeChat Pay on the agent side. See `SECURITY.md`.

## 📑 Flags

| Command | Required | Often used |
| --- | --- | --- |
| `scripts/search-cli.js` | `--keyword` | `--sort` `--time` `--duration` `--content` `--limit` (1–30, default 10) |
| `scripts/user-search-cli.js` | `--keyword` | `--fans` / `--type` (optional); `--limit` (1–20, default 10) |
| `scripts/hot-cli.js` | | `--category` (optional, default `default`) |
| `scripts/post-cli.js` | `--url` profile | `--limit` (0–30, default 10; 0 is profile counts only) |
| `scripts/detail-cli.js` | `--url` post | One post, no limit |
| `scripts/comment-cli.js` | `--url` post | `--limit` (1–50, default 20) |

Post links can be `douyin.com/video/`, `douyin.com/note/`, a `v.douyin.com` short link, or a numeric post id. A profile uses `douyin.com/user/`, a short link, or a sec_uid. An unrecognized link is rejected before payment. A full share paste is fine.

Agent instructions are in `SKILL.md` (Chinese). Field names are in `references/fields.md`; deliverable templates are in `references/deliverables.md`. Open them from the installed skill package.
