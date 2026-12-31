const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const fs = require("node:fs");
const os = require("node:os");
const pkg = require("../package.json");
const {
  httpsStatusOk,
  DOCTOR_PROBE_PATHS,
} = require("../scripts/utils/cliGates");

const root = path.join(__dirname, "..");

function runCli(script, args) {
  return spawnSync(process.execPath, [path.join(root, "scripts/weibo", script), ...args], {
    encoding: "utf8",
    env: { ...process.env, GUAIKEI_API_TOKEN: "" },
  });
}

describe("cli gates", () => {
  for (const script of [
    "hot-cli.js",
    "search-cli.js",
    "post-cli.js",
    "comment-cli.js",
  ]) {
    it(`${script} --version`, () => {
      const r = runCli(script, ["--version"]);
      assert.equal(r.status, 0, r.stderr);
      assert.equal(r.stdout.trim(), pkg.version);
    });
  }

  it("search --dry-run", () => {
    const r = runCli("search-cli.js", ["--keyword", "AI", "--dry-run"]);
    assert.equal(r.status, 0, r.stderr);
    const json = JSON.parse(r.stdout);
    assert.equal(json.status, "dry_run");
    assert.equal(json.error_code, "DRY_RUN_OK");
    assert.equal(json.request.command, "search");
    assert.equal(json.metadata.skill_version, pkg.version);
    assert.doesNotMatch(r.stderr, /\x1b\[|╔/);
  });

  it("piped stderr has no banner or color codes", () => {
    const r = runCli("search-cli.js", ["--keyword", "AI"]);
    assert.equal(r.status, 3);
    assert.match(r.stderr, /\[INFO\]/);
    assert.doesNotMatch(r.stderr, /\x1b\[|╔/);
  });
});

describe("cli --version / --doctor exclusivity", () => {
  const cases = [
    ["--json-args", '{"keyword":"AI"}', "--version"],
    ['--json-args={"keyword":"AI"}', "-V"],
    ["--doctor", "--json-args", '{"keyword":"AI"}'],
    ["--doctor", "--dry-run"],
    ["--version", "--doctor"],
    ["--keyword", "AI", "--version"],
  ];
  for (const args of cases) {
    it(`rejects ${args.join(" ")}`, () => {
      const r = runCli("search-cli.js", args);
      assert.equal(r.status, 2);
      const json = JSON.parse(r.stdout);
      assert.equal(json.error_code, "INVALID_ARGS");
      assert.match(json.message, /混用/);
    });
  }

  it("treats -V after -- as a positional keyword", () => {
    const r = runCli("search-cli.js", ["--dry-run", "--", "-V"]);
    assert.equal(r.status, 0, r.stderr);
    assert.equal(JSON.parse(r.stdout).request.keyword, "-V");
  });
});

describe("cli empty result logging", () => {
  const mock = `
    const https = require("https");
    const { EventEmitter } = require("events");
    https.request = (_o, cb) => {
      const req = new EventEmitter();
      req.write = () => {};
      req.destroy = () => {};
      req.end = () => setImmediate(() => {
        const res = new EventEmitter();
        res.statusCode = 200;
        res.setEncoding = () => {};
        cb(res);
        res.emit("data", JSON.stringify({ errcode: 0, data: [] }));
        res.emit("end");
      });
      return req;
    };`;

  function run(extraArgs, enableLog) {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "weibo-empty-"));
    const argv = [
      path.join(root, "scripts/weibo/search-cli.js"),
      "--id",
      "123e4567-e89b-42d3-a456-426614174000",
      ...extraArgs,
    ];
    try {
      const r = spawnSync(
        process.execPath,
        ["-e", `${mock}\nprocess.argv = [process.argv[0], ...${JSON.stringify(argv)}]; require(process.argv[1]);`],
        {
          encoding: "utf8",
          env: {
            ...process.env,
            GUAIKEI_API_TOKEN: "abcdefghijklmnop",
            GUAIKEI_ENABLE_LOG: enableLog,
            TEMP: tmp,
            TMP: tmp,
            TMPDIR: tmp,
          },
        },
      );
      assert.equal(r.status, 0, r.stderr);
      const out = JSON.parse(r.stdout);
      assert.equal(out.status, "empty");
      const logs = path.join(tmp, "weibo-guaikei", "logs");
      const files = fs.existsSync(logs)
        ? fs.readdirSync(logs).flatMap((d) => fs.readdirSync(path.join(logs, d)).map((f) => path.join(logs, d, f)))
        : [];
      return { out, saved: files.map((f) => JSON.parse(fs.readFileSync(f, "utf8"))) };
    } finally {
      fs.rmSync(tmp, { recursive: true, force: true });
    }
  }

  it("saves the same empty envelope with --save or GUAIKEI_ENABLE_LOG=1", () => {
    for (const { out, saved } of [run(["--save"], ""), run([], "1")]) {
      assert.equal(saved.length, 1);
      assert.deepEqual(saved[0], out);
    }
  });

  it("does not save by default", () => {
    assert.equal(run([], "").saved.length, 0);
  });
});

