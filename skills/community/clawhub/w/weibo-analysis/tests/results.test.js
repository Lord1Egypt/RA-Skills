const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const {
  keepResultObjects,
  sanitizeCommentResults,
  sanitizePostResults,
} = require("../scripts/utils/results");

describe("result object filter", () => {
  it("drops null, string, and nested arrays", () => {
    assert.deepEqual(
      keepResultObjects([{ id: 1 }, null, "x", ["nested"], { id: 2 }]),
      [{ id: 1 }, { id: 2 }],
    );
  });

  it("sanitizes nested comment replies", () => {
    assert.deepEqual(
      sanitizeCommentResults([
        { text: "a", comments: [{ text: "r" }, null, "bad"] },
        null,
      ]),
      [{ text: "a", comments: [{ text: "r" }] }],
    );
  });

  it("sanitizes post list without dropping user", () => {
    assert.deepEqual(
      sanitizePostResults({
        user: { name: "n" },
        post: [{ text: "p" }, null, "x"],
      }),
      { user: { name: "n" }, post: [{ text: "p" }] },
    );
  });
});
