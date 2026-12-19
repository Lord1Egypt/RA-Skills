#!/usr/bin/env node
// Verify package integrity and exercise a clean restore in an OS temp directory.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const PKG = path.resolve(HERE, '..');
const PAYLOAD = path.join(PKG, 'payload');
const manifest = JSON.parse(fs.readFileSync(path.join(PKG, 'manifest.json'), 'utf8'));
const problems = [];
const skillText = fs.readFileSync(path.join(PKG, 'SKILL.md'), 'utf8');
if (!/^---\s*\n/.test(skillText)) problems.push('root SKILL.md lacks YAML frontmatter');
if (path.basename(PKG) !== manifest.name) problems.push('package directory name != manifest.name (' + path.basename(PKG) + ' vs ' + manifest.name + ')');
if (!new RegExp('^name:\\s*' + manifest.name + '\\s*$', 'm').test(skillText)) problems.push('root SKILL.md name != manifest.name');
if (!/^description:\s*\S/m.test(skillText)) problems.push('root SKILL.md lacks non-empty description');
if (!new RegExp('^version:\\s*' + manifest.version.replace(/\./g, '\\.') + '\\s*$', 'm').test(skillText)) problems.push('root SKILL.md version != manifest.version');

const hash = (file) => crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const expected = manifest.files;
if (!expected || typeof expected !== 'object') problems.push('manifest.files missing');
const actual = [];
for (const rel of walk(PAYLOAD)) actual.push(rel);
function walk(dir, base = dir, out = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, base, out);
    else if (e.isFile()) out.push(path.relative(base, p).split(path.sep).join('/'));
  }
  return out;
}
for (const [rel, digest] of Object.entries(expected)) {
  const file = path.join(PAYLOAD, rel);
  if (!fs.existsSync(file)) { problems.push('missing payload file: ' + rel); continue; }
  if (hash(file) !== digest) problems.push('checksum mismatch: ' + rel);
}
for (const rel of actual) if (!(rel in expected)) problems.push('extra unpinned payload file: ' + rel);
if (problems.length) { console.error(problems.join('\n')); process.exit(1); }
console.log('package integrity: ' + actual.length + ' files OK');

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'dshpe-verify-'));
const target = path.join(tmp, 'home');
try {
  console.log('restore test: ' + target);
  const r = spawnSync(process.execPath, [path.join(HERE, 'bootstrap.mjs'), '--target', target], { stdio: 'inherit' });
  if (r.status !== 0) throw new Error('bootstrap exited ' + r.status);
  const landed = walk(path.join(target, 'skills'), path.join(target, 'skills'));
  if (landed.length !== actual.length - 1) throw new Error('restored skill file count mismatch: ' + landed.length + ' vs ' + (actual.length - 1));
  if (!fs.existsSync(path.join(target, 'AGENTS.md'))) throw new Error('AGENTS.md was not restored');
  console.log('restore test PASS: ' + landed.length + ' skills files + AGENTS.md');
} finally {
  fs.rmSync(tmp, { recursive: true, force: true });
}
console.log('verify PASS: package ' + manifest.name + '@' + manifest.version);
