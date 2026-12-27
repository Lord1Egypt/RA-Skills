// Turns one session's event lines into a readable record. Plain rules, no model call.
import path from 'node:path';
import fs from 'node:fs';
import { clip, sha, readText, readJson, writeFile, writeJson } from './util.mjs';
import { liveFile, readLive, toMarkdown } from './store.mjs';

const LOOKING = new Set(['ls', 'cat', 'head', 'tail', 'less', 'more', 'grep', 'egrep', 'rg', 'ag', 'find', 'fd', 'cd', 'pwd', 'echo', 'printf',
  'which', 'type', 'wc', 'sort', 'uniq', 'cut', 'awk', 'sed', 'jq', 'tree', 'stat', 'file', 'du', 'df', 'ps', 'env', 'export', 'sleep', 'true', 'test', '[', 'date', 'diff', 'mkdir', 'touch', 'clear', 'history', 'man', 'whoami', 'read']);
const GIT_LOOKING = /^git\s+(?:-\S+\s+)*(?:status|log|diff|show|branch|remote|blame|ls-files|rev-parse|fetch|stash list|add|config)\b/;

export const segments = (command) => String(command).split(/&&|\|\||;|\n|\|/).map((s) => s.trim().replace(/^(?:\w+=\S*\s+)+/, '')).filter(Boolean);

// Reading around is noise. Builds, tests, installs, commits and scripts are worth a line.
export const worthKeeping = (command) => segments(command).some((s) => !LOOKING.has(path.basename(s.split(/\s+/)[0])) && !GIT_LOOKING.test(s));

// The same command typed slightly differently should count as the same command.
export const commandKey = (command) => {
  const core = segments(command).filter((s) => !LOOKING.has(path.basename(s.split(/\s+/)[0])) && !GIT_LOOKING.test(s));
  return (core[0] || String(command)).replace(/\s+\d?>&?\s*\S+/g, '').replace(/\s+/g, ' ').trim();
};
const family = (key) => key.split(' ').slice(0, 2).join(' ');

export function findCommit(command, output) {
  if (!/\bgit\b[^|;&]*\bcommit\b/.test(command)) return null;
  const m = /^\[[^\]\n]*?\b([0-9a-f]{7,40})\]\s+(.+)$/m.exec(output || '');
  return m && { hash: m[1], subject: m[2] };
}

// The line of an error output that says the most.
export function errorLine(text) {
  const lines = String(text || '').slice(0, 50_000).split('\n').map((l) => l.trim()).filter((l) => l && !/^(?:Exit code \d+|\^+|at |npm (?:ERR!|error)\s*$|throw )/.test(l));
  const plain = lines.filter((l) => !/^(?:>|node:|triggerUncaught|Traceback|File "|\{|\})/.test(l));
  return plain.find((l) => /^(?:\w+\.)*\w*(?:Error|Exception|Panic|Failure)\b(?:\s*\[[^\]]+\])?: \S/.test(l)) // AssertionError: ..., ValueError: ...
    || plain.find((l) => /\berror(?:\[?\s?[A-Z]+\d+\]?)?: \S|\berror [A-Z]+\d+|^--- FAIL|^E\s{2,}\S|panicked at/i.test(l))     // compilers and test runners
    || plain.find((l) => /(?:error|exception|failed|failure|cannot|not found|denied|expected|undefined|\u2716|\u2717|FAIL)\b/i.test(l))
    || plain.at(-1) || lines.at(-1) || '';
}

function firstSentence(text) {
  const plain = clip(text, 400);
  return clip(/^(.{12,}?[.!?])(?:\s|$)/.exec(plain)?.[1] || plain, 90);
}

export function summarise(events) {
  const seen = new Set();
  const list = events.filter((e) => {
    if (!e.id) return true;
    const key = `${e.k}:${e.id}:${e.file || ''}`;
    return seen.has(key) ? false : seen.add(key);
  });
  const files = new Map();
  const runs = new Map();
  const asks = [], commits = [], fixes = [];
  let branch = null, reply = '', main = '';

  for (const e of list) {
    if (e.branch) branch = e.branch;
    if (e.k === 'ask' && e.text) asks.push(e.text);
    if (e.k === 'reply' && e.text) reply = e.text;
    if (e.k === 'commit') commits.push(e);
    // The request that led to the first change names the session better than an opening "where were we?"
    if ((e.k === 'edit' || e.k === 'commit') && !main) main = asks.at(-1) || ' ';
    if (e.k === 'edit') {
      const f = files.get(e.file) || { file: e.file, edits: 0, add: 0, del: 0, created: false };
      f.edits += 1; f.add += e.add || 0; f.del += e.del || 0; f.created ||= Boolean(e.created);
      files.set(e.file, f);
      for (const r of runs.values()) if (r.failing) r.touched.add(e.file);
    }
    if (e.k === 'run') {
      const key = commandKey(e.cmd);
      const r = runs.get(key) || { cmd: key, ok: 0, failed: 0, failing: false, error: '', touched: new Set() };
      if (e.ok) {
        r.ok += 1;
        // A pass also settles earlier failures of the same tool, such as one test file and then the whole suite.
        for (const other of [r, ...runs.values()]) {
          if (!other.failing || (other !== r && family(other.cmd) !== family(key))) continue;
          other.failing = false;
          fixes.push({ cmd: other.cmd, error: other.error, files: [...other.touched] });
          other.touched = new Set();
        }
      } else {
        r.failed += 1;
        if (!r.failing) r.touched = new Set();
        r.failing = true;
        r.error = e.err || r.error;
      }
      runs.set(key, r);
    }
  }
  const wordy = (a) => a.trim().split(/\s+/).length >= 4;
  const titleAsk = wordy(main) ? main : asks.find(wordy) || asks[0];
  return {
    branch, asks, reply, commits, fixes,
    files: [...files.values()],
    runs: [...runs.values()],
    failing: [...runs.values()].filter((r) => r.failing && !/^git\b/.test(r.cmd)), // "nothing to commit" is not a loose end
    title: titleAsk ? firstSentence(titleAsk) : commits[0]?.subject || (files.size ? `Edited ${[...files.keys()][0]}` : ''),
    started: list[0]?.at, updated: list.at(-1)?.at,
    empty: !files.size && !runs.size && !commits.length && !(asks.length && reply),
  };
}

const tick = (s) => `\`${String(s).replace(/`/g, "'")}\``;
const few = (list, max, line) => [...list.slice(0, max).map(line), ...(list.length > max ? [`- and ${list.length - max} more`] : [])];

