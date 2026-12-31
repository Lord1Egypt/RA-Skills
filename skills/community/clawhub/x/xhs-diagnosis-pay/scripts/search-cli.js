#!/usr/bin/env node
const { start, takeInt } = require("./run");

start({
  action: "xhs_search",
  limitText: "付费版笔记搜索最多 16 条。",
  required: ["keyword"],
  numbers: ["type", "sort", "time", "limit"],
  defaults: { type: 0, sort: 0, time: 0, limit: 16, out_trade_no: "" },
  rules: {
    keyword: { kind: "string", label: "关键词", minRunes: 1, maxRunes: 50 },
    type: { kind: "int", flag: "--type", oneOf: [0, 1, 2] },
    sort: { kind: "int", flag: "--sort", oneOf: [0, 1, 2, 3, 4] },
    time: { kind: "int", flag: "--time", oneOf: [0, 1, 2, 3] },
    limit: { kind: "int", flag: "--limit", min: 1, max: 16, planLimit: true },
  },
  help: "node scripts/search-cli.js --keyword \"露营装备\" [--type 0|1|2] [--sort 0|1|2|3|4] [--time 0|1|2|3] [--limit 1-16] [--out-trade-no 单号] [--dry-run] [--version]",
  body(values) {
    const pick = (key, fallback) => {
      const chosen = values[key];
      if (chosen == null || chosen === "") return fallback;
      return takeInt(chosen);
    };
    return {
      keyword: values.keyword,
      type: pick("type", 0),
      sort: pick("sort", 0),
      time: pick("time", 0),
      limit: values.limit,
    };
  },
});
