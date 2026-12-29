#!/usr/bin/env node
const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const root = path.join(__dirname, "..");

function listRelFiles(relDir, predicate) {
  const absDir = path.join(root, relDir);
  const out = [];
  function walk(dir) {
    for (const name of fs.readdirSync(dir)) {
      const full = path.join(dir, name);
      const st = fs.statSync(full);
      if (st.isDirectory()) {
        walk(full);
      } else if (predicate(name, full)) {
        out.push(path.relative(root, full).split(path.sep).join("/"));
      }
    }
  }
  walk(absDir);
  return out.sort();
}

const scriptJsFiles = listRelFiles("scripts", (name) => name.endsWith(".js"));
const requiredFiles = [
  "SKILL.md",
  "SECURITY.md",
  "readme.md",
  "package.json",
  ...scriptJsFiles,
  ...listRelFiles("assets", (name) => name.endsWith(".json")),
  ...listRelFiles("references", (name) => name.endsWith(".md")),
  "examples/sample-output.json",
  "examples/error-auth-required.json",
  "examples/error-plan-limit.json",
  "examples/empty-no-match.json",
  "examples/dry-run.json",
  "examples/timeout-resume.json",
];

const syntaxCheckFiles = scriptJsFiles;

function run(label, args) {
  const result = spawnSync(process.execPath, args, {
    cwd: root,
    encoding: "utf8",
    shell: false,
  });
  if (result.status !== 0) {
    process.stderr.write(`${label} failed\n`);
    if (result.stdout) process.stderr.write(result.stdout);
    if (result.stderr) process.stderr.write(result.stderr);
    process.exit(result.status || 1);
  }
  if (result.stdout) process.stdout.write(result.stdout);
}

for (const rel of requiredFiles) {
  const file = path.join(root, rel);
  if (!fs.existsSync(file)) {
    process.stderr.write(`missing ${rel}\n`);
    process.exit(1);
  }
}

run("check-version", [path.join(root, "scripts", "check-version.js")]);

for (const rel of syntaxCheckFiles) {
  run(`node --check ${rel}`, ["--check", path.join(root, rel)]);
}

const testsDir = path.join(root, "tests");
const testFiles = fs
  .readdirSync(testsDir)
  .filter((name) => name.endsWith(".test.js"))
  .map((name) => path.join(testsDir, name))
  .sort();
if (testFiles.length === 0) {
  process.stderr.write("no tests found\n");
  process.exit(1);
}
run("tests", ["--test", ...testFiles]);
process.stdout.write("validate ok\n");
