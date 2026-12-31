const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { mapBackendApiError } = require("../scripts/utils/backendCodes");
const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { publicErrorCode, ERROR_CODES } = require("../scripts/utils/output");
const { classifyPollError } = require("../scripts/utils/request");

describe("envelope error_code closed enum", () => {
  it("keeps internal poll code 1 for classifyPollError", () => {
    const e = mapBackendApiError(1, "处理中, 请稍后");
    assert.equal(e.code, "1");
    assert.equal(classifyPollError(e), "pending");
  });

  it("does not leak bare numeric codes into the envelope", () => {
    const e = mapBackendApiError(1, "获取TOKEN价格错误");
    assert.equal(e.code, "1");
    assert.equal(publicErrorCode(e.code), "API_ERROR");
    assert.equal(publicErrorCode("12"), "API_ERROR");
    assert.equal(publicErrorCode("TIMEOUT"), "TIMEOUT");
    assert.equal(publicErrorCode("AUTH_REQUIRED"), "AUTH_REQUIRED");
    assert.equal(publicErrorCode(""), "UNKNOWN");
  });

  it("keeps HTTP status codes and folds unregistered codes into UNKNOWN", () => {
    assert.equal(publicErrorCode("HTTP_418"), "HTTP_418");
    assert.equal(publicErrorCode("HTTP_5xx"), "HTTP_5xx");
    assert.equal(publicErrorCode("ENOENT"), "UNKNOWN");
    assert.equal(publicErrorCode("PATH_INVALID"), "UNKNOWN");
  });

  it("matches the codes listed in contract.md", () => {
    const contract = fs.readFileSync(path.join(__dirname, "../references/contract.md"), "utf8");
    const line = contract.split(/\r?\n/).find((l) => l.startsWith("- `error_code` 取值："));
    const listed = [...line.split("，或")[0].matchAll(/`([^`]+)`/g)].map((m) => m[1]).slice(1);
    assert.deepEqual(listed, ERROR_CODES);
  });

  it("keeps request keys within the contract", () => {
    const allowed = new Set(["command", "id", "mode", "category", "keyword_raw", "keyword", "search_type", "url", "sort", "limit"]);
    const runs = {
      hot: [],
      search: ["--keyword", "AI"],
      post: ["--url", "6105713761"],
      comment: ["--url", "5369045752217697"],
    };
    for (const [name, args] of Object.entries(runs)) {
      const cli = path.join(__dirname, `../scripts/weibo/${name}-cli.js`);
      const r = spawnSync(process.execPath, [cli, ...args, "--dry-run"], { encoding: "utf8" });
      assert.equal(r.status, 0, r.stderr);
      for (const key of Object.keys(JSON.parse(r.stdout).request)) {
        assert.ok(allowed.has(key), `${name}: ${key}`);
      }
    }
  });
});
