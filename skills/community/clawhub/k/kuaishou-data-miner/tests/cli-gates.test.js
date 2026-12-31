const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const { buildEnvelope } = require("../scripts/utils/output");
const {
  passesNodeEngine,
  skillVersion,
  httpsStatusOk,
  DOCTOR_PROBE_PATHS,
} = require("../scripts/utils/cliGates");
const pkg = require("../package.json");

const root = path.join(__dirname, "..");
const videoId = "3xabc";
const videoUrl = `https://www.kuaishou.com/short-video/${videoId}`;
const profileUrl = "https://www.kuaishou.com/profile/3xuser";
const userId = "123456";

function runCli(script, args, env = {}) {
  return spawnSync(process.execPath, [path.join(root, "scripts/kuaishou", script), ...args], {
    encoding: "utf8",
    env: { ...process.env, GUAIKEI_API_TOKEN: "", ...env },
  });
}

function parseStdout(r) {
  const text = String(r.stdout || "").trim();
  assert.ok(text, `expected JSON stdout, stderr=${r.stderr}`);
  return JSON.parse(text);
}

describe("buildEnvelope / skillVersion", () => {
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

  it("skillVersion matches package.json", () => {
    assert.equal(skillVersion(), pkg.version);
  });

  it("passesNodeEngine accepts engine floor", () => {
    assert.equal(passesNodeEngine("16.14.0", 16, 14), true);
    assert.equal(passesNodeEngine("16.13.0", 16, 14), false);
    assert.equal(passesNodeEngine("18.0.0", 16, 14), true);
  });

  it("httpsStatusOk accepts 2xx/3xx and rejects 404", () => {
    assert.equal(httpsStatusOk(200), true);
    assert.equal(httpsStatusOk(301), true);
    assert.equal(httpsStatusOk(404), false);
    assert.equal(httpsStatusOk(500), false);
  });

  it("doctor probe paths cover four commands", () => {
    assert.deepEqual(Object.keys(DOCTOR_PROBE_PATHS).sort(), [
      "comment",
      "hot",
      "post",
      "search",
    ]);
  });
});

describe("cli --version", () => {
  for (const script of ["search-cli.js", "post-cli.js", "comment-cli.js", "hot-cli.js"]) {
    it(`${script} --version`, () => {
      const r = runCli(script, ["--version"]);
      assert.equal(r.status, 0, r.stderr);
      assert.equal(r.stdout.trim(), pkg.version);
    });
  }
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
      const json = parseStdout(r);
      assert.equal(json.error_code, "INVALID_ARGS");
      assert.match(json.message, /混用/);
    });
  }

  it("treats --version after -- as a positional keyword", () => {
    const r = runCli("search-cli.js", ["--dry-run", "--", "--version"]);
    assert.equal(r.status, 0, r.stderr);
    assert.equal(parseStdout(r).request.keyword, "--version");
  });
});

