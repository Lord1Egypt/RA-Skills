const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const {
  pickTaskId,
  normalizeTaskId,
  requireTaskId,
} = require("../scripts/utils/cost");
const { explicitSchemaKeys, withResumeHint } = require("../scripts/utils/runCommand");
const { commonTaskFlags } = require("../scripts/utils/cliFlags");

const root = path.join(__dirname, "..");
const SAMPLE_ID = "123e4567-e89b-42d3-a456-426614174000";

function run(script, args) {
  return spawnSync(
    process.execPath,
    [path.join(root, "scripts/kuaishou", script), ...args],
    {
      encoding: "utf8",
      env: { ...process.env, GUAIKEI_API_TOKEN: "" },
    },
  );
}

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
});

describe("withResumeHint", () => {
  it("adds --id hint for TIMEOUT and NETWORK_ERROR when id exists", () => {
    const req = { id: SAMPLE_ID };
    assert.match(
      withResumeHint({ code: "TIMEOUT", message: "任务仍在处理中, 请稍后重试" }, req),
      new RegExp(`--id ${SAMPLE_ID}`),
    );
    assert.match(
      withResumeHint(
        { code: "NETWORK_ERROR", message: "网络错误: connect ECONNREFUSED" },
        req,
      ),
      new RegExp(`--id ${SAMPLE_ID}`),
    );
  });

  it("does not add --id hint without id or for other codes", () => {
    assert.equal(
      withResumeHint(
        { code: "NETWORK_ERROR", message: "网络错误: connect ECONNREFUSED" },
        {},
      ),
      "网络错误: connect ECONNREFUSED",
    );
    assert.equal(
      withResumeHint({ code: "TASK_FAILED", message: "获取失败" }, { id: SAMPLE_ID }),
      "获取失败",
    );
    assert.equal(
      withResumeHint({ code: "TIMEOUT", message: "请求超时或连接被重置" }, {}),
      "请求超时或连接被重置",
    );
  });
});

describe("cli --id", () => {
  it("search --id dry-run only validates uuid", () => {
    const r = run("search-cli.js", ["--id", SAMPLE_ID, "--dry-run"]);
    assert.equal(r.status, 0, r.stderr);
    const json = JSON.parse(r.stdout);
    assert.equal(json.status, "dry_run");
    assert.deepEqual(json.request, { command: "search", id: SAMPLE_ID });
  });
  it("rejects mixed --id and keyword", () => {
    const r = run("search-cli.js", [
      "--id",
      SAMPLE_ID,
      "--keyword",
      "AI",
      "--dry-run",
    ]);
    assert.equal(r.status, 2);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "INVALID_ARGS");
    assert.match(json.message, /不可与业务参数混用/);
  });
  it("rejects mixed --id and uppercase short flags", () => {
    for (const [script, extra] of [
      ["hot-cli.js", ["-C", "fun"]],
      ["search-cli.js", ["-K=AI"]],
    ]) {
      const r = run(script, ["--id", SAMPLE_ID, ...extra, "--dry-run"]);
      assert.equal(r.status, 2, r.stdout);
      assert.equal(JSON.parse(r.stdout).error_code, "INVALID_ARGS");
    }
  });
  it("rejects non-uuid --id", () => {
    const r = run("comment-cli.js", ["--id", "not-a-uuid", "--dry-run"]);
    assert.equal(r.status, 2);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "INVALID_ARGS");
    assert.match(json.message, /36 位任务 uuid/);
  });
  it("post --id dry-run", () => {
    const r = run("post-cli.js", ["--id", SAMPLE_ID, "--dry-run"]);
    assert.equal(r.status, 0, r.stderr);
    const json = JSON.parse(r.stdout);
    assert.deepEqual(json.request, { command: "post", id: SAMPLE_ID });
  });
  it("hot --id dry-run", () => {
    const r = run("hot-cli.js", ["--id", SAMPLE_ID, "--dry-run"]);
    assert.equal(r.status, 0, r.stderr);
    const json = JSON.parse(r.stdout);
    assert.deepEqual(json.request, { command: "hot", id: SAMPLE_ID });
  });
});
