const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const {
  parseArgs,
  parseCliArgs,
  parseBooleanFlagValue,
  buildHelp,
  META_FLAGS,
} = require("../scripts/utils/args");

const schema = {
  flags: {
    "--keyword": { alias: "-k", key: "keyword", type: "string", required: true, desc: "kw" },
    "--limit": { alias: "-l", key: "limit", type: "number", default: 10, transform: (v) => Number(v), desc: "n" },
    "--save": { key: "save", type: "boolean", default: false, desc: "save" },
    "--dry-run": { key: "dry_run", type: "boolean", default: false, desc: "dry" },
  },
  positionalKey: "keyword",
};

describe("parseBooleanFlagValue / parseArgs", () => {
  it("bare dry-run is true", () => {
    const p = parseArgs(["--keyword", "AI", "--dry-run"], schema);
    assert.equal(p.dry_run, true);
  });
  it("save=false works", () => {
    const p = parseArgs(["--keyword", "AI", "--save=false"], schema);
    assert.equal(p.save, false);
  });
  it("json-args works", () => {
    const p = parseCliArgs(['--json-args', '{"keyword":"AI","dry_run":true}'], schema);
    assert.equal(p.dry_run, true);
  });
  it("flags before -- still apply; flags after -- are positionals", () => {
    const ok = parseArgs(["--dry-run", "--", "-AI"], schema);
    assert.equal(ok.keyword, "-AI");
    assert.equal(ok.dry_run, true);
    assert.throws(
      () => parseArgs(["--", "-AI", "--dry-run"], schema),
      /位置参数重复/,
    );
  });
  it("help lists every meta flag and --dry-run once", () => {
    const text = buildHelp(schema, "node scripts/kuaishou/search-cli.js");
    for (const flag of Object.values(META_FLAGS).flat()) {
      assert.ok(text.includes(flag), flag);
    }
    assert.equal((text.match(/--dry-run/g) || []).length, 1);
  });
});
