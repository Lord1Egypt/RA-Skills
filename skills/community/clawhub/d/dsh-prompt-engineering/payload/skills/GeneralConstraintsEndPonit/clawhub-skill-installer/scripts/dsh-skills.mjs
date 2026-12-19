#!/usr/bin/env node
// DSH skill installer: installs ClawHub skills into a flat directory that
// DSH-style loaders can scan (one `<skills>/<name>/SKILL.md` level only).
//
// Layout produced under --root (default D:\dsh_home):
//   _clawhub_src/            registry-managed workspace (keeps @owner nesting + lock)
//     .clawhub/lock.json
//     skills/@owner/slug/
//   skills/                  flat scan target for DSH
//     slug/
//
// Why two dirs: `clawhub install` always writes <dir>/@<owner>/<slug> and has no
// flat option, while most skill loaders only scan one level and skip the @owner
// wrapper entirely. Staging keeps `clawhub update` working; `sync` flattens a copy.
//
// DSH also ignores a skill whose entry file is not named exactly SKILL.md or whose
// YAML frontmatter has no non-empty `name` / `description`. `sync` normalizes the
// entry-file case in the flat copy, and validation refuses to publish a package
// that is missing usable frontmatter.

import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const CLAWHUB_BIN = process.env.CLAWHUB_BIN || 'clawhub';

function parseArgs(argv) {
  const out = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--root' || a === '-r') out.root = argv[++i];
    else if (a.startsWith('--root=')) out.root = a.slice(7);
    else if (a === '-f' || a === '--dir') out.f = argv[++i];
    else if (a === '--dry-run') out.dryRun = true;
    else out._.push(a);
  }
  return out;
}

const args = parseArgs(process.argv.slice(2));
const action = args._[0];
const root = path.resolve(args.root || process.env.DSH_HOME || 'D:\\dsh_home');
const staging = path.join(root, '_clawhub_src');
const stagingSkills = path.join(staging, 'skills');
const skillsDir = path.join(root, 'skills');

let tmpSeq = 0;

function log(msg) { console.log(msg); }
function warn(msg) { console.error('! ' + msg); }
function die(msg) { console.error('x ' + msg); process.exit(1); }

function ensureDirs() {
  for (const d of [staging, skillsDir]) fs.mkdirSync(d, { recursive: true });
}

