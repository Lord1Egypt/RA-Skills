#!/usr/bin/env node
const { start, takeInt } = require("./run");

start({
  action: "ks_post",
  urlKind: "profile",
  limitText: "付费版快手博主作品最多 50 条。",
  required: ["url"],
  numbers: ["sort", "limit"],
  defaults: { sort: 1, limit: 10, out_trade_no: "" },
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
    sort: { kind: "int", flag: "--sort", oneOf: [0, 1] },
    limit: { kind: "int", flag: "--limit", min: 0, max: 50, planLimit: true },
  },
  help: "node scripts/post-cli.js --url \"https://www.kuaishou.com/profile/xxx\" [--sort 0|1] [--limit 0-50] [--out-trade-no 单号] [--dry-run] [--version]",
  body(values) {
    const pick = (key, fallback) => {
      const chosen = values[key];
      if (chosen == null || chosen === "") return fallback;
      return takeInt(chosen);
    };
    return { url: values.url, sort: pick("sort", 1), limit: values.limit };
  },
});
