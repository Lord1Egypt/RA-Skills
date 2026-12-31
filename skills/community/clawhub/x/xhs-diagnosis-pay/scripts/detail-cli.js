#!/usr/bin/env node
const { start } = require("./run");

start({
  action: "xhs_detail",
  urlKind: "note",
  required: ["url"],
  numbers: [],
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
  },
  defaults: { out_trade_no: "" },
  help: "node scripts/detail-cli.js --url \"https://www.xiaohongshu.com/explore/xxx\" [--out-trade-no 单号] [--dry-run] [--version]",
  body(values) {
    return { url: values.url };
  },
});
