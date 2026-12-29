const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const {
  buildEnvelope,
  publicErrorCode,
  ERROR_CODES,
  HTTP_CODE_PATTERN,
} = require("../scripts/utils/output");
const {
  passesNodeEngine,
  skillVersion,
  httpsStatusOk,
  DOCTOR_PROBE_PATHS,
} = require("../scripts/utils/cliGates");
const pkg = require("../package.json");

const root = path.join(__dirname, "..");
const SAMPLE_ID = "123e4567-e89b-42d3-a456-426614174000";

describe("buildEnvelope", () => {
  it("includes skill_version metadata", () => {
    const env = buildEnvelope({
      status: "dry_run",
      errorCode: "DRY_RUN_OK",
      message: "ok",
      request: { command: "search" },
      startTime: Date.now(),
    });
    assert.equal(env.status, "dry_run");
    assert.equal(env.error_code, "DRY_RUN_OK");
    assert.equal(env.metadata.skill_version, pkg.version);
  });
});

describe("publicErrorCode", () => {
  it("keeps stable codes and remaps bare numeric codes", () => {
    assert.equal(publicErrorCode("TIMEOUT"), "TIMEOUT");
    assert.equal(publicErrorCode("API_ERROR"), "API_ERROR");
    assert.equal(publicErrorCode("1"), "API_ERROR");
    assert.equal(publicErrorCode(1), "API_ERROR");
    assert.equal(publicErrorCode(""), "UNKNOWN");
    assert.equal(publicErrorCode(undefined), "UNKNOWN");
    assert.equal(publicErrorCode("HTTP_418"), "HTTP_418");
    assert.equal(publicErrorCode("HTTP_5xx"), "HTTP_5xx");
    assert.equal(publicErrorCode("ENOENT"), "UNKNOWN");
    assert.equal(publicErrorCode("PATH_INVALID"), "UNKNOWN");
  });

  it("matches the envelope schema", () => {
    const schema = require("../assets/output_envelope.schema.json");
    const [stable, http] = schema.properties.error_code.anyOf;
    assert.deepEqual(stable.enum, ERROR_CODES);
    assert.equal(http.pattern, HTTP_CODE_PATTERN);
    assert.equal(schema.properties.request.additionalProperties, false);
  });

  it("covers every command's request keys in the envelope schema", () => {
    const schema = require("../assets/output_envelope.schema.json");
    const allowed = schema.properties.request.properties;
    const video = "https://www.douyin.com/video/7123456789012345678";
    const runs = {
      search: ["--keyword", "AI"],
      "user-search": ["--keyword", "AI"],
      post: ["--url", "https://www.douyin.com/user/MS4wLjABAAAAexample"],
      comment: ["--url", video],
      detail: ["--url", video],
      hot: [],
    };
    for (const [name, args] of Object.entries(runs)) {
      const r = spawnSync(
        process.execPath,
        [path.join(root, `scripts/douyin/${name}-cli.js`), ...args, "--dry-run"],
        { encoding: "utf8" },
      );
      assert.equal(r.status, 0, `${name}: ${r.stdout}`);
      for (const key of Object.keys(JSON.parse(r.stdout).request)) {
        assert.ok(allowed[key], `${name}: ${key}`);
      }
    }
  });
});

describe("passesNodeEngine", () => {
  it("accepts current major", () => {
    assert.equal(passesNodeEngine("16.14.0", 16, 14), true);
    assert.equal(passesNodeEngine("16.13.0", 16, 14), false);
    assert.equal(passesNodeEngine("18.0.0", 16, 14), true);
  });
});

