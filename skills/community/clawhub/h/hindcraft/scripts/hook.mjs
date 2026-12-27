#!/usr/bin/env node
// Entry point for Claude Code hooks: node hook.mjs <plugin|settings>, event JSON on stdin.
// Whatever goes wrong here, it exits 0 and prints nothing, so a session never breaks over its memory.
import fs from 'node:fs';
import path from 'node:path';
import { config, projectFor, projectMeta, saveProjectMeta, isOff, logError, readJson, writeJson, makeDir, clip, home } from './util.mjs';
import { scrub, readPrompt, pathGuard, showPath } from './privacy.mjs';
import { appendLive, readLive, liveFile, tidy } from './store.mjs';
import { writeSession, worthKeeping, findCommit, errorLine } from './digest.mjs';
import { buildBrief, findNudges, nudgeText } from './brief.mjs';

const EDITS = new Set(['Edit', 'Write', 'MultiEdit', 'NotebookEdit']);

function say(event, text, toUser) {
  const out = {};
  if (text) out.hookSpecificOutput = { hookEventName: event, additionalContext: text };
  if (toUser) out.systemMessage = toUser;
  if (Object.keys(out).length) process.stdout.write(JSON.stringify(out));
}

function lineCounts(input, response) {
  let add = 0, del = 0;
  for (const hunk of response?.structuredPatch || []) {
    for (const l of hunk.lines || []) { if (l[0] === '+') add += 1; else if (l[0] === '-') del += 1; }
  }
  if (!add && !del && response?.type === 'create') add = String(input.content || '').replace(/\n$/, '').split('\n').length;
  return { add, del };
}

function onTool(e, project, session, guard) {
  // The newest prompt decides how much of this turn may be kept.
  const turn = readLive(project, session).findLast((x) => x.k === 'ask' || x.k === 'hush');
  if (turn?.k === 'hush' && turn.mode === 'all') return;
  const input = e.tool_input || {};
  const failed = e.hook_event_name === 'PostToolUseFailure';

  if (EDITS.has(e.tool_name) && !failed) {
    const file = input.file_path || input.notebook_path;
    if (!file || guard.blocked(file)) return;
    appendLive(project, session, {
      k: 'edit', id: e.tool_use_id, file: scrub(showPath(path.resolve(e.cwd || project.top, file), project)),
      ...lineCounts(input, e.tool_response), created: e.tool_response?.type === 'create' || undefined,
    });
  } else if (e.tool_name === 'Bash' && turn?.k !== 'hush') {
    const command = String(input.command || '');
    if (!command || e.is_interrupt || guard.commandBlocked(command) || !worthKeeping(command)) return;
    appendLive(project, session, {
      k: 'run', id: e.tool_use_id, cmd: clip(scrub(command), 300), ok: !failed,
      err: failed ? clip(scrub(errorLine(e.error)), 240) : undefined, // output of commands that worked is never kept
    });
    const commit = !failed && findCommit(command, e.tool_response?.stdout);
    if (commit) appendLive(project, session, { k: 'commit', id: e.tool_use_id, hash: commit.hash, subject: scrub(commit.subject) });
  }
}

function onPrompt(e, project, session, guard, settings) {
  const raw = String(e.prompt || '');
  if (/^\s*</.test(raw) && !/^\s*<nomem>/i.test(raw)) return; // messages the app itself sends
  const { hush, text } = readPrompt(raw);
  const events = readLive(project, session);
  if (e.prompt_id && events.some((x) => x.id === e.prompt_id && (x.k === 'ask' || x.k === 'hush'))) return;
  const slash = /^\s*\/[\w:-]+\s*$/.test(text);
  if (text.trim() && !slash) appendLive(project, session, { k: 'ask', id: e.prompt_id, text: clip(scrub(text), 600), branch: project.branch || undefined });
  if (hush) appendLive(project, session, { k: 'hush', id: e.prompt_id, mode: hush });

  if (!settings.nudge || hush || slash) return;
  const stateFile = liveFile(project, session, 'brief');
  const state = readJson(stateFile, { shown: [] });
  const hits = findNudges(project, text, new Set(state.shown), session);
  if (!hits.length) return;
  writeJson(stateFile, { ...state, shown: [...state.shown, ...hits.map((h) => h.record.id)] });
  say('UserPromptSubmit', nudgeText(hits, project));
}

function onStart(e, project, session, settings, via) {
  const stateFile = liveFile(project, session, 'brief');
  const state = readJson(stateFile, { shown: [] });
  if (state.source === e.source && Date.now() - state.at < 3000) return; // plugin and settings hooks both on
  makeDir(path.dirname(stateFile));
  const first = !projectMeta(project).since;
  if (first) saveProjectMeta(project, { since: new Date().toISOString() });
  tidy(project, settings.keepDays);
  if (e.source === 'resume' || e.source === 'fork') { // the conversation already holds it
    writeJson(stateFile, { ...state, at: Date.now(), source: e.source });
    return;
  }
  const { text, shown } = buildBrief(project, { limit: Math.min(settings.briefChars, 9500), via, session, compact: e.source === 'compact' });
  writeJson(stateFile, { at: Date.now(), source: e.source, shown: [...new Set([...state.shown, ...shown])] });
  say('SessionStart', text, first
    ? `hindcraft now keeps notes on "${project.name}" in ${home()}. Start a message with "off the record" to keep that turn out, or ask to pause hindcraft.`
    : null);
}

function main() {
  const via = process.argv[2] === 'settings' ? 'settings' : 'plugin';
  const e = JSON.parse(fs.readFileSync(0, 'utf8'));
  if (!e.session_id) return;
  const settings = config();
  const project = projectFor(process.env.CLAUDE_PROJECT_DIR || e.cwd);
  if (isOff(project, settings)) return;
  const guard = pathGuard(project, settings);
  if (guard.whole) return;
  const session = e.session_id;

  switch (e.hook_event_name) {
    case 'SessionStart': return onStart(e, project, session, settings, via);
    case 'UserPromptSubmit': return onPrompt(e, project, session, guard, settings);
    case 'PostToolUse':
    case 'PostToolUseFailure': return onTool(e, project, session, guard);
    case 'Stop': {
      const turn = readLive(project, session).findLast((x) => x.k === 'ask' || x.k === 'hush');
      // A reply can repeat what was kept private, so it goes unrecorded for those turns.
      if (turn && turn.k !== 'hush' && e.last_assistant_message) {
        appendLive(project, session, { k: 'reply', id: turn.id, text: scrub(e.last_assistant_message).slice(0, 2000) });
      }
      writeSession(project, session);
      return;
    }
    case 'SessionEnd': writeSession(project, session); return;
    default:
  }
}

try { main(); } catch (error) { logError(error); }
