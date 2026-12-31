[中文](README.md)

# xhs-diagnosis-pay — Pay per query

> **💡 In one line**: Pay CNY 0.20 with WeChat, once, and get public Xiaohongshu data as JSON. Find breakout topics, peer creators, one note's body, or comment-section themes. No signup, and no login to a Xiaohongshu account. **Public data only—does not collect DMs, phone numbers, WeChat IDs, or other non-public contacts.** **Without this skill, the assistant cannot fetch a public Xiaohongshu API snapshot**—it can only guess.

**About this skill**: Pay-per-query public Xiaohongshu (RED) data. Keyword search for notes, a creator's posts and follower counts, one note's detail, and comments. About **CNY 0.20 + 10–20 seconds** each. It does not log in, post, like, comment, or send DMs; it is for public content research, topic insight, peer-account analysis, and comment-theme summaries—it must not invent contact fields that are not returned. Keywords: Xiaohongshu search, rednote, xhs, comments, topic research, peer accounts, competitor analysis, public opinion, pay per query, WeChat Pay.

**Version**: `1.1.0`. Changelog: `references/changelog.md` (Chinese). Needs Node.js 18+. Feedback: [小红书账号诊断数据·按次查询](https://www.guaikei.com).

Try one query first. For multi-step goals, say the total cost before running.

For daily use or higher limits, register with a phone number at [小红书账号诊断数据·按次查询](https://www.guaikei.com) and open a TOKEN. Plans also cover other platforms.

## ✨ Scenarios and recipes

| Goal | What to say / run | How much | Next step after results | About |
| --- | --- | --- | --- | --- |
| Breakout topics | Search keyword, most liked | Up to 16 | Detail on top 1–3; comments on the top note | search 0.2 + detail 0.2 + comments 0.2 ≈ **CNY 0.6** |
| One creator | Paste profile → posts | Up to 16; default 10; `limit 0` = counts only | Detail/comments on single notes if needed | posts from 0.2 |
| One note | Paste link → detail | That note | Comments if you need quotes | detail 0.2; +comments 0.4 |
| Comment pain points | Paste link → comments | Up to 9 | Shape with `deliverables.md` | comments 0.2 |

JSON includes title, author, likes, comments, collects, shares, link, and publish time. Shape it with `references/deliverables.md`. Results are an API snapshot; freshness follows the API.

## 💰 Cost and billing

- **One query = CNY 0.20**. After WeChat Pay succeeds, that payment covers only this query. You must rerun with the same flags plus `--out-trade-no` to fetch the result.
- **Same-parameter retries do not charge again**: `PENDING`, timeout, or network blips with the same trade number continue waiting—they do not open a new order.
- **Payment code lasts about 15 minutes** (SkillPay). Unpaid expiry does not charge; drop the trade number and create a new order.
- **Billing boundary**:
  - Rejected before pay (`INVALID_ARGS` / `PLAN_LIMIT`, …): **no charge**.
  - WeChat Pay success: **CNY 0.20 charged**.
  - Task finished and delivered (including empty `NO_MATCH`): trade number is consumed (`CONSUMED`); empty is still a completed query. If you dispute the result, open a consultation or refund from the WeChat bill page; the platform assists per the payment channel's rules.
  - Acquisition `FAILED`: payment already happened; do not hammer the same trade number; keep it for support, then create a new order or use bill-page consultation if needed.
  - Paid but system cannot fulfill: keep `out_trade_no` and contact [小红书账号诊断数据·按次查询](https://www.guaikei.com).

## ⏱️ Start in 30 seconds

Tell your assistant:

> Use Xiaohongshu pay-per-query to search the 10 most-liked notes for “camping gear”.

It will open WeChat Pay. **One query = CNY 0.20 + about 10–20 seconds**. After payment it fetches with the same query. The next new question pays again.

You can also run locally. Zero npm dependencies, no API key, no Xiaohongshu login, no TOKEN. Without a pay environment: `--dry-run`; sample success output: `examples/sample-output.json` (labeled sample, not live).

```bash
node scripts/search-cli.js --keyword "camping gear" --sort 2 --limit 10
node scripts/search-cli.js --keyword "camping gear" --sort 2 --limit 10 --dry-run
```

## 📋 Copy-paste commands

```bash
node scripts/search-cli.js --keyword "camping gear" --sort 2 --limit 10
node scripts/post-cli.js --url "https://www.xiaohongshu.com/user/profile/xxx" --limit 16
node scripts/post-cli.js --url "https://www.xiaohongshu.com/user/profile/xxx" --limit 0
node scripts/detail-cli.js --url "https://www.xiaohongshu.com/explore/xxx"
node scripts/comment-cli.js --url "https://www.xiaohongshu.com/explore/xxx" --limit 9
```

Sort: `--sort 0` comprehensive, `1` latest, `2` most liked, `3` most comments, `4` most collects. Time: `--time 1` day, `2` week, `3` half year. Video `--type 1`, image notes `--type 2`.

## 👀 Example outcomes (illustrative)

Dialogue summaries only—numbers are sample-shaped. Real queries return an API snapshot.

1. **Breakout topics** — User asks for the 10 most-liked “camping gear” notes → pays CNY 0.20 (`S…001`) → gets titles/likes/links → asks for comments on the top note → pays another CNY 0.20.
2. **One creator** — User pastes a profile link for recent posts → pays CNY 0.20 → gets note list + engagement → asks for the first note’s detail → pays CNY 0.20.
3. **One note** — User pastes a note link for body and likes → pays CNY 0.20 for detail.

Sample JSON shape after payment:

```json
{
  "status": "success",
  "error_code": "OK",
  "message": "ok",
  "out_trade_no": "S...",
  "task_id": "...",
  "request": { "skill_id": "xiaohongshu-pay", "action": "xhs_search", "keyword": "camping gear", "limit": 10 },
  "results": []
}
```

Full samples: `examples/sample-output.json` and `examples/sample-envelopes.json`. Envelope notes: `references/contract.md`. Exit codes: `success` / `empty` / `payment_required` → 0; `error` → 1 (`references/errors.md`).

## 🛠️ Commands

| Command | Role | Limit |
| --- | --- | --- |
| `scripts/search-cli.js` | Keyword note search | 1–16, default 16 |
| `scripts/post-cli.js` | Creator profile / notes | 0–16, default 10 |
| `scripts/detail-cli.js` | One note detail | 1 |
| `scripts/comment-cli.js` | One note comments | 1–9, default 9 |

Agent rules, payment steps, and errors: `SKILL.md`.

## 🔐 Privacy

- Public data only; no Xiaohongshu login.
- Sole outbound host: `https://www.guaikei.com` (HTTPS).
- No private messages or non-public contact fields.
- Never show or log payment credentials. See `SECURITY.md`.

## 📦 Validate

```bash
npm test
npm run validate
```

Node.js 18+. Zero npm dependencies.