describe("skillVersion", () => {
  it("matches package.json", () => {
    assert.equal(skillVersion(), pkg.version);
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
  it("covers all six commands", () => {
    assert.deepEqual(Object.keys(DOCTOR_PROBE_PATHS).sort(), [
      "comment",
      "detail",
      "hot",
      "post",
      "search",
      "user_search",
    ]);
  });
});

describe("cli --doctor envelope", () => {
  it("emits unified envelope fields", () => {
    const r = spawnSync(
      process.execPath,
      [path.join(root, "scripts/douyin/search-cli.js"), "--doctor"],
      { encoding: "utf8" },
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
      "/api/douyin/general-search/info",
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
    if (json.metadata.doctor.ok) {
      assert.equal(r.status, 0);
      assert.equal(json.status, "success");
      assert.equal(json.error_code, "OK");
      assert.match(json.message, /未验证 TOKEN 有效性/);
      assert.equal(json.metadata.doctor.checks.token.verified, false);
    } else {
      assert.equal(r.status, 1);
      assert.equal(json.status, "error");
      assert.equal(json.error_code, "DOCTOR_FAIL");
    }
  });

  it("fails with DOCTOR_FAIL when TOKEN is missing", () => {
    const r = spawnSync(
      process.execPath,
      [path.join(root, "scripts/douyin/search-cli.js"), "--doctor"],
      { encoding: "utf8", env: { ...process.env, GUAIKEI_API_TOKEN: "" } },
    );
    assert.equal(r.status, 1);
    const json = JSON.parse(r.stdout);
    assert.equal(json.status, "error");
    assert.equal(json.error_code, "DOCTOR_FAIL");
    assert.equal(json.results, null);
    assert.equal(json.metadata.doctor.checks.token.ok, false);
    assert.equal(json.metadata.doctor.checks.token.verified, false);
  });
});

describe("cli --version / --doctor exclusivity", () => {
  const cli = path.join(root, "scripts/douyin/search-cli.js");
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
      const r = spawnSync(process.execPath, [cli, ...args], { encoding: "utf8" });
      assert.equal(r.status, 2);
      const json = JSON.parse(r.stdout);
      assert.equal(json.error_code, "INVALID_ARGS");
      assert.match(json.message, /混用/);
    });
  }

  it("treats --version after -- as a positional keyword", () => {
    const r = spawnSync(process.execPath, [cli, "--dry-run", "--", "--version"], {
      encoding: "utf8",
    });
    assert.equal(r.status, 0);
    assert.equal(JSON.parse(r.stdout).request.keyword, "--version");
  });
});

describe("cli dry-run / version", () => {
  it("search --version prints package version", () => {
    const r = spawnSync(
      process.execPath,
      [path.join(root, "scripts/douyin/search-cli.js"), "--version"],
      { encoding: "utf8" },
    );
    assert.equal(r.status, 0);
    assert.equal(r.stdout.trim(), pkg.version);
  });

  it("search --dry-run returns DRY_RUN_OK without network task", () => {
    const r = spawnSync(
      process.execPath,
      [
        path.join(root, "scripts/douyin/search-cli.js"),
        "--keyword",
        "AI",
        "--sort",
        "1",
        "--dry-run",
      ],
      { encoding: "utf8", env: { ...process.env, GUAIKEI_API_TOKEN: "" } },
    );
    assert.equal(r.status, 0);
    const json = JSON.parse(r.stdout);
    assert.equal(json.status, "dry_run");
    assert.equal(json.error_code, "DRY_RUN_OK");
    assert.equal(json.request.command, "search");
    assert.equal(json.request.keyword, "AI");
    assert.equal(json.request.sort, 1);
    assert.doesNotMatch(r.stderr, /\x1b\[|╔/);
  });

  it("hot --dry-run works", () => {
    const r = spawnSync(
      process.execPath,
      [path.join(root, "scripts/douyin/hot-cli.js"), "--dry-run"],
      { encoding: "utf8" },
    );
    assert.equal(r.status, 0);
    const json = JSON.parse(r.stdout);
    assert.equal(json.status, "dry_run");
    assert.equal(json.request.command, "hot");
    assert.equal(json.request.category, "default");
  });

  it("hot rejects illegal category", () => {
    const r = spawnSync(
      process.execPath,
      [path.join(root, "scripts/douyin/hot-cli.js"), "--category", "nope", "--dry-run"],
      { encoding: "utf8" },
    );
    assert.notEqual(r.status, 0);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "INVALID_ARGS");
  });

  it("invalid url fails before dry-run success", () => {
    const r = spawnSync(
      process.execPath,
      [
        path.join(root, "scripts/douyin/detail-cli.js"),
        "--url",
        "hello",
        "--dry-run",
      ],
      { encoding: "utf8" },
    );
    assert.notEqual(r.status, 0);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "INVALID_URL");
  });
});

