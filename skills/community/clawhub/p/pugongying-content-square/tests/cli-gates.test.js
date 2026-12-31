const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("child_process");
const path = require("path");
const { flagNamesOnly, httpsStatusOk } = require("../scripts/utils/cliGates");
const pkg = require("../package.json");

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
    assert.notEqual(r.stdout.trim(), pkg.version);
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
    const r = run(["--version"]);
    assert.equal(r.code, 0);
    assert.equal(r.stdout.trim(), pkg.version);
  });
});

describe("meta flags share one definition", () => {
  const { META_FLAGS, EARLY_FLAGS, buildHelp } = require("../scripts/utils/args");
  const { earlyFlagConflict } = require("../scripts/utils/cliGates");

  it("help lists each meta flag and --dry-run once", () => {
    const help = buildHelp(
      { flags: { "--dry-run": { key: "dry_run", type: "boolean", desc: "x" } } },
      "cli",
    );
    for (const flag of [...Object.values(META_FLAGS).map((f) => f[0]), "--dry-run"]) {
      const count = help.split("\r\n").filter((l) => l.startsWith(`  ${flag}\t`)).length;
      assert.equal(count, 1, flag);
    }
  });

  it("every early flag must be used alone", () => {
    for (const flag of EARLY_FLAGS) {
      assert.equal(earlyFlagConflict([flag]), "");
      assert.match(earlyFlagConflict([flag, "--dry-run"]), /只能单独使用/);
    }
  });
});

describe("--version / --doctor reject mixed arguments", () => {
  const json = JSON.stringify({ type: 2, industry: "美妆个护" });
  for (const args of [
    ["--json-args", json, "--version"],
    ["--doctor", "--json-args", json],
    [`--json-args=${json}`, "-V"],
    ["--doctor", "--dry-run"],
    ["--type", "2", "--version"],
    ["--version", "--doctor"],
  ]) {
    it(args.join(" "), () => {
      const r = run(args);
      assert.equal(r.code, 2, r.stdout);
      assert.equal(r.json.error_code, "INVALID_ARGS");
      if (args.some((a) => a.startsWith("--json-args"))) {
        assert.match(r.json.message, /--json-args 不可与其它参数混用/);
      }
    });
  }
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
    assert.equal(r.json.results[0].checks.token.verified, false);
    const httpsCheck = r.json.results[0].checks.https;
    assert.ok(httpsCheck);
    assert.equal(typeof httpsCheck.ok, "boolean");
    if (httpsCheck.ok) {
      assert.doesNotMatch(String(httpsCheck.detail), /^HTTP 404$/);
      assert.doesNotMatch(String(httpsCheck.detail), /^HTTP 410$/);
    }
  });
});

describe("httpsStatusOk", () => {
  it("treats 2xx/3xx and auth/rate-limit 4xx as reachable", () => {
    assert.equal(httpsStatusOk(200), true);
    assert.equal(httpsStatusOk(301), true);
    assert.equal(httpsStatusOk(401), true);
    assert.equal(httpsStatusOk(403), true);
    assert.equal(httpsStatusOk(429), true);
  });

  it("rejects 404 / 410 / 5xx", () => {
    assert.equal(httpsStatusOk(404), false);
    assert.equal(httpsStatusOk(410), false);
    assert.equal(httpsStatusOk(500), false);
    assert.equal(httpsStatusOk(503), false);
  });
});
