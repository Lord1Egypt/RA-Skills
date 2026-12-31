const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { ERROR_CODES, HTTP_CODE_PATTERN } = require("../scripts/utils/errors");

const root = path.join(__dirname, "..");
const readJson = (rel) => JSON.parse(fs.readFileSync(path.join(root, rel), "utf8"));
const schema = readJson("assets/output_envelope.schema.json");
const requestProps = schema.properties.request.properties;

function typeOf(v) {
  if (Array.isArray(v)) return "array";
  return typeof v;
}

function assertEnvelope(env) {
  assert.ok(
    ERROR_CODES.includes(env.error_code) || new RegExp(HTTP_CODE_PATTERN).test(env.error_code),
    env.error_code,
  );
  for (const [k, v] of Object.entries(env.request)) {
    assert.ok(requestProps[k], `request.${k} 未在 schema 中声明`);
    const types = [].concat(requestProps[k].type);
    assert.ok(types.includes(typeOf(v)), `request.${k} 类型 ${typeOf(v)}`);
  }
}

function runCli(name, args) {
  const cli = path.join(root, "scripts", "pugongying", `${name}-cli.js`);
  const r = spawnSync(process.execPath, [cli, ...args], {
    cwd: root,
    encoding: "utf8",
    env: { ...process.env, GUAIKEI_API_TOKEN: "" },
  });
  return JSON.parse(r.stdout);
}

describe("output envelope schema", () => {
  it("error_code constraint matches runtime codes", () => {
    const [stable, http] = schema.properties.error_code.anyOf;
    assert.deepEqual(stable.enum, ERROR_CODES);
    assert.equal(http.pattern, HTTP_CODE_PATTERN);
  });

  it("declares every business request field", () => {
    assert.equal(schema.properties.request.additionalProperties, false);
    const control = new Set(["max_wait", "dry_run", "save"]);
    for (const f of ["content_square", "blogger_search"]) {
      const req = readJson(`assets/${f}_cli_req.schema.json`);
      for (const k of Object.keys(req.properties)) {
        if (!control.has(k)) assert.ok(requestProps[k], `${f}: ${k}`);
      }
    }
  });

  it("examples conform", () => {
    for (const f of fs.readdirSync(path.join(root, "examples"))) {
      assertEnvelope(readJson(`examples/${f}`));
    }
  });

  it("CLI output conforms", () => {
    const cases = [
      ["content-square", ["--dry-run", "--type", "2", "--industry", "美妆个护"]],
      ["content-square", ["--dry-run", "--type", "1", "--industry", "美妆个护"]],
      ["blogger-search", ["--dry-run", "--keyword", "咖啡", "--fans-count", "1000:", "--limit", "10"]],
      ["blogger-search", ["--id", "123e4567-e89b-42d3-a456-426614174000", "--dry-run"]],
      ["blogger-filters", ["--dry-run", "--key", "content_tags", "--search", "美妆"]],
      ["blogger-filters", ["--dry-run", "--key", "not_a_key"]],
      ["content-square", ["--doctor"]],
    ];
    for (const [name, args] of cases) assertEnvelope(runCli(name, args));
  });
});
