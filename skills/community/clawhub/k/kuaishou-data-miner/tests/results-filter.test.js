const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { keepObjectItems } = require("../scripts/utils/results");

describe("keepObjectItems", () => {
  it("keeps plain objects and drops dirty elements", () => {
    const kept = keepObjectItems([
      { id: "a" },
      null,
      "x",
      1,
      ["nested"],
      { id: "b" },
    ]);
    assert.deepEqual(kept, [{ id: "a" }, { id: "b" }]);
  });
  it("returns empty array for non-array input", () => {
    assert.deepEqual(keepObjectItems(null), []);
    assert.deepEqual(keepObjectItems({ id: "a" }), []);
  });
});
