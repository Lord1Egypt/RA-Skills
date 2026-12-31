const { describe, it, afterEach } = require("node:test");
const assert = require("node:assert/strict");
const https = require("node:https");
const fs = require("node:fs");
const path = require("node:path");
const { EventEmitter } = require("node:events");
const { spawnSync } = require("node:child_process");
const constants = require("../scripts/config/constants");
const { pollTaskResult, pollDelay } = require("../scripts/utils/request");
const { withWaitBudget } = require("../scripts/utils/waitBudget");
const { parseMaxWait } = require("../scripts/utils/cliFlags");
const { withResumeHint } = require("../scripts/utils/runCommand");
const { withRetry } = require("../scripts/utils/retry");

const root = path.join(__dirname, "..");
const SAMPLE_ID = "123e4567-e89b-42d3-a456-426614174000";
const realRequest = https.request;

function run(script, args) {
  return spawnSync(
    process.execPath,
    [path.join(root, "scripts/kuaishou", script), ...args],
    { encoding: "utf8" },
  );
}

function fakeHttps(body) {
  const state = { calls: 0, destroyed: 0 };
  https.request = (_opts, cb) => {
    state.calls++;
    const req = new EventEmitter();
    req.write = () => {};
    req.destroy = () => {
      state.destroyed++;
    };
    req.end = () => {
      if (body === null) return;
      setImmediate(() => {
        const res = new EventEmitter();
        res.statusCode = 200;
        res.setEncoding = () => {};
        cb(res);
        res.emit("data", JSON.stringify(body));
        res.emit("end");
      });
    };
    return req;
  };
  return state;
}

afterEach(() => {
  https.request = realRequest;
});

describe("max-wait flag", () => {
  it("accepts the allowed range only", () => {
    assert.equal(parseMaxWait("10"), 10);
    assert.equal(parseMaxWait("900"), 900);
    assert.throws(() => parseMaxWait("9"), /--max-wait/);
    assert.throws(() => parseMaxWait("901"), /--max-wait/);
    assert.throws(() => parseMaxWait("60.5"), /--max-wait/);
  });

  for (const script of ["search-cli.js", "post-cli.js", "comment-cli.js", "hot-cli.js"]) {
    it(`${script} accepts --max-wait with --id`, () => {
      const ok = run(script, ["--id", SAMPLE_ID, "--max-wait", "60", "--dry-run"]);
      assert.equal(ok.status, 0, ok.stderr);
      assert.equal(JSON.parse(ok.stdout).request.max_wait, undefined);
    });
  }

  it("accepts json-args max_wait and rejects out-of-range values", () => {
    const json = run("search-cli.js", [
      "--json-args",
      `{"id":"${SAMPLE_ID}","max_wait":60,"dry_run":true}`,
    ]);
    assert.equal(json.status, 0, json.stderr);

    const bad = run("search-cli.js", ["--keyword", "AI", "--max-wait", "5", "--dry-run"]);
    assert.equal(bad.status, 2);
    assert.equal(JSON.parse(bad.stdout).error_code, "INVALID_ARGS");
  });

  it("is declared in every request schema", () => {
    const dir = path.join(root, "assets");
    const files = fs.readdirSync(dir).filter((f) => f.endsWith("_req.schema.json"));
    assert.equal(files.length, 4);
    for (const f of files) {
      const p = JSON.parse(fs.readFileSync(path.join(dir, f), "utf8")).properties.max_wait;
      assert.equal(p.default, constants.MAX_WAIT_DEFAULT, f);
      assert.equal(p.minimum, constants.MAX_WAIT_MIN, f);
      assert.equal(p.maximum, constants.MAX_WAIT_MAX, f);
    }
  });

  it("keeps a custom --max-wait in the resume hint", () => {
    const err = { code: "TIMEOUT", message: "x" };
    assert.match(withResumeHint(err, { id: SAMPLE_ID }, 60), /--max-wait 60/);
    assert.doesNotMatch(withResumeHint(err, { id: SAMPLE_ID }, 120), /--max-wait/);
  });
});

describe("poll budget", () => {
  it("caps the poll interval", () => {
    assert.deepEqual([0, 1, 2, 3, 10].map(pollDelay), [2000, 4000, 8000, 10000, 10000]);
  });

  it("returns TIMEOUT when the budget runs out while pending", async () => {
    const state = fakeHttps({ errcode: 1, errmsg: "处理中" });
    await assert.rejects(
      withWaitBudget(Date.now() + 300, () =>
        pollTaskResult("/x", { id: SAMPLE_ID }, "t", "查询任务"),
      ),
      (e) => e.code === "TIMEOUT",
    );
    assert.equal(state.calls, 1);
  });

  it("aborts a hanging poll request at the deadline", async () => {
    const state = fakeHttps(null);
    const started = Date.now();
    await assert.rejects(
      withWaitBudget(Date.now() + 100, () =>
        pollTaskResult("/x", { id: SAMPLE_ID }, "t", "查询任务"),
      ),
      (e) => e.code === "TIMEOUT",
    );
    assert.equal(state.destroyed, 1);
    assert.ok(Date.now() - started < 2000);
  });

  it("returns a finished result inside the budget", async () => {
    fakeHttps({ errcode: 0, data: [] });
    const res = await withWaitBudget(Date.now() + 1000, () =>
      pollTaskResult("/x", { id: SAMPLE_ID }, "t", "查询任务"),
    );
    assert.equal(res.errcode, 0);
  });

  it("caps a hanging create request by wall clock", async () => {
    const { postJson } = require("../scripts/utils/request");
    const state = fakeHttps(null);
    const saved = constants.REQUEST_TIMEOUT;
    constants.REQUEST_TIMEOUT = 100;
    try {
      await assert.rejects(
        postJson("/x", {}, { a: 1 }, "t"),
        (e) => e.code === "TIMEOUT" && !e.deadlineHit,
      );
      assert.equal(state.destroyed, 1);
    } finally {
      constants.REQUEST_TIMEOUT = saved;
    }
  });

  it("stops create retries when a full retry no longer fits", async () => {
    let calls = 0;
    await assert.rejects(
      withWaitBudget(Date.now() + constants.REQUEST_TIMEOUT, () =>
        withRetry(async () => {
          calls++;
          throw new Error("boom");
        }, 3),
      ),
      /boom/,
    );
    assert.equal(calls, 1);
  });
});
