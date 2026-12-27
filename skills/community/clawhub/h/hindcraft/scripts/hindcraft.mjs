#!/usr/bin/env node
// Command line for people and for the skill.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { config, setConfig, configPath, home, projectFor, allProjects, saveProjectMeta, isOff, readText, writeFile, clip, day } from './util.mjs';
import { everything, notes, sessions, saveNote, removeRecord, removeLive, liveNames, liveFile, driftText, ownFiles, ownProject, removeOwn, KINDS } from './store.mjs';
import { search, snippet, parseWhen } from './search.mjs';
import { buildBrief } from './brief.mjs';
import { pathGuard, scrub } from './privacy.mjs';
import { writePage } from './page.mjs';

const HELP = `hindcraft: memory for your coding agent, kept as plain files

Look
  search <words> [--kind K] [--file PATH] [--since 7d] [--limit N] [--all]
  list [--since 7d] [--all]       newest first
  show <id>... [--all]            print records in full
  brief                           what the next session will be told
  page [--all]                    write a page you can open in a browser
  status                          what is on, where it is, how much there is

Keep
  save "<text>" --kind ${KINDS.join('|')}
       [--files a,b] [--pin] [--replaces id,id]
  pin <id> | unpin <id>

Remove (each shows what would go, and does it only with --yes)
  forget <id>...
  forget --match "<text>" | --since 2h | --before 2026-01-31 | --project | --everything
  redact "<text>"                 blank a phrase out of every record; use - to read it from stdin

Switch
  pause [--everywhere] | resume [--everywhere]
  hooks on|off|status [--project]  only for installs without the plugin

Options work anywhere. --all covers every project; otherwise it is the project you are in.`;

const FLAGS = { kind: 1, file: 1, files: 1, since: 1, before: 1, limit: 1, match: 1, replaces: 1, all: 0, pin: 0, yes: 0, project: 0, everything: 0, everywhere: 0, help: 0 };

function parse(argv) {
  const opts = {}, rest = [];
  for (let i = 0; i < argv.length; i += 1) {
    const m = /^--([a-z]+)(?:=([\s\S]*))?$/.exec(argv[i]);
    if (!m) { rest.push(argv[i]); continue; }
    if (!(m[1] in FLAGS)) throw new Error(`Unknown option --${m[1]}. Run with --help to see them all.`);
    if (!FLAGS[m[1]]) { opts[m[1]] = true; continue; }
    const value = m[2] ?? argv[++i];
    if (value === undefined) throw new Error(`--${m[1]} needs a value.`);
    opts[m[1]] = value;
  }
  return { opts, rest };
}

const print = (text) => process.stdout.write(text + '\n');
const splitList = (text) => String(text || '').split(',').map((s) => s.trim()).filter(Boolean);

function line(record, project, matched = []) {
  const flags = [record.pinned && 'pinned', record.replaced_by && `replaced by ${record.replaced_by}`, project && driftText(record, project)].filter(Boolean).join('; ');
  const extra = record.type === 'session' && matched.length ? clip(snippet(record, matched), 140) : '';
  return `${record.id}  ${day(record.when).padEnd(12)}  ${(record.type === 'note' ? record.kind : 'session').padEnd(10)}  ${clip(record.type === 'note' ? record.body : record.title, 150)}${flags ? `  (${flags})` : ''}${extra ? `\n${' '.repeat(36)}${extra}` : ''}`;
}

function settingsFile(projectOnly, project) {
  if (projectOnly) return path.join(project.top, '.claude', 'settings.local.json');
  return path.join(process.env.CLAUDE_CONFIG_DIR || path.join(os.homedir(), '.claude'), 'settings.json');
}

const HOOK = path.join(path.dirname(fileURLToPath(import.meta.url)), 'hook.mjs');
const isOurs = (h) => /hindcraft[\\/]scripts[\\/]hook\.mjs$/.test(h?.args?.[0] || '');

function loadSettings(file) {
  const text = readText(file);
  if (text === null) return {};
  try { return JSON.parse(text); } catch { throw new Error(`${file} is not valid JSON, so it was left alone. Fix it first.`); }
}

function withoutOurs(settings) {
  const hooks = {};
  for (const [event, groups] of Object.entries(settings.hooks || {})) {
    const kept = (Array.isArray(groups) ? groups : []).map((g) => ({ ...g, hooks: (g.hooks || []).filter((h) => !isOurs(h)) })).filter((g) => g.hooks.length);
    if (kept.length) hooks[event] = kept;
  }
  const { hooks: _, ...others } = settings;
  return Object.keys(hooks).length ? { ...others, hooks } : others;
}

