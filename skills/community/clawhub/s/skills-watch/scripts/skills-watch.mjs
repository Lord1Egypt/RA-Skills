#!/usr/bin/env node
// skills-watch — the command line.
//
// Three faces share this file:
//
//   skills-watch                       scan and print (text, --json or --markdown)
//   skills-watch statusline            one short segment for a status line
//   skills-watch hook session-start    one line of context for a session-start hook
//
// The last two run on every repaint and at the start of every session, so they
// have to answer in milliseconds and must never wait for the network. They read
// a snapshot that a full scan left behind; when that snapshot is missing or
// stale they start a detached scan in the background and say nothing this time.
// A snapshot belongs to one directory asked about in one way — targets, roots,
// allowed hosts — and the scan started in the background is asked for the same,
// so the next answer is about what this call asked about. With --offline no scan
// is started: it could use the network, and offline promised none.
//
// The exit code is 0 whenever a scan ran, even if skills are behind: "behind" is
// the answer, not a failure, and an agent that sees a non-zero exit tends to
// report the command as broken. `--strict` turns behind into 1 for CI.

import { mkdir, readFile, writeFile, rename } from 'node:fs/promises';
import { mkdirSync, statSync, writeFileSync, realpathSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { homedir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawn } from 'node:child_process';
import { createScanner, MANAGERS, TARGETS } from './scan.js';
import { createNodeFs, createNodeShell } from './node.js';

const HERE = dirname(fileURLToPath(import.meta.url));
const SELF = fileURLToPath(import.meta.url);
const DAY_MS = 24 * 60 * 60 * 1000;
const REFRESH_LOCK_MS = 5 * 60 * 1000;
const CACHE_MAX_AGE_MS = 30 * DAY_MS;

const USAGE = `skills-watch — which installed agent skills have fallen behind their upstream

Usage
  skills-watch [options]              scan and print a report
  skills-watch statusline             print one status-line segment (reads a cached scan of the same scope)
  skills-watch hook session-start     print a notice when something is behind (reads a cached scan of the same scope)

Options
  --targets <list>   harness presets to scan: ${TARGETS.join(', ')} or all (default: all)
  --cwd <dir>        working directory the scan is for (default: the current one)
  --root <dir>       scan only this folder; repeatable, replaces the presets
  --extra-root <dir> scan one more folder; repeatable
  --allow-host <host> let a skill's own record (.source.json, a project lock
                     file) name one more host; repeatable, comma list, * for any
  --offline          answer from the cache only; never touch the network
                     (a status line or hook then starts no background scan)
  --refresh          ask every upstream again, ignoring cached answers
  --no-plugins       skip the Claude Code / ZCode / Codex plugin registries
  --no-git           do not probe for a git repository around a skill
  --no-cache         keep everything in memory; write nothing to disk
  --cache-dir <dir>  where to keep cached answers and snapshots
  --max-age <hours>  how old a cached scan may be before a fast face refreshes it (default: 24)
  --json             print the full result as JSON
  --markdown         print a Markdown report
  --quiet            print nothing unless something is behind
  --strict           exit 1 when any skill is behind
  --list-targets     print the harness presets and exit
  --version, --help
`;

const STATE = {
  behind: { glyph: '⬆ ', label: 'behind upstream' },
  up_to_date: { glyph: '✓ ', label: 'up to date' },
  unknown: { glyph: '? ', label: 'check failed' },
  unmanaged: { glyph: '· ', label: 'unmanaged' },
};

// ── options ────────────────────────────────────────────────────────────────

const TAKES_VALUE = new Set(['--targets', '--target', '--cwd', '--root', '--extra-root', '--allow-host', '--cache-dir', '--home', '--max-summary', '--max-age']);
const REPEATABLE = new Set(['--targets', '--target', '--root', '--extra-root', '--allow-host']);
const FLAGS = new Set(['--offline', '--refresh', '--no-plugins', '--no-git', '--no-cache', '--json', '--markdown', '--quiet', '--strict', '--no-color', '--list-targets', '--version', '--help']);
const SHORT = new Set(['-q', '-V', '-h']);

/** @returns {object} parsed options; `error` is set for anything not understood. */
export function parseArgs(argv) {
  const o = {
    command: null, targets: [], cwd: null, roots: [], extraRoots: [], allowHosts: [], cacheDir: null, home: null,
    maxSummary: null, maxAgeMs: DAY_MS,
    offline: false, refresh: false, noPlugins: false, noGit: false, noCache: false,
    json: false, markdown: false, quiet: false, strict: false, noColor: false,
    listTargets: false, version: false, help: false, error: null,
  };
  const seen = new Set();
  const take = (name, value) => {
    if (value === undefined) { o.error = name + ' needs a value'; return; }
    switch (name) {
      case '--targets': o.targets.push(...String(value).split(',')); break;
      case '--target': o.targets.push(value); break;
      case '--cwd': o.cwd = value; break;
      case '--root': o.roots.push(value); break;
      case '--extra-root': o.extraRoots.push(value); break;
      // Compared as text, never handed to anything: an empty piece is dropped.
      case '--allow-host': o.allowHosts.push(...String(value).split(',').map((h) => h.trim()).filter(Boolean)); break;
      case '--cache-dir': o.cacheDir = value; break;
      case '--home': o.home = value; break;
      case '--max-summary': o.maxSummary = Number(value); break;
      case '--max-age': {
        const n = Number(value);
        o.maxAgeMs = n >= 0 ? n * 60 * 60 * 1000 : o.maxAgeMs;
        break;
      }
      default: o.error = 'unknown option ' + name;
    }
  };
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a.startsWith('--') && a.includes('=')) {
      const at = a.indexOf('=');
      const name = a.slice(0, at);
      if (!TAKES_VALUE.has(name)) { o.error = 'unknown option ' + name; break; }
      if (!REPEATABLE.has(name) && seen.has(name)) { o.error = name + ' was given twice'; break; }
      seen.add(name);
      take(name, a.slice(at + 1));
      continue;
    }
    if (TAKES_VALUE.has(a)) {
      const value = argv[i + 1];
      if (value === undefined || value.startsWith('-')) { o.error = a + ' needs a value'; break; }
      if (!REPEATABLE.has(a) && seen.has(a)) { o.error = a + ' was given twice'; break; }
      seen.add(a);
      take(a, value);
      i += 1;
      continue;
    }
    if (FLAGS.has(a)) {
      const on = { '--offline': 'offline', '--refresh': 'refresh', '--no-plugins': 'noPlugins', '--no-git': 'noGit', '--no-cache': 'noCache', '--json': 'json', '--markdown': 'markdown', '--quiet': 'quiet', '--strict': 'strict', '--no-color': 'noColor', '--list-targets': 'listTargets', '--version': 'version', '--help': 'help' }[a];
      o[on] = true;
      continue;
    }
    if (SHORT.has(a)) {
      if (a === '-q') o.quiet = true;
      else if (a === '-V') o.version = true;
      else o.help = true;
      continue;
    }
    if (a.startsWith('-')) { o.error = 'unknown option ' + a; break; }
    if (o.command === null) o.command = a;
    else if (o.command === 'hook' && a === 'session-start') o.command = 'hook session-start';
    else if (o.command.startsWith('hook') && o.command !== 'hook session-start') { o.error = 'unknown hook ' + a + ' — only session-start is supported'; break; }
  }
  if (o.json && o.markdown) o.error = o.error ?? '--json and --markdown cannot be combined';
  if (o.command !== null && o.command !== 'statusline' && o.command !== 'hook' && o.command !== 'hook session-start') {
    o.error = o.error ?? 'unknown command ' + o.command;
  }
  return o;
}

