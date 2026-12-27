const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { assertHotCategory, HOT_CATEGORIES } = require("../src/validate/hot");

describe("assertHotCategory", () => {
  it("accepts known categories", () => {
    for (const c of HOT_CATEGORIES) {
      assert.equal(assertHotCategory(c), c);
    }
  });
  it("rejects illegal category", () => {
    assert.throws(() => assertHotCategory("realtimehot"));
    assert.throws(() => assertHotCategory(""));
  });
});
