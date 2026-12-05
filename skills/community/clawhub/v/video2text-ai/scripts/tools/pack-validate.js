#!/usr/bin/env node
const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const root = path.join(__dirname, "..", "..");

const requiredFiles = [
  "SKILL.md",
  "SECURITY.md",
  "README.md",
  "package.json",
  "scripts/tools/check-version.js",
  "scripts/tools/pack-validate.js",
  "scripts/video2text/index.js",
  "scripts/utils/args.js",
  "scripts/utils/cliGates.js",
  "scripts/utils/backendCodes.js",
  "scripts/utils/request.js",
  "scripts/utils/token.js",
  "scripts/api/video.js",
  "examples/sample-output.txt",
  "examples/error-auth-required.json",
  "examples/error-plan-limit.json",
  "examples/still-processing.json",
  "examples/dry-run.json",
];

const syntaxCheckFiles = [
  "scripts/tools/check-version.js",
  "scripts/tools/pack-validate.js",
  "scripts/utils/args.js",
  "scripts/utils/cliGates.js",
  "scripts/utils/backendCodes.js",
  "scripts/utils/request.js",
  "scripts/utils/token.js",
  "scripts/utils/validator.js",
  "scripts/utils/errors.js",
  "scripts/api/video.js",
  "scripts/video2text/index.js",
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

for (const rel of requiredFiles) {
  const file = path.join(root, rel);
  if (!fs.existsSync(file)) {
    process.stderr.write(`missing ${rel}\n`);
    process.exit(1);
  }
}

run("check-version", [path.join(root, "scripts", "tools", "check-version.js")]);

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