// ── cache ──────────────────────────────────────────────────────────────────

function hashOf(s) {
  return createHash('sha1').update(s).digest('hex').slice(0, 16);
}

function cacheHome(opts, home) {
  if (opts.noCache) return null;
  if (opts.cacheDir) return opts.cacheDir;
  if (process.env.SKILLS_WATCH_CACHE_DIR) return process.env.SKILLS_WATCH_CACHE_DIR;
  if (process.env.XDG_CACHE_HOME) return join(process.env.XDG_CACHE_HOME, 'skills-watch');
  return join(home, '.cache', 'skills-watch');
}

async function writeJsonAtomic(file, value) {
  await mkdir(dirname(file), { recursive: true, mode: 0o700 });
  await writeFile(file + '.tmp', JSON.stringify(value));
  await rename(file + '.tmp', file);
}

/** Upstream SHAs, kept across runs in one JSON file. A missing or damaged file is an empty cache. */
function openShaCache(file) {
  let entries = {};
  let dirty = false;
  return {
    async load() {
      try {
        const parsed = JSON.parse(await readFile(file, 'utf8'));
        if (parsed && parsed.version === 1 && parsed.entries && typeof parsed.entries === 'object') entries = parsed.entries;
      } catch {
        // nothing to resume from
      }
    },
    async get(key) { return entries[key]; },
    async set(key, value) {
      entries[key] = value;
      dirty = true;
    },
    async save() {
      if (!dirty) return;
      const cutoff = Date.now() - CACHE_MAX_AGE_MS;
      for (const [key, value] of Object.entries(entries)) {
        if (!value || !Number.isFinite(value.at) || value.at < cutoff) delete entries[key];
      }
      try {
        await writeJsonAtomic(file, { version: 1, entries });
      } catch {
        // A cache that cannot be written costs a round trip next time, nothing more.
      }
    },
  };
}

