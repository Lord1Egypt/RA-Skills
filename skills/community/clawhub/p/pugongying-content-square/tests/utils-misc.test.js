const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { pickCost, pickTaskId } = require("../scripts/utils/cost");
const { isValidToken } = require("../scripts/utils/key");
const constants = require("../scripts/config/constants");
const { parseCliArgs } = require("../scripts/utils/args");
const { passesNodeEngine } = require("../scripts/utils/cliGates");
const { beijingDateStr, formatBeijingTime } = require("../scripts/utils/time");
const { keepObjectItems } = require("../scripts/utils/results");
const pkg = require("../package.json");

describe("constants / version", () => {
  it("VERSION matches package.json", () => {
    assert.equal(constants.VERSION, pkg.version);
  });

  it("monthly max is 10", () => {
    assert.equal(constants.MONTHLY_CONTENT_SQUARE_MAX, 10);
  });

  it("does not export search/comment leftovers", () => {
    assert.equal(constants.COMMENT_EXPIRED_AT_MAX_DAYS, undefined);
    assert.equal(constants.MONTHLY_SEARCH_MAX, undefined);
    assert.equal(constants.MONTHLY_POST_MAX, undefined);
    assert.equal(constants.MONTHLY_COMMENT_MAX, undefined);
  });
});

describe("pickTaskId / pickCost", () => {
  it("accepts uuid task id", () => {
    assert.equal(
      pickTaskId({ id: "550e8400-e29b-41d4-a716-446655440000" }),
      "550e8400-e29b-41d4-a716-446655440000",
    );
  });

  it("rejects non-uuid (aligned with ResolveTaskByUUID)", () => {
    assert.equal(pickTaskId({ id: "123" }), undefined);
    assert.equal(pickTaskId({ id: 12345 }), undefined);
    assert.equal(pickTaskId({}), undefined);
  });

  it("picks finite cost only", () => {
    assert.equal(pickCost({ cost: 1 }), 1);
    assert.equal(pickCost({ cost: "1" }), undefined);
    assert.equal(pickCost({}), undefined);
  });
});

describe("isValidToken", () => {
  it("enforces length and charset", () => {
    assert.equal(isValidToken("short"), false);
    assert.equal(isValidToken("a".repeat(16)), true);
    assert.equal(isValidToken("abc_DEF-0123456789"), true);
    assert.equal(isValidToken("bad token!!!!!!!!"), false);
  });
});

describe("parseCliArgs / json-args", () => {
  const schema = {
    flags: {
      "--type": { key: "type", type: "number", default: 1, transform: Number },
      "--industry": { key: "industry", type: "string", default: "" },
      "--limit": { key: "limit", type: "number", default: 0, transform: Number },
      "--dry-run": { key: "dry_run", type: "boolean", default: false },
    },
  };

  it("parses flags", () => {
    const out = parseCliArgs(
      ["--type", "2", "--industry", "美妆个护", "--limit", "10", "--dry-run"],
      schema,
    );
    assert.equal(out.type, 2);
    assert.equal(out.industry, "美妆个护");
    assert.equal(out.limit, 10);
    assert.equal(out.dry_run, true);
  });

  it("parses --json-args", () => {
    const out = parseCliArgs(
      [
        "--json-args",
        JSON.stringify({ type: 5, industry: "家居家装", limit: 10 }),
      ],
      schema,
    );
    assert.equal(out.type, 5);
    assert.equal(out.industry, "家居家装");
  });

  it("PowerShell-stripped JSON hints traditional flags (not single quotes)", () => {
    assert.throws(
      () => parseCliArgs(["--json-args", "{type:2,industry:美妆个护}"], schema),
      (err) => {
        assert.match(err.message, /传统 flag/);
        assert.doesNotMatch(err.message, /外层单引号/);
        assert.doesNotMatch(err.message, /'\{\\"keyword\\"/);
        return true;
      },
    );
  });

  it("rejects mixing --json-args with other flags", () => {
    assert.throws(
      () =>
        parseCliArgs(
          ["--dry-run", "--json-args", JSON.stringify({ type: 2 })],
          schema,
        ),
      /不可与其它参数混用/,
    );
  });

  it("rejects decimal number flags at parse time", () => {
    assert.throws(
      () => parseCliArgs(["--type", "2", "--limit", "10.5"], schema),
      /需要数字/,
    );
  });
});

describe("passesNodeEngine", () => {
  it("checks >=16.14", () => {
    assert.equal(passesNodeEngine("16.14.0", 16, 14), true);
    assert.equal(passesNodeEngine("16.13.0", 16, 14), false);
    assert.equal(passesNodeEngine("18.0.0", 16, 14), true);
    assert.equal(passesNodeEngine("15.99.0", 16, 14), false);
  });
});

describe("beijingDateStr", () => {
  it("matches calendar day in formatBeijingTime (UTC+8)", () => {
    // 2024-01-01 23:30 UTC → 北京 1/2；日志目录日须与 timestamp 同日
    const d = new Date("2024-01-01T23:30:00.000Z");
    assert.equal(beijingDateStr(d), "2024-01-02");
    assert.match(formatBeijingTime(d), /^2024\/1\/2 /);
  });
});

describe("keepObjectItems", () => {
  it("drops null / string / number / array elements, keeps plain objects", () => {
    const kept = { note_id: "n1" };
    assert.deepEqual(
      keepObjectItems([kept, null, "x", 1, ["a"], { user_id: "u1" }]),
      [kept, { user_id: "u1" }],
    );
  });

  it("returns empty array when every element is non-object", () => {
    assert.deepEqual(keepObjectItems([null, "x", []]), []);
  });

  it("leaves non-array input unchanged", () => {
    assert.equal(keepObjectItems(null), null);
    assert.equal(keepObjectItems("raw"), "raw");
  });
});
