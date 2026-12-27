const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const { buildEnvelope } = require("../src/utils/output");
const { passesNodeEngine, skillVersion } = require("../src/utils/cliGates");
const pkg = require("../package.json");

const root = path.join(__dirname, "..");
const noteId = "6a0123456789abcdef012345";
const noteUrl = `https://www.xiaohongshu.com/explore/${noteId}`;
const profileUrl = `https://www.xiaohongshu.com/user/profile/${noteId}`;

function runCli(script, args, env = {}) {
  return spawnSync(process.execPath, [path.join(root, "src/xiaohongshu", script), ...args], {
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
  for (const script of [
    "search-cli.js",
    "detail-cli.js",
    "comment-cli.js",
    "post-cli.js",
  ]) {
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
      "  露营  ",
      "--type",
      "2",
      "--sort",
      "2",
      "--time",
      "2",
      "--limit",
      "5",
      "--dry-run",
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.status, "dry_run");
    assert.equal(json.error_code, "DRY_RUN_OK");
    assert.equal(json.request.command, "search");
    assert.equal(json.request.keyword_raw, "  露营  ");
    assert.equal(json.request.keyword, "露营");
    assert.equal(json.request.type, 2);
    assert.equal(json.request.sort, 2);
    assert.equal(json.request.time, 2);
    assert.equal(json.request.limit, 5);
    assert.equal(json.metadata.skill_version, pkg.version);
  });

  it("search --json-args dry-run", () => {
    const r = runCli("search-cli.js", [
      "--json-args",
      JSON.stringify({ keyword: "露营装备", sort: 1, limit: 8, dry_run: true }),
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.status, "dry_run");
    assert.equal(json.request.keyword, "露营装备");
    assert.equal(json.request.sort, 1);
    assert.equal(json.request.limit, 8);
  });

  it("detail dry-run normalizes note url", () => {
    const r = runCli("detail-cli.js", ["--url", noteUrl, "--dry-run"]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.request.command, "detail");
    assert.equal(json.request.url, noteUrl);
    assert.equal(json.request.url_raw, noteUrl);
  });

  it("comment dry-run fills expired_at default", () => {
    const r = runCli("comment-cli.js", [
      "--url",
      noteUrl,
      "--limit",
      "5",
      "--dry-run",
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.request.command, "comment");
    assert.equal(json.request.url, noteUrl);
    assert.equal(json.request.limit, 5);
    assert.equal(typeof json.request.expired_at, "string");
    assert.match(json.request.expired_at, /^\d{4}-\d{2}-\d{2} /);
  });

  it("post dry-run accepts profile url and limit", () => {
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
      "露营",
      "--sort",
      "9",
      "--dry-run",
    ]);
    assert.notEqual(r.status, 0);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
    assert.equal(json.request.command, "search");
  });

  it("invalid keyword → INVALID_KEYWORD (no dry_run success)", () => {
    const r = runCli("search-cli.js", ["--keyword", "bad<", "--dry-run"]);
    assert.equal(r.status, 1);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_KEYWORD");
    assert.equal(json.request.keyword_raw, "bad<");
  });

  it("detail invalid url → INVALID_URL before dry-run ok", () => {
    const r = runCli("detail-cli.js", ["--url", "hello", "--dry-run"]);
    assert.notEqual(r.status, 0);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_URL");
    assert.equal(json.request.command, "detail");
  });

  it("comment invalid url → INVALID_URL", () => {
    const r = runCli("comment-cli.js", ["--url", "not-a-note", "--dry-run"]);
    assert.notEqual(r.status, 0);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_URL");
  });

  it("post note url rejected as profile → INVALID_URL", () => {
    const r = runCli("post-cli.js", ["--url", noteUrl, "--dry-run"]);
    assert.notEqual(r.status, 0);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_URL");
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

  it("missing token without dry-run → AUTH_REQUIRED exit 3", () => {
    const r = runCli("detail-cli.js", ["--url", noteUrl], {
      GUAIKEI_API_TOKEN: "",
    });
    assert.equal(r.status, 3);
    const json = parseStdout(r);
    assert.equal(json.error_code, "AUTH_REQUIRED");
    assert.equal(json.request.command, "detail");
    assert.equal(json.request.url, noteUrl);
  });
});