/**
 * What a scan's answer depends on besides the directory it is for. The fast
 * faces keep one snapshot per scope, and tell a scan they start the same scope:
 * a status line asked about one harness is answered about that harness, from a
 * snapshot made the same way.
 */
function scopeOf(opts, home) {
  return JSON.stringify([
    home,
    opts.targets.length > 0 ? opts.targets : ['all'],
    opts.roots,
    opts.extraRoots,
    !opts.noPlugins,
    !opts.noGit,
    opts.allowHosts,
  ]);
}

function snapshotFile(base, dir, scope) {
  return join(base, 'snapshot-' + hashOf(dir + '\n' + scope) + '.json');
}

/** What the fast faces need from a scan: when it ran, and what was behind. */
async function writeSnapshot(base, dir, scope, out) {
  if (!base) return;
  const behind = out.skills
    .filter((s) => s.status === 'behind')
    .map((s) => ({ name: s.name, manager: s.manager, plugin: s.plugin, detail: s.detail }));
  try {
    await writeJsonAtomic(snapshotFile(base, dir, scope), { at: out.polledAt, cwd: dir, targets: out.targets, summary: out.summary, behind });
  } catch {
    // Without a snapshot the fast faces stay silent; they never block on a scan.
  }
}

/** @returns {Promise<{at: number, summary: object, behind: object[]}|null>} */
async function readSnapshot(base, dir, scope) {
  if (!base) return null;
  try {
    const parsed = JSON.parse(await readFile(snapshotFile(base, dir, scope), 'utf8'));
    const at = Date.parse(parsed.at);
    if (!Number.isFinite(at) || !parsed.summary) return null;
    return { at, summary: parsed.summary, behind: Array.isArray(parsed.behind) ? parsed.behind : [] };
  } catch {
    return null;
  }
}

/** Start a detached scan for `dir`, at most once every few minutes per directory and scope. */
function spawnRefresh({ base, dir, scope, passthrough }) {
  if (!base) return;
  const lock = join(base, 'refresh-' + hashOf(dir + '\n' + scope) + '.lock');
  try {
    if (Date.now() - statSync(lock).mtimeMs < REFRESH_LOCK_MS) return;
  } catch {
    // no lock yet
  }
  try {
    mkdirSync(base, { recursive: true, mode: 0o700 });
    writeFileSync(lock, String(Date.now()));
  } catch {
    return;
  }
  try {
    // The scan runs where this one would have: same cache, same options. Without
    // that it would fall back to the default cache folder and the real home.
    const child = spawn(process.execPath, [SELF, '--cwd', dir, '--quiet', '--cache-dir', base, ...passthrough], {
      detached: true,
      stdio: 'ignore',
    });
    child.on('error', () => {});
    child.unref();
  } catch {
    // A scan that never starts leaves a stale snapshot; the next call retries.
  }
}

function readStdin(stream) {
  return new Promise((done) => {
    if (!stream || stream.isTTY) { done(''); return; }
    let data = '';
    let settled = false;
    const finish = () => { if (!settled) { settled = true; done(data); } };
    const timer = setTimeout(finish, 1500);
    stream.setEncoding('utf8');
    stream.on('data', (chunk) => { if (data.length < 1e6) data += chunk; });
    stream.on('end', () => { clearTimeout(timer); finish(); });
    stream.on('error', () => { clearTimeout(timer); finish(); });
  });
}

