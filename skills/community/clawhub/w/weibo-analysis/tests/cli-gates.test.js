const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const pkg = require("../package.json");

const root = path.join(__dirname, "..");

function runCli(script, args) {
  return spawnSync(process.execPath, [path.join(root, "scripts/weibo", script), ...args], {
    encoding: "utf8",
    env: { ...process.env, GUAIKEI_API_TOKEN: "" },
  });
}

describe("cli gates", () => {
  for (const script of [
    "hot-cli.js",
    "search-cli.js",
    "post-cli.js",
    "comment-cli.js",
  ]) {
    it(`${script} --version`, () => {
      const r = runCli(script, ["--version"]);
      assert.equal(r.status, 0, r.stderr);
      assert.equal(r.stdout.trim(), pkg.version);
    });
  }

  it("search --dry-run", () => {
    const r = runCli("search-cli.js", ["--keyword", "AI", "--dry-run"]);
    assert.equal(r.status, 0, r.stderr);
    const json = JSON.parse(r.stdout);
    assert.equal(json.status, "dry_run");
    assert.equal(json.error_code, "DRY_RUN_OK");
    assert.equal(json.request.command, "search");
    assert.equal(json.metadata.skill_version, pkg.version);
  });
});
