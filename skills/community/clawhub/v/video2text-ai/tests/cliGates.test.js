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
} = require("../scripts/utils/cliGates");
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

  it("--dry-run without source exits 1", () => {
    const r = spawnSync(process.execPath, [cli, "--dry-run"], {
      encoding: "utf8",
    });
    assert.equal(r.status, 1);
  });
});