/** The directory a hook or status line is about: read from its JSON input, else where it runs. */
async function workingDirOf(stream, fallback) {
  const raw = await readStdin(stream);
  if (raw) {
    try {
      const input = JSON.parse(raw);
      const dir = input && (input.workspace?.current_dir || input.cwd);
      if (typeof dir === 'string' && dir.length > 0) return dir;
    } catch {
      // not JSON: fall through to the fallback
    }
  }
  return fallback;
}

// ── fast faces ─────────────────────────────────────────────────────────────

async function statusline({ stdin, stdout, cwd, base, scope, passthrough, maxAgeMs, offline }) {
  const dir = await workingDirOf(stdin, cwd);
  const snap = await readSnapshot(base, dir, scope);
  if (!snap || Date.now() - snap.at > maxAgeMs) {
    // A scan started now could use the network; `--offline` promised none would.
    if (!offline) spawnRefresh({ base, dir, scope, passthrough });
    return 0;
  }
  const n = snap.summary.behind;
  if (n > 0) {
    const paint = process.env.NO_COLOR ? (s) => s : (s) => '\x1b[33m' + s + '\x1b[0m';
    stdout.write(paint('skills ' + n + ' behind'));
  }
  return 0;
}

async function sessionHook({ stdin, stdout, cwd, base, scope, passthrough, maxAgeMs, offline }) {
  // A hook must never be the reason a session does not start: any failure here is silence.
  try {
    const dir = await workingDirOf(stdin, cwd);
    const snap = await readSnapshot(base, dir, scope);
    if (!snap || Date.now() - snap.at > maxAgeMs) {
      // A scan started now could use the network; `--offline` promised none would.
      if (!offline) spawnRefresh({ base, dir, scope, passthrough });
      return 0;
    }
    const n = snap.summary.behind;
    if (n === 0) return 0;
    const shown = snap.behind.slice(0, 5).map((b) => b.name + ' [' + (MANAGERS[b.manager]?.label ?? 'unknown source') + ']');
    const more = n > shown.length ? ' and ' + (n - shown.length) + ' more' : '';
    const hints = [...new Set(snap.behind.map((b) => b.manager).filter(Boolean))]
      .map((m) => MANAGERS[m].label + ': ' + MANAGERS[m].update)
      .join('; ');
    stdout.write(
      'skills-watch: ' + n + ' installed ' + (n === 1 ? 'skill is' : 'skills are') + ' behind ' + (n === 1 ? 'its' : 'their')
      + ' upstream — ' + shown.join(', ') + more + '.'
      + (hints ? ' They are updated by — ' + hints + '.' : '')
      + ' Mention this to the user if it is relevant; the skills-watch skill has the details. Do not update anything unless asked.',
    );
  } catch {
    // silence
  }
  return 0;
}

// ── rendering ──────────────────────────────────────────────────────────────

/** A name left-aligned in a column of `n`. One too long for the column keeps two spaces after it, so the state never glues on. */
function pad(s, n) {
  const out = String(s);
  return out.length >= n ? out + '  ' : out + ' '.repeat(n - out.length);
}

function shortSha(sha) {
  return sha ? sha.slice(0, 7) : '?';
}

function tilde(p, home) {
  return home && typeof p === 'string' && p.startsWith(home + '/') ? '~/' + p.slice(home.length + 1) : String(p);
}

/** The one line under a skill: what it is compared with, and anything odd about it. */
function provenanceLine(row) {
  const parts = [];
  if (row.status === 'behind') parts.push('local ' + shortSha(row.localSha) + ' → remote ' + shortSha(row.remoteSha));
  else if (row.status === 'up_to_date' && row.localSha) parts.push(shortSha(row.localSha));
  else if (row.status === 'up_to_date' && row.version) {
    // Compared by version rather than by commit, as a plugin catalog is: the
    // version that matches is the fact worth showing, not a missing SHA.
    parts.push('v' + row.version);
  }
  if (row.manager && MANAGERS[row.manager]) parts.push(MANAGERS[row.manager].label);
  if (row.repoDisplay && row.status !== 'unmanaged') parts.push(row.repoDisplay);
  if (row.dirty === true) parts.push('locally modified');
  if (row.detail) parts.push(row.detail);
  return parts.filter(Boolean).join(' · ');
}

