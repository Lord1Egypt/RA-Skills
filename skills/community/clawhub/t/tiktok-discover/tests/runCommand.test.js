const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const { CliFail, AUTH_MESSAGE } = require("../scripts/utils/runCommand");

const root = path.join(__dirname, "..");
const profileUrl = "https://www.tiktok.com/@username";
const videoUrl = "https://www.tiktok.com/@username/video/1234567890123456789";

function run(script, args) {
  return spawnSync(
    process.execPath,
    [path.join(root, "scripts/tiktok", script), ...args],
    {
      encoding: "utf8",
      env: { ...process.env, GUAIKEI_API_TOKEN: "" },
    },
  );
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

  it("AUTH_MESSAGE stays short and stable for envelopes", () => {
    assert.equal(
      AUTH_MESSAGE,
      "GUAIKEI_API_TOKEN 未配置或格式无效。须为 16-256 位字母、数字、下划线或连字符",
    );
    assert.equal(/guaikei\.com/i.test(AUTH_MESSAGE), false);
  });
});

describe("runCommand orchestration invariants", () => {
  it("search dry-run request is prepared.request (no ghost fields)", () => {
    const r = run("search-cli.js", ["--keyword", "AI", "--dry-run"]);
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
    ]);
    assert.equal("duration" in json.request, false);
    assert.equal("content" in json.request, false);
    assert.equal("category" in json.request, false);
    assert.equal("type" in json.request, false);
    assert.equal("publishTime" in json.request, false);
  });

  it("post dry-run request has no ghost fields", () => {
    const r = run("post-cli.js", ["--url", profileUrl, "--dry-run"]);
    assert.equal(r.status, 0, r.stderr);
    const json = JSON.parse(r.stdout);
    const keys = Object.keys(json.request).sort();
    assert.deepEqual(keys, ["command", "limit", "sort", "url", "url_raw"]);
    assert.equal("duration" in json.request, false);
    assert.equal("keyword" in json.request, false);
  });

  it("comment dry-run request has no ghost fields", () => {
    const r = run("comment-cli.js", ["--url", videoUrl, "--dry-run"]);
    assert.equal(r.status, 0, r.stderr);
    const json = JSON.parse(r.stdout);
    const keys = Object.keys(json.request).sort();
    assert.deepEqual(keys, ["command", "limit", "url", "url_raw"]);
    assert.equal("duration" in json.request, false);
    assert.equal("expired_at" in json.request, false);
  });

  it("validation failure short-circuits before AUTH_REQUIRED", () => {
    const r = run("post-cli.js", ["--url", videoUrl]);
    assert.notEqual(r.status, 0);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "INVALID_URL");
    assert.notEqual(json.error_code, "AUTH_REQUIRED");
  });

  it("prepare success + empty token hits AUTH_REQUIRED not UNKNOWN", () => {
    const r = run("comment-cli.js", ["--url", videoUrl]);
    assert.equal(r.status, 3);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "AUTH_REQUIRED");
    assert.equal(json.message, AUTH_MESSAGE);
  });
});