describe("cli dry-run success (runCommand rewrite)", () => {
  it("writes plain stderr without banner or color when piped", () => {
    for (const args of [["--keyword", "AI", "--dry-run"], ["--keyword", "AI"]]) {
      const r = runCli("search-cli.js", args);
      assert.match(r.stderr, /\[INFO\]/);
      assert.doesNotMatch(r.stderr, /\x1b\[|╔/);
      parseStdout(r);
    }
  });

  it("search keeps normalized fields in request", () => {
    const r = runCli("search-cli.js", [
      "--keyword",
      "  AI  ",
      "--sort",
      "2",
      "--time",
      "7",
      "--duration",
      "1",
      "--limit",
      "5",
      "--dry-run",
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.status, "dry_run");
    assert.equal(json.error_code, "DRY_RUN_OK");
    assert.equal(json.request.command, "search");
    assert.equal(json.request.keyword_raw, "  AI  ");
    assert.equal(json.request.keyword, "AI");
    assert.equal(json.request.sort, 2);
    assert.equal(json.request.time, 7);
    assert.equal(json.request.duration, 1);
    assert.equal(json.request.limit, 5);
    assert.equal(json.metadata.skill_version, pkg.version);
  });

  it("search --json-args dry-run", () => {
    const r = runCli("search-cli.js", [
      "--json-args",
      JSON.stringify({ keyword: "AI 教程", sort: 1, limit: 8, dry_run: true }),
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.status, "dry_run");
    assert.equal(json.request.keyword, "AI 教程");
    assert.equal(json.request.sort, 1);
    assert.equal(json.request.limit, 8);
    assert.equal(json.request.time, 0);
    assert.equal(json.request.duration, 0);
  });

  it("post dry-run accepts profile url, default sort 1", () => {
    const r = runCli("post-cli.js", [
      "--url",
      profileUrl,
      "--limit",
      "10",
      "--dry-run",
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.request.command, "post");
    assert.equal(json.request.url, profileUrl);
    assert.equal(json.request.url_raw, profileUrl);
    assert.equal(json.request.sort, 1);
    assert.equal(json.request.limit, 10);
  });

  it("post dry-run accepts numeric user_id and sort 0", () => {
    const r = runCli("post-cli.js", [
      "--url",
      userId,
      "--sort",
      "0",
      "--limit",
      "0",
      "--dry-run",
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.request.url, userId);
    assert.equal(json.request.sort, 0);
    assert.equal(json.request.limit, 0);
  });

  it("comment dry-run normalizes video url", () => {
    const r = runCli("comment-cli.js", [
      "--url",
      videoUrl,
      "--limit",
      "5",
      "--dry-run",
    ]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.request.command, "comment");
    assert.equal(json.request.url, videoUrl);
    assert.equal(json.request.url_raw, videoUrl);
    assert.equal(json.request.limit, 5);
  });

  it("comment dry-run accepts 3x video id", () => {
    const r = runCli("comment-cli.js", ["--url", videoId, "--dry-run"]);
    assert.equal(r.status, 0, r.stderr);
    const json = parseStdout(r);
    assert.equal(json.request.url, videoId);
    assert.equal(json.request.limit, 10);
  });
});

describe("cli validate-before-task (fail-fast)", () => {
  it("empty argv → INVALID_ARGS exit 2", () => {
    const r = runCli("search-cli.js", []);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
    assert.match(json.message, /缺少命令参数/);
  });

  it("illegal search enum → INVALID_ARGS", () => {
    const r = runCli("search-cli.js", [
      "--keyword",
      "AI",
      "--sort",
      "9",
      "--dry-run",
    ]);
    assert.notEqual(r.status, 0);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
    assert.equal(json.request.command, "search");
  });

  it("illegal search time → INVALID_ARGS", () => {
    const r = runCli("search-cli.js", [
      "--keyword",
      "AI",
      "--time",
      "2",
      "--dry-run",
    ]);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
  });

  it("invalid keyword → INVALID_KEYWORD (no dry_run success)", () => {
    const r = runCli("search-cli.js", ["--keyword", "bad<", "--dry-run"]);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_KEYWORD");
    assert.equal(json.request.keyword_raw, "bad<");
    assert.match(r.stderr, /关键词不合法/);
  });

  it("comment invalid url → INVALID_URL", () => {
    const r = runCli("comment-cli.js", ["--url", "not-a-video", "--dry-run"]);
    assert.notEqual(r.status, 0);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_URL");
    assert.equal(json.request.command, "comment");
  });

  it("comment rejects numeric user_id → INVALID_URL", () => {
    const r = runCli("comment-cli.js", ["--url", userId, "--dry-run"]);
    assert.notEqual(r.status, 0);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_URL");
  });

  it("post video url rejected as profile → INVALID_URL", () => {
    const r = runCli("post-cli.js", ["--url", videoUrl, "--dry-run"]);
    assert.notEqual(r.status, 0);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_URL");
    assert.equal(json.request.command, "post");
  });

  it("post illegal limit → INVALID_ARGS", () => {
    const r = runCli("post-cli.js", [
      "--url",
      profileUrl,
      "--limit",
      "-1",
      "--dry-run",
    ]);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
  });

  it("comment illegal limit → INVALID_ARGS", () => {
    const r = runCli("comment-cli.js", [
      "--url",
      videoUrl,
      "--limit",
      "0",
      "--dry-run",
    ]);
    assert.equal(r.status, 2);
    const json = parseStdout(r);
    assert.equal(json.error_code, "INVALID_ARGS");
  });

  it("doctor emits unified envelope", () => {
    const r = runCli("search-cli.js", ["--doctor"], {
      GUAIKEI_API_TOKEN: "abcdefghijklmnop",
    });
    const json = parseStdout(r);
    assert.equal(typeof json.timestamp, "string");
    assert.equal(typeof json.metadata.skill_version, "string");
    assert.equal(typeof json.metadata.runtime_version, "string");
    assert.equal(typeof json.metadata.execution_time, "number");
    assert.equal(json.request.command, "search");
    assert.equal(json.request.mode, "doctor");
    assert.equal(json.results, null);
    assert.equal(typeof json.metadata.doctor.ok, "boolean");
    assert.equal(json.metadata.doctor.checks.token.verified, false);
    assert.equal(
      json.metadata.doctor.checks.https.path,
      "/api/kuaishou/search/info",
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
    } else {
      assert.equal(r.status, 1);
      assert.equal(json.status, "error");
      assert.equal(json.error_code, "DOCTOR_FAIL");
    }
  });

  it("doctor fails with DOCTOR_FAIL when TOKEN is missing", () => {
    const r = runCli("search-cli.js", ["--doctor"], {
      GUAIKEI_API_TOKEN: "",
    });
    assert.equal(r.status, 1);
    const json = parseStdout(r);
    assert.equal(json.status, "error");
    assert.equal(json.error_code, "DOCTOR_FAIL");
    assert.equal(json.results, null);
    assert.equal(json.metadata.doctor.checks.token.ok, false);
  });

  it("missing token without dry-run → AUTH_REQUIRED exit 3", () => {
    const r = runCli("comment-cli.js", ["--url", videoUrl], {
      GUAIKEI_API_TOKEN: "",
    });
    assert.equal(r.status, 3);
    const json = parseStdout(r);
    assert.equal(json.error_code, "AUTH_REQUIRED");
    assert.equal(json.request.command, "comment");
    assert.equal(json.request.url, videoUrl);
    assert.match(json.message, /GUAIKEI_API_TOKEN/);
    assert.equal(json.message.includes("guaikei.com"), false);
  });
});

describe("empty result logging", () => {
  const fs = require("node:fs");
  const os = require("node:os");
  const sampleId = "123e4567-e89b-42d3-a456-426614174000";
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

  function runEmpty(extraArgs, enableLog) {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "kuaishou-empty-"));
    const argv = [path.join(root, "scripts/kuaishou/search-cli.js"), "--id", sampleId, ...extraArgs];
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
      const out = parseStdout(r);
      assert.equal(out.status, "empty");
      const logs = path.join(tmp, "kuaishou-guaikei", "logs");
      const files = fs.existsSync(logs)
        ? fs.readdirSync(logs).flatMap((d) => fs.readdirSync(path.join(logs, d)).map((f) => path.join(logs, d, f)))
        : [];
      return { out, saved: files.map((f) => JSON.parse(fs.readFileSync(f, "utf8"))) };
    } finally {
      fs.rmSync(tmp, { recursive: true, force: true });
    }
  }

  it("saves the same empty envelope with --save or GUAIKEI_ENABLE_LOG=1", () => {
    for (const { out, saved } of [runEmpty(["--save"], ""), runEmpty([], "1")]) {
      assert.equal(saved.length, 1);
      assert.deepEqual(saved[0], out);
    }
  });

  it("does not save by default", () => {
    assert.equal(runEmpty([], "").saved.length, 0);
  });
});