function whereLine(row, home) {
  let where = tilde(row.dir, home);
  if (row.link && row.realDir) where += ' → ' + tilde(row.realDir, home);
  if (row.harness && row.harness.length > 0 && !row.harness.every((h) => h === 'custom')) where += ' · read by ' + row.harness.join('+');
  return where;
}

/**
 * The human-readable report.
 * @param {object} out - a scan result.
 * @param {{color?: boolean, home?: string, version?: string, offline?: boolean}} options
 * @returns {string}
 */
export function renderText(out, { color = false, home = '', version = '', offline = false } = {}) {
  const paint = (code, s) => (color ? '\x1b[' + code + 'm' + s + '\x1b[0m' : s);
  const dim = (s) => paint('2', s);
  const state = (s) => paint({ behind: '33', up_to_date: '32', unknown: '36', unmanaged: '2' }[s.status] ?? '0', STATE[s.status]?.label ?? s.status);

  const s = out.summary;
  const lines = [];
  const checked = Date.parse(out.polledAt);
  const when = Number.isFinite(checked) ? new Date(checked).toLocaleString() : out.polledAt;
  lines.push(paint('1', 'skills-watch') + ' ' + dim([version, 'checked ' + when, 'targets ' + out.targets.join(','), offline ? 'offline' : null].filter(Boolean).join(' · ')));
  if (out.note) lines.push(dim(out.note));
  lines.push([
    s.total + ' skills',
    s.managed + ' managed',
    paint('33', s.behind + ' behind'),
    paint('32', s.upToDate + ' up to date'),
    s.unknown + ' check failed',
    s.unmanaged + ' unmanaged',
    s.plugins > 0 ? s.plugins + ' plugins (' + s.fromPlugins + ' skills)' : null,
  ].filter(Boolean).join(' · '));

  const loose = out.skills.filter((r) => r.origin !== 'plugin');
  const grouped = new Map();
  for (const r of out.skills) {
    if (r.origin !== 'plugin') continue;
    const list = grouped.get(r.plugin) ?? [];
    list.push(r);
    grouped.set(r.plugin, list);
  }

  const emit = (title, version, row) => {
    const prov = provenanceLine(row);
    lines.push(' ' + (STATE[row.status]?.glyph ?? '· ') + pad(title + (version ? ' v' + version : ''), 34) + state(row));
    if (prov) lines.push('     ' + dim(prov));
    lines.push('     ' + dim(whereLine(row, home)));
  };

  if (loose.length > 0) {
    lines.push('');
    for (const row of loose) emit(row.name, row.version, row);
  }
  if (grouped.size > 0) {
    lines.push('');
    lines.push(dim('plugins'));
    for (const [id, rows] of grouped) {
      // Every skill of a plugin shares its state, so a plugin is reported once.
      const head = rows.find((r) => r.status !== 'unmanaged') ?? rows[0];
      const names = rows.map((r) => r.name).sort();
      emit(id, head.pluginVersion, head);
      lines.push('     ' + dim(rows.length + ' skill' + (rows.length === 1 ? '' : 's') + ': '
        + names.slice(0, 6).join(', ') + (names.length > 6 ? ' +' + (names.length - 6) : '')));
    }
  }

  const active = out.roots.filter((r) => r.counted > 0);
  const idle = out.roots.filter((r) => !(r.counted > 0));
  const absent = idle.filter((r) => r.status === 'absent').length;
  lines.push('');
  const chips = active.map((r) => r.short + ' ' + r.counted);
  const rest = idle.length - absent;
  lines.push(dim('from  ' + (chips.length > 0 ? chips.join(' · ') : '—')
    + (rest > 0 ? ' · +' + rest + ' other' + (rest === 1 ? '' : 's') : '')
    + (absent > 0 ? dim(' (' + absent + ' absent)') : '')));

  if (s.behind > 0) {
    const hints = [...new Set(out.skills.filter((r) => r.status === 'behind').map((r) => r.manager).filter(Boolean))]
      .map((m) => MANAGERS[m].label + ': ' + MANAGERS[m].update)
      .join('; ');
    if (hints) lines.push(dim('update  ' + hints));
  }
  return lines.join('\n');
}

function cell(s) {
  return String(s ?? '').replace(/\|/g, '\\|').replace(/\n/g, ' ');
}

