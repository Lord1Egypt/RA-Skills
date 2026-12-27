const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const { buildEnvelope } = require("../scripts/utils/output");
const { passesNodeEngine, skillVersion } = require("../scripts/utils/cliGates");
const pkg = require("../package.json");

const root = path.join(__dirname, "..");
const profileUrl = "https://www.tiktok.com/@username";
const videoUrl = "https://www.tiktok.com/@username/video/1234567890123456789";
const awemeId = "1234567890123456789";

function runCli(script, args, env = {}) {
  return spawnSync(
    process.execPath,
    [path.join(root, "scripts/tiktok", script), ...args],
    {
      encoding: "utf8",
      env: { ...process.env, GUAIKEI_API_TOKEN: "", ...env },
    },
  );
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
      "1",
      "--time",
      "90",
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
    assert.equal(json.request.sort, 1);
    assert.equal(json.request.time, 90);
    assert.equal(json.request.limit, 5);
    assert.equal("region" in json.request, false);
    assert.equal("duration" in json.request, false);
    assert.equal(json.metadata.skill_version, pkg.version);
  });

  it("search --region dry-run keeps canonical region", () => {
    const r = runCli("search-cli.js", [
      "--keyword",
      "AI",
      "--region",
      "jp",
      "--limit",
      "10",
      "--dry-run",
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.status, "dry_run");
    assert.equal(json.request.region, "JP");
  });

  it("search --region UK dry-run aliases to GB", () => {
    const r = runCli("search-cli.js", [
      "--keyword",
      "AI",
      "--region",
      "UK",
      "--dry-run",
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.request.region, "GB");
  });

  it("search --json-args dry-run", () => {
    const r = runCli("search-cli.js", [
      "--json-args",
      JSON.stringify({
        keyword: "AI tutorial",
        sort: 1,
        time: 180,
        region: "GB",
        limit: 8,
        dry_run: true,
      }),
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.status, "dry_run");
    assert.equal(json.request.keyword, "AI tutorial");
    assert.equal(json.request.sort, 1);
    assert.equal(json.request.time, 180);
    assert.equal(json.request.region, "GB");
    assert.equal(json.request.limit, 8);
  });

  it("post dry-run resolves profile url and keeps sort default 0", () => {
    const r = runCli("post-cli.js", [
      "--url",
      "username",
      "--limit",
      "20",
      "--dry-run",
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.request.command, "post");
    assert.equal(json.request.url_raw, "username");
    assert.equal(json.request.url, profileUrl);
    assert.equal(json.request.sort, 0);
    assert.equal(json.request.limit, 20);
    assert.ok(Array.isArray([]) && !("note" in json.request));
  });

  it("post dry-run accepts canonical profile url and sort 1", () => {
    const r = runCli("post-cli.js", [
      "--url",
      profileUrl,
      "--sort",
      "1",
      "--limit",
      "10",
      "--dry-run",
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.request.url, profileUrl);
    assert.equal(json.request.sort, 1);
    assert.equal(json.request.limit, 10);
  });

  it("comment dry-run resolves video url", () => {
    const r = runCli("comment-cli.js", [
      "--url",
      videoUrl,
      "--limit",
      "40",
      "--dry-run",
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.request.command, "comment");
    assert.equal(json.request.url, videoUrl);
    assert.equal(json.request.url_raw, videoUrl);
    assert.equal(json.request.limit, 40);
  });

  it("comment dry-run accepts numeric aweme_id", () => {
    const r = runCli("comment-cli.js", ["--url", awemeId, "--limit", "5", "--dry-run"]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.request.url, awemeId);
    assert.equal(json.request.limit, 5);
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
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
    assert.equal(json.request.command, "search");
  });

  it("illegal search region → INVALID_ARGS", () => {
    const r = runCli("search-cli.js", [
      "--keyword",
      "AI",
      "--region",
      "XX",
      "--dry-run",
    ]);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
    assert.match(json.message, /ISO 3166-1|region/i);
  });

  it("search time 2 is not two days → INVALID_ARGS", () => {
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

  it("invalid keyword → INVALID_KEYWORD exit 2 (no dry_run success)", () => {
    const r = runCli("search-cli.js", ["--keyword", "bad<", "--dry-run"]);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_KEYWORD");
    assert.equal(json.request.keyword_raw, "bad<");
    assert.match(json.message, /不能包含/);
  });

  it("post video url rejected as profile → INVALID_URL", () => {
    const r = runCli("post-cli.js", ["--url", videoUrl, "--dry-run"]);
    assert.equal(r.status, 1);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_URL");
    assert.equal(json.request.command, "post");
  });

  it("post illegal limit 0 → INVALID_ARGS", () => {
    const r = runCli("post-cli.js", [
      "--url",
      profileUrl,
      "--limit",
      "0",
      "--dry-run",
    ]);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
  });

  it("comment profile url rejected as video → INVALID_URL", () => {
    const r = runCli("comment-cli.js", ["--url", profileUrl, "--dry-run"]);
    assert.equal(r.status, 1);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_URL");
    assert.match(json.message, /博主主页/);
  });

  it("comment illegal limit → INVALID_ARGS", () => {
    const r = runCli("comment-cli.js", [
      "--url",
      videoUrl,
      "--limit",
      "-1",
      "--dry-run",
    ]);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
  });

  it("missing token without dry-run → AUTH_REQUIRED exit 3", () => {
    const r = runCli("search-cli.js", ["--keyword", "AI"], {
      GUAIKEI_API_TOKEN: "",
    });
    assert.equal(r.status, 3);
    const json = parseStdout(r);
    assert.equal(json.error_code, "AUTH_REQUIRED");
    assert.equal(json.request.command, "search");
    assert.equal(json.request.keyword, "AI");
    assert.match(json.message, /GUAIKEI_API_TOKEN/);
    assert.equal(/guaikei\.com/.test(json.message), false);
  });

  it("post missing token without dry-run → AUTH_REQUIRED exit 3", () => {
    const r = runCli("post-cli.js", ["--url", profileUrl]);
    assert.equal(r.status, 3);
    const json = parseStdout(r);
    assert.equal(json.error_code, "AUTH_REQUIRED");
    assert.equal(json.request.command, "post");
    assert.equal(json.request.url, profileUrl);
  });

  it("comment missing token without dry-run → AUTH_REQUIRED exit 3", () => {
    const r = runCli("comment-cli.js", ["--url", videoUrl]);
    assert.equal(r.status, 3);
    const json = parseStdout(r);
    assert.equal(json.error_code, "AUTH_REQUIRED");
    assert.equal(json.request.command, "comment");
    assert.equal(json.request.url, videoUrl);
  });
});
