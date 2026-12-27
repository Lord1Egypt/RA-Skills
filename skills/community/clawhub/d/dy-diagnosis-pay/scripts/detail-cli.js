#!/usr/bin/env node
const { start } = require("./run");

start({
  action: "detail",
  urlKind: "aweme",
  required: ["url"],
  numbers: [],
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
  },
  defaults: { out_trade_no: "" },
  help: "node scripts/detail-cli.js --url \"https://www.douyin.com/video/xxx\" [--out-trade-no 单号] [--dry-run]",
  body(values) {
    return { url: values.url };
  },
});