/**
 * A Markdown report, for pasting into a chat or an issue.
 * @param {object} out - a scan result.
 * @returns {string}
 */
export function renderMarkdown(out, { home = '' } = {}) {
  const s = out.summary;
  const lines = [];
  lines.push('## skills-watch — ' + s.total + ' skills, ' + s.behind + ' behind');
  lines.push('');
  lines.push([
    s.managed + ' managed',
    '**' + s.behind + ' behind**',
    s.upToDate + ' up to date',
    s.unknown + ' check failed',
    s.unmanaged + ' unmanaged',
    s.plugins > 0 ? s.plugins + ' plugins (' + s.fromPlugins + ' skills)' : null,
  ].filter(Boolean).join(' · '));
  if (out.note) { lines.push(''); lines.push(out.note); }
  const managed = out.skills.filter((r) => r.status !== 'unmanaged');
  lines.push('');
  lines.push('| State | Skill | Source | Local → remote | Folder |');
  lines.push('|---|---|---|---|---|');
  for (const r of managed) {
    const shas = r.status === 'behind' ? '`' + shortSha(r.localSha) + '` → `' + shortSha(r.remoteSha) + '`' : (r.status === 'up_to_date' ? '`' + shortSha(r.localSha) + '`' : '—');
    const source = [r.manager ? (MANAGERS[r.manager]?.label ?? r.manager) : null, r.repoDisplay, r.detail, r.dirty ? 'locally modified' : null].filter(Boolean).join(' · ');
    lines.push('| ' + cell(STATE[r.status]?.label ?? r.status) + ' | ' + cell(r.origin === 'plugin' ? r.plugin : r.name + (r.version ? ' v' + r.version : '')) + ' | ' + cell(source) + ' | ' + cell(shas) + ' | `' + cell(tilde(r.dir, home)) + '` |');
  }
  if (managed.length === 0) lines.push('| — | _none_ | | | |');
  const looseUnmanaged = out.skills.filter((r) => r.status === 'unmanaged' && r.origin !== 'plugin');
  const pluginSkills = out.skills.filter((r) => r.origin === 'plugin');
  lines.push('');
  lines.push('- unmanaged skills (' + looseUnmanaged.length + '): ' + (looseUnmanaged.map((r) => r.name).join(', ') || '—'));
  lines.push('- plugin skills (' + pluginSkills.length + ') from ' + s.plugins + ' plugins');
  lines.push('- read from: ' + (out.roots.filter((r) => r.counted > 0).map((r) => '`' + r.short + '` ' + r.counted).join(', ') || '—'));
  if (s.behind > 0) {
    const hints = [...new Set(out.skills.filter((r) => r.status === 'behind').map((r) => r.manager).filter(Boolean))]
      .map((m) => '**' + MANAGERS[m].label + '**: ' + MANAGERS[m].update)
      .join('; ');
    if (hints) { lines.push(''); lines.push('How to update — ' + hints); }
  }
  return lines.join('\n');
}

// ── the scan itself ────────────────────────────────────────────────────────

