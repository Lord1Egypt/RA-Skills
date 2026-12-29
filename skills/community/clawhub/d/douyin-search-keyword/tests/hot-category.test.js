const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { assertHotCategory, HOT_CATEGORIES } = require("../scripts/validate/hot");

const root = path.join(__dirname, "..");
const SAMPLE_ID = "123e4567-e89b-42d3-a456-426614174000";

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

describe("hot request schema id/category", () => {
  it("declares id and category as mutually exclusive", () => {
    const schema = JSON.parse(
      fs.readFileSync(path.join(root, "assets/hot_cli_req.schema.json"), "utf8"),
    );
    assert.equal(Array.isArray(schema.oneOf), true);
    assert.equal(schema.oneOf.length, 2);
    assert.deepEqual(schema.oneOf[0].not.required, ["id"]);
    assert.deepEqual(schema.oneOf[1].required, ["id"]);
    assert.deepEqual(schema.oneOf[1].not.required, ["category"]);
  });

  it("rejects --id mixed with --category at runtime", () => {
    const r = spawnSync(
      process.execPath,
      [
        path.join(root, "scripts/douyin/hot-cli.js"),
        "--id",
        SAMPLE_ID,
        "--category",
        "fun",
        "--dry-run",
      ],
      { encoding: "utf8" },
    );
    assert.notEqual(r.status, 0);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "INVALID_ARGS");
  });
});
