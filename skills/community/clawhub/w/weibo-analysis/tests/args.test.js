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
  it("treats tokens after -- as positional and rejects later flags", () => {
    const positionalSchema = {
      ...schema,
      positionalKey: "keyword",
      flags: {
        ...schema.flags,
        "--keyword": { ...schema.flags["--keyword"], required: false },
      },
    };
    const parsed = parseArgs(["--dry-run", "--", "-AI"], positionalSchema);
    assert.equal(parsed.keyword, "-AI");
    assert.equal(parsed.dry_run, true);
    assert.throws(
      () => parseArgs(["--", "-AI", "--dry-run"], positionalSchema),
      /`--` 之后不能再写选项/,
    );
    assert.throws(
      () => parseArgs(["--", "--dry-run"], positionalSchema),
      /`--` 之后不能再写选项/,
    );
  });
});

describe("buildHelp", () => {
  it("does not duplicate --dry-run when schema already has it", () => {
    const text = buildHelp(schema, "node scripts/weibo/search-cli.js");
    assert.equal((text.match(/--dry-run/g) || []).length, 1);
  });
  it("lists every meta flag", () => {
    const text = buildHelp(schema, "node scripts/weibo/search-cli.js");
    for (const flag of Object.values(META_FLAGS).flat()) {
      assert.ok(text.includes(flag), flag);
    }
  });
});
