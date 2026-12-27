#!/usr/bin/env node
const { start, takeInt } = require("./run");

start({
  action: "search",
  limitText: "付费版综合搜索最多 30 条。",
  required: ["keyword"],
  numbers: ["sort_type", "publish_time", "filter_duration", "content_type", "limit"],
  defaults: { sort_type: 0, publish_time: 0, filter_duration: 0, content_type: 0, limit: 10, out_trade_no: "" },
  rules: {
    keyword: { kind: "string", label: "关键词", minRunes: 1, maxRunes: 50 },
    sort_type: { kind: "int", flag: "--sort", oneOf: [0, 1, 2] },
    publish_time: { kind: "int", flag: "--time", oneOf: [0, 1, 7, 180] },
    filter_duration: { kind: "int", flag: "--duration", oneOf: [0, 1, 2, 3] },
    content_type: { kind: "int", flag: "--content", oneOf: [0, 1, 2] },
    limit: { kind: "int", flag: "--limit", min: 1, max: 30, planLimit: true },
  },
  help: "node scripts/search-cli.js --keyword \"AI 教程\" [--sort 0|1|2] [--time 0|1|7|180] [--duration 0|1|2|3] [--content 0|1|2] [--limit 1-30] [--out-trade-no 单号] [--dry-run]",
  body(values) {
    const pick = (full, short, fallback) => {
      const chosen = values[short] != null && values[short] !== "" ? values[short] : values[full];
      if (chosen == null || chosen === "") return fallback;
      return takeInt(chosen);
    };
    return {
      keyword: values.keyword,
      sort_type: pick("sort_type", "sort", 0),
      publish_time: pick("publish_time", "time", 0),
      filter_duration: pick("filter_duration", "duration", 0),
      content_type: pick("content_type", "content", 0),
      limit: values.limit,
    };
  },
});
