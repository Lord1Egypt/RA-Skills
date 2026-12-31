const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const { skillToken, isValidToken } = require("../scripts/utils/token");

const root = path.join(__dirname, "..");
const VALID = "abcdefghijklmnop";

describe("skillToken trim", () => {
  it("accepts a valid token with surrounding spaces and returns the trimmed value", () => {
    assert.equal(isValidToken(` ${VALID} `), false);
    assert.equal(skillToken(` ${VALID} `), VALID);
  });

  it("treats whitespace-only as missing", () => {
    assert.equal(skillToken("   "), "");
    assert.equal(skillToken(""), "");
    assert.equal(skillToken(undefined), "");
  });

  it("still rejects an invalid token after trim", () => {
    assert.equal(skillToken(" short "), "");
    assert.equal(skillToken(" bad token!!!!!!! "), "");
  });
});

describe("doctor TOKEN format with padding", () => {
  it("still reports format_ok for a padded valid TOKEN", () => {
    const r = spawnSync(
      process.execPath,
      [path.join(root, "scripts/video2text/index.js"), "--doctor"],
      {
        encoding: "utf8",
        env: { ...process.env, GUAIKEI_API_TOKEN: ` ${VALID} ` },
      },
    );
    assert.equal(r.stderr, "");
    const json = JSON.parse(r.stdout);
    assert.equal(json.results.checks.token.format_ok, true);
    assert.equal(json.results.checks.token.verified, false);
    if (json.status === "ok") {
      assert.match(json.message, /未验证 TOKEN 有效性/);
    }
  });
});