export function bodyOf(s) {
  const out = [`# ${s.title || 'Untitled session'}`];
  const section = (title, lines) => { if (lines.length) out.push('', `## ${title}`, ...lines); };
  section('Asked', few(s.asks, 12, (a) => `- ${clip(a, 240)}`));
  section('Changed', few(s.files, 25, (f) => `- ${tick(f.file)}${f.created ? ' new' : ''}${f.add || f.del ? ` (+${f.add} -${f.del})` : ''}`));
  section('Fixed', few(s.fixes, 8, (f) => `- ${tick(clip(f.cmd, 120))} failed${f.error ? ` with "${clip(f.error, 160)}"` : ''}, then passed${f.files.length ? ` after changes to ${f.files.slice(0, 4).map(tick).join(', ')}` : ''}`));
  section('Still failing', few(s.failing, 5, (r) => `- ${tick(clip(r.cmd, 120))}${r.error ? `: "${clip(r.error, 160)}"` : ''}`));
  section('Commits', few(s.commits, 12, (c) => `- ${c.hash} ${clip(c.subject, 120)}`));
  const plain = s.runs.filter((r) => !r.failing && !s.fixes.some((f) => f.cmd === r.cmd) && !/^git\b/.test(r.cmd));
  section('Ran', few(plain, 8, (r) => `- ${tick(clip(r.cmd, 120))}`));
  if (s.reply) section('Left off', [trimReply(s.reply)]);
  return out.join('\n');
}

export function trimReply(text, max = 900) {
  const tidy = String(text).replace(/```[\s\S]*?(?:```|$)/g, '(code left out)').replace(/^#+\s*/gm, '').replace(/\n{3,}/g, '\n\n').trim();
  if (tidy.length <= max) return tidy;
  const cut = tidy.slice(0, max);
  const at = Math.max(cut.lastIndexOf('\n'), cut.lastIndexOf('. ') + 1);
  return `${cut.slice(0, at > max / 2 ? at : max).trim()} …`;
}

// Rewrites this session's file. A file someone edited or deleted by hand is theirs: later events start a new one.
export function writeSession(project, session) {
  const events = readLive(project, session);
  if (!events.length) return null;
  const stateFile = liveFile(project, session, 'state.json');
  const state = { part: 0, from: 0, upto: 0, file: null, hash: null, ...readJson(stateFile, {}) };
  const dir = path.join(project.dir, 'sessions');
  const touched = state.file && sha(readText(path.join(dir, state.file)) ?? '') !== state.hash;
  if (touched) Object.assign(state, { part: state.part + 1, from: state.upto, file: null, hash: null });

  const s = summarise(events.slice(state.from));
  if (s.empty) { if (touched) writeJson(stateFile, state); return null; }
  let id, name = state.file;
  for (;; state.part += 1) {
    id = `s-${sha(`${session}/${state.part}`).slice(0, 6)}`;
    if (name) break;
    const candidate = `${String(s.started).slice(0, 10)}-${id}.md`;
    if (!fs.existsSync(path.join(dir, candidate))) { name = candidate; break; }
  }
  const text = toMarkdown({
    id, session, started: s.started, updated: s.updated, branch: s.branch,
    files: s.files.slice(0, 40).map((f) => f.file),
    failing: s.failing.length ? s.failing.map((r) => clip(r.cmd, 120)).slice(0, 5) : null,
  }, bodyOf(s));
  writeFile(path.join(dir, name), text);
  writeJson(stateFile, { ...state, file: name, hash: sha(text), upto: events.length });
  return { id, file: path.join(dir, name) };
}
