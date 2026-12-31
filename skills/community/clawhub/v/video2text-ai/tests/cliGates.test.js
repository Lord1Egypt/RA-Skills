const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {
  passesNodeEngine,
  skillVersion,
  buildGateEnvelope,
  earlyFlagConflict,
} = require("../scripts/utils/cliGates");
const { META_FLAGS, EARLY_FLAGS, flagName } = require("../scripts/utils/args");
const pkg = require("../package.json");

const root = path.join(__dirname, "..");
const cli = path.join(root, "scripts", "video2text", "index.js");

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

describe("buildGateEnvelope", () => {
  it("includes skill_version metadata", () => {
    const env = buildGateEnvelope({
      status: "dry_run",
      errorCode: "DRY_RUN_OK",
      message: "ok",
      request: { command: "video2text" },
      startTime: Date.now(),
    });
    assert.equal(env.status, "dry_run");
    assert.equal(env.error_code, "DRY_RUN_OK");
    assert.equal(env.metadata.skill_version, pkg.version);
  });
});

describe("meta flags", () => {
  it("derives early flags from META_FLAGS", () => {
    assert.deepEqual(EARLY_FLAGS, [...META_FLAGS.version, ...META_FLAGS.doctor]);
    assert.equal(flagName("--prompt=--version"), "--prompt");
  });

  it("lists each meta flag and --dry-run once in help", () => {
    const r = spawnSync(process.execPath, [cli, "--help"], { encoding: "utf8" });
    assert.equal(r.status, 0);
    const options = r.stdout.split("示例:")[0];
    const flags = [...Object.values(META_FLAGS).map((n) => n[0]), "--dry-run"];
    for (const flag of flags) {
      const count = options.split("\n").filter((l) => l.trim().startsWith(flag));
      assert.equal(count.length, 1, flag);
    }
  });
});

describe("cli version / dry-run", () => {
  it("--version prints package version", () => {
    const r = spawnSync(process.execPath, [cli, "--version"], {
      encoding: "utf8",
    });
    assert.equal(r.status, 0);
    assert.equal(r.stdout.trim(), pkg.version);
  });

  it("--dry-run with url returns DRY_RUN_OK without token", () => {
    const r = spawnSync(
      process.execPath,
      [
        cli,
        "--file",
        "https://example.com/demo.mp4",
        "--prompt",
        "总结要点",
        "--dry-run",
      ],
      { encoding: "utf8", env: { ...process.env, GUAIKEI_API_TOKEN: "" } },
    );
    assert.equal(r.status, 0);
    const json = JSON.parse(r.stdout);
    assert.equal(json.status, "dry_run");
    assert.equal(json.error_code, "DRY_RUN_OK");
    assert.equal(json.request.command, "video2text");
    assert.equal(json.request.source, "url");
    assert.equal(json.request.prompt, "总结要点");
  });

  it("--dry-run with local mp4 validates file", () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "v2t-"));
    const mp4 = path.join(dir, "clip.mp4");
    fs.writeFileSync(mp4, Buffer.from([0, 1, 2, 3]));
    try {
      const r = spawnSync(
        process.execPath,
        [cli, "--file", mp4, "--dry-run"],
        { encoding: "utf8", env: { ...process.env, GUAIKEI_API_TOKEN: "" } },
      );
      assert.equal(r.status, 0);
      const json = JSON.parse(r.stdout);
      assert.equal(json.status, "dry_run");
      assert.equal(json.request.source, "local");
    } finally {
      fs.rmSync(dir, { recursive: true, force: true });
    }
  });

  it("rejects --version / --doctor mixed with other args", () => {
    assert.equal(earlyFlagConflict(["--version"]), "");
    assert.equal(earlyFlagConflict(["--doctor"]), "");
    assert.equal(earlyFlagConflict(["--prompt=--version"]), "");

    const cases = [
      ["--json-args", "{}", "--version"],
      ["--file", "https://example.com/a.mp4", "--dry-run", "--version"],
      ["--doctor", "--dry-run"],
      ["--version", "--doctor"],
      ["-V", "--file", "a.mp4"],
    ];
    for (const args of cases) {
      const r = spawnSync(process.execPath, [cli, ...args], {
        encoding: "utf8",
      });
      assert.equal(r.status, 1, args.join(" "));
      assert.match(r.stderr, /只能单独使用/);
      assert.notEqual(r.stdout.trim(), pkg.version);
    }
  });

  it("keeps stderr empty for successful gate commands", () => {
    for (const args of [
      ["--version"],
      ["--file", "https://example.com/a.mp4", "--dry-run"],
    ]) {
      const r = spawnSync(process.execPath, [cli, ...args], {
        encoding: "utf8",
      });
      assert.equal(r.status, 0);
      assert.equal(r.stderr, "");
    }

    const r = spawnSync(
      process.execPath,
      [cli, "--id", "abc", "--file", "https://example.com/a.mp4", "--dry-run"],
      { encoding: "utf8" },
    );
    assert.equal(r.status, 0);
    assert.equal(r.stderr, "");
    const json = JSON.parse(r.stdout);
    assert.equal(json.request.id, "abc");
    assert.match(json.metadata.warnings[0], /已忽略 --file/);
  });

  it("omits banner and ANSI codes when stderr is not a TTY", () => {
    const r = spawnSync(process.execPath, [cli, "--id", "abc"], {
      encoding: "utf8",
      env: { ...process.env, GUAIKEI_API_TOKEN: "" },
    });
    assert.equal(r.status, 3);
    assert.match(r.stderr, /GUAIKEI_API_TOKEN/);
    assert.doesNotMatch(r.stderr, /\x1b\[|╔/);
  });

  it("--dry-run without source exits 1", () => {
    const r = spawnSync(process.execPath, [cli, "--dry-run"], {
      encoding: "utf8",
    });
    assert.equal(r.status, 1);
  });
});
