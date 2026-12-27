#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';

const HEADINGS = ['Status', 'What changed', 'Verification', 'Assumptions', 'Found along the way'];
const STATUS = /^(DONE|DONE_WITH_CONCERNS: \S.*|NEEDS_CONTEXT: \S.*|BLOCKED: \S.*)$/;
const TAG = /\s[—-]\s*(verified|assumed \(.+\)|not run(: \S.*| \(.+\))?)\s*$/;
const SCRATCH = ['.claude/goal-runner/', '.claude/autopilot/', '.claude/handoffs/', '.claude/design-briefs/', '.claude/worktrees/'];

const USAGE = `usage:
  check-run.mjs snapshot <out.json> [--repo <dir>]
  check-run.mjs report <task-N-report.md> [--since <snapshot.json>] [--repo <dir>]
  check-run.mjs next <progress.md>`;
const fail = (message, code = 2) => {
  process.stderr.write(`${message}\n`);
  process.exit(code);
};

const args = process.argv.slice(2);
const opt = (name) => {
  const i = args.indexOf(name);
  if (i < 0) return undefined;
  const value = args[i + 1];
  if (value === undefined || value.startsWith('--')) fail(USAGE);
  args.splice(i, 2);
  return value;
};
const repoArg = opt('--repo');
const since = opt('--since');
const [command, target, ...rest] = args;
if (!['snapshot', 'report', 'next'].includes(command) || target === undefined || rest.length > 0) fail(USAGE);

const read = (file) => {
  try {
    return fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n');
  } catch (error) {
    return fail(`check-run: cannot read ${file}: ${error.code ?? error.message}`);
  }
};

const git = (cwd, ...gitArgs) => {
  const run = spawnSync('git', gitArgs, { cwd, encoding: 'utf8' });
  return run.status === 0 ? run.stdout : undefined;
};
const repoTop = () => {
  const repo = path.resolve(repoArg ?? process.cwd());
  const top = git(repo, 'rev-parse', '--show-toplevel')?.trim();
  return top ?? fail(`check-run: ${repo} is not a git work tree`);
};
const treeState = (top) => {
  const files = {};
  for (const line of (git(top, 'status', '--porcelain', '--untracked-files=all') ?? '').split('\n')) {
    if (line.length < 4) continue;
    const file = line.slice(3).split(' -> ').pop().replace(/^"|"$/g, '');
    if (SCRATCH.some((dir) => file.startsWith(dir))) continue;
    const full = path.join(top, file);
    files[file] = fs.existsSync(full) && fs.statSync(full).isFile() ? crypto.createHash('sha1').update(fs.readFileSync(full)).digest('hex') : 'deleted';
  }
  return { head: git(top, 'rev-parse', 'HEAD')?.trim() ?? null, files };
};

if (command === 'snapshot') {
  const state = treeState(repoTop());
  const out = path.resolve(target);
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(`${out}.tmp`, `${JSON.stringify(state, null, 2)}\n`);
  fs.renameSync(`${out}.tmp`, out);
  process.stdout.write(`snapshot: ${Object.keys(state.files).length} dirty file(s) at ${state.head?.slice(0, 7) ?? 'no commit'} → ${target}\n`);
  process.exit(0);
}

if (command === 'next') {
  const lines = read(target).split('\n').map((line) => line.trim()).filter((line) => /^Task \d+: /.test(line));
  if (lines.length === 0) {
    process.stdout.write('next: no task in flight (the ledger has no Task lines)\n');
    process.exit(0);
  }
  const last = lines.at(-1);
  const task = /^Task (\d+): /.exec(last)[1];
  const events = lines.filter((line) => line.startsWith(`Task ${task}: `)).map((line) => line.slice(`Task ${task}: `.length));
  const event = events.at(-1);
  const fixRounds = events.filter((e) => /^fix round\b/.test(e)).length;
  const lastWrite = events.findLastIndex((e) => /^(coded|fix round)\b/.test(e));
  const failedChecks = events.slice(lastWrite + 1).filter((e) => /^report check FAIL\b/.test(e)).length;
  const blockers = Number(/^reviewed \((\d+) blockers?\)/.exec(event)?.[1]);
  let step;
  if (/^(complete|BLOCKED)\b/.test(event)) step = null;
  else if (/^started\b/.test(event)) step = 'code';
  else if (/^(coded|fix round)\b/.test(event)) step = 'report check';
  else if (/^report check PASS\b/.test(event)) step = 'review';
  else if (/^report check FAIL\b/.test(event)) step = failedChecks >= 3 ? 'BLOCKED (the report failed its check after two corrections)' : `report correction ${failedChecks}/2`;
  else if (blockers === 0) step = 'regression';
  else if (blockers > 0) step = fixRounds >= 2 ? 'BLOCKED (two fix rounds spent, blockers remain)' : `fix round ${fixRounds + 1}/2`;
  else if (/^regression\b/.test(event)) step = 'close-out';
  else {
    process.stdout.write(`resume: Task ${task} at an unknown step (last: "${last}") — re-derive it from git and the run directory\n`);
    process.exit(3);
  }
  if (step === null) process.stdout.write(`next: no task in flight (last: "${last}")\n`);
  else process.stdout.write(`resume: Task ${task} at ${step} (last: "${last}")\n`);
  process.exit(0);
}

