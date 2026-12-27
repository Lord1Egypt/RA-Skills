#!/usr/bin/env node
const { start, takeInt } = require("./run");
const { normalizeSearchRegion } = require("./region");

start({
  action: "tt_search",
  limitText: "付费版 TikTok 搜索最多 30 条。",
  required: ["keyword"],
  numbers: ["sort", "time", "limit"],
  defaults: { sort: 0, time: 0, region: "", limit: 10, out_trade_no: "" },
  rules: {
    keyword: { kind: "string", label: "关键词", minRunes: 1, maxRunes: 100 },
    sort: { kind: "int", flag: "--sort", oneOf: [0, 1] },
    time: { kind: "int", flag: "--time", oneOf: [0, 1, 7, 30, 90, 180] },
    limit: { kind: "int", flag: "--limit", min: 1, max: 30, planLimit: true },
  },
  help: "node scripts/search-cli.js --keyword \"AI\" [--sort 0|1] [--time 0|1|7|30|90|180] [--region US|GB|JP|…] [--limit 1-30] [--out-trade-no 单号] [--dry-run] [--version]",
  body(values) {
    const pick = (key, fallback) => {
      const chosen = values[key];
      if (chosen == null || chosen === "") return fallback;
      return takeInt(chosen);
    };
    let region = "";
    try {
      region = normalizeSearchRegion(values.region);
    } catch (err) {
      const error = new Error(err.message);
      error.code = "INVALID_ARGS";
      throw error;
    }
    const out = {
      keyword: values.keyword,
      sort: pick("sort", 0),
      time: pick("time", 0),
      limit: values.limit,
    };
    if (region) out.region = region;
    return out;
  },
});
