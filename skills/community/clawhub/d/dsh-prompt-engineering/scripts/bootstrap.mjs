#!/usr/bin/env node
// Restore the portable prompt-engineering payload into a target DSH home.
// No network access, no package installation, no deletion of unrelated files.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const PKG = path.resolve(HERE, '..');
const PAYLOAD = path.join(PKG, 'payload');

function usage() {
  console.log('usage: node scripts/bootstrap.mjs [--target <DSH_HOME>] [--dry-run] [--force] [--skip-checks]');
  console.log('  --target  target DSH home (default: env DSH_HOME or ' + (process.platform === 'win32' ? 'D:\\dsh_home' : '~/.dsh_home') + ')');
  console.log('  --dry-run preview only; --force overwrite differing payload files; --skip-checks skip post-copy checks');
}
const opts = { target: null, dryRun: false, force: false, skipChecks: false };
const argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i++) {
  const a = argv[i];
  if (a === '--target' || a === '-t') opts.target = argv[++i];
  else if (a.startsWith('--target=')) opts.target = a.slice(9);
  else if (a === '--dry-run') opts.dryRun = true;
  else if (a === '--force') opts.force = true;
  else if (a === '--skip-checks') opts.skipChecks = true;
  else if (a === '--help' || a === '-h') { usage(); process.exit(0); }
  else if (!a.startsWith('-') && !opts.target) opts.target = a;
  else { console.error('unknown argument: ' + a); usage(); process.exit(2); }
}
if (!fs.existsSync(PAYLOAD)) { console.error('missing payload/ next to scripts/'); process.exit(1); }
const defaultTarget = process.platform === 'win32' ? 'D:\\dsh_home' : path.join(os.homedir(), '.dsh_home');
const target = path.resolve(opts.target || process.env.DSH_HOME || defaultTarget);

function walk(dir, base = dir, out = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, base, out);
    else if (e.isFile()) out.push(path.relative(base, p).split(path.sep).join('/'));
  }
  return out;
}
function rewrite(text) {
  const win = target;
  const posix = target.replace(/\\/g, '/');
  return text.replaceAll('D:\\dsh_home', win).replaceAll('D:/dsh_home', posix);
}
const items = [];
const conflicts = [];
let create = 0, update = 0, same = 0;
for (const rel of walk(PAYLOAD)) {
  const src = path.join(PAYLOAD, rel);
  const raw = fs.readFileSync(src);
  let content = raw;
  if (!raw.includes(0)) content = Buffer.from(rewrite(raw.toString('utf8')), 'utf8');
  let dest = path.join(target, rel);
  if (rel === 'AGENTS.md') {
    if (fs.existsSync(dest) && !fs.readFileSync(dest).equals(content)) {
      dest = path.join(target, 'AGENTS.portable.md');
      console.log('note: existing AGENTS.md differs; keeping it and writing AGENTS.portable.md');
    }
  }
  if (fs.existsSync(dest)) {
    if (fs.readFileSync(dest).equals(content)) { same++; continue; }
    conflicts.push(rel + ' -> ' + dest);
    items.push({ rel, dest, content, action: 'update' });
    update++;
  } else {
    items.push({ rel, dest, content, action: 'create' });
    create++;
  }
}
if (conflicts.length && !opts.force) {
  console.error('bootstrap aborted: ' + conflicts.length + ' existing file(s) differ (nothing was written). Use --force to overwrite payload files.');
  for (const c of conflicts.slice(0, 40)) console.error('  ' + c);
  if (conflicts.length > 40) console.error('  ... ' + (conflicts.length - 40) + ' more');
  process.exit(1);
}
console.log('target=' + target + '  files=' + (create + update + same) + '  create=' + create + '  overwrite=' + (opts.force ? update : 0) + '  same=' + same + '  conflicts=' + conflicts.length);
if (opts.dryRun) {
  for (const it of items.slice(0, 30)) console.log('  would ' + it.action + ': ' + path.relative(target, it.dest));
  if (items.length > 30) console.log('  ... ' + (items.length - 30) + ' more');
  process.exit(0);
}
for (const it of items) {
  if (fs.existsSync(it.dest) && fs.readFileSync(it.dest).equals(it.content)) continue;
  fs.mkdirSync(path.dirname(it.dest), { recursive: true });
  fs.writeFileSync(it.dest, it.content);
}
console.log('bootstrap: payload restored into ' + target);
console.log('next: open a new DSH session so it rescans ' + path.join(target, 'skills'));

if (!opts.skipChecks) {
  const checks = [
    ['validator', path.join(target, 'skills', 'Tooling', 'validator.mjs'), []],
    ['check-constraint', path.join(target, 'skills', 'GeneralConstraintsEndPonit', 'ThinkingConstraint', 'check-constraint.mjs'), []],
    ['installer-verify', path.join(target, 'skills', 'GeneralConstraintsEndPonit', 'clawhub-skill-installer', 'scripts', 'dsh-skills.mjs'), ['verify', '--root', target]],
  ];
  for (const [name, file, args] of checks) {
    console.log('$ node ' + path.relative(target, file) + (args.length ? ' ' + args.join(' ') : ''));
    const r = spawnSync(process.execPath, [file, ...args], { stdio: 'inherit', cwd: target });
    if (r.status !== 0) {
      console.error('bootstrap: ' + name + ' failed (exit ' + r.status + ')');
      process.exit(1);
    }
  }
}
console.log('bootstrap PASS');
