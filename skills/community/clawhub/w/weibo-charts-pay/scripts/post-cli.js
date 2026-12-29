#!/usr/bin/env node
const { start } = require("./run");

start({
  action: "wb_post",
  urlKind: "post",
  limitText: "付费版微博博主作品最多 30 条。",
  required: ["url"],
  numbers: ["limit"],
  defaults: { limit: 10, out_trade_no: "" },
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
    limit: { kind: "int", flag: "--limit", min: 0, max: 30, planLimit: true },
  },
  help: "node scripts/post-cli.js --url \"6105713761\" [--limit 0-30] [--out-trade-no 单号] [--dry-run] [--version]",
  body(values) {
    return {
      url: values.url,
      limit: values.limit,
    };
  },
});
