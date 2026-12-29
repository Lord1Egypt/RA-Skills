#!/usr/bin/env node
const config = require("./config");
const { start } = require("./run");

start({
  action: "wb_hot",
  required: [],
  numbers: [],
  defaults: { category: "realtimehot", out_trade_no: "" },
  rules: {
    category: {
      kind: "string",
      label: "热搜类目",
      flag: "--category",
      minRunes: 1,
      maxRunes: 32,
      oneOf: config.HOT_CATEGORIES,
    },
  },
  help: `node scripts/hot-cli.js [--category ${config.HOT_CATEGORIES.join("|")}] [--out-trade-no 单号] [--dry-run] [--version]`,
  body(values) {
    const category =
      values.category == null || values.category === ""
        ? "realtimehot"
        : String(values.category).trim();
    return { category };
  },
});
