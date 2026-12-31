const { describe, it, afterEach } = require("node:test");
const assert = require("node:assert/strict");
const https = require("node:https");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { EventEmitter } = require("node:events");
const { spawnSync } = require("node:child_process");
const constants = require("../scripts/config/constants");
const { pollTaskResult, pollDelay } = require("../scripts/utils/request");
const { withRetry, withWaitBudget } = require("../scripts/utils/retry");
const { parseMaxWait } = require("../scripts/utils/args");
const { withResumeHint } = require("../scripts/utils/runCommand");

const root = path.join(__dirname, "..");
const SAMPLE_ID = "123e4567-e89b-42d3-a456-426614174000";
const CLIS = [
  ["content-square", ["--type", "2", "--industry", "美妆个护"], { type: 2 }],
  ["blogger-search", ["--keyword", "咖啡"], { keyword: "咖啡" }],
];
const realRequest = https.request;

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

function runCli(name, args, preload) {
  const cli = path.join(root, "scripts", "pugongying", `${name}-cli.js`);
  const argv = preload ? ["-r", preload, cli, ...args] : [cli, ...args];
  const r = spawnSync(process.execPath, argv, {
    cwd: root,
    encoding: "utf8",
    env: { ...process.env, GUAIKEI_API_TOKEN: preload ? "a".repeat(32) : "" },
  });
  return { code: r.status, json: JSON.parse(r.stdout) };
}

describe("max-wait flag", () => {
  it("accepts the allowed range only", () => {
    assert.equal(parseMaxWait("10"), 10);
    assert.equal(parseMaxWait(900), 900);
    for (const bad of ["9", "901", "10.5", "", null, true]) {
      assert.throws(() => parseMaxWait(bad), /--max-wait/);
    }
  });

  for (const [name, biz, bizJson] of CLIS) {
    it(`${name}: --id and --max-wait`, () => {
      const ok = runCli(name, ["--id", SAMPLE_ID, "--max-wait", "60", "--dry-run"]);
      assert.equal(ok.code, 0);
      assert.deepEqual(ok.json.request, { command: name, id: SAMPLE_ID });

      const json = runCli(name, [
        "--json-args",
        JSON.stringify({ id: SAMPLE_ID, max_wait: 60, dry_run: true }),
      ]);
      assert.equal(json.code, 0);
      assert.deepEqual(json.json.request, { command: name, id: SAMPLE_ID });

      const create = runCli(name, [...biz, "--max-wait", "30", "--dry-run"]);
      assert.equal(create.code, 0);
      assert.equal(create.json.request.max_wait, undefined);

      for (const args of [
        [...biz, "--max-wait", "5", "--dry-run"],
        ["--json-args", JSON.stringify({ ...bizJson, max_wait: 901, dry_run: true })],
        ["--id", "nope", "--dry-run"],
        ["--id", SAMPLE_ID, ...biz, "--dry-run"],
        ["--json-args", JSON.stringify({ id: SAMPLE_ID, ...bizJson, dry_run: true })],
      ]) {
        const bad = runCli(name, args);
        assert.equal(bad.code, 2, args.join(" "));
        assert.equal(bad.json.error_code, "INVALID_ARGS");
      }
    });

    it(`${name}: live envelope carries request.id and resume skips create`, () => {
      const dir = fs.mkdtempSync(path.join(os.tmpdir(), "pgy-"));
      const preload = path.join(dir, "fake.js");
      fs.writeFileSync(
        preload,
        `const https=require("https");const {EventEmitter}=require("events");
https.request=(o,cb)=>{const req=new EventEmitter();req.write=()=>{};req.destroy=()=>{};
req.end=()=>setImmediate(()=>{const res=new EventEmitter();res.statusCode=200;res.setEncoding=()=>{};cb(res);
const body=o.method==="POST"?{errcode:0,id:"${SAMPLE_ID}"}:{errcode:0,data:[{k:1}]};
if(o.method==="POST")process.stderr.write("CREATED\\n");
res.emit("data",JSON.stringify(body));res.emit("end");});return req;};`,
      );
      try {
        const created = runCli(name, biz, preload);
        assert.equal(created.code, 0);
        assert.equal(created.json.request.id, SAMPLE_ID);

        const cli = path.join(root, "scripts", "pugongying", `${name}-cli.js`);
        const r = spawnSync(process.execPath, ["-r", preload, cli, "--id", SAMPLE_ID], {
          cwd: root,
          encoding: "utf8",
          env: { ...process.env, GUAIKEI_API_TOKEN: "a".repeat(32) },
        });
        assert.equal(r.status, 0, r.stdout);
        assert.doesNotMatch(r.stderr, /CREATED/);
        assert.equal(JSON.parse(r.stdout).status, "success");
      } finally {
        fs.rmSync(dir, { recursive: true, force: true });
      }
    });
  }

  it("is declared in every request schema", () => {
    const dir = path.join(root, "assets");
    const files = fs.readdirSync(dir).filter((f) => f.endsWith("_req.schema.json"));
    assert.equal(files.length, 2);
    for (const f of files) {
      const s = JSON.parse(fs.readFileSync(path.join(dir, f), "utf8"));
      const p = s.properties.max_wait;
      assert.equal(p.default, constants.MAX_WAIT_DEFAULT, f);
      assert.equal(p.minimum, constants.MAX_WAIT_MIN, f);
      assert.equal(p.maximum, constants.MAX_WAIT_MAX, f);
      assert.ok(s.properties.id, f);
      assert.deepEqual(s.if.required, ["id"], f);
    }
  });

  it("keeps a custom --max-wait in the resume hint", () => {
    const req = { id: SAMPLE_ID };
    assert.match(withResumeHint("TIMEOUT", "x", req, 60), /--max-wait 60/);
    assert.doesNotMatch(withResumeHint("TIMEOUT", "x", req, 120), /--max-wait/);
    assert.match(withResumeHint("NETWORK_ERROR", "down", req, 120), /down。.*--id/);
    assert.match(
      withResumeHint("TIMEOUT", "x", { command: "content-square", id: SAMPLE_ID }, 120),
      /content-square-cli\.js 加 --id/,
    );
    assert.equal(withResumeHint("TIMEOUT", "x", {}, 120), "x");
    assert.equal(withResumeHint("API_ERROR", "x", req, 120), "x");
  });

  it("timeout example matches the resume hint", () => {
    const ex = JSON.parse(
      fs.readFileSync(path.join(root, "examples", "timeout-resume.json"), "utf8"),
    );
    assert.equal(ex.error_code, "TIMEOUT");
    assert.equal(ex.results, null);
    assert.equal(ex.message, withResumeHint("TIMEOUT", "", ex.request, 120));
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
