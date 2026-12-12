'use strict';
// Everything that touches git. Repositories are cloned bare (no files are ever checked out by the scan),
// with hooks, filters, credential helpers, submodules and the user's own git configuration switched off.

const os = require('node:os');
const path = require('node:path');
const fs = require('node:fs');
const { run, baseEnv } = require('./util');

const DEVNULL = os.devNull;

/**
 * git (and gitleaks, which calls git) get PATH, HOME, LANG and TMPDIR from the environment and nothing else:
 * no inherited GIT_* settings, no tokens, no other secrets. Clones are of public repositories over https, so no
 * credentials are needed.
 */
function gitEnv() {
  return baseEnv([], {
    GIT_CONFIG_NOSYSTEM: '1',
    GIT_CONFIG_GLOBAL: DEVNULL,
    GIT_ATTR_NOSYSTEM: '1',
    GIT_TERMINAL_PROMPT: '0',
    GIT_LFS_SKIP_SMUDGE: '1',
    GIT_PAGER: 'cat',
    GIT_ASKPASS: '',
    SSH_ASKPASS: '',
    GIT_OPTIONAL_LOCKS: '0',
    LC_ALL: 'C',
  });
}

const HARDEN = [
  '-c', `core.hooksPath=${DEVNULL}`,
  '-c', 'core.fsmonitor=false',
  '-c', 'core.symlinks=false',
  '-c', `core.attributesFile=${DEVNULL}`,
  '-c', 'core.pager=cat',
  '-c', 'core.quotePath=false',
  '-c', 'protocol.ext.allow=never',
  '-c', 'submodule.recurse=false',
  '-c', 'filter.lfs.smudge=',
  '-c', 'filter.lfs.clean=',
  '-c', 'filter.lfs.process=',
  '-c', 'filter.lfs.required=false',
  '-c', 'credential.helper=',
  '-c', 'gc.auto=0',
  '-c', 'maintenance.auto=false',
  '-c', 'advice.detachedHead=false',
];

function git(gitDir, args, opts = {}) {
  const full = [...HARDEN, ...(opts.config || []), ...(gitDir ? ['--git-dir', gitDir] : []), ...args];
  return run('git', full, { ...opts, env: gitEnv() });
}

function gitAvailable() {
  const r = run('git', ['--version'], { env: gitEnv(), timeout: 15000 });
  return r.ok;
}

/**
 * Bare clone with full history. `source` is an https URL, or an absolute local path when `local` is true.
 * A bare clone has no working tree, so no file of the repository is written out and nothing in it can run.
 */
function cloneBare(source, dest, { local = false, timeout = 900000 } = {}) {
  const args = ['clone', '--bare', '--quiet', '--template=', '--no-recurse-submodules'];
  if (local) args.push('--no-local');
  args.push('--', source, dest);
  return git(null, args, {
    timeout,
    config: ['-c', `protocol.file.allow=${local ? 'always' : 'never'}`],
  });
}

/**
 * Walk every commit on every branch and tag once. Returns who committed (emails only), every path that
 * ever existed, and where each file version (blob) first appeared.
 */
function readHistory(gitDir) {
  const r = git(gitDir, [
    'log', '--all', '--no-renames', '--raw', '-z', '--no-abbrev', '--no-ext-diff', '--no-textconv',
    '--format=%x01%H%x02%cI%x02%ae%x02%ce%x03',
  ], { timeout: 600000 });
  const history = { commits: 0, emails: new Map(), paths: new Map(), blobs: new Map(), ok: r.ok };
  if (!r.ok) return history;
  const tokens = r.stdout.split('\0');
  let commit = null;
  for (let i = 0; i < tokens.length; i++) {
    const tok = tokens[i].replace(/^\n+/, '');
    if (tok.startsWith('\x01')) {
      const [hash, date, authorEmail, committerEmail] = tok.slice(1).replace(/\x03[\s\S]*$/, '').split('\x02');
      commit = { hash, date: utcDate(date) };
      history.commits++;
      for (const [role, email] of [['author', authorEmail], ['committer', committerEmail]]) {
        if (!email) continue;
        const key = email.toLowerCase();
        const entry = history.emails.get(key) || { author: 0, committer: 0 };
        entry[role]++;
        history.emails.set(key, entry);
      }
      continue;
    }
    const m = /^:(\d{6}) (\d{6}) ([0-9a-f]{40,64}) ([0-9a-f]{40,64}) ([A-Z])/.exec(tok);
    if (!m || !commit) continue;
    const file = tokens[++i];
    if (file == null) break;
    const [, , newMode, , newOid, status] = m;
    const entry = history.paths.get(file) || { first: commit.date, last: commit.date, oids: new Set() };
    if (commit.date && (!entry.first || commit.date < entry.first)) entry.first = commit.date;
    if (commit.date && (!entry.last || commit.date > entry.last)) entry.last = commit.date;
    if (status !== 'D' && newMode !== '160000' && !/^0+$/.test(newOid)) {
      entry.oids.add(newOid);
      const seen = history.blobs.get(newOid);
      if (!seen || (commit.date && commit.date < seen.date)) {
        history.blobs.set(newOid, { path: file, date: commit.date, commit: commit.hash });
      }
    }
    history.paths.set(file, entry);
  }
  return history;
}

