const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("child_process");
const path = require("path");
const { flagNamesOnly } = require("../scripts/utils/cliGates");

const root = path.join(__dirname, "..");
const cli = path.join(root, "scripts", "pugongying", "content-square-cli.js");

function run(args) {
  const result = spawnSync(process.execPath, [cli, ...args], {
    cwd: root,
    encoding: "utf8",
    env: { ...process.env, GUAIKEI_API_TOKEN: "" },
    shell: false,
  });
  let json = null;
  const text = (result.stdout || "").trim();
  if (text.startsWith("{")) {
    try {
      json = JSON.parse(text);
    } catch (_) {
      json = null;
    }
  }
  return { code: result.status, stdout: text, json };
}

describe("flagNamesOnly", () => {
  it("skips values that look like meta flags", () => {
    assert.deepEqual(
      flagNamesOnly([
        "--dry-run",
        "--type",
        "2",
        "--keyword",
        "--version",
        "--industry",
        "美妆个护",
      ]),
      ["--dry-run", "--type", "--keyword", "--industry"],
    );
  });

  it("still sees real --version / --doctor flags", () => {
    assert.deepEqual(flagNamesOnly(["--type", "2", "--version"]), [
      "--type",
      "--version",
    ]);
    assert.deepEqual(flagNamesOnly(["--doctor"]), ["--doctor"]);
  });

  it("handles inline equals without treating value as flag name", () => {
    assert.deepEqual(flagNamesOnly(["--keyword=--version", "--dry-run"]), [
      "--keyword",
      "--dry-run",
    ]);
  });
});

describe("handleEarlyFlags does not false-trigger on values", () => {
  it("--keyword --version stays dry-run", () => {
    const r = run([
      "--dry-run",
      "--type",
      "2",
      "--industry",
      "美妆个护",
      "--keyword",
      "--version",
    ]);
    assert.equal(r.code, 0, r.stdout);
    assert.equal(r.json && r.json.error_code, "DRY_RUN_OK");
    assert.equal(r.json.request.keyword, "--version");
    assert.notEqual(r.stdout.trim(), "1.0.0");
  });

  it("--keyword --version=x stays dry-run", () => {
    const r = run([
      "--dry-run",
      "--type",
      "2",
      "--industry",
      "美妆个护",
      "--keyword",
      "--version=x",
    ]);
    assert.equal(r.code, 0, r.stdout);
    assert.equal(r.json && r.json.error_code, "DRY_RUN_OK");
    assert.equal(r.json.request.keyword, "--version=x");
  });

  it("--keyword --doctor stays dry-run (no doctor envelope)", () => {
    const r = run([
      "--dry-run",
      "--type",
      "2",
      "--industry",
      "美妆个护",
      "--keyword",
      "--doctor",
    ]);
    assert.equal(r.code, 0, r.stdout);
    assert.equal(r.json && r.json.error_code, "DRY_RUN_OK");
    assert.equal(r.json.request.keyword, "--doctor");
    assert.notEqual(r.json.error_code, "DOCTOR_OK");
    assert.notEqual(r.json.error_code, "DOCTOR_FAIL");
  });

  it("real --version still prints version", () => {
    const r = run(["--type", "2", "--version"]);
    assert.equal(r.code, 0);
    assert.equal(r.stdout.trim(), "1.0.0");
  });
});

describe("--doctor envelope matches output schema shape", () => {
  it("includes timestamp/metadata and status=doctor with array results", () => {
    const r = run(["--doctor"]);
    assert.ok(r.json, r.stdout);
    assert.equal(r.json.status, "doctor");
    assert.ok(["DOCTOR_OK", "DOCTOR_FAIL"].includes(r.json.error_code));
    assert.equal(typeof r.json.timestamp, "string");
    assert.ok(r.json.metadata);
    assert.equal(typeof r.json.metadata.skill_version, "string");
    assert.equal(typeof r.json.metadata.runtime_version, "string");
    assert.equal(typeof r.json.metadata.execution_time, "number");
    assert.ok(Array.isArray(r.json.results));
    assert.equal(r.json.results.length, 1);
    assert.equal(typeof r.json.results[0].ok, "boolean");
    assert.ok(r.json.results[0].checks);
    assert.notEqual(r.json.status, "ok");
  });
});
