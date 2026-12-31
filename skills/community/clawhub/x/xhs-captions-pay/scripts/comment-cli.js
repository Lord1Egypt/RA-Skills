#!/usr/bin/env node
const { start } = require("./run");

start({
  action: "xhs_comment",
  urlKind: "note",
  limitText: "付费版笔记评论最多 9 条。",
  required: ["url"],
  numbers: ["limit"],
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
    limit: { kind: "int", flag: "--limit", min: 1, max: 9, planLimit: true },
  },
  defaults: { limit: 9, out_trade_no: "", expired_at: "" },
  help: "node scripts/comment-cli.js --url \"https://www.xiaohongshu.com/explore/xxx\" [--expired_at 1-2190|YYYY-MM-DD HH:mm:ss] [--limit 1-9] [--out-trade-no 单号] [--dry-run] [--version]",
  body(values) {
    const out = { url: values.url, limit: values.limit };
    if (values.expired_at != null && values.expired_at !== "") {
      out.expired_at = values.expired_at;
    }
    return out;
  },
});
