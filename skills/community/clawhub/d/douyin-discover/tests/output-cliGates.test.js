const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const { buildEnvelope } = require("../src/utils/output");
const { passesNodeEngine, skillVersion } = require("../src/utils/cliGates");
const pkg = require("../package.json");

const root = path.join(__dirname, "..");

describe("buildEnvelope", () => {
  it("includes skill_version metadata", () => {
    const env = buildEnvelope({
      status: "dry_run",
      errorCode: "DRY_RUN_OK",
      message: "ok",
      request: { command: "search" },
      startTime: Date.now(),
    });
    assert.equal(env.status, "dry_run");
    assert.equal(env.error_code, "DRY_RUN_OK");
    assert.equal(env.metadata.skill_version, pkg.version);
  });
});

describe("passesNodeEngine", () => {
  it("accepts current major", () => {
    assert.equal(passesNodeEngine("16.14.0", 16, 14), true);
    assert.equal(passesNodeEngine("16.13.0", 16, 14), false);
    assert.equal(passesNodeEngine("18.0.0", 16, 14), true);
  });
});

describe("skillVersion", () => {
  it("matches package.json", () => {
    assert.equal(skillVersion(), pkg.version);
  });
});

describe("cli dry-run / version", () => {
  it("search --version prints package version", () => {
    const r = spawnSync(
      process.execPath,
      [path.join(root, "src/douyin/search-cli.js"), "--version"],
      { encoding: "utf8" },
    );
    assert.equal(r.status, 0);
    assert.equal(r.stdout.trim(), pkg.version);
  });

  it("search --dry-run returns DRY_RUN_OK without network task", () => {
    const r = spawnSync(
      process.execPath,
      [
        path.join(root, "src/douyin/search-cli.js"),
        "--keyword",
        "AI",
        "--sort",
        "1",
        "--dry-run",
      ],
      { encoding: "utf8", env: { ...process.env, GUAIKEI_API_TOKEN: "" } },
    );
    assert.equal(r.status, 0);
    const json = JSON.parse(r.stdout);
    assert.equal(json.status, "dry_run");
    assert.equal(json.error_code, "DRY_RUN_OK");
    assert.equal(json.request.command, "search");
    assert.equal(json.request.keyword, "AI");
    assert.equal(json.request.sort, 1);
  });

  it("hot --dry-run works", () => {
    const r = spawnSync(
      process.execPath,
      [path.join(root, "src/douyin/hot-cli.js"), "--dry-run"],
      { encoding: "utf8" },
    );
    assert.equal(r.status, 0);
    const json = JSON.parse(r.stdout);
    assert.equal(json.status, "dry_run");
    assert.equal(json.request.command, "hot");
    assert.equal(json.request.category, "default");
  });

  it("hot rejects illegal category", () => {
    const r = spawnSync(
      process.execPath,
      [path.join(root, "src/douyin/hot-cli.js"), "--category", "nope", "--dry-run"],
      { encoding: "utf8" },
    );
    assert.notEqual(r.status, 0);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "INVALID_ARGS");
  });

  it("invalid url fails before dry-run success", () => {
    const r = spawnSync(
      process.execPath,
      [
        path.join(root, "src/douyin/detail-cli.js"),
        "--url",
        "hello",
        "--dry-run",
      ],
      { encoding: "utf8" },
    );
    assert.notEqual(r.status, 0);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "INVALID_URL");
  });
});