function q(s) { return /[\s"]/.test(s) ? `"${s}"` : s; }

// Quote one token for `cmd.exe /c` (used only on Windows).
function cmdQuote(s) {
  s = String(s);
  return /[\s"&|<>^()]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

// Run the clawhub CLI. On Windows npm installs a .cmd shim, so drive cmd.exe
// directly instead of using `shell: true` (which is deprecated when combined
// with an args array and unsafe for paths containing spaces).
function spawnClawhub(clawArgs, { inherit = true } = {}) {
  const full = ['--workdir', staging, ...clawArgs];
  log('$ ' + CLAWHUB_BIN + ' ' + full.map(q).join(' '));
  let cmd, argv;
  if (process.platform === 'win32') {
    const line = [CLAWHUB_BIN, ...full].map(cmdQuote).join(' ');
    cmd = process.env.ComSpec || 'cmd.exe';
    argv = ['/d', '/s', '/c', line];
  } else {
    cmd = CLAWHUB_BIN;
    argv = full;
  }
  return spawnSync(cmd, argv, { stdio: inherit ? 'inherit' : 'pipe', encoding: inherit ? undefined : 'utf8' });
}

function checkSpawn(r) {
  if (r.error) die(`cannot run "${CLAWHUB_BIN}": ${r.error.message}. Install it with: npm i -g clawhub`);
  return r;
}

// Collect installable skill folders from staging, as [{owner, slug, src}].
// Handles both <staging>/skills/@owner/slug and flat <staging>/skills/slug.
function collectStaged() {
  if (!fs.existsSync(stagingSkills)) return [];
  const found = [];
  for (const entry of fs.readdirSync(stagingSkills, { withFileTypes: true })) {
    if (!entry.isDirectory() || entry.name.startsWith('.')) continue;
    const p = path.join(stagingSkills, entry.name);
    if (entry.name.startsWith('@')) {
      for (const sub of fs.readdirSync(p, { withFileTypes: true })) {
        if (!sub.isDirectory() || sub.name.startsWith('.')) continue;
        found.push({ owner: entry.name.slice(1), slug: sub.name, src: path.join(p, sub.name) });
      }
    } else {
      found.push({ owner: '(flat)', slug: entry.name, src: p });
    }
  }
  return found;
}

function groupBySlug(staged) {
  const bySlug = new Map();
  for (const s of staged) {
    if (!bySlug.has(s.slug)) bySlug.set(s.slug, []);
    bySlug.get(s.slug).push(s);
  }
  return bySlug;
}

function findEntry(dir) {
  const names = fs.readdirSync(dir);
  const exact = names.find((n) => n === 'SKILL.md');
  const actual = exact || names.find((n) => n.toLowerCase() === 'skill.md');
  return { exact: Boolean(exact), actual: actual || null };
}

// Minimal but strict YAML frontmatter check. DSH needs both a non-empty `name`
// and `description`; without them the skill is skipped or shown as "未提供简介".
function parseFrontmatter(text) {
  if (text.charCodeAt(0) === 0xfeff) text = text.slice(1);
  const lines = text.replace(/\r\n?/g, '\n').split('\n');
  if (lines[0].trim() !== '---') {
    return { ok: false, reason: 'missing YAML frontmatter (first line must be ---)' };
  }
  let end = -1;
  for (let i = 1; i < lines.length; i++) {
    if (lines[i].trim() === '---' || lines[i].trim() === '...') { end = i; break; }
  }
  if (end < 0) return { ok: false, reason: 'unterminated YAML frontmatter' };

  const block = lines.slice(1, end);
  const values = {};
  for (let i = 0; i < block.length; i++) {
    const m = /^([A-Za-z0-9_-]+):(?:\s*(.*))?$/.exec(block[i]);
    if (!m) continue;
    const key = m[1];
    let value = (m[2] || '').trim();
    const isBlock = value === '' || /^[|>]/.test(value);
    if (isBlock) {
      const parts = [];
      let j = i + 1;
      for (; j < block.length; j++) {
        if (block[j].trim() !== '' && !/^\s/.test(block[j])) break;
        if (block[j].trim() !== '') parts.push(block[j].trim());
      }
      if (value.startsWith('|') || value.startsWith('>')) value = parts.join(' ').trim();
      else if (value === '') value = parts.join(' ').trim();
      i = j - 1;
    } else if ((value.startsWith('"') && value.endsWith('"')) || (value.startsWith("'") && value.endsWith("'"))) {
      value = value.slice(1, -1).trim();
    }
    if (!(key in values)) values[key] = value;
  }
  const name = (values.name || '').trim();
  const description = (values.description || '').trim();
  if (!name) return { ok: false, reason: 'frontmatter is missing a non-empty "name"' };
  if (!description) return { ok: false, reason: 'frontmatter is missing a non-empty "description"' };
  return { ok: true, name, description };
}

// Validate one package in place. Returns ok + warnings (quality hints only).
function inspectSkill(dir, slug) {
  let entry;
  try { entry = findEntry(dir); } catch (e) {
    return { ok: false, reason: `cannot read package: ${e.message}` };
  }
  if (!entry.actual) return { ok: false, reason: 'no SKILL.md entry file' };
  let text;
  try { text = fs.readFileSync(path.join(dir, entry.actual), 'utf8'); } catch (e) {
    return { ok: false, reason: `cannot read ${entry.actual}: ${e.message}` };
  }
  const fm = parseFrontmatter(text);
  if (!fm.ok) return { ok: false, reason: fm.reason, entry: entry.actual };
  const warnings = [];
  if (fm.description.length < 30) warnings.push('description is very short');
  if (text.split(/\r?\n/).length < 20) warnings.push('SKILL.md is very short; check the package content');
  return { ok: true, name: fm.name, description: fm.description, entry: entry.actual, warnings };
}

// Make the flat copy use the exact entry filename DSH looks for.
function normalizeEntry(dir) {
  const entry = findEntry(dir);
  if (!entry.actual || entry.actual === 'SKILL.md') return null;
  const target = path.join(dir, 'SKILL.md');
  const temp = path.join(dir, `.entry-${process.pid}-${Date.now()}-${tmpSeq++}.tmp`);
  fs.renameSync(path.join(dir, entry.actual), temp);
  fs.renameSync(temp, target);
  return entry.actual;
}

function removeDir(dir) {
  if (!fs.existsSync(dir)) return;
  for (let attempt = 0; ; attempt++) {
    try {
      fs.rmSync(dir, { recursive: true, force: true });
      return;
    } catch (e) {
      if (!isTransientFsError(e) || attempt >= 4) throw e;
      sleepSync(80 * (attempt + 1));
    }
  }
}

function isTransientFsError(e) {
  return ['EPERM', 'EACCES', 'EBUSY'].includes(e && e.code);
}

function sleepSync(ms) {
  Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
}

// Windows virus scanners and skill-directory watchers briefly lock folders;
// retry transient rename failures before giving up on an atomic swap.
function renameWithRetry(from, to) {
  for (let attempt = 0; ; attempt++) {
    try {
      fs.renameSync(from, to);
      return;
    } catch (e) {
      if (!isTransientFsError(e) || attempt >= 4) throw e;
      sleepSync(80 * (attempt + 1));
    }
  }
}

// Copy one staged package into skills/<slug> through a temporary sibling so a
// failed copy can never leave the previous, working skill deleted.
function publishOne(src, slug, target) {
  const tag = `${process.pid}-${Date.now()}-${tmpSeq++}`;
  const temp = path.join(skillsDir, `.dsh-sync-${tag}`);
  const backup = path.join(skillsDir, `.dsh-backup-${tag}`);
  let movedOld = false;
  try {
    fs.cpSync(src, temp, { recursive: true });
    const normalized = normalizeEntry(temp);
    const check = inspectSkill(temp, slug);
    if (!check.ok) throw new Error(check.reason);
    if (fs.existsSync(target)) {
      renameWithRetry(target, backup);
      movedOld = true;
    }
    renameWithRetry(temp, target);
    try { removeDir(backup); } catch (e) {
      warn(`could not delete backup ${backup}: ${e.message}`);
    }
    return { normalized, warnings: check.warnings };
  } catch (e) {
    removeDir(temp);
    if (movedOld && !fs.existsSync(target) && fs.existsSync(backup)) {
      try { renameWithRetry(backup, target); } catch { /* retain backup for manual recovery */ }
    }
    throw e;
  }
}

// Copy every staged skill into <root>/skills/<slug>, dropping the @owner level.
// A flat copy exists if the slug already lives at the top level or anywhere in
// the endpoint tree (e.g. SoftwareDevelopment/<slug>). Skip re-publishing then,
// so install / sync / update never duplicate an already-installed skill.
function hasFlatCopy(slug) {
  // v2 flat layout: a skill counts as published only at the top level.
  // Nested copies under old domain dirs do NOT suppress a flat re-publish.
  return fs.existsSync(path.join(skillsDir, slug, 'SKILL.md'));
}

function normalizeRel(p) {
  let s = String(p || '').replace(/\\/g, '/').replace(/^\/+/, '').replace(/\/+$/, '');
  s = s.split('/').filter(function (x) { return x && x !== '.'; }).join('/');
  const parts = s ? s.split('/') : [];
  for (const x of parts) if (x === '..' || x.charAt(0) === '@') die('-f must be a relative path inside skills/, no ".." and no "@owner"');
  return parts.join('/');
}
// v2 physical-flat layout: skills land at skills/<slug>/SKILL.md (no domain subdir).
function defaultFlatRel() { return ''; }
function flatTargetDir(slug) {
  const rel = args.f ? normalizeRel(args.f) : defaultFlatRel();
  return path.join(skillsDir, ...(rel ? rel.split('/') : []), slug);
}
function findFlatDir(slug) {
  const top = path.join(skillsDir, slug);
  if (fs.existsSync(top)) return top;
  const hit = collectSkillDirs(skillsDir).find(function (d) { return path.basename(d) === slug; });
  return hit || null;
}
function addDomainRow(parentIdx, name, row) {
  const t = tableShape(parentIdx);
  if (!t) return false;
  const already = t.rows.some(function (r) { return r.link.indexOf('/' + name + '/index.md') >= 0; });
  if (already) return false;
  t.lines.splice(t.insertAt, 0, row);
  fs.writeFileSync(parentIdx, t.lines.join('\n'), 'utf8');
  return true;
}
function ensureDomain(rel) {
  if (!rel || rel === '.') return; // v2 flat layout: no domain dirs, never recreate index.md at skills root
  const dir = path.join(skillsDir, ...(rel.split('/')));
  fs.mkdirSync(dir, { recursive: true });
  const idx = path.join(dir, 'index.md');
  if (!fs.existsSync(idx)) {
    const name = rel.split('/').pop();
    fs.writeFileSync(idx, ['# ' + name, '', '| 技能 | 何时用 | 入口 |', '|---|---|---|', ''].join('\n'), 'utf8');
    log('  [domain] created: ' + path.relative(skillsDir, idx));
    const parentDir = path.dirname(dir);
    const parentIdx = path.join(parentDir, 'index.md');
    if (fs.existsSync(parentIdx)) {
      const row = '| ' + name + ' | （新领域，待补触发场景） | [' + name + '](./' + path.relative(parentDir, dir).replace(/\\/g, '/') + '/index.md) |';
      if (addDomainRow(parentIdx, name, row)) log('  [domain] registered in: ' + path.relative(skillsDir, parentIdx));
    }
  }
}

function syncToFlat({ quiet = false } = {}) {
  ensureDirs();
  const staged = collectStaged();
  const stats = {
    synced: 0, normalized: [], conflicts: [], invalid: [], skipped: [], warnings: [],
  };
  if (!staged.length) {
    warn('nothing staged yet; run: init then install <ref>');
    return stats;
  }

  for (const [slug, list] of groupBySlug(staged)) {
    if (list.length > 1) {
      // Two owners publishing the same slug would land on the same target folder.
      // Refuse to guess: an arbitrary pick can silently install the wrong package.
      stats.conflicts.push(`${slug} <- ${list.map((s) => s.owner).join(', ')}`);
      continue;
    }
    const chosen = list[0];
    const info = inspectSkill(chosen.src, slug);
    if (!info.ok) {
      stats.invalid.push(`${slug} (${chosen.owner}): ${info.reason}`);
      warn(`skip "${slug}": ${info.reason}`);
      continue;
    }
    for (const w of info.warnings) stats.warnings.push(`${slug}: ${w}`);
    if (hasFlatCopy(slug)) {
      stats.skipped.push(slug);
      if (!quiet) log(`  [skip] ${slug}  (flat copy already exists; not re-published)`);
      continue;
    }
    if (args.dryRun) {
      log(`[dry-run] would sync ${slug} <- ${chosen.owner}${info.entry === 'SKILL.md' ? '' : ` (normalize ${info.entry} -> SKILL.md)`}`);
      continue;
    }
    try {
      ensureDomain(path.dirname(path.relative(skillsDir, flatTargetDir(slug))));
      const result = publishOne(chosen.src, slug, flatTargetDir(slug));
      stats.synced++;
      if (result.normalized) stats.normalized.push(`${slug} (${result.normalized} -> SKILL.md)`);
      if (!quiet) log(`  [ok] ${slug}  <- ${chosen.owner}`);
    } catch (e) {
      stats.invalid.push(`${slug} (${chosen.owner}): ${e.message}`);
      warn(`failed to sync "${slug}": ${e.message}`);
    }
  }

  const stray = fs.readdirSync(skillsDir).filter((n) => n.startsWith('@'));
  log(`synced ${stats.synced} skill(s) -> ${skillsDir}`);
  if (stats.skipped.length) log('skipped (flat already exists): ' + stats.skipped.join(', '));
  if (stats.normalized.length) log(`normalized entry: ${stats.normalized.join(', ')}`);
  for (const w of stats.warnings) warn(`quality hint: ${w}`);
  if (stats.conflicts.length) {
    warn('slug conflict, NOT synced (same folder name from different owners):');
    for (const c of stats.conflicts) log('  - ' + c);
    log('  resolve with: remove <owner>/<slug>   (keep only one per slug)');
  }
  if (stats.invalid.length) {
    warn(`invalid package(s), NOT synced:`);
    for (const s of stats.invalid) log('  - ' + s);
  }
  if (stray.length) warn(`stray @owner folders inside skills dir (will be skipped by loaders): ${stray.join(', ')}`);
  if (!args.dryRun) syncIndexes();
  return stats;
}

function syncFailed(stats) {
  return stats.conflicts.length > 0 || stats.invalid.length > 0;
}

function cmdInit() {
  ensureDirs();
  log(`staging : ${staging}`);
  log(`skills  : ${skillsDir}`);
  log('init done.');
}

function cmdInstall(refs) {
  if (!refs.length) die('usage: install <owner/slug> [more refs...]');
  ensureDirs();
  const failed = [];
  for (const ref of refs) {
    const r = checkSpawn(spawnClawhub(['install', ref]));
    if (r.status !== 0) { warn(`install failed: ${ref}`); failed.push(ref); }
  }
  log('');
  const stats = syncToFlat({ quiet: true });
  if (failed.length || syncFailed(stats)) {
    if (failed.length) warn(`${failed.length} install(s) failed: ${failed.join(', ')}`);
    warn('install did not fully succeed; run "verify" for details');
    process.exit(1);
  }
}

// Remove one staged package. By default also removes its flat copy; cleanup of
// a rejected candidate passes removeFlat:false so an unrelated flat skill with
// the same slug is never touched before a sync has happened.
function uninstallStaged(s, { removeFlat = true, quiet = false } = {}) {
  if (!s) return;
  if (s.src) {
    const ref = s.owner === '(flat)' ? s.slug : `${s.owner}/${s.slug}`;
    const r = spawnClawhub(['uninstall', ref, '--yes'], { inherit: false });
    if (r.error) die(`cannot run "${CLAWHUB_BIN}": ${r.error.message}. Install it with: npm i -g clawhub`);
    // Not tracked in the lockfile is fine; the folder removal below still applies.
    if (r.status !== 0) warn(`clawhub could not uninstall ${ref}; removing folder directly`);
    removeDir(s.src);
    // Drop an emptied @owner wrapper so staging stays tidy.
    if (s.owner && s.owner !== '(flat)') {
      const ownerDir = path.dirname(s.src);
      try { if (fs.readdirSync(ownerDir).length === 0) fs.rmdirSync(ownerDir); } catch { /* best effort */ }
    }
  }
  if (removeFlat && s.slug) { const fd = findFlatDir(s.slug); if (fd) removeDir(fd); }
  if (!quiet) log(`removed ${s.owner && s.owner !== '(flat)' ? s.owner + '/' : ''}${s.slug}`);
}

function cmdRemove(slugs) {
  if (!slugs.length) die('usage: remove <slug|owner/slug> [more...]');
  let removed = 0;
  let missing = 0;
  for (const arg of slugs) {
    const staged = collectStaged().filter(
      (s) => s.slug === arg || `${s.owner}/${s.slug}` === arg || `@${s.owner}/${s.slug}` === arg
    );
    if (staged.length) {
      for (const s of staged) { uninstallStaged(s); removed++; }
      continue;
    }
    const slug = arg.includes('/') ? arg.replace(/^@/, '').split('/').pop() : arg;
    const target = findFlatDir(slug);
    if (target && fs.existsSync(target)) {
      removeDir(target);
      log(`removed flat-only ${slug}`);
      removed++;
    } else {
      warn(`not found: ${arg}`);
      missing++;
    }
  }
  if (!removed) { if (missing) process.exit(1); return; }
  log(`removed ${removed} folder(s).`);
  log('');
  const stats = syncToFlat({ quiet: true });
  if (syncFailed(stats)) {
    warn('remaining staging has problems; run "verify"');
    process.exit(1);
  }
}

function slugFromRef(ref) {
  const clean = String(ref).replace(/^@/, '').replace(/^skills-sh:/, '');
  const parts = clean.split('/').filter(Boolean);
  return parts[parts.length - 1] || clean;
}

// Install a replacement first, validate it, and only then remove the old skill.
// The old skill is left untouched if the install or validation fails.
function cmdReplace([oldArg, newRef]) {
  if (!oldArg || !newRef) die('usage: replace <old slug|owner/slug> <new owner/slug>');
  ensureDirs();

  const oldMatches = collectStaged().filter(
    (s) => s.slug === oldArg || `${s.owner}/${s.slug}` === oldArg || `@${s.owner}/${s.slug}` === oldArg
  );
  let old;
  if (oldMatches.length === 1) {
    old = oldMatches[0];
  } else if (oldMatches.length > 1) {
    die(`ambiguous old skill "${oldArg}": ${oldMatches.map((s) => `${s.owner}/${s.slug}`).join(', ')}; pass owner/slug`);
  } else {
    const oldSlug = oldArg.includes('/') ? slugFromRef(oldArg) : oldArg;
    if (!fs.existsSync(path.join(skillsDir, oldSlug))) die(`old skill not found: ${oldArg}`);
    old = { owner: null, slug: oldSlug, src: null };
  }

  const newSlug = slugFromRef(newRef);
  if (newSlug === old.slug) {
    die(`replacement has the same slug "${newSlug}"; use "update" for the same package, or "remove" then "install" for a different owner`);
  }

  const newlyStaged = collectStaged().filter((s) => s.slug === newSlug);
  if (newlyStaged.length) {
    die(`slug "${newSlug}" is already staged as ${newlyStaged.map((s) => `${s.owner}/${s.slug}`).join(', ')}; remove it first`);
  }
  const flatExist = findFlatDir(newSlug);
  if (flatExist) {
    die(`flat skill "${newSlug}" already exists at ${path.relative(skillsDir, flatExist)}; remove it first so it is not overwritten`);
  }

  const r = checkSpawn(spawnClawhub(['install', newRef]));
  if (r.status !== 0) die(`install failed: ${newRef}; old skill "${old.slug}" was left untouched`);

  const candidates = collectStaged().filter((s) => s.slug === newSlug);
  if (candidates.length !== 1) {
    for (const c of candidates) uninstallStaged(c, { removeFlat: false, quiet: true });
    die(`replacement did not stage a unique "${newSlug}"; old skill "${old.slug}" was left untouched`);
  }
  const candidate = candidates[0];
  const info = inspectSkill(candidate.src, newSlug);
  if (!info.ok) {
    uninstallStaged(candidate, { removeFlat: false, quiet: true });
    die(`replacement rejected (${info.reason}); old skill "${old.slug}" was left untouched`);
  }
  for (const w of info.warnings) warn(`quality hint: ${newSlug}: ${w}`);

  syncToFlat({ quiet: true });
  const installed = inspectSkill(flatTargetDir(newSlug), newSlug);
  if (!installed.ok) {
    die(`replacement did not pass post-sync validation (${installed.reason}); old skill "${old.slug}" was left untouched; run "verify"`);
  }

  if (old.src) uninstallStaged(old);
  else { const od = findFlatDir(old.slug); if (od) removeDir(od); log(`removed flat-only ${old.slug}`); }
  log(`replaced ${old.slug} -> ${newSlug} (${candidate.owner}/${candidate.slug})`);

  const after = syncToFlat({ quiet: true });
  const ok = cmdVerify();
  // The first sync ran while the old package was still staged and could warn
  // about its invalid content; the final verify is authoritative.
  if (syncFailed(after) || !ok) process.exitCode = 1;
}

// ---- index consistency (v2 YAML truth source) ----
// Config-zone dirs hold YAML pipeline config, not installable skills; skip them.
const CONFIG_DIRS = ['control', 'Mindware', 'Router', 'Tooling'];
function collectIndexFiles(dir, out = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    if (e.name.startsWith('.') || e.name === 'node_modules') continue;
    if (e.isDirectory() && CONFIG_DIRS.indexOf(e.name) >= 0) continue;
    const p = path.join(dir, e.name);
    if (e.isDirectory()) collectIndexFiles(p, out);
    else if (e.name.toLowerCase() === 'index.yaml') out.push(p);
  }
  return out;
}

function collectSkillDirs(dir, out = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    if (e.name.startsWith('.') || e.name === 'node_modules') continue;
    if (e.isDirectory() && CONFIG_DIRS.indexOf(e.name) >= 0) continue;
    const p = path.join(dir, e.name);
    if (e.isDirectory()) collectSkillDirs(p, out);
    else if (e.name === 'SKILL.md') out.push(path.dirname(p));
  }
  return out;
}

// Returns { unreached: string[], broken: string[] }
function checkIndexConsistency(scanDir) {
  const idxFiles = collectIndexFiles(scanDir);
  const skillDirs = collectSkillDirs(scanDir);
  const refs = new Set();
  // YAML refs: `ref:`, `path:`, `index:` in both standalone and inline-map form
  const linkRe = /\b(?:ref|path|index):\s*([^\s,}\]#]+)/g;
  for (const f of idxFiles) {
    let text;
    try { text = fs.readFileSync(f, 'utf8'); } catch { continue; }
    let m;
    while ((m = linkRe.exec(text))) {
      const raw = m[1].split('#')[0].trim();
      if (!raw || /^(https?:|mailto:)/.test(raw)) continue;
      refs.add(path.resolve(path.dirname(f), raw).toLowerCase());
    }
  }
  const parentDirsWithIndex = new Set(idxFiles.map((f) => path.dirname(f).toLowerCase()));
  const unreached = [];
  for (const s of skillDirs) {
    if (!parentDirsWithIndex.has(path.dirname(s).toLowerCase())) continue; // e.g. ThinkingEndpoint
    const d = s.toLowerCase();
    const hit = [...refs].some((r) => r === d || r === path.join(d, 'skill.md'));
    if (!hit) unreached.push(s);
  }
  const broken = [...refs].filter((r) => !fs.existsSync(r));
  return { unreached, broken };
}

// ---- index auto-sync (2026-12-16): keep endpoint-tree index tables in sync
// after install / update / replace / remove / sync. Per index-sync.md:
// add row from frontmatter name + description; remove row when its link target
// no longer exists; keep relative links so verify passes. ----
const INDEX_TABLES = [
  path.join(skillsDir, 'GeneralConstraintsEndPonit', 'index.md'),
  path.join(skillsDir, 'ThinkingModule', 'index.md'),
  path.join(skillsDir, 'ThinkingModule', 'SoftwareDevelopment', 'index.md'),
];

function tableShape(file) {
  if (!fs.existsSync(file)) return null;
  const lines = fs.readFileSync(file, 'utf8').split('\n');
  for (let i = 0; i < lines.length - 1; i++) {
    if (!lines[i].includes('|')) continue;
    const sep = lines[i + 1];
    if (!/^\s*\|?[\s:|-]+\|?\s*$/.test(sep) || !sep.includes('-')) continue;
    let end = i + 2;
    while (end < lines.length && lines[end].trim().startsWith('|')) end++;
    const rows = [];
    for (let j = i + 2; j < end; j++) {
      const m = /\]\(([^)]+)\)/.exec(lines[j]);
      if (m) rows.push({ link: m[1].split('#')[0].trim(), lineIndex: j });
    }
    return { lines, insertAt: end, rows };
  }
  return null;
}

