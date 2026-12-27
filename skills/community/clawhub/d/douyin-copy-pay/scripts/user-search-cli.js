#!/usr/bin/env node
const { start } = require("./run");

start({
  action: "user_search",
  limitText: "付费版用户搜索最多 20 条。",
  required: ["keyword"],
  numbers: ["fans", "type", "limit"],
  rules: {
    keyword: { kind: "string", label: "关键词", minRunes: 1, maxRunes: 50 },
    fans: { kind: "int", flag: "--fans", oneOf: [0, 1, 2, 3, 4, 5] },
    type: { kind: "int", flag: "--type", oneOf: [0, 1, 2, 3] },
    limit: { kind: "int", flag: "--limit", min: 1, max: 20, planLimit: true },
  },
  defaults: { fans: 0, type: 0, limit: 10, out_trade_no: "" },
  help: "node scripts/user-search-cli.js --keyword \"AI\" [--fans 0-5] [--type 0-3] [--limit 1-20] [--out-trade-no 单号] [--dry-run]",
  body(values) {
    return {
      keyword: values.keyword,
      fans: values.fans,
      type: values.type,
      limit: values.limit,
    };
  },
});