function hooksCommand(action, opts, project) {
  const file = settingsFile(opts.project, project);
  const settings = loadSettings(file);
  const present = Object.values(settings.hooks || {}).flat().some((g) => g?.hooks?.some(isOurs));
  if (action === 'status' || !action) return print(`Hooks are ${present ? 'on' : 'off'} in ${file}.`);
  if (action !== 'on' && action !== 'off') throw new Error('Use hooks on, hooks off or hooks status.');
  if (action === 'off' && !present) return print(`No hindcraft hooks in ${file}.`);
  const next = withoutOurs(settings);
  if (action === 'on') {
    next.hooks ||= {};
    const entry = (matcher) => ({ ...(matcher && { matcher }), hooks: [{ type: 'command', command: process.execPath, args: [HOOK, 'settings'], timeout: 10 }] });
    for (const event of ['SessionStart', 'UserPromptSubmit', 'PostToolUse', 'PostToolUseFailure', 'Stop', 'SessionEnd']) {
      next.hooks[event] = [...(next.hooks[event] || []), entry(event.startsWith('PostTool') ? 'Edit|Write|MultiEdit|NotebookEdit|Bash' : '')];
    }
  }
  if (readText(file) !== null) fs.copyFileSync(file, `${file}.before-hindcraft`);
  const mode = fs.statSync(file, { throwIfNoEntry: false })?.mode;
  writeFile(file, JSON.stringify(next, null, 2) + '\n');
  if (mode) fs.chmodSync(file, mode);
  return print(action === 'on'
    ? `Hooks added to ${file}. New sessions will be recorded.`
    : `Hooks removed from ${file}. Your notes are still in ${home()}.`);
}

const few = (names) => names.slice(0, 5).join(', ') + (names.length > 5 ? ` and ${names.length - 5} more` : '');

function forget(opts, rest, project) {
  if (opts.everything) {
    const own = ownFiles();
    const others = few(own.kept);
    if (!own.files.length) {
      if (opts.yes) removeOwn(own); // empty folders, if any
      return print(`hindcraft has nothing in ${own.base}, so nothing was deleted.`);
    }
    if (!opts.yes) return print(`This deletes everything hindcraft wrote in ${own.base}: ${own.records} record${own.records === 1 ? '' : 's'} in ${own.projects} project(s), its settings and its working files.${others ? ` Not written by hindcraft, so they stay: ${others}.` : ''} Add --yes to do it.`);
    if (removeOwn(own)) return print(`Deleted ${own.base}.`);
    return print(`Deleted everything hindcraft wrote in ${own.base}. The folder is still there${others ? ` because it holds other files: ${others}` : ''}.`);
  }
  if (opts.project) {
    const own = ownProject(project.dir);
    if (!own?.files.length) {
      if (own && opts.yes) removeOwn(own);
      return print(`hindcraft has nothing about "${project.name}", so nothing was deleted.`);
    }
    const others = few(own.kept.map((f) => path.relative(project.dir, f)));
    if (!opts.yes) return print(`This deletes everything hindcraft wrote about "${project.name}": ${own.records} record${own.records === 1 ? '' : 's'} and its working files in ${project.dir}.${others ? ` Not written by hindcraft, so they stay: ${others}.` : ''} Add --yes to do it.`);
    removeOwn(own);
    return print(`Deleted everything hindcraft wrote about "${project.name}".${others ? ` Other files are still in ${project.dir}: ${others}.` : ''}`);
  }
  if (!rest.length && !opts.match && !opts.since && !opts.before) throw new Error('Say what to forget: ids, --match, --since, --before, --project or --everything.');
  const scope = opts.all ? allProjects() : [project];
  const since = opts.since && parseWhen(opts.since), before = opts.before && parseWhen(opts.before);
  const needle = opts.match?.toLowerCase();
  const found = scope.flatMap((p) => everything(p).filter((r) => (!rest.length || rest.includes(r.id))
    && (!needle || readText(r.file).toLowerCase().includes(needle))
    && (!since || Date.parse(r.when) >= since) && (!before || Date.parse(r.when) < before)).map((r) => ({ p, r })));
  const missing = rest.filter((id) => !found.some(({ r }) => r.id === id));
  if (missing.length) throw new Error(`No record ${missing.join(', ')}. Nothing was deleted.`);
  // Event lines can hold a phrase that never made it into a session file.
  const loose = needle ? scope.flatMap((p) => liveNames(p).filter((s) => readText(liveFile(p, s))?.toLowerCase().includes(needle)).map((s) => ({ p, s }))) : [];
  if (!found.length && !loose.length) return print('Nothing matches, so nothing was deleted.');
  if (!opts.yes) return print(`${found.map(({ p, r }) => line(r, p)).join('\n')}\nThis would delete ${found.length} record${found.length === 1 ? '' : 's'}${loose.length ? ` and the working log of ${loose.length} session${loose.length === 1 ? '' : 's'}` : ''}. Add --yes to do it.`);
  for (const { p, r } of found) removeRecord(p, r);
  for (const { p, s } of loose) removeLive(p, s);
  return print(`Deleted ${found.length} record${found.length === 1 ? '' : 's'}${loose.length ? ' and the matching working logs' : ''}.`);
}

