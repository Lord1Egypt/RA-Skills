#!/usr/bin/env node
const { start } = require("./run");

start({
  action: "post",
  urlKind: "user",
  limitText: "付费版作品最多 30 条。",
  required: ["url"],
  numbers: ["limit"],
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
    limit: { kind: "int", flag: "--limit", min: 0, max: 30, planLimit: true },
  },
  defaults: { limit: 10, out_trade_no: "" },
  help: "node scripts/post-cli.js --url \"https://www.douyin.com/user/xxx\" [--limit 0-30] [--out-trade-no 单号] [--dry-run]",
  body(values) {
    return { url: values.url, limit: values.limit };
  },
});