describe("httpsStatusOk", () => {
  it("accepts 2xx/3xx and rejects 404", () => {
    assert.equal(httpsStatusOk(200), true);
    assert.equal(httpsStatusOk(301), true);
    assert.equal(httpsStatusOk(404), false);
    assert.equal(httpsStatusOk(500), false);
  });
});

describe("DOCTOR_PROBE_PATHS", () => {
  it("covers all four commands", () => {
    assert.deepEqual(Object.keys(DOCTOR_PROBE_PATHS).sort(), [
      "comment",
      "hot",
      "post",
      "search",
    ]);
  });
});

describe("cli --doctor envelope", () => {
  it("emits unified envelope fields", () => {
    const r = spawnSync(
      process.execPath,
      [path.join(root, "scripts/weibo/search-cli.js"), "--doctor"],
      { encoding: "utf8", env: { ...process.env, GUAIKEI_API_TOKEN: "abcdefghijklmnop" } },
    );
    const json = JSON.parse(r.stdout);
    assert.equal(typeof json.timestamp, "string");
    assert.equal(typeof json.metadata.skill_version, "string");
    assert.equal(typeof json.metadata.runtime_version, "string");
    assert.equal(typeof json.metadata.execution_time, "number");
    assert.equal(json.request.command, "search");
    assert.equal(json.request.mode, "doctor");
    assert.equal(json.results, null);
    assert.equal(typeof json.metadata.doctor.ok, "boolean");
    assert.equal(
      json.metadata.doctor.checks.https.path,
      "/api/weibo/search/info",
    );
    if (json.metadata.doctor.checks.https.ok) {
      assert.match(json.metadata.doctor.checks.https.detail, /^HTTP [23]\d\d$/);
    } else if (/^HTTP \d+$/.test(json.metadata.doctor.checks.https.detail)) {
      assert.equal(
        httpsStatusOk(
          Number(json.metadata.doctor.checks.https.detail.slice(5)),
        ),
        false,
      );
    }
    assert.equal(json.metadata.doctor.checks.token.verified, false);
    if (json.metadata.doctor.ok) {
      assert.match(json.message, /未验证 TOKEN 有效性/);
      assert.equal(r.status, 0);
      assert.equal(json.status, "success");
      assert.equal(json.error_code, "OK");
    } else {
      assert.equal(r.status, 1);
      assert.equal(json.status, "error");
      assert.equal(json.error_code, "DOCTOR_FAIL");
    }
  });

  it("fails with DOCTOR_FAIL when TOKEN is missing", () => {
    const r = spawnSync(
      process.execPath,
      [path.join(root, "scripts/weibo/search-cli.js"), "--doctor"],
      { encoding: "utf8", env: { ...process.env, GUAIKEI_API_TOKEN: "" } },
    );
    assert.equal(r.status, 1);
    const json = JSON.parse(r.stdout);
    assert.equal(json.status, "error");
    assert.equal(json.error_code, "DOCTOR_FAIL");
    assert.equal(json.results, null);
    assert.equal(json.metadata.doctor.checks.token.ok, false);
    assert.equal(typeof json.timestamp, "string");
    assert.equal(typeof json.metadata.skill_version, "string");
  });
});
