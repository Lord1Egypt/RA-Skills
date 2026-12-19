#!/usr/bin/env node
const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const root = path.join(__dirname, "..");
const requiredFiles = [
  "SKILL.md",
  "SECURITY.md",
  "package.json",
  "scripts/check-version.js",
  "scripts/pack-validate.js",
  "scripts/utils/cliGates.js",
  "scripts/utils/runCommand.js",
  "scripts/weibo/search-cli.js",
  "examples/sample-output.json",
  "examples/dry-run.json",
];
const syntaxCheckFiles = [
  "scripts/check-version.js",
  "scripts/pack-validate.js",
  "scripts/utils/args.js",
  "scripts/utils/cliGates.js",
  "scripts/utils/runCommand.js",
  "scripts/utils/backendCodes.js",
  "scripts/utils/output.js",
  "scripts/weibo/search-cli.js",
  "scripts/weibo/comment-cli.js",
  "scripts/weibo/post-cli.js",
  "scripts/weibo/hot-cli.js",
];

function run(label, args) {
  const result = spawnSync(process.execPath, args, {
    cwd: root,
    encoding: "utf8",
    shell: false,
  });
  if (result.status !== 0) {
    process.stderr.write(label + " failed\n");
    if (result.stdout) process.stderr.write(result.stdout);
    if (result.stderr) process.stderr.write(result.stderr);
    process.exit(result.status || 1);
  }
  if (result.stdout) process.stdout.write(result.stdout);
}

for (const rel of requiredFiles) {
  if (!fs.existsSync(path.join(root, rel))) {
    process.stderr.write("missing " + rel + "\n");
    process.exit(1);
  }
}
run("check-version", [path.join(root, "scripts", "check-version.js")]);
for (const rel of syntaxCheckFiles) {
  run("node --check " + rel, ["--check", path.join(root, rel)]);
}
const testsDir = path.join(root, "tests");
const testFiles = fs
  .readdirSync(testsDir)
  .filter((n) => n.endsWith(".test.js"))
  .map((n) => path.join(testsDir, n))
  .sort();
if (testFiles.length === 0) {
  process.stderr.write("no tests found\n");
  process.exit(1);
}
run("tests", ["--test", ...testFiles]);
process.stdout.write("validate ok\n");
