#!/usr/bin/env node
const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const root = path.join(__dirname, "..", "..");

const requiredFiles = [
  "SKILL.md",
  "SECURITY.md",
  "readme.md",
  "package.json",
  "src/tools/check-version.js",
  "src/tools/pack-validate.js",
  "src/douyin/search-cli.js",
  "src/douyin/user-search-cli.js",
  "src/douyin/post-cli.js",
  "src/douyin/comment-cli.js",
  "src/douyin/detail-cli.js",
  "src/douyin/hot-cli.js",
  "src/utils/args.js",
  "src/utils/cliGates.js",
  "src/utils/backendCodes.js",
  "src/utils/output.js",
  "assets/output_envelope.schema.json",
  "examples/sample-output.json",
  "examples/error-auth-required.json",
  "examples/error-plan-limit.json",
  "examples/empty-no-match.json",
  "examples/dry-run.json",
];

const syntaxCheckFiles = [
  "src/tools/check-version.js",
  "src/tools/pack-validate.js",
  "src/utils/args.js",
  "src/utils/cliGates.js",
  "src/utils/backendCodes.js",
  "src/utils/output.js",
  "src/utils/token.js",
  "src/validate/keyword.js",
  "src/validate/post.js",
  "src/validate/aweme.js",
  "src/validate/url.js",
  "src/validate/hot.js",
  "src/api/hot.js",
  "src/douyin/search-cli.js",
  "src/douyin/user-search-cli.js",
  "src/douyin/post-cli.js",
  "src/douyin/comment-cli.js",
  "src/douyin/detail-cli.js",
  "src/douyin/hot-cli.js",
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

run("check-version", [path.join(root, "src", "tools", "check-version.js")]);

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