function removeDeadRows(file) {
  const t = tableShape(file);
  if (!t) return 0;
  let removed = 0;
  for (const r of t.rows) {
    if (/^(https?:|mailto:)/.test(r.link)) continue;
    const resolved = path.resolve(path.dirname(file), r.link);
    if (!fs.existsSync(resolved)) { t.lines[r.lineIndex] = null; removed++; }
  }
  if (removed) fs.writeFileSync(file, t.lines.filter(function (l) { return l !== null; }).join('\n'), 'utf8');
  return removed;
}

function addRowIfMissing(file, slug, row) {
  const t = tableShape(file);
  if (!t) return false;
  const already = t.rows.some(function (r) { return r.link.indexOf('/' + slug + '/SKILL.md') >= 0; });
  if (already) return false;
  t.lines.splice(t.insertAt, 0, row);
  fs.writeFileSync(file, t.lines.join('\n'), 'utf8');
  return true;
}

function syncIndexes() {
  // v2 YAML truth source: index.yaml files are structured, hand/agent-maintained
  // config (domain + dispatch_keywords + coverage_keywords + priority). Auto-writing
  // them from frontmatter would destroy those fields. Instead, run the YAML
  // validator and surface any drift for the agent to fix explicitly.
  const validator = path.join(skillsDir, 'Tooling', 'validator.mjs');
  if (fs.existsSync(validator)) {
    const r = spawnSync(process.execPath, [validator, '--root', root], { encoding: 'utf8' });
    const out = String(r.stdout || '').trim().split('\n').filter(Boolean);
    if (out.length) for (const line of out) log('  ' + line);
    if (r.status !== 0) warn('index.yaml drift detected; run Tooling/validator.mjs for details');
  } else {
    warn('Tooling/validator.mjs missing; cannot validate index.yaml truth source');
  }
}

