#!/usr/bin/env node
const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const root = path.join(__dirname, "..");
const scriptsDir = path.join(root, "scripts");

const runtimeScripts = [
  "config.js",
  "url.js",
  "pay.js",
  "run.js",
  "search-cli.js",
  "user-search-cli.js",
  "post-cli.js",
  "detail-cli.js",
  "comment-cli.js",
  "hot-cli.js",
  "check-version.js",
  "validate.js",
];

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

run("check-version", [path.join(scriptsDir, "check-version.js")]);

for (const name of runtimeScripts) {
  const file = path.join(scriptsDir, name);
  if (!fs.existsSync(file)) {
    process.stderr.write(`missing ${name}\n`);
    process.exit(1);
  }
  run(`node --check ${name}`, ["--check", file]);
}

const testsDir = path.join(root, "tests");
const testFiles = fs
  .readdirSync(testsDir)
  .filter((name) => name.endsWith(".test.js"))
  .map((name) => path.join(testsDir, name));
if (testFiles.length === 0) {
  process.stderr.write("no tests found\n");
  process.exit(1);
}
run("tests", ["--test", ...testFiles]);
process.stdout.write("validate ok\n");
