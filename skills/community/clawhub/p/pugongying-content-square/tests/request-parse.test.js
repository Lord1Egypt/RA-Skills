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
    assert.doesNotMatch(block, /mapBackendApiError/);
  });

  it("mapBackendApiError runs outside the JSON.parse try", () => {
    const src = fs.readFileSync(
      path.join(__dirname, "..", "scripts", "utils", "request.js"),
      "utf8",
    );
    const parseTry = src.match(
      /try\s*\{\s*jsonBody = JSON\.parse\(body\);\s*\}\s*catch\s*\(\s*parseError\s*\)/,
    );
    assert.ok(parseTry, "JSON.parse 应单独包在 try 中");
    const mapAt = src.indexOf("mapBackendApiError(jsonBody.errcode");
    const catchAt = src.indexOf("catch (parseError)");
    assert.ok(mapAt > catchAt, "mapBackendApiError 须在 parse catch 之后调用");
  });
});
