const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");

const root = path.join(__dirname, "..");
const CLIS = [
  "search-cli.js",
  "user-search-cli.js",
  "post-cli.js",
  "comment-cli.js",
  "detail-cli.js",
  "hot-cli.js",
];

describe("help --json-args escape", () => {
  for (const name of CLIS) {
    it(`${name} help keeps JSON backslashes`, () => {
      const r = spawnSync(
        process.execPath,
        [path.join(root, "scripts/douyin", name), "--help"],
        { encoding: "utf8" },
      );
      assert.equal(r.status, 0);
      assert.match(r.stderr, /--json-args "/);
      assert.match(r.stderr, /\\"/);
      assert.doesNotMatch(r.stderr, /--json-args "\{"/);
      const dry = r.stderr.match(/--dry-run/g) || [];
      assert.equal(dry.length, 1);
    });
  }
});
