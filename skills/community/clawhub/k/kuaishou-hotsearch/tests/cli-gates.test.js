const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const { buildEnvelope } = require("../scripts/utils/output");
const { passesNodeEngine, skillVersion } = require("../scripts/utils/cliGates");
const pkg = require("../package.json");

const root = path.join(__dirname, "..");
const videoId = "3xabc";
const videoUrl = `https://www.kuaishou.com/short-video/${videoId}`;
const profileUrl = "https://www.kuaishou.com/profile/3xuser";
const userId = "123456";

function runCli(script, args, env = {}) {
  return spawnSync(process.execPath, [path.join(root, "scripts/kuaishou", script), ...args], {
    encoding: "utf8",
    env: { ...process.env, GUAIKEI_API_TOKEN: "", ...env },
  });
}

function parseStdout(r) {
  const text = String(r.stdout || "").trim();
  assert.ok(text, `expected JSON stdout, stderr=${r.stderr}`);
  return JSON.parse(text);
}

describe("buildEnvelope / skillVersion", () => {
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

  it("skillVersion matches package.json", () => {
    assert.equal(skillVersion(), pkg.version);
  });

  it("passesNodeEngine accepts engine floor", () => {
    assert.equal(passesNodeEngine("16.14.0", 16, 14), true);
    assert.equal(passesNodeEngine("16.13.0", 16, 14), false);
    assert.equal(passesNodeEngine("18.0.0", 16, 14), true);
  });
});

describe("cli --version", () => {
  for (const script of ["search-cli.js", "post-cli.js", "comment-cli.js"]) {
    it(`${script} --version`, () => {
      const r = runCli(script, ["--version"]);
      assert.equal(r.status, 0, r.stderr);
      assert.equal(r.stdout.trim(), pkg.version);
    });
  }
});

describe("cli dry-run success (runCommand rewrite)", () => {
  it("search keeps normalized fields in request", () => {
    const r = runCli("search-cli.js", [
      "--keyword",
      "  AI  ",
      "--sort",
      "2",
      "--time",
      "7",
      "--duration",
      "1",
      "--limit",
      "5",
      "--dry-run",
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.status, "dry_run");
    assert.equal(json.error_code, "DRY_RUN_OK");
    assert.equal(json.request.command, "search");
    assert.equal(json.request.keyword_raw, "  AI  ");
    assert.equal(json.request.keyword, "AI");
    assert.equal(json.request.sort, 2);
    assert.equal(json.request.time, 7);
    assert.equal(json.request.duration, 1);
    assert.equal(json.request.limit, 5);
    assert.equal(json.metadata.skill_version, pkg.version);
  });

  it("search --json-args dry-run", () => {
    const r = runCli("search-cli.js", [
      "--json-args",
      JSON.stringify({ keyword: "AI 教程", sort: 1, limit: 8, dry_run: true }),
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.status, "dry_run");
    assert.equal(json.request.keyword, "AI 教程");
    assert.equal(json.request.sort, 1);
    assert.equal(json.request.limit, 8);
    assert.equal(json.request.time, 0);
    assert.equal(json.request.duration, 0);
  });

  it("post dry-run accepts profile url, default sort 1", () => {
    const r = runCli("post-cli.js", [
      "--url",
      profileUrl,
      "--limit",
      "10",
      "--dry-run",
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.request.command, "post");
    assert.equal(json.request.url, profileUrl);
    assert.equal(json.request.url_raw, profileUrl);
    assert.equal(json.request.sort, 1);
    assert.equal(json.request.limit, 10);
  });

  it("post dry-run accepts numeric user_id and sort 0", () => {
    const r = runCli("post-cli.js", [
      "--url",
      userId,
      "--sort",
      "0",
      "--limit",
      "0",
      "--dry-run",
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.request.url, userId);
    assert.equal(json.request.sort, 0);
    assert.equal(json.request.limit, 0);
  });

  it("comment dry-run normalizes video url", () => {
    const r = runCli("comment-cli.js", [
      "--url",
      videoUrl,
      "--limit",
      "5",
      "--dry-run",
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.request.command, "comment");
    assert.equal(json.request.url, videoUrl);
    assert.equal(json.request.url_raw, videoUrl);
    assert.equal(json.request.limit, 5);
  });

  it("comment dry-run accepts 3x video id", () => {
    const r = runCli("comment-cli.js", ["--url", videoId, "--dry-run"]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.request.url, videoId);
    assert.equal(json.request.limit, 10);
  });
});

describe("cli validate-before-task (fail-fast)", () => {
  it("empty argv → INVALID_ARGS exit 2", () => {
    const r = runCli("search-cli.js", []);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
    assert.match(json.message, /缺少命令参数/);
  });

  it("illegal search enum → INVALID_ARGS", () => {
    const r = runCli("search-cli.js", [
      "--keyword",
      "AI",
      "--sort",
      "9",
      "--dry-run",
    ]);
    assert.notEqual(r.status, 0);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
    assert.equal(json.request.command, "search");
  });

  it("illegal search time → INVALID_ARGS", () => {
    const r = runCli("search-cli.js", [
      "--keyword",
      "AI",
      "--time",
      "2",
      "--dry-run",
    ]);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
  });

  it("invalid keyword → INVALID_KEYWORD (no dry_run success)", () => {
    const r = runCli("search-cli.js", ["--keyword", "bad<", "--dry-run"]);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_KEYWORD");
    assert.equal(json.request.keyword_raw, "bad<");
    assert.match(r.stderr, /关键词不合法/);
  });

  it("comment invalid url → INVALID_URL", () => {
    const r = runCli("comment-cli.js", ["--url", "not-a-video", "--dry-run"]);
    assert.notEqual(r.status, 0);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_URL");
    assert.equal(json.request.command, "comment");
  });

  it("comment rejects numeric user_id → INVALID_URL", () => {
    const r = runCli("comment-cli.js", ["--url", userId, "--dry-run"]);
    assert.notEqual(r.status, 0);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_URL");
  });

  it("post video url rejected as profile → INVALID_URL", () => {
    const r = runCli("post-cli.js", ["--url", videoUrl, "--dry-run"]);
    assert.notEqual(r.status, 0);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_URL");
    assert.equal(json.request.command, "post");
  });

  it("post illegal limit → INVALID_ARGS", () => {
    const r = runCli("post-cli.js", [
      "--url",
      profileUrl,
      "--limit",
      "-1",
      "--dry-run",
    ]);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
  });

  it("comment illegal limit → INVALID_ARGS", () => {
    const r = runCli("comment-cli.js", [
      "--url",
      videoUrl,
      "--limit",
      "0",
      "--dry-run",
    ]);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
  });

  it("missing token without dry-run → AUTH_REQUIRED exit 3", () => {
    const r = runCli("comment-cli.js", ["--url", videoUrl], {
      GUAIKEI_API_TOKEN: "",
    });
    assert.equal(r.status, 3);
    const json = parseStdout(r);
    assert.equal(json.error_code, "AUTH_REQUIRED");
    assert.equal(json.request.command, "comment");
    assert.equal(json.request.url, videoUrl);
    assert.match(json.message, /GUAIKEI_API_TOKEN/);
    assert.equal(json.message.includes("guaikei.com"), false);
  });
});
