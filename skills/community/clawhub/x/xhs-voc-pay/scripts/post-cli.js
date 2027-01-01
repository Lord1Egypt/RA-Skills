#!/usr/bin/env node
const { start } = require("./run");

start({
  action: "xhs_post",
  urlKind: "profile",
  limitText: "付费版博主笔记最多 16 条。",
  required: ["url"],
  numbers: ["limit"],
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 300 },
    limit: { kind: "int", flag: "--limit", min: 0, max: 16, planLimit: true },
  },
  defaults: { limit: 10, out_trade_no: "" },
  help: "node scripts/post-cli.js --url \"https://www.xiaohongshu.com/user/profile/xxx\" [--limit 0-16] [--out-trade-no 单号] [--dry-run] [--version]",
  body(values) {
    return { url: values.url, limit: values.limit };
  },
});