const text = read(target);
const problems = [];
const problem = (where, what) => problems.push(`${where}: ${what}`);
const sections = new Map();
let current;
let inFence = false;
for (const line of text.split('\n')) {
  if (/^\s*(```|~~~)/.test(line)) inFence = !inFence;
  const heading = !inFence && /^## (.+?)\s*$/.exec(line);
  if (heading) sections.set((current = heading[1]), []);
  else if (current !== undefined) sections.get(current).push(line);
}
for (const name of HEADINGS) if (!sections.has(name)) problem(name, `heading "## ${name}" is missing`);
const body = (name) => (sections.get(name) ?? []).filter((line) => line.trim() !== '');
const isNone = (name) => body(name).length === 1 && /^_?none\.?_?$/i.test(body(name)[0].replace(/^- /, '').trim());

const status = (body('Status')[0] ?? '').trim();
if (sections.has('Status') && !STATUS.test(status)) problem('Status', `"${status}" is not DONE, DONE_WITH_CONCERNS: …, NEEDS_CONTEXT: … or BLOCKED: …`);
const kind = status.split(':')[0];

const verification = body('Verification').filter((line) => /^\s*[-*] /.test(line));
const unverified = [];
verification.forEach((line, i) => {
  const tag = TAG.exec(line);
  if (!tag) return problem('Verification', `line ${i + 1} ends without a tag (verified / assumed (…) / not run): ${line.trim().slice(0, 80)}`);
  if (tag[1] === 'verified' && !/`[^`]+`/.test(line)) problem('Verification', `line ${i + 1} is verified but quotes no output in backticks`);
  if (tag[1] !== 'verified') unverified.push(i + 1);
});
if (['DONE', 'DONE_WITH_CONCERNS'].includes(kind) && verification.length === 0) problem('Verification', `status ${kind} with no verification lines`);
if (kind === 'DONE' && unverified.length > 0) problem('Status', `is DONE but verification line(s) ${unverified.join(', ')} are not verified; say DONE_WITH_CONCERNS and name them`);

if (!isNone('Assumptions')) {
  body('Assumptions')
    .filter((line) => line.trim().startsWith('|'))
    .slice(2)
    .forEach((line, i) => {
      const cells = line.trim().replace(/^\||\|$/g, '').split('|').map((cell) => cell.trim());
      if (!/[\w./-]+:\d+/.test(cells[2] ?? '') && !/no precedent found/i.test(cells[2] ?? '')) problem('Assumptions', `row ${i + 1} cites no file:line and does not say "no precedent found"`);
    });
}

const listed = new Set();
for (const line of body('What changed')) {
  const file = /^\s*[-*] `([^`]+)`/.exec(line)?.[1];
  if (file) listed.add(file.replace(/^\.\//, ''));
}
if (['DONE', 'DONE_WITH_CONCERNS'].includes(kind) && listed.size === 0) problem('What changed', `status ${kind} lists no changed file`);

const top = repoTop();
const now = treeState(top);
let note;
if (since !== undefined) {
  let before;
  try {
    before = JSON.parse(read(since));
  } catch {
    fail(`check-run: ${since} is not a snapshot written by "check-run.mjs snapshot"`);
  }
  if (before.head !== now.head) problem('Git', `HEAD moved from ${before.head?.slice(0, 7)} to ${now.head?.slice(0, 7)} during the task; the coder never commits`);
  const changed = new Set();
  for (const [file, hash] of Object.entries(now.files)) if (before.files[file] !== hash) changed.add(file);
  for (const file of Object.keys(before.files)) if (!(file in now.files)) changed.add(file);
  for (const file of changed) if (!listed.has(file)) problem('What changed', `${file} changed during the task but is not listed`);
  for (const file of listed) if (!changed.has(file)) problem('What changed', `${file} is listed but did not change during the task`);
  note = `${changed.size} file(s) changed since the snapshot`;
} else {
  for (const file of listed) if (!(file in now.files)) problem('What changed', `${file} is listed but has no change in the tree`);
  note = 'listed files checked against the tree (no snapshot: unlisted changes not attributable)';
}

if (problems.length === 0) {
  process.stdout.write(`report-check: PASS (${note})\n`);
  process.exit(0);
}
process.stdout.write(`report-check: FAIL (${problems.length} problem${problems.length === 1 ? '' : 's'})\n${problems.map((p) => `- ${p}`).join('\n')}\n`);
process.exit(1);