function redact(phrase, opts) {
  const needle = (phrase === '-' ? fs.readFileSync(0, 'utf8') : phrase || '').trim();
  if (needle.length < 3) throw new Error('Give at least three characters to blank out.');
  // The working logs are JSON, so look for the escaped spelling there too.
  const spellings = [...new Set([needle, JSON.stringify(needle).slice(1, -1)])];
  const files = [];
  for (const p of allProjects()) {
    for (const folder of ['sessions', 'notes', 'live']) {
      const dir = path.join(p.dir, folder);
      for (const n of fs.existsSync(dir) ? fs.readdirSync(dir) : []) {
        const text = readText(path.join(dir, n));
        if (text && spellings.some((s) => text.includes(s))) files.push({ file: path.join(dir, n), text });
      }
    }
  }
  const page = path.join(home(), 'page.html');
  if (!files.length) return print('That phrase is not in any record.');
  if (!opts.yes) return print(`It appears in ${files.length} file${files.length === 1 ? '' : 's'}. Add --yes to replace it with [removed].`);
  for (const { file, text } of files) writeFile(file, spellings.reduce((t, s) => t.split(s).join('[removed]'), text));
  fs.rmSync(page, { force: true }); // a copy made earlier
  return print(`Blanked out in ${files.length} file${files.length === 1 ? '' : 's'}.`);
}

function setPin(id, pinned, project) {
  const note = notes(project).find((n) => n.id === id);
  if (!note) throw new Error(`No note ${id} here. Only saved notes can be pinned.`);
  const text = readText(note.file).replace(/^pinned: .*\r?\n/m, '');
  writeFile(note.file, pinned ? text.replace(/^(id: .*\r?\n)/m, '$1pinned: true\n') : text);
  print(`${id} ${pinned ? 'will always be shown first' : 'is no longer pinned'}.`);
}

function status(project) {
  const settings = config();
  const off = isOff(project, settings) || (pathGuard(project, settings).whole && 'excluded by .hindcraftignore');
  const n = notes(project).length, s = sessions(project).length;
  print([
    `Project    ${project.name} (${project.root})`,
    `Recording  ${off ? `off: ${off}` : 'on, whenever its hooks run'}`,
    `Kept       ${n} note${n === 1 ? '' : 's'}, ${s} session${s === 1 ? '' : 's'}; ${allProjects().length} project(s) in all`,
    `Folder     ${project.dir}`,
    `Settings   ${configPath()} ${JSON.stringify(settings)}`,
    `Next start ${buildBrief(project, { limit: settings.briefChars }).text.length} characters added`,
  ].join('\n'));
}

function main() {
  const { opts, rest } = parse(process.argv.slice(2));
  const command = rest.shift();
  if (!command || command === 'help' || opts.help) return print(HELP);
  const project = projectFor(process.cwd());
  const scope = opts.all ? allProjects() : [project];
  switch (command) {
    case 'search':
    case 'list': {
      if (command === 'search' && !rest.length && !opts.file && !opts.kind) throw new Error('Give some words to search for.');
      const hits = search(scope, command === 'list' ? '' : rest.join(' '), { limit: Number(opts.limit) || (command === 'list' ? 30 : 8), kind: opts.kind, file: opts.file, since: opts.since && parseWhen(opts.since) });
      return print(hits.map(({ record, matched }) => line(record, opts.all ? null : project, matched) + (opts.all ? `  [${record.project}]` : '')).join('\n') || 'Nothing found.');
    }
    case 'show': {
      const pool = scope.flatMap(everything);
      if (!rest.length) throw new Error('Give at least one id.');
      return print(rest.map((id) => { const r = pool.find((x) => x.id === id); if (!r) throw new Error(`No record ${id}${opts.all ? '' : ' in this project'}.`); return readText(r.file); }).join('\n'));
    }
    case 'brief': return print(buildBrief(project, { limit: config().briefChars }).text);
    case 'save': {
      const guard = pathGuard(project);
      const off = isOff(project) || (guard.whole && 'excluded by .hindcraftignore');
      if (off) throw new Error(`Not saved: hindcraft is off (${off}).`);
      const note = saveNote(project, { text: rest.join(' '), kind: opts.kind, files: splitList(opts.files).filter((f) => !guard.blocked(f)), pinned: opts.pin, replaces: splitList(opts.replaces), branch: project.branch });
      if (!note.repeated && scrub(rest.join(' ')) !== rest.join(' ')) print('Something that looked like a secret was left out.');
      return print(note.repeated ? `Already saved as ${note.id}.` : `Saved as ${note.id}.`);
    }
    case 'pin': return setPin(rest[0], true, project);
    case 'unpin': return setPin(rest[0], false, project);
    case 'forget': return forget(opts, rest, project);
    case 'redact': return redact(rest.join(' '), opts);
    case 'pause':
    case 'resume': {
      const paused = command === 'pause';
      if (opts.everywhere) setConfig({ paused }); else saveProjectMeta(project, { paused });
      return print(`hindcraft is ${paused ? 'paused' : 'on again'} ${opts.everywhere ? 'everywhere' : `for "${project.name}"`}.`);
    }
    case 'hooks': return hooksCommand(rest[0], opts, project);
    case 'page': return print(`Open this in a browser: ${writePage(scope)}`);
    case 'status': return status(project);
    default: throw new Error(`Unknown command "${command}". Run with --help to see them all.`);
  }
}

try { main(); } catch (error) { process.stderr.write(`${error.message}\n`); process.exitCode = 1; }
