const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const {
  pickTaskId,
  normalizeTaskId,
  requireTaskId,
} = require("../scripts/utils/cost");
const { explicitSchemaKeys } = require("../scripts/utils/runCommand");
const { commonTaskFlags } = require("../scripts/utils/cliFlags");

const SAMPLE_ID = "123e4567-e89b-42d3-a456-426614174000";

describe("task id", () => {
  it("picks uuid from Create response", () => {
    assert.equal(pickTaskId({ id: SAMPLE_ID }), SAMPLE_ID);
  });
  it("rejects missing or non-uuid id", () => {
    assert.equal(pickTaskId({}), "");
    assert.equal(pickTaskId({ id: "abc" }), "");
    assert.equal(normalizeTaskId("not-a-uuid"), "");
  });
  it("requireTaskId throws when missing", () => {
    assert.throws(() => requireTaskId({ errcode: 0 }), /未返回合法任务 id/);
  });
});

describe("explicitSchemaKeys", () => {
  const schema = {
    flags: {
      "--keyword": { key: "keyword", type: "string" },
      "--limit": { key: "limit", type: "number", default: 10 },
      ...commonTaskFlags(),
    },
    positionalKey: "keyword",
  };

  it("lists --id and ignores defaults", () => {
    assert.deepEqual(explicitSchemaKeys(["--id", SAMPLE_ID], schema), ["id"]);
  });
  it("lists mixed business flags", () => {
    const keys = explicitSchemaKeys(
      ["--id", SAMPLE_ID, "--keyword", "AI"],
      schema,
    );
    assert.ok(keys.includes("id"));
    assert.ok(keys.includes("keyword"));
  });
  it("lists json-args keys", () => {
    const keys = explicitSchemaKeys(
      ["--json-args", `{"id":"${SAMPLE_ID}","dry_run":true}`],
      schema,
    );
    assert.deepEqual(keys.sort(), ["dry_run", "id"]);
  });
  it("hot --id ignores default category", () => {
    const hotSchema = {
      flags: {
        "--category": {
          key: "category",
          type: "string",
          default: "realtimehot",
        },
        ...commonTaskFlags(),
      },
    };
    assert.deepEqual(explicitSchemaKeys(["--id", SAMPLE_ID], hotSchema), ["id"]);
  });
});
