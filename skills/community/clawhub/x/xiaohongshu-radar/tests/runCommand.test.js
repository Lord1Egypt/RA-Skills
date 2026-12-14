const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const { CliFail, AUTH_MESSAGE } = require("../src/utils/runCommand");

const root = path.join(__dirname, "..");
const noteId = "6a0123456789abcdef012345";
const noteUrl = `https://www.xiaohongshu.com/explore/${noteId}`;

function run(script, args) {
  return spawnSync(process.execPath, [path.join(root, "src/xiaohongshu", script), ...args], {
    encoding: "utf8",
    env: { ...process.env, GUAIKEI_API_TOKEN: "" },
  });
}

describe("runCommand helpers", () => {
  it("CliFail carries code / exit / request", () => {
    const fail = new CliFail(
      "INVALID_ARGS",
      "bad",
      2,
      { command: "search" },
      { stderr: false },
    );
    assert.equal(fail.name, "CliFail");
    assert.equal(fail.code, "INVALID_ARGS");
    assert.equal(fail.exitCode, 2);
    assert.equal(fail.stderr, false);
    assert.deepEqual(fail.request, { command: "search" });
  });

  it("AUTH_MESSAGE stays stable for envelopes", () => {
    assert.match(AUTH_MESSAGE, /GUAIKEI_API_TOKEN/);
    assert.match(AUTH_MESSAGE, /guaikei\.com/);
  });
});

describe("runCommand orchestration invariants", () => {
  it("dry-run request is prepared.request (no ghost fields)", () => {
    const r = run("search-cli.js", ["--keyword", "露营", "--dry-run"]);
    assert.equal(r.status, 0, r.stderr);
    const json = JSON.parse(r.stdout);
    assert.equal(json.status, "dry_run");
    const keys = Object.keys(json.request).sort();
    assert.deepEqual(keys, [
      "command",
      "keyword",
      "keyword_raw",
      "limit",
      "sort",
      "time",
      "type",
    ]);
    assert.equal("duration" in json.request, false);
    assert.equal("content" in json.request, false);
    assert.equal("category" in json.request, false);
  });

  it("validation failure short-circuits before AUTH_REQUIRED", () => {
    const r = run("detail-cli.js", ["--url", "hello"]);
    assert.notEqual(r.status, 0);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "INVALID_URL");
    assert.notEqual(json.error_code, "AUTH_REQUIRED");
  });

  it("prepare success + empty token hits AUTH_REQUIRED not UNKNOWN", () => {
    const r = run("detail-cli.js", ["--url", noteUrl]);
    assert.equal(r.status, 3);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "AUTH_REQUIRED");
    assert.match(json.message, /GUAIKEI_API_TOKEN/);
  });

  it("detail prepare does not accept profile url", () => {
    const r = run("detail-cli.js", [
      "--url",
      `https://www.xiaohongshu.com/user/profile/${noteId}`,
      "--dry-run",
    ]);
    assert.notEqual(r.status, 0);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "INVALID_URL");
  });
});
