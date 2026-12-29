const test = require("node:test");
const assert = require("node:assert/strict");
const { compareQuotes } = require("../advisor");

test("ranks complete written scope above cheap surface-wipe quote", () => {
  const res = compareQuotes([
    {
      vendor: "Cheap Spray",
      priceUsd: 800,
      writtenScope: false,
      moistureSourcePlan: false,
      containmentHepa: false,
      moistureMeterCutLine: false,
      materialDisposal: false,
      independentTestingOption: false,
      bleachOnlyOrPaintOver: true,
    },
    {
      vendor: "Thorough Crew",
      priceUsd: 2300,
      writtenScope: true,
      moistureSourcePlan: true,
      containmentHepa: true,
      moistureMeterCutLine: true,
      materialDisposal: true,
      independentTestingOption: true,
    },
  ]);

  assert.equal(res.topRecommendation, "Thorough Crew");
  assert.equal(res.rankedQuotes[0].rating, "Strong");
  assert.equal(res.rankedQuotes[1].rating, "Weak / Incomplete");
  assert.ok(res.rankedQuotes[1].redFlags.length >= 2);
});
