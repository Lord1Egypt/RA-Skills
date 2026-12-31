const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const { assertHotCategory, HOT_CATEGORIES } = require("../scripts/validate/hot");

const root = path.join(__dirname, "..");

function run(args) {
  return spawnSync(
    process.execPath,
    [path.join(root, "scripts/kuaishou/hot-cli.js"), ...args],
    {
      encoding: "utf8",
      env: { ...process.env, GUAIKEI_API_TOKEN: "" },
    },
  );
}

describe("assertHotCategory", () => {
  it("accepts known categories", () => {
    for (const c of HOT_CATEGORIES) {
      assert.equal(assertHotCategory(c), c);
    }
  });
  it("trims surrounding spaces on a legal key", () => {
    assert.equal(assertHotCategory(" fun "), "fun");
  });
  it("rejects illegal, Chinese, and case variants", () => {
    assert.throws(() => assertHotCategory("seeding"));
    assert.throws(() => assertHotCategory(""));
    assert.throws(() => assertHotCategory("文娱"));
    assert.throws(() => assertHotCategory("热榜"));
    assert.throws(() => assertHotCategory("FUN"));
    assert.throws(() => assertHotCategory("realtimehot"));
  });
});

describe("hot-cli", () => {
  it("no args dry-run uses default", () => {
    const r = run(["--dry-run"]);
    assert.equal(r.status, 0, r.stderr);
    const json = JSON.parse(r.stdout);
    assert.equal(json.status, "dry_run");
    assert.deepEqual(json.request, { command: "hot", category: "default" });
  });
  it("omitted category without token hits AUTH_REQUIRED with default", () => {
    const r = run([]);
    assert.equal(r.status, 3);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "AUTH_REQUIRED");
    assert.equal(json.request.command, "hot");
    assert.equal(json.request.category, "default");
  });
  it("accepts legal category", () => {
    const r = run(["--category", "useful", "--dry-run"]);
    assert.equal(r.status, 0, r.stderr);
    const json = JSON.parse(r.stdout);
    assert.equal(json.request.category, "useful");
  });
  it("rejects illegal category", () => {
    const r = run(["--category", "seeding", "--dry-run"]);
    assert.equal(r.status, 2);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "INVALID_ARGS");
    assert.match(json.message, /热榜类目/);
  });
  it("rejects Chinese alias", () => {
    const r = run(["--category", "文娱", "--dry-run"]);
    assert.equal(r.status, 2);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "INVALID_ARGS");
  });
  it("rejects mixed --id and category", () => {
    const r = run([
      "--id",
      "123e4567-e89b-42d3-a456-426614174000",
      "--category",
      "fun",
      "--dry-run",
    ]);
    assert.equal(r.status, 2);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "INVALID_ARGS");
    assert.match(json.message, /不可与业务参数混用/);
  });
  it("--id dry-run only validates uuid", () => {
    const r = run([
      "--id",
      "123e4567-e89b-42d3-a456-426614174000",
      "--dry-run",
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = JSON.parse(r.stdout);
    assert.deepEqual(json.request, {
      command: "hot",
      id: "123e4567-e89b-42d3-a456-426614174000",
    });
  });
  it("json-args dry-run", () => {
    const r = run([
      "--json-args",
      JSON.stringify({ category: "social", dry_run: true }),
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = JSON.parse(r.stdout);
    assert.equal(json.request.category, "social");
  });
});
