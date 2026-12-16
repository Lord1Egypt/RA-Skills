const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const path = require("path");

describe("HTTP 200 non-JSON parse failure", () => {
  it("request.js parseError catch uses ApiError noRetry=true", () => {
    const src = fs.readFileSync(
      path.join(__dirname, "..", "scripts", "utils", "request.js"),
      "utf8",
    );
    const m = src.match(
      /catch\s*\(\s*parseError\s*\)\s*\{([\s\S]*?)\n\s*\}/,
    );
    assert.ok(m, "未找到 parseError catch 块");
    const block = m[1];
    assert.match(block, /new ApiError\(\s*"API_ERROR"/);
    assert.match(block, /true\s*,/);
    assert.doesNotMatch(block, /NetworkError/);
  });
});
