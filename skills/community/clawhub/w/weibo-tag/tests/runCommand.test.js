const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const { CliFail, AUTH_MESSAGE } = require("../scripts/utils/runCommand");
const pkg = require("../package.json");

const root = path.join(__dirname, "..");
const commentUrl = "https://weibo.com/detail/1234567890";
const postUrl = "6105713761";

function run(script, args, env = {}) {
  return spawnSync(process.execPath, [path.join(root, "scripts/weibo", script), ...args], {
    encoding: "utf8",
    env: { ...process.env, GUAIKEI_API_TOKEN: "", ...env },
  });
}

function parseStdout(r) {
  const text = String(r.stdout || "").trim();
  assert.ok(text, `expected JSON stdout, stderr=${r.stderr}`);
  return JSON.parse(text);
}

const GHOST_KEYS = [
  "duration",
  "content",
  "publishTime",
  "type",
  "time",
];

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

  it("AUTH_MESSAGE stays the short envelope text", () => {
    assert.equal(
      AUTH_MESSAGE,
      "GUAIKEI_API_TOKEN 未配置或格式无效。须为 16-256 位字母、数字、下划线或连字符",
    );
    assert.equal(AUTH_MESSAGE.includes("http"), false);
  });
});

describe("runCommand --version", () => {
  for (const script of [
    "hot-cli.js",
    "search-cli.js",
    "post-cli.js",
    "comment-cli.js",
  ]) {
    it(`${script} --version`, () => {
      const r = run(script, ["--version"]);
      assert.equal(r.status, 0, r.stderr);
      assert.equal(r.stdout.trim(), pkg.version);
    });
  }
});

describe("hot requireArgs false / category", () => {
  it("empty argv is not INVALID_ARGS", () => {
    const r = run("hot-cli.js", []);
    assert.notEqual(r.status, 2);
    const json = parseStdout(r);
    assert.notEqual(json.error_code, "INVALID_ARGS");
    assert.equal(json.error_code, "AUTH_REQUIRED");
    assert.equal(json.request.command, "hot");
    assert.equal(json.request.category, "realtimehot");
  });

  it("dry-run empty argv defaults category to realtimehot", () => {
    const r = run("hot-cli.js", ["--dry-run"]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.status, "dry_run");
    assert.equal(json.error_code, "DRY_RUN_OK");
    assert.deepEqual(Object.keys(json.request).sort(), ["category", "command"]);
    assert.equal(json.request.command, "hot");
    assert.equal(json.request.category, "realtimehot");
    for (const key of [...GHOST_KEYS, "keyword", "url", "sort", "limit", "search_type"]) {
      assert.equal(key in json.request, false, `ghost field ${key}`);
    }
  });

  it("illegal category fails before AUTH_REQUIRED", () => {
    const r = run("hot-cli.js", ["--category", "nope", "--dry-run"]);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
    assert.notEqual(json.error_code, "AUTH_REQUIRED");
    assert.equal(json.request.command, "hot");
    assert.equal(json.request.category, "nope");
  });
});

