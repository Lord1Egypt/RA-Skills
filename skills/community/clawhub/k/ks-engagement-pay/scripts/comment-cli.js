#!/usr/bin/env node
const { start } = require("./run");

start({
  action: "ks_comment",
  urlKind: "video",
  limitText: "付费版快手评论最多 60 条。",
  required: ["url"],
  numbers: ["limit"],
  defaults: { limit: 10, out_trade_no: "" },
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
    limit: { kind: "int", flag: "--limit", min: 1, max: 60, planLimit: true },
  },
  help: "node scripts/comment-cli.js --url \"https://www.kuaishou.com/short-video/xxx\" [--limit 1-60] [--out-trade-no 单号] [--dry-run] [--version]",
  body(values) {
    return { url: values.url, limit: values.limit };
  },
});