function utcDate(iso) {
  const t = Date.parse(iso || '');
  return Number.isNaN(t) ? '' : new Date(t).toISOString();
}

/** Files added only inside merge commits do not show in the walk above; this catches them. */
function addUnseenObjects(gitDir, history) {
  const r = git(gitDir, ['rev-list', '--objects', '--all', '--no-object-names'], { timeout: 600000 });
  if (!r.ok) return [];
  return r.stdout.split('\n').filter((l) => /^[0-9a-f]{40,64}$/.test(l));
}

/** The current files on the default branch: path -> blob id. */
function readHead(gitDir) {
  const r = git(gitDir, ['ls-tree', '-r', '-z', '--full-tree', 'HEAD'], { timeout: 120000 });
  const files = new Map();
  if (!r.ok) return files;
  for (const rec of r.stdout.split('\0')) {
    const m = /^(\d{6}) (\w+) ([0-9a-f]{40,64})\t([\s\S]*)$/.exec(rec);
    if (m && m[2] === 'blob') files.set(m[4], m[3]);
  }
  return files;
}

function readTree(gitDir, ref) {
  const r = git(gitDir, ['ls-tree', '-r', '-z', '--full-tree', ref], { timeout: 120000 });
  const files = new Map();
  if (!r.ok) return null;
  for (const rec of r.stdout.split('\0')) {
    const m = /^(\d{6}) (\w+) ([0-9a-f]{40,64})\t([\s\S]*)$/.exec(rec);
    if (m && m[2] === 'blob') files.set(m[4], m[3]);
  }
  return files;
}

/** Type and size of each object id. */
function objectSizes(gitDir, oids) {
  const sizes = new Map();
  if (!oids.length) return sizes;
  const r = git(gitDir, ['cat-file', '--batch-check'], { input: oids.join('\n') + '\n', timeout: 600000 });
  if (!r.ok) return sizes;
  for (const line of r.stdout.split('\n')) {
    const m = /^([0-9a-f]{40,64}) (\w+) (\d+)$/.exec(line);
    if (m) sizes.set(m[1], { type: m[2], size: Number(m[3]) });
  }
  return sizes;
}

/** Read blob contents in batches. Calls `each(oid, buffer)` for every blob. */
function readBlobs(gitDir, oids, sizes, each, batchBytes = 48 * 1024 * 1024) {
  let batch = [];
  let bytes = 0;
  const flush = () => {
    if (!batch.length) return;
    const r = git(gitDir, ['cat-file', '--batch'], { input: batch.join('\n') + '\n', binary: true, timeout: 600000 });
    batch = [];
    bytes = 0;
    if (!r.ok) return;
    const out = r.stdout;
    let pos = 0;
    while (pos < out.length) {
      const nl = out.indexOf(10, pos);
      if (nl < 0) break;
      const header = out.toString('latin1', pos, nl);
      pos = nl + 1;
      const m = /^([0-9a-f]{40,64}) (\w+) (\d+)$/.exec(header);
      if (!m) continue; // "<oid> missing"
      const size = Number(m[3]);
      if (m[2] === 'blob') each(m[1], out.subarray(pos, pos + size));
      pos += size + 1;
    }
  };
  for (const oid of oids) {
    const size = (sizes.get(oid) || {}).size || 0;
    if (bytes + size > batchBytes && batch.length) flush();
    batch.push(oid);
    bytes += size;
  }
  flush();
}

function readOneBlob(gitDir, oid, maxBytes = 2 * 1024 * 1024) {
  if (!/^[0-9a-f]{40,64}$/.test(oid)) return null;
  const r = git(gitDir, ['cat-file', 'blob', oid], { binary: true, timeout: 60000, maxBuffer: 64 * 1024 * 1024 });
  if (!r.ok) return null;
  return r.stdout.subarray(0, maxBytes);
}

function hasCommits(gitDir) {
  return git(gitDir, ['rev-parse', '--verify', '--quiet', 'HEAD^{commit}'], { timeout: 30000 }).ok;
}

function isLocalRepo(dir) {
  return fs.existsSync(path.join(dir, '.git')) || (fs.existsSync(path.join(dir, 'HEAD')) && fs.existsSync(path.join(dir, 'objects')));
}

module.exports = {
  gitEnv, HARDEN, git, gitAvailable, cloneBare, readHistory, addUnseenObjects, readHead, readTree,
  objectSizes, readBlobs, readOneBlob, hasCommits, isLocalRepo,
};
