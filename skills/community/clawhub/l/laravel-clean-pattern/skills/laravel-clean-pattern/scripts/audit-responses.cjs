#!/usr/bin/env node
/**
 * Audit Laravel controllers and services for raw response()->json() calls.
 * Usage: node audit-responses.cjs [projectRoot]
 */
const fs = require('fs');
const path = require('path');

const root = process.argv[2] || process.cwd();
const dirs = [
  path.join(root, 'app', 'Http', 'Controllers'),
  path.join(root, 'app', 'Services'),
  path.join(root, 'app', 'Shared', 'Services'),
].filter((d) => fs.existsSync(d));

const modulesDir = path.join(root, 'app', 'Modules');
if (fs.existsSync(modulesDir)) {
  for (const entry of fs.readdirSync(modulesDir, { withFileTypes: true })) {
    if (!entry.isDirectory()) continue;
    for (const sub of [path.join('Http', 'Controllers'), 'Services']) {
      const full = path.join(modulesDir, entry.name, sub);
      if (fs.existsSync(full)) {
        dirs.push(full);
      }
    }
  }
}

function walk(dir) {
  let out = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walk(p));
    else if (entry.name.endsWith('.php')) out.push(p);
  }
  return out;
}

let findings = 0;
for (const dir of dirs) {
  for (const file of walk(dir)) {
    const lines = fs.readFileSync(file, 'utf8').split(/\r?\n/);
    lines.forEach((line, idx) => {
      if (/\bresponse\(\)->json\s*\(/.test(line)) {
        findings++;
        console.log(`${path.relative(root, file)}:${idx + 1} ${line.trim()}`);
      }
    });
  }
}

if (findings > 0) {
  console.log(`\nFound ${findings} raw response()->json() call(s). Use ApiResponse / Controller helpers instead.`);
  process.exit(1);
}
console.log('OK: 0 raw response()->json() calls found.');
