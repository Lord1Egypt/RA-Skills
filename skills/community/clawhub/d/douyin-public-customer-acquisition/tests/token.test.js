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
      [path.join(root, "scripts/douyin/search-cli.js"), "--doctor"],
      {
        encoding: "utf8",
        env: { ...process.env, GUAIKEI_API_TOKEN: ` ${VALID} ` },
      },
    );
    const json = JSON.parse(r.stdout);
    assert.equal(json.status, "success");
    assert.equal(json.error_code, "OK");
    assert.equal(json.results, null);
    assert.equal(json.metadata.doctor.checks.token.format_ok, true);
  });
});
