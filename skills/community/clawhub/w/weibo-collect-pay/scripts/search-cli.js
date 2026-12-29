#!/usr/bin/env node
const { start, takeInt } = require("./run");

start({
  action: "wb_search",
  limitText: "付费版微博搜索最多 30 条。",
  required: ["keyword"],
  numbers: ["search_type", "limit"],
  defaults: { search_type: 1, limit: 10, out_trade_no: "" },
  rules: {
    keyword: { kind: "string", label: "关键词", minRunes: 1, maxRunes: 50 },
    search_type: { kind: "int", flag: "--search-type", oneOf: [1, 2, 3, 4, 5, 6, 7] },
    limit: { kind: "int", flag: "--limit", min: 1, max: 30, planLimit: true },
  },
  help: "node scripts/search-cli.js --keyword \"AI 教程\" [--search-type 1-7] [--limit 1-30] [--out-trade-no 单号] [--dry-run] [--version]",
  body(values) {
    const pick = (key, fallback) => {
      const chosen = values[key];
      if (chosen == null || chosen === "") return fallback;
      return takeInt(chosen);
    };
    return {
      keyword: values.keyword,
      search_type: pick("search_type", 1),
      limit: values.limit,
    };
  },
});
