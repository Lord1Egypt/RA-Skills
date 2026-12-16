const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const path = require("path");

const REQUIRED = [
  "status",
  "error_code",
  "message",
  "timestamp",
  "request",
  "metadata",
  "results",
];

function assertEnvelopeShape(ex) {
  for (const k of REQUIRED) {
    assert.ok(k in ex, `missing ${k}`);
  }
  assert.ok(ex.metadata.skill_version);
  assert.ok(ex.metadata.runtime_version);
  assert.equal(typeof ex.metadata.execution_time, "number");
  assert.equal(ex.request.command, "content-square");
}

describe("examples/dry-run.json", () => {
  it("matches output envelope required fields and live CLI message", () => {
    const ex = JSON.parse(
      fs.readFileSync(path.join(__dirname, "..", "examples", "dry-run.json"), "utf8"),
    );
    assertEnvelopeShape(ex);
    assert.equal(ex.status, "dry_run");
    assert.equal(ex.error_code, "DRY_RUN_OK");
    assert.equal(ex.message, "参数校验通过；未创建任务、未消耗额度");
    assert.equal(ex.results, null);
    assert.equal(ex.request.type, 2);
    assert.equal(ex.request.industry, "美妆个护");
    assert.equal(ex.request.limit, 10);
  });
});

describe("examples/success.json", () => {
  it("is a desensitized success envelope with array results", () => {
    const ex = JSON.parse(
      fs.readFileSync(path.join(__dirname, "..", "examples", "success.json"), "utf8"),
    );
    assertEnvelopeShape(ex);
    assert.equal(ex.status, "success");
    assert.equal(ex.error_code, "OK");
    assert.ok(Array.isArray(ex.results));
    assert.ok(ex.results.length >= 1);
    assert.ok(String(ex.results[0].title || "").includes("脱敏"));
  });
});
