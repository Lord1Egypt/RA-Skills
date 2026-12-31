const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");
const {
  publicErrorCode,
  ERROR_CODES,
  HTTP_CODE_PATTERN,
} = require("../scripts/utils/output");
const schema = require("../assets/output_envelope.schema.json");

const root = path.join(__dirname, "..");
const { mapBackendApiError } = require("../scripts/utils/backendCodes");

describe("publicErrorCode", () => {
  it("folds bare numeric codes to API_ERROR", () => {
    assert.equal(publicErrorCode("1"), "API_ERROR");
    assert.equal(publicErrorCode(1), "API_ERROR");
    assert.equal(publicErrorCode("12"), "API_ERROR");
  });
  it("keeps closed enum codes", () => {
    assert.equal(publicErrorCode("TIMEOUT"), "TIMEOUT");
    assert.equal(publicErrorCode("API_ERROR"), "API_ERROR");
    assert.equal(publicErrorCode("AUTH_ERROR"), "AUTH_ERROR");
    assert.equal(publicErrorCode("HTTP_404"), "HTTP_404");
    assert.equal(publicErrorCode("HTTP_418"), "HTTP_418");
    assert.equal(publicErrorCode("HTTP_5xx"), "HTTP_5xx");
  });
  it("folds unregistered codes to UNKNOWN", () => {
    assert.equal(publicErrorCode("ENOENT"), "UNKNOWN");
    assert.equal(publicErrorCode("PATH_INVALID"), "UNKNOWN");
  });
  it("matches the envelope schema", () => {
    const [stable, http] = schema.properties.error_code.anyOf;
    assert.deepEqual(stable.enum, ERROR_CODES);
    assert.equal(http.pattern, HTTP_CODE_PATTERN);
    assert.equal(schema.properties.request.additionalProperties, false);
  });
  it("covers request keys of commands and examples", () => {
    const allowed = schema.properties.request.properties;
    const check = (label, env) => {
      assert.equal(publicErrorCode(env.error_code), env.error_code, label);
      for (const key of Object.keys(env.request)) {
        assert.ok(allowed[key], `${label}: ${key}`);
      }
    };
    const runs = {
      search: ["--keyword", "AI"],
      post: ["--url", "123456"],
      comment: ["--url", "3xabc"],
      hot: [],
    };
    for (const [name, args] of Object.entries(runs)) {
      const r = spawnSync(
        process.execPath,
        [path.join(root, `scripts/kuaishou/${name}-cli.js`), ...args, "--dry-run"],
        { encoding: "utf8" },
      );
      assert.equal(r.status, 0, `${name}: ${r.stdout}`);
      check(name, JSON.parse(r.stdout));
    }
    const dir = path.join(root, "examples");
    for (const f of fs.readdirSync(dir).filter((n) => n.endsWith(".json"))) {
      check(f, JSON.parse(fs.readFileSync(path.join(dir, f), "utf8")));
    }
  });
  it("falls back empty to UNKNOWN", () => {
    assert.equal(publicErrorCode(""), "UNKNOWN");
    assert.equal(publicErrorCode(null), "UNKNOWN");
    assert.equal(publicErrorCode(undefined), "UNKNOWN");
  });
  it("poll mapping still uses internal code 1", () => {
    assert.equal(mapBackendApiError(1, "处理中, 请稍后").code, "1");
  });
});
