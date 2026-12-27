const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const {
  parseArgs,
  parseCliArgs,
  parseDecimalInteger,
  parseBooleanFlagValue,
} = require("../src/utils/args");

const schema = {
  flags: {
    "--keyword": {
      alias: "-k",
      key: "keyword",
      type: "string",
      required: true,
      desc: "kw",
    },
    "--limit": {
      alias: "-l",
      key: "limit",
      type: "number",
      default: 10,
      transform: parseDecimalInteger,
      desc: "n",
    },
    "--save": {
      key: "save",
      type: "boolean",
      default: false,
      desc: "save",
    },
    "--dry-run": {
      key: "dry_run",
      type: "boolean",
      default: false,
      desc: "dry",
    },
  },
};

describe("parseDecimalInteger", () => {
  it("accepts decimal integers", () => {
    assert.equal(parseDecimalInteger("10"), 10);
  });
  it("rejects hex / scientific", () => {
    assert.throws(() => parseDecimalInteger("0x10"));
    assert.throws(() => parseDecimalInteger("1e2"));
  });
});

describe("parseBooleanFlagValue", () => {
  it("bare flag is true", () => {
    assert.equal(parseBooleanFlagValue(undefined, "--save"), true);
  });
  it("accepts false/0", () => {
    assert.equal(parseBooleanFlagValue("false", "--save"), false);
    assert.equal(parseBooleanFlagValue("0", "--save"), false);
  });
  it("rejects illegal values", () => {
    assert.throws(() => parseBooleanFlagValue("no", "--save"));
  });
});

describe("parseArgs", () => {
  it("parses flags and defaults", () => {
    const parsed = parseArgs(["--keyword", "AI"], schema);
    assert.equal(parsed.keyword, "AI");
    assert.equal(parsed.limit, 10);
    assert.equal(parsed.save, false);
  });
  it("sets dry_run from bare flag", () => {
    const parsed = parseArgs(["--keyword", "AI", "--dry-run"], schema);
    assert.equal(parsed.dry_run, true);
  });
  it("sets save=false with assignment", () => {
    const parsed = parseArgs(["--keyword", "AI", "--save=false"], schema);
    assert.equal(parsed.save, false);
  });
});

describe("parseCliArgs json-args", () => {
  it("accepts JSON object", () => {
    const parsed = parseCliArgs(
      ['--json-args', '{"keyword":"AI","limit":5,"dry_run":true}'],
      schema,
    );
    assert.equal(parsed.keyword, "AI");
    assert.equal(parsed.limit, 5);
    assert.equal(parsed.dry_run, true);
  });
  it("rejects unknown keys", () => {
    assert.throws(() =>
      parseCliArgs(['--json-args', '{"keyword":"AI","__proto__":{}}'], schema),
    );
  });
  it("rejects invalid JSON as INVALID path", () => {
    assert.throws(() => parseCliArgs(["--json-args", "{bad"], schema));
  });
  it("rejects mix with other flags", () => {
    assert.throws(() =>
      parseCliArgs(["--keyword", "AI", "--json-args", '{"keyword":"B"}'], schema),
    );
  });
});