function cmdVerify() {
  if (!fs.existsSync(skillsDir)) die(`missing: ${skillsDir}`);
  const problems = [];
  const loadable = [];
  const loadableDirs = [];
  const flatOnly = [];

  // Structural containers (endpoint-tree intermediate nodes) hold an index.md and
  // nested skills instead of their own SKILL.md. Recurse into them instead of failing.
  const isStructural = (dir) => {
    if (fs.existsSync(path.join(dir, 'SKILL.md'))) return false;
    const entries = fs.readdirSync(dir, { withFileTypes: true });
    const hasIndex = entries.some((e) => e.isFile() && /^index\.(md|yaml)$/i.test(e.name));
    const hasNested = entries.some((e) => e.isDirectory() && !e.name.startsWith('.'));
    return hasIndex || hasNested;
  };

  const scanDir = (dir, depth) => {
    if (depth > 4) return;
    const dirs = fs.readdirSync(dir, { withFileTypes: true })
      .filter((d) => d.isDirectory() && !d.name.startsWith('.'));
    for (const d of dirs) {
      const p = path.join(dir, d.name);
      if (d.name.startsWith('@')) {
        problems.push(`${path.relative(skillsDir, p)}: nested @owner directory, loaders skip this`);
        continue;
      }
      // v2 config-zone dirs are containers, not skills; recurse past them silently
      if (CONFIG_DIRS.indexOf(d.name) >= 0) continue;
      if (isStructural(p)) { scanDir(p, depth + 1); continue; }
      const info = inspectSkill(p, d.name);
      if (!info.ok) { problems.push(`${path.relative(skillsDir, p)}: ${info.reason}`); continue; }
      if (info.entry !== 'SKILL.md') {
        problems.push(`${path.relative(skillsDir, p)}: entry is ${info.entry}, DSH needs SKILL.md`);
        continue;
      }
      loadable.push(d.name);
      loadableDirs.push({ name: d.name, p: path.relative(skillsDir, p) });
      for (const w of info.warnings) warn(`quality hint: ${d.name}: ${w}`);
    }
  };
  scanDir(skillsDir, 0);

  const staged = collectStaged();
  const bySlug = groupBySlug(staged);
  for (const [slug, list] of bySlug) {
    if (list.length > 1) {
      problems.push(`staging conflict: ${slug} <- ${list.map((s) => s.owner).join(', ')}`);
      continue;
    }
    const s = list[0];
    const info = inspectSkill(s.src, slug);
    if (!info.ok) { problems.push(`staging ${s.owner}/${slug}: ${info.reason}`); continue; }
    if (!loadable.includes(slug) && !collectSkillDirs(skillsDir).some((d) => path.basename(d) === slug)) {
      problems.push(`not synced: ${s.owner}/${slug} (run sync)`);
    }
  }

  const stagedSlugs = new Set(staged.map((s) => s.slug));
  for (const name of loadable) if (!stagedSlugs.has(name)) flatOnly.push(name);

  // duplicate names: two loadable dirs with the same basename are a layout error
  const dupNames = new Map();
  for (const ld of loadableDirs) dupNames.set(ld.name, (dupNames.get(ld.name) || 0) + 1);
  for (const [name, cnt] of dupNames) {
    if (cnt > 1) {
      const where = loadableDirs.filter((x) => x.name === name).map((x) => x.p).join(', ');
      problems.push('duplicate skill: "' + name + '" appears ' + cnt + ' times (' + where + ')');
    }
  }

  const lockPath = path.join(staging, '.clawhub', 'lock.json');
  let tracked = null;
  try {
    tracked = Object.keys(JSON.parse(fs.readFileSync(lockPath, 'utf8')).skills || {}).length;
  } catch { /* lock is optional for a brand-new root */ }

  // index consistency: skills reachable from an index.md, and no broken links
  try {
    const { unreached, broken } = checkIndexConsistency(skillsDir);
    for (const u of unreached) {
      problems.push(`not indexed: ${path.relative(skillsDir, u)} (add a row to its parent index.md)`);
    }
    for (const b of broken) {
      problems.push(`broken index link: ${path.relative(root, b)}`);
    }
  } catch (e) {
    warn(`index check skipped: ${e.message}`);
  }

  log(`loadable skills: ${loadable.length}`);
  if (flatOnly.length) log(`flat-only (not managed by staging): ${flatOnly.join(', ')}`);
  log(`staged packages: ${staged.length}${tracked === null ? '' : `, tracked in lock: ${tracked}`}`);
  if (problems.length) {
    warn(`problems: ${problems.length}`);
    for (const p of problems) log('  - ' + p);
    warn('verify failed.');
    process.exitCode = 1;
    return false;
  }
  log('verify passed.');
  return true;
}