describe("examples and help limits", () => {
  it("search examples match the runtime request shape", () => {
    const fs = require("node:fs");
    const dir = path.join(root, "examples");
    for (const file of fs.readdirSync(dir).filter((f) => f.endsWith(".json"))) {
      const env = JSON.parse(fs.readFileSync(path.join(dir, file), "utf8"));
      assert.equal(env.request.command, "search", file);
      for (const key of ["keyword_raw", "keyword", "sort", "time", "duration", "content", "limit"]) {
        assert.notEqual(env.request[key], undefined, `${file}: ${key}`);
      }
      assert.equal(env.metadata.total, undefined, file);
    }
  });

  it("help examples stay within monthly limits", () => {
    const caps = { search: 30, "user-search": 20, post: 30, comment: 50 };
    for (const [name, cap] of Object.entries(caps)) {
      const r = spawnSync(
        process.execPath,
        [path.join(root, `scripts/douyin/${name}-cli.js`), "--help"],
        { encoding: "utf8" },
      );
      for (const m of r.stderr.matchAll(/(?:--limit|-l) (\d+)|limit\\?":(\d+)/g)) {
        assert.ok(Number(m[1] || m[2]) <= cap, `${name}: ${m[0]}`);
      }
    }
  });
});

describe("empty result logging", () => {
  const fs = require("node:fs");
  const os = require("node:os");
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
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "douyin-empty-"));
    try {
      const r = spawnSync(
        process.execPath,
        ["-e", `${mock}\nprocess.argv = [process.argv[0], ...${JSON.stringify([path.join(root, "scripts/douyin/search-cli.js"), "--id", SAMPLE_ID, ...extraArgs])}]; require(process.argv[1]);`],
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
      assert.deepEqual(out.request, { command: "search", id: SAMPLE_ID });
      const logs = path.join(tmp, "douyin-guaikei", "logs");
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

describe("cli --id resume dry-run", () => {
  it("search --id alone dry-run only validates uuid", () => {
    const r = spawnSync(
      process.execPath,
      [
        path.join(root, "scripts/douyin/search-cli.js"),
        "--id",
        SAMPLE_ID,
        "--dry-run",
      ],
      { encoding: "utf8", env: { ...process.env, GUAIKEI_API_TOKEN: "" } },
    );
    assert.equal(r.status, 0);
    const json = JSON.parse(r.stdout);
    assert.equal(json.status, "dry_run");
    assert.equal(json.request.command, "search");
    assert.equal(json.request.id, SAMPLE_ID);
    assert.equal(json.request.keyword, undefined);
  });

  it("rejects --id mixed with keyword", () => {
    const r = spawnSync(
      process.execPath,
      [
        path.join(root, "scripts/douyin/search-cli.js"),
        "--id",
        SAMPLE_ID,
        "--keyword",
        "AI",
        "--dry-run",
      ],
      { encoding: "utf8" },
    );
    assert.notEqual(r.status, 0);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "INVALID_ARGS");
  });

  it("rejects illegal --id", () => {
    const r = spawnSync(
      process.execPath,
      [
        path.join(root, "scripts/douyin/search-cli.js"),
        "--id",
        "not-a-uuid",
        "--dry-run",
      ],
      { encoding: "utf8" },
    );
    assert.notEqual(r.status, 0);
    const json = JSON.parse(r.stdout);
    assert.equal(json.error_code, "INVALID_ARGS");
  });

  it("hot --id dry-run skips category", () => {
    const r = spawnSync(
      process.execPath,
      [
        path.join(root, "scripts/douyin/hot-cli.js"),
        "--id",
        SAMPLE_ID,
        "--dry-run",
      ],
      { encoding: "utf8" },
    );
    assert.equal(r.status, 0);
    const json = JSON.parse(r.stdout);
    assert.equal(json.request.id, SAMPLE_ID);
    assert.equal(json.request.category, undefined);
  });
});