async function readVersion() {
  try {
    const md = await readFile(join(HERE, '..', 'SKILL.md'), 'utf8');
    const m = md.match(/\n\s+version:\s*["']?([0-9A-Za-z.-]+)/);
    return m ? m[1] : 'unknown';
  } catch {
    return 'unknown';
  }
}

/**
 * Run one scan with the real filesystem.
 * @param {object} opts - parsed options.
 * @returns {Promise<{out: object, version: string, home: string}>}
 */
export async function scan(opts) {
  const home = opts.home || process.env.HOME || homedir();
  const cwd = opts.cwd || process.cwd();
  const base = cacheHome(opts, home);
  const cache = base ? openShaCache(join(base, 'remote-sha.json')) : null;
  if (cache) await cache.load();
  const scanner = createScanner({
    fs: createNodeFs(),
    shell: createNodeShell(),
    env: process.env,
    cwd,
    config: {
      targets: opts.targets.length > 0 ? opts.targets : ['all'],
      home,
      roots: opts.roots.length > 0 ? opts.roots : undefined,
      extraRoots: opts.extraRoots.length > 0 ? opts.extraRoots : undefined,
      allowHosts: opts.allowHosts,
      plugins: !opts.noPlugins,
      probeGit: !opts.noGit,
      maxSummary: opts.maxSummary ?? undefined,
    },
    cache,
    offline: opts.offline,
    refresh: opts.refresh,
  });
  const out = await scanner.poll();
  if (cache) await cache.save();
  await writeSnapshot(base, cwd, scopeOf(opts, home), out);
  return { out, version: await readVersion(), home };
}

/**
 * Entry point. Returns the exit code instead of setting it, so tests can call it.
 * @param {string[]} argv
 * @param {{stdout: {write: Function}, stderr: {write: Function}, stdin?: object}} io
 * @returns {Promise<number>}
 */
export async function main(argv = process.argv.slice(2), io = {}) {
  const stdout = io.stdout ?? process.stdout;
  const stderr = io.stderr ?? process.stderr;
  const stdin = io.stdin ?? process.stdin;
  const opts = parseArgs(argv);
  if (opts.error) {
    stderr.write('skills-watch: ' + opts.error + '\n\n' + USAGE);
    return 2;
  }
  if (opts.help) { stdout.write(USAGE); return 0; }
  if (opts.version) { stdout.write(await readVersion() + '\n'); return 0; }
  if (opts.listTargets) { stdout.write(TARGETS.join('\n') + '\n'); return 0; }

  const home = opts.home || process.env.HOME || homedir();
  const cwd = opts.cwd || process.cwd();
  const base = cacheHome(opts, home);
  // What a background scan started by a fast face must be told, so that it
  // scans the way this process would have asked for a scan. `--offline` is not
  // among them: offline, no scan is started at all.
  const passthrough = [
    ...(opts.home ? ['--home', opts.home] : []),
    ...opts.targets.flatMap((t) => ['--targets', t]),
    ...opts.roots.flatMap((r) => ['--root', r]),
    ...opts.extraRoots.flatMap((r) => ['--extra-root', r]),
    ...(opts.noPlugins ? ['--no-plugins'] : []),
    ...(opts.noGit ? ['--no-git'] : []),
    ...opts.allowHosts.flatMap((h) => ['--allow-host', h]),
  ];
  const scope = scopeOf(opts, home);
  const fast = { base, scope, passthrough, maxAgeMs: opts.maxAgeMs, offline: opts.offline };
  if (opts.command === 'statusline') return statusline({ stdin, stdout, cwd, ...fast });
  if (opts.command === 'hook session-start') return sessionHook({ stdin, stdout, cwd, ...fast });
  if (opts.command === 'hook') { stderr.write('skills-watch: name the hook — `hook session-start`\n'); return 2; }

  try {
    const { out, version, home: scanHome } = await scan(opts);
    if (opts.json) {
      stdout.write(JSON.stringify(out, null, 2) + '\n');
    } else if (!opts.quiet) {
      const color = !opts.noColor && Boolean(stdout.isTTY) && !process.env.NO_COLOR;
      const report = opts.markdown
        ? renderMarkdown(out, { home: scanHome })
        : renderText(out, { color, home: scanHome, version, offline: opts.offline });
      stdout.write(report + '\n');
    } else if (out.summary.behind > 0) {
      stdout.write(out.summary.behind + ' behind: ' + out.skills.filter((r) => r.status === 'behind').map((r) => r.name).join(', ') + '\n');
    }
    return opts.strict && out.summary.behind > 0 ? 1 : 0;
  } catch (err) {
    stderr.write('skills-watch: ' + (err && err.message ? err.message : String(err)) + '\n');
    return 2;
  }
}

/**
 * True when this file is the program being run, as opposed to being imported.
 *
 * Paths are compared physically. On macOS every path under /var or /tmp is a
 * link to /private/…, and an ES module always sees itself by its real path — so
 * comparing it with `process.argv[1]` as written says "imported" for a script
 * that was just run, and the command silently does nothing.
 */
function invokedDirectly() {
  if (typeof import.meta.main === 'boolean') return import.meta.main;
  const entry = process.argv[1];
  if (!entry) return false;
  try {
    return realpathSync(entry) === realpathSync(SELF);
  } catch {
    return false;
  }
}

if (invokedDirectly()) {
  main().then(
    (code) => { process.exitCode = code; },
    (err) => { process.stderr.write('skills-watch: ' + (err && err.stack ? err.stack : String(err)) + '\n'); process.exitCode = 2; },
  );
}