function cmdList() {
  const r = checkSpawn(spawnClawhub(['list']));
  if (r.status !== 0) process.exit(1);
}

function cmdUpdate() {
  ensureDirs();
  const r = checkSpawn(spawnClawhub(['update', '--all']));
  if (r.status !== 0) die(`clawhub exited with code ${r.status}`);
  log('');
  const stats = syncToFlat();
  if (syncFailed(stats)) {
    warn('update finished with problems; run "verify"');
    process.exit(1);
  }
}

const actions = {
  init: () => { if (args._.length > 1) die('init takes no arguments'); cmdInit(); },
  install: () => cmdInstall(args._.slice(1)),
  sync: () => { if (syncFailed(syncToFlat())) process.exit(1); },
  verify: () => { cmdVerify(); },
  indexsync: () => { syncIndexes(); },
  initdomain: () => { const rel = normalizeRel(args._[1] || ''); if (!rel) die('usage: initdomain <rel-path-inside-skills>'); ensureDomain(rel); syncIndexes(); },
  list: cmdList,
  update: cmdUpdate,
  remove: () => cmdRemove(args._.slice(1)),
  uninstall: () => cmdRemove(args._.slice(1)),
  replace: () => cmdReplace(args._.slice(1)),
};

if (!action || !actions[action]) {
  console.log(`usage: node dsh-skills.mjs <init|install|sync|verify|list|update|remove|replace|indexsync|initdomain> [args] [--root <dir>] [--dry-run]

  init              create <root>/skills and <root>/_clawhub_src
  install <ref...>  install from ClawHub into staging, validate, and flatten
  sync              re-flatten staging -> skills (normalizes skill.md -> SKILL.md)
  verify            check entry file, YAML frontmatter, sync state, slug conflicts, index reachability
  list              show skills tracked in staging
  update            update all staged skills, then flatten
  indexsync         add/remove rows in endpoint-tree indexes to match flat skills
  initdomain <rel>  create an empty domain folder + its index.md, register in parent index
  remove <slug...>  uninstall from staging and delete from skills, then fill conflicts
  replace <old> <new>
                    install and validate <new>, then remove <old>; old survives failure

  --root <dir>      DSH home (default: $DSH_HOME or D:\\dsh_home)
  --dry-run         report what sync would do without touching files
  -f <relpath>      place installed skills under skills/<relpath> (default ThinkingModule/SoftwareDevelopment)

  verify exits non-zero on any problem; a skill folder is loadable only when it
  contains SKILL.md with frontmatter name + description and no @owner wrapper.`);
  process.exit(action ? 1 : 0);
}

actions[action]();
