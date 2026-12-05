#!/usr/bin/env node
/**
 * Audit Laravel controllers for direct Eloquent/DB calls or inline validation
 * that belong in a Repository or FormRequest.
 * Usage: node audit-controllers.cjs [path/to/app/Http/Controllers]
 */
const fs = require('fs');
const path = require('path');

const targetArg = process.argv[2];
const targetDirs = [];

if (targetArg) {
  if (!fs.existsSync(targetArg)) {
    console.error(`Directory not found: ${targetArg}`);
    process.exit(1);
  }
  targetDirs.push(targetArg);
} else {
  const classicDir = path.join(process.cwd(), 'app', 'Http', 'Controllers');
  if (fs.existsSync(classicDir)) {
    targetDirs.push(classicDir);
  }
  const modulesDir = path.join(process.cwd(), 'app', 'Modules');
  if (fs.existsSync(modulesDir)) {
    for (const entry of fs.readdirSync(modulesDir, { withFileTypes: true })) {
      if (!entry.isDirectory()) continue;
      const modControllers = path.join(modulesDir, entry.name, 'Http', 'Controllers');
      if (fs.existsSync(modControllers)) {
        targetDirs.push(modControllers);
      }
    }
  }
  if (targetDirs.length === 0) {
    console.error('No controller directories found (checked app/Http/Controllers and app/Modules/*/Http/Controllers).');
    process.exit(1);
  }
}

const patterns = [
  { name: 'DB::transaction', regex: /\bDB::transaction\s*\(/ },
  { name: 'DB::table', regex: /\bDB::table\s*\(/ },
  { name: 'Model::query()', regex: /\b[A-Z][A-Za-z0-9_]*::query\s*\(/ },
  { name: 'Model::where()', regex: /\b[A-Z][A-Za-z0-9_]*::where\s*\(/ },
  { name: 'Model::find()', regex: /\b[A-Z][A-Za-z0-9_]*::find(?:OrFail)?\s*\(/ },
  { name: 'Model::create()', regex: /\b[A-Z][A-Za-z0-9_]*::create\s*\(/ },
  { name: 'Schema::hasTable()', regex: /\bSchema::hasTable\s*\(/ },
  { name: 'Inline $request->validate()', regex: /\$request->validate\s*\(/ },
];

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
for (const dir of targetDirs) {
  for (const file of walk(dir)) {
    const lines = fs.readFileSync(file, 'utf8').split(/\r?\n/);
    lines.forEach((line, idx) => {
      const trimmed = line.trim();
      if (trimmed.startsWith('//') || trimmed.startsWith('*') || trimmed.startsWith('/*')) {
        return;
      }
      for (const p of patterns) {
        if (p.regex.test(line)) {
          findings++;
          console.log(`${path.relative(process.cwd(), file)}:${idx + 1} [${p.name}] ${trimmed}`);
        }
      }
    });
  }
}

if (findings > 0) {
  console.log(`\nFound ${findings} controller architecture violation(s).`);
  process.exit(1);
}
console.log('OK: 0 direct persistence or inline validation calls found in controllers.');
