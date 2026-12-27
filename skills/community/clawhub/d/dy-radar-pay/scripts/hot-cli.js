#!/usr/bin/env node
const { start } = require("./run");

start({
  action: "hot",
  required: [],
  numbers: [],
  rules: {
    category: {
      kind: "string",
      label: "热榜类目",
      flag: "--category",
      minRunes: 1,
      maxRunes: 32,
      oneOf: ["default", "seeding", "fun", "social", "challenge"],
    },
  },
  defaults: { category: "default", out_trade_no: "" },
  help: "node scripts/hot-cli.js [--category default|seeding|fun|social|challenge] [--out-trade-no 单号] [--dry-run]",
  body(values) {
    return { category: values.category };
  },
});
