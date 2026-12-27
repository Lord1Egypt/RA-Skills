#!/usr/bin/env node
const { start } = require("./run");

start({
  action: "tt_comment",
  urlKind: "video",
  limitText: "付费版 TikTok 评论最多 40 条。",
  required: ["url"],
  numbers: ["limit"],
  defaults: { limit: 10, out_trade_no: "" },
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
    limit: { kind: "int", flag: "--limit", min: 1, max: 40, planLimit: true },
  },
  help: "node scripts/comment-cli.js --url \"https://www.tiktok.com/@username/video/123\" [--limit 1-40] [--out-trade-no 单号] [--dry-run] [--version]",
  body(values) {
    return { url: values.url, limit: values.limit };
  },
});
