#!/usr/bin/env node
const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const root = path.join(__dirname, "..", "..");
const requiredFiles = [
  "SKILL.md",
  "SECURITY.md",
  "package.json",
  "scripts/tools/check-version.js",
  "scripts/tools/pack-validate.js",
  "scripts/utils/cliGates.js",
  "scripts/config/constants.js",
  "scripts/pugongying/content-square-cli.js",
  "examples/dry-run.json",
  "examples/success.json",
  "readme_en.md",
  "references/cases.md",
  ".clawhubignore",
];

/** 递归收集 scripts 下全部 .js（语法检查覆盖全运行时） */
function listJsUnder(relDir) {
  const abs = path.join(root, relDir);
  const out = [];
  function walk(dir, rel) {
    for (const name of fs.readdirSync(dir)) {
      const full = path.join(dir, name);
      const r = path.join(rel, name).replace(/\\/g, "/");
      const st = fs.statSync(full);
      if (st.isDirectory()) walk(full, r);
      else if (name.endsWith(".js")) out.push(r);
    }
  }
  walk(abs, relDir);
  return out.sort();
}

const syntaxCheckFiles = listJsUnder("scripts");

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
run("check-version", [path.join(root, "scripts", "tools", "check-version.js")]);
for (const rel of syntaxCheckFiles) {
  run("node --check " + rel, ["--check", path.join(root, rel)]);
}
const testsDir = path.join(root, "tests");
if (fs.existsSync(testsDir)) {
  const testFiles = fs
    .readdirSync(testsDir)
    .filter((n) => n.endsWith(".test.js"))
    .map((n) => path.join(testsDir, n))
    .sort();
  if (testFiles.length > 0) {
    run("tests", ["--test", ...testFiles]);
  }
}
process.stdout.write("validate ok\n");
