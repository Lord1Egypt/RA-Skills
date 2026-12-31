const { describe, it, before } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("child_process");
const path = require("path");
const pkg = require("../package.json");

const root = path.join(__dirname, "..");
const cli = path.join(root, "scripts", "pugongying", "content-square-cli.js");

function run(args, env = {}) {
  const result = spawnSync(process.execPath, [cli, ...args], {
    cwd: root,
    encoding: "utf8",
    env: { ...process.env, ...env },
    shell: false,
  });
  let json = null;
  const text = (result.stdout || "").trim();
  if (text) {
    try {
      json = JSON.parse(text);
    } catch (_) {
      json = null;
    }
  }
  return {
    code: result.status,
    stdout: result.stdout || "",
    stderr: result.stderr || "",
    json,
  };
}

describe("CLI smoke", () => {
  it("--version prints package version", () => {
    const r = run(["--version"]);
    assert.equal(r.code, 0);
    assert.equal(r.stdout.trim(), pkg.version);
  });

  it("dry-run succeeds for all 8 boards (SKILL examples)", () => {
    const cases = [
      ["--dry-run", "--type", "1", "--category", "内容类目#美食", "--limit", "10"],
      [
        "--dry-run",
        "--type",
        "2",
        "--industry",
        "美妆个护",
        "--placement",
        "1",
        "--note-type",
        "2",
        "--theme",
        "测评类",
        "--limit",
        "10",
      ],
      [
        "--dry-run",
        "--type",
        "3",
        "--industry",
        "彩妆/香水/美妆工具",
        "--marketing-target",
        "3",
        "--sort",
        "9",
        "--limit",
        "10",
      ],
      [
        "--dry-run",
        "--type",
        "4",
        "--industry",
        "母婴",
        "--author-type",
        "2",
        "--price-kind",
        "1",
        "--price-min",
        "10000",
        "--price-max",
        "50000",
        "--limit",
        "10",
      ],
      [
        "--dry-run",
        "--type",
        "5",
        "--industry",
        "家居家装",
        "--content-type",
        "1",
        "--time",
        "7",
        "--sort",
        "3",
        "--limit",
        "10",
      ],
      [
        "--dry-run",
        "--type",
        "6",
        "--industry",
        "美容护肤/美体/精油",
        "--sort",
        "11",
        "--limit",
        "10",
      ],
      [
        "--dry-run",
        "--type",
        "7",
        "--industry",
        "食品饮料",
        "--placement",
        "3",
        "--note-type",
        "2",
        "--limit",
        "10",
      ],
      [
        "--dry-run",
        "--type",
        "8",
        "--industry",
        "3C数码",
        "--sub-biz-type",
        "1",
        "--limit",
        "10",
      ],
    ];
    for (const args of cases) {
      const r = run(args);
      assert.equal(r.code, 0, r.stderr || r.stdout);
      assert.equal(r.json.error_code, "DRY_RUN_OK");
      assert.equal(r.json.status, "dry_run");
      assert.equal(r.json.metadata.skill_version, pkg.version);
      assert.equal(r.stderr, "");
    }
  });

  it("json-args dry_run works without mixing flags", () => {
    const r = run([
      "--json-args",
      JSON.stringify({
        type: 2,
        industry: "美妆个护",
        limit: 10,
        dry_run: true,
      }),
    ]);
    assert.equal(r.code, 0, r.stderr || r.stdout);
    assert.equal(r.json.error_code, "DRY_RUN_OK");
    assert.equal(r.json.request.type, 2);
  });

  it("rejects invalid combinations with INVALID_ARGS exit 2", () => {
    const bads = [
      ["--dry-run", "--type", "2", "--industry", "母婴#母婴出行", "--limit", "10"],
      ["--dry-run", "--type", "1", "--industry", "美妆个护", "--limit", "10"],
      [
        "--dry-run",
        "--type",
        "4",
        "--content-type",
        "1",
        "--industry",
        "母婴",
        "--limit",
        "10",
      ],
      ["--dry-run", "--type", "2", "--sort", "9", "--industry", "美妆个护", "--limit", "10"],
      ["--dry-run", "--type", "3", "--industry", "彩妆#套装", "--limit", "10"],
    ];
    for (const args of bads) {
      const r = run(args);
      assert.equal(r.code, 2, args.join(" ") + " => " + (r.stdout || r.stderr));
      assert.equal(r.json.error_code, "INVALID_ARGS");
    }
  });

  it("missing TOKEN yields AUTH_REQUIRED exit 3", () => {
    const r = run(
      ["--type", "2", "--industry", "美妆个护", "--limit", "1"],
      { GUAIKEI_API_TOKEN: "" },
    );
    assert.equal(r.code, 3);
    assert.equal(r.json.error_code, "AUTH_REQUIRED");
    assert.match(r.stderr, /\[INFO\]/);
    assert.doesNotMatch(r.stderr, /╔|\x1b\[/);
  });
});
