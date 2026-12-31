[中文](README.md)

# weibo-search-api-pay — Pay per query

CNY **0.20** per WeChat Pay query for public Weibo hot lists, keyword search, creator posts/profile, and post comments. No API key, no login, no `GUAIKEI_API_TOKEN`. Caps align with the monthly plan: search ≤30, posts ≤30 (`0` = profile only), comments ≤50; hot has no limit param.

Actions: `wb_hot` / `wb_search` / `wb_post` / `wb_comment`. Host: `https://www.guaikei.com`. X402 flow: `POST /skillpay/invoke` then `GET /skillpay/weibo/task`.

```bash
node scripts/hot-cli.js
node scripts/search-cli.js --keyword "AI" --search-type 1 --limit 10
node scripts/post-cli.js --url "6105713761" --limit 20
node scripts/post-cli.js --url "https://weibo.com/u/6105713761" --limit 0
node scripts/comment-cli.js --url "https://weibo.com/detail/123" --limit 20
```

Use `--dry-run` to validate without ordering. After payment, rerun with the same flags plus `--out-trade-no`. See `SKILL.md` and `SECURITY.md`. Version `1.0.1`.
