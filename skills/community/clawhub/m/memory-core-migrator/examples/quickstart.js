import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

// This demo only reads the bundled synthetic export. It never uses --apply.
const cli = fileURLToPath(new URL("../bin/openclaw-memory-migrator.js", import.meta.url));
const fixture = fileURLToPath(new URL("./lancedb-pro.json", import.meta.url));
const scratch = mkdtempSync(join(tmpdir(), "openclaw-migrator-example-"));

function run(command, ...options) {
  const stdout = execFileSync(process.execPath, [cli, command, "--input", fixture, ...options], {
    cwd: scratch,
    encoding: "utf8",
  });
  return JSON.parse(stdout);
}

try {
  const canonical = join(scratch, "memory-records.jsonl");
  const staged = join(scratch, "staged-memory");
  const dryRun = ["--dry-run", "--adapter", "lancedb-pro", "--expected-total", "2"];

  const preflight = run("preflight", "--output", canonical);
  assert.equal(preflight.ok, true);
  const normalize = run("normalize", ...dryRun, "--output", canonical);
  assert.equal(normalize.dry_run, true);
  assert.equal(normalize.records, 2);
  const audit = run("audit", ...dryRun, "--require-complete-approximate");
  assert.equal(audit.total, 2);
  assert.equal(audit.completeness.approximate_audit_complete, true);
  assert.deepEqual(audit.exact_text_duplicates, []);
  const render = run("render", ...dryRun, "--output", staged);
  assert.equal(render.dry_run, true);
  assert.equal(render.records, 2);
  assert.deepEqual(render.files, ["2026-01-02.md", "durable.md"]);
  assert.deepEqual(readdirSync(scratch), [], "Dry-run created unexpected files");

  console.log(JSON.stringify({
    preflight: "ok",
    normalized_records: normalize.records,
    audited_records: audit.total,
    rendered_files: render.files,
    writes: "none",
  }, null, 2));
} finally {
  rmSync(scratch, { recursive: true, force: true });
}