describe("search / post / comment dry-run and fail-fast", () => {
  it("search dry-run request is prepared.request (no ghost fields)", () => {
    const r = run("search-cli.js", ["--keyword", "AI", "--dry-run"]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.status, "dry_run");
    assert.deepEqual(Object.keys(json.request).sort(), [
      "command",
      "keyword",
      "keyword_raw",
      "limit",
      "search_type",
    ]);
    assert.equal(json.request.command, "search");
    assert.equal(json.request.keyword, "AI");
    assert.equal(json.request.search_type, 1);
    assert.equal(json.request.limit, 10);
    for (const key of [...GHOST_KEYS, "sort", "category", "url", "duration"]) {
      assert.equal(key in json.request, false, `ghost field ${key}`);
    }
  });

  it("search keyword with & → INVALID_KEYWORD exit 1", () => {
    const r = run("search-cli.js", ["--keyword", "AI&foo", "--dry-run"]);
    assert.equal(r.status, 1);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_KEYWORD");
    assert.notEqual(json.status, "dry_run");
    assert.equal(json.request.keyword_raw, "AI&foo");
  });

  it("search empty argv → INVALID_ARGS exit 2", () => {
    const r = run("search-cli.js", []);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
    assert.match(json.message, /缺少命令参数/);
  });

  it("post dry-run keeps url/limit and omits url_raw", () => {
    const r = run("post-cli.js", ["--url", postUrl, "--limit", "0", "--dry-run"]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.status, "dry_run");
    assert.deepEqual(Object.keys(json.request).sort(), ["command", "limit", "url"]);
    assert.equal(json.request.command, "post");
    assert.equal(json.request.url, postUrl);
    assert.equal(json.request.limit, 0);
    assert.equal("url_raw" in json.request, false);
    for (const key of [...GHOST_KEYS, "keyword", "category", "search_type", "sort"]) {
      assert.equal(key in json.request, false, `ghost field ${key}`);
    }
  });

  it("post invalid url → INVALID_URL before AUTH_REQUIRED", () => {
    const r = run("post-cli.js", ["--url", "https://weibo.com/detail/123"]);
    assert.equal(r.status, 1);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_URL");
    assert.notEqual(json.error_code, "AUTH_REQUIRED");
    assert.equal(json.request.command, "post");
  });

  it("post empty argv → INVALID_ARGS exit 2", () => {
    const r = run("post-cli.js", []);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
    assert.match(json.message, /缺少命令参数/);
  });

  it("comment dry-run keeps url/sort/limit and omits url_raw", () => {
    const r = run("comment-cli.js", [
      "--url",
      commentUrl,
      "--sort",
      "1",
      "--limit",
      "20",
      "--dry-run",
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.status, "dry_run");
    assert.deepEqual(Object.keys(json.request).sort(), [
      "command",
      "limit",
      "sort",
      "url",
    ]);
    assert.equal(json.request.command, "comment");
    assert.equal(json.request.url, commentUrl);
    assert.equal(json.request.sort, 1);
    assert.equal(json.request.limit, 20);
    assert.equal("url_raw" in json.request, false);
    for (const key of [...GHOST_KEYS, "keyword", "category", "search_type"]) {
      assert.equal(key in json.request, false, `ghost field ${key}`);
    }
  });

  it("comment invalid url → INVALID_URL before AUTH_REQUIRED", () => {
    const r = run("comment-cli.js", ["--url", "hello"]);
    assert.equal(r.status, 1);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_URL");
    assert.notEqual(json.error_code, "AUTH_REQUIRED");
    assert.equal(json.request.command, "comment");
    assert.equal(json.request.url, "hello");
  });

  it("comment empty argv → INVALID_ARGS exit 2", () => {
    const r = run("comment-cli.js", []);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
    assert.match(json.message, /缺少命令参数/);
  });
});

describe("AUTH_REQUIRED after successful prepare", () => {
  it("search valid args + empty token", () => {
    const r = run("search-cli.js", ["--keyword", "AI"]);
    assert.equal(r.status, 3);
    const json = parseStdout(r);
    assert.equal(json.error_code, "AUTH_REQUIRED");
    assert.equal(json.message, AUTH_MESSAGE);
    assert.equal(json.request.command, "search");
    assert.equal(json.request.keyword, "AI");
  });

  it("post valid url + empty token", () => {
    const r = run("post-cli.js", ["--url", postUrl]);
    assert.equal(r.status, 3);
    const json = parseStdout(r);
    assert.equal(json.error_code, "AUTH_REQUIRED");
    assert.equal(json.message, AUTH_MESSAGE);
    assert.equal(json.request.command, "post");
    assert.equal(json.request.url, postUrl);
    assert.equal("url_raw" in json.request, false);
  });

  it("comment valid url + empty token", () => {
    const r = run("comment-cli.js", ["--url", commentUrl]);
    assert.equal(r.status, 3);
    const json = parseStdout(r);
    assert.equal(json.error_code, "AUTH_REQUIRED");
    assert.equal(json.message, AUTH_MESSAGE);
    assert.equal(json.request.command, "comment");
    assert.equal(json.request.url, commentUrl);
    assert.equal("url_raw" in json.request, false);
  });
});
