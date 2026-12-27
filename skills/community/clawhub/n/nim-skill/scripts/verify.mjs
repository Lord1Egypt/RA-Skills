#!/usr/bin/env node
// nim-skill: run a project's real checks and report what passed.
// No dependencies and no network calls. It runs only the commands given with
// --cmd, or the project's own typecheck/lint/test commands.
//
//   verify.mjs run [--cmd "<command>"]... [--timeout <seconds>]
//   verify.mjs status
//
// Exit codes: 0 verified · 1 failed, stale or no result · 2 no checks or bad usage

import { spawn, spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, lstatSync, readFileSync, readlinkSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const TAIL_LINES = 40;
const MAX_OUTPUT = 200_000;
const EMPTY_TREE = '4b825dc642cb6eb9a060e54bf8d69288fbee4904';
const NO_TESTS = /\bno tests? (?:found|ran|to run|were run)|\bcollected 0 items\b|\bran 0 tests\b|^\W*tests:?\s+0\s*$/im;
const TEST_FILE = /(^|\/)(tests?|__tests__|spec)\/|[._-](test|spec)\.[a-z]+$|(^|\/)test_[^/]+\.py$/i;

function git(args) {
  const res = spawnSync('git', args, { encoding: 'utf8', maxBuffer: 512 * 1024 * 1024 });
  return res.status === 0 ? res.stdout : null;
}

/** Hash of the commit, tracked changes and untracked files, or null outside Git. */
function fingerprint() {
  const root = git(['rev-parse', '--show-toplevel'])?.trim();
  if (!root) return null;
  const base = git(['rev-parse', '--verify', '--quiet', 'HEAD'])?.trim() || EMPTY_TREE;
  const diff = git(['-C', root, 'diff', '--binary', '--no-ext-diff', base]);
  const untracked = git(['-C', root, 'ls-files', '--others', '--exclude-standard', '-z']);
  if (diff === null || untracked === null) return null;
  const hash = createHash('sha256').update(base).update('\0').update(diff);
  for (const file of untracked.split('\0').filter(Boolean).sort()) {
    const path = join(root, file);
    hash.update('\0').update(file).update('\0');
    try {
      const stat = lstatSync(path);
      if (stat.isSymbolicLink()) hash.update(readlinkSync(path));
      else if (stat.isFile()) hash.update(readFileSync(path));
    } catch {
      hash.update('unreadable');
    }
  }
  return hash.digest('hex');
}

function receiptPath() {
  const dir = git(['rev-parse', '--absolute-git-dir'])?.trim();
  return dir ? join(dir, 'nim-skill-verify.json') : null;
}

function changedTests() {
  const tracked = git(['diff', '--name-only', 'HEAD']) ?? '';
  return tracked.split('\n').filter((file) => TEST_FILE.test(file));
}

function detectChecks() {
  if (existsSync('package.json')) {
    let scripts = {};
    try {
      scripts = JSON.parse(readFileSync('package.json', 'utf8')).scripts ?? {};
    } catch {
      console.error('Could not read package.json; pass --cmd instead.');
    }
    const runner = existsSync('pnpm-lock.yaml') ? 'pnpm' : existsSync('yarn.lock') ? 'yarn'
      : existsSync('bun.lock') || existsSync('bun.lockb') ? 'bun' : 'npm';
    const found = ['typecheck', 'lint', 'test']
      .filter((name) => scripts[name] && !/no test specified/.test(scripts[name]))
      .map((name) => `${runner} run ${name}`);
    if (found.length) return found;
  }
  if (existsSync('go.mod')) return ['go test ./...'];
  if (existsSync('Cargo.toml')) return ['cargo test'];
  if (['pytest.ini', 'pyproject.toml', 'tox.ini'].some((f) => existsSync(f)) && existsSync('tests')) return ['python3 -m pytest'];
  return [];
}

function runCheck(command, timeoutMs) {
  return new Promise((done) => {
    const started = Date.now();
    const posix = process.platform !== 'win32';
    // CI=1 keeps test runners out of watch mode. The process group lets a
    // timeout stop the whole command, not just its shell.
    const child = spawn(command, { shell: true, detached: posix, stdio: ['ignore', 'pipe', 'pipe'], env: { ...process.env, CI: process.env.CI ?? '1' } });
    let output = '';
    let timedOut = false;
    const collect = (chunk) => { output = (output + chunk).slice(-MAX_OUTPUT); };
    child.stdout.setEncoding('utf8').on('data', collect);
    child.stderr.setEncoding('utf8').on('data', collect);
    const kill = () => {
      try { posix ? process.kill(-child.pid, 'SIGKILL') : child.kill('SIGKILL'); } catch { /* already exited */ }
    };
    const timer = setTimeout(() => { timedOut = true; kill(); }, timeoutMs);
    const finish = (code, signal) => {
      clearTimeout(timer);
      done({ command, code, signal, timedOut, ok: code === 0 && !timedOut, seconds: (Date.now() - started) / 1000, output });
    };
    child.on('error', (error) => { output += error.message; finish(null, null); });
    child.on('close', finish);
  });
}

async function run(commands, timeoutMs) {
  const checks = commands.length ? commands : detectChecks();
  if (!checks.length) {
    console.log('NO CHECKS: nothing was run. Pass a command that proves the change with --cmd.');
    return 2;
  }
  const before = fingerprint();
  const results = [];
  for (const command of checks) {
    const result = await runCheck(command, timeoutMs);
    results.push(result);
    const why = result.timedOut ? `timed out after ${timeoutMs / 1000}s` : result.code === null ? `stopped by ${result.signal ?? 'an error'}` : `exit ${result.code}`;
    console.log(`${result.ok ? 'PASS' : 'FAIL'}  ${command}  (${why}, ${result.seconds.toFixed(1)}s)`);
    if (!result.ok) console.log(result.output.trimEnd().split('\n').slice(-TAIL_LINES).map((line) => `  | ${line}`).join('\n'));
    if (result.ok && NO_TESTS.test(result.output)) console.log('WARNING: the output suggests that zero tests ran.');
  }
  const after = fingerprint();
  if (before !== after) console.log('WARNING: the checks changed files in the working tree.');
  const tests = changedTests();
  if (tests.length) console.log(`NOTE: test files changed since the last commit: ${tests.join(', ')}`);

  const ok = results.every((result) => result.ok);
  const path = receiptPath();
  if (path && after) {
    const receipt = { ok, fingerprint: after, at: new Date().toISOString(), checks: results.map(({ command, code, ok: passed }) => ({ command, code, ok: passed })) };
    writeFileSync(path, `${JSON.stringify(receipt, null, 2)}\n`);
  }
  const passed = results.filter((result) => result.ok).length;
  console.log(`${ok ? 'VERIFIED' : 'NOT VERIFIED'}: ${passed} of ${results.length} checks passed.`);
  return ok ? 0 : 1;
}

function status() {
  const path = receiptPath();
  if (!path) {
    console.log('NO RESULT: not a Git repository, so results are not saved. Run the checks again.');
    return 1;
  }
  let receipt;
  try {
    receipt = JSON.parse(readFileSync(path, 'utf8'));
  } catch {
    console.log('NO RESULT: no checks have been recorded here.');
    return 1;
  }
  const names = receipt.checks.map((check) => check.command).join(', ');
  if (receipt.fingerprint !== fingerprint()) {
    console.log(`STALE: files changed since the checks ran at ${receipt.at}. Run them again.`);
    return 1;
  }
  console.log(`${receipt.ok ? 'VERIFIED' : 'NOT VERIFIED'}: ${names} (${receipt.at}), and no files have changed since.`);
  return receipt.ok ? 0 : 1;
}

function usage(message) {
  console.error(`${message}\nUsage: verify.mjs run [--cmd "<command>"]... [--timeout <seconds>] | verify.mjs status`);
  return 2;
}

async function main([action, ...args]) {
  if (action === 'status' && !args.length) return status();
  if (action !== 'run') return usage('Expected "run" or "status".');
  const commands = [];
  let timeout = 600;
  for (let i = 0; i < args.length; i += 2) {
    const value = args[i + 1];
    if (args[i] === '--cmd' && value?.trim()) commands.push(value);
    else if (args[i] === '--timeout' && Number(value) > 0) timeout = Number(value);
    else return usage(`Bad argument: ${args[i]}`);
  }
  return run(commands, timeout * 1000);
}

process.exitCode = await main(process.argv.slice(2));
