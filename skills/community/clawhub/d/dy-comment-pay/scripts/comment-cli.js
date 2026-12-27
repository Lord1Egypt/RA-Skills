#!/usr/bin/env node
const { start } = require("./run");

start({
  action: "comment",
  urlKind: "aweme",
  limitText: "付费版评论最多 50 条。",
  required: ["url"],
  numbers: ["limit"],
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
    limit: { kind: "int", flag: "--limit", min: 1, max: 50, planLimit: true },
  },
  defaults: { limit: 20, out_trade_no: "" },
  help: "node scripts/comment-cli.js --url \"https://www.douyin.com/video/xxx\" [--limit 1-50] [--out-trade-no 单号] [--dry-run]",
  body(values) {
    return { url: values.url, limit: values.limit };
  },
});
