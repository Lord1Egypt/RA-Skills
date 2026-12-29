#!/usr/bin/env node
const fs = require("fs");
const { compareQuotes } = require("./advisor");

const file = process.argv[2];
const sample = [
  {
    vendor: "Quote A (Full Scope)",
    priceUsd: 2450,
    writtenScope: true,
    moistureSourcePlan: true,
    containmentHepa: true,
    moistureMeterCutLine: true,
    materialDisposal: true,
    independentTestingOption: true,
  },
  {
    vendor: "Quote B (Surface Wipe Only)",
    priceUsd: 950,
    writtenScope: false,
    moistureSourcePlan: false,
    containmentHepa: false,
    moistureMeterCutLine: false,
    materialDisposal: false,
    independentTestingOption: true,
    bleachOnlyOrPaintOver: true,
  },
];

const input = file ? JSON.parse(fs.readFileSync(file, "utf8")) : sample;
const report = compareQuotes(input);
console.log(JSON.stringify(report, null, 2));
