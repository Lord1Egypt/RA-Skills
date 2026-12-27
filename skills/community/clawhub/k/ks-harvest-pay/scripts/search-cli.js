#!/usr/bin/env node
const { start, takeInt } = require("./run");

start({
  action: "ks_search",
  limitText: "付费版快手搜索最多 30 条。",
  required: ["keyword"],
  numbers: ["sort", "time", "duration", "limit"],
  defaults: { sort: 0, time: 0, duration: 0, limit: 10, out_trade_no: "" },
  rules: {
    keyword: { kind: "string", label: "关键词", minRunes: 1, maxRunes: 50 },
    sort: { kind: "int", flag: "--sort", oneOf: [0, 1, 2] },
    time: { kind: "int", flag: "--time", oneOf: [0, 1, 7, 30] },
    duration: { kind: "int", flag: "--duration", oneOf: [0, 1, 2, 3] },
    limit: { kind: "int", flag: "--limit", min: 1, max: 30, planLimit: true },
  },
  help: "node scripts/search-cli.js --keyword \"具身智能\" [--sort 0|1|2] [--time 0|1|7|30] [--duration 0|1|2|3] [--limit 1-30] [--out-trade-no 单号] [--dry-run] [--version]",
  body(values) {
    const pick = (key, fallback) => {
      const chosen = values[key];
      if (chosen == null || chosen === "") return fallback;
      return takeInt(chosen);
    };
    return {
      keyword: values.keyword,
      sort: pick("sort", 0),
      time: pick("time", 0),
      duration: pick("duration", 0),
      limit: values.limit,
    };
  },
});
