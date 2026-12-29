#!/usr/bin/env node
const { start, takeInt } = require("./run");

start({
  action: "wb_comment",
  urlKind: "weibo",
  limitText: "付费版微博评论最多 50 条。",
  required: ["url"],
  numbers: ["sort", "limit"],
  defaults: { sort: 0, limit: 10, out_trade_no: "" },
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
    sort: { kind: "int", flag: "--sort", oneOf: [0, 1] },
    limit: { kind: "int", flag: "--limit", min: 1, max: 50, planLimit: true },
  },
  help: "node scripts/comment-cli.js --url \"https://weibo.com/detail/123\" [--sort 0|1] [--limit 1-50] [--out-trade-no 单号] [--dry-run] [--version]",
  body(values) {
    const pick = (key, fallback) => {
      const chosen = values[key];
      if (chosen == null || chosen === "") return fallback;
      return takeInt(chosen);
    };
    return {
      url: values.url,
      sort: pick("sort", 0),
      limit: values.limit,
    };
  },
});
