const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { skillToken, isValidToken } = require("../scripts/utils/token");

const PADDED = " abcdefghijklmnop ";
const TRIMMED = "abcdefghijklmnop";

describe("TOKEN trim", () => {
  it("isValidToken rejects surrounding spaces; trimmed value passes", () => {
    assert.equal(isValidToken(PADDED), false);
    assert.equal(isValidToken(TRIMMED), true);
  });

  it("skillToken trims before validate and returns trimmed value", () => {
    assert.equal(skillToken(PADDED), TRIMMED);
  });

  it("whitespace-only TOKEN is treated as missing", () => {
    assert.equal(skillToken("   "), "");
  });
});
