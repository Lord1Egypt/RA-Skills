// Codex local adapter.
// Reads ~/.codex/sessions/ & ~/.codex/archived_sessions/ (.jsonl and .jsonl.zst via native Node zlib.zstdDecompressSync)
// and ~/.codex/session_index.jsonl for thread names.
//
// CRITICAL TOKEN SEMANTICS (OpenAI/Codex):
//   input_tokens ALREADY INCLUDES cached_input_tokens
//   output_tokens ALREADY INCLUDES reasoning_output_tokens
//   So:
//     cr  = cached_input_tokens
//     inp = Math.max(0, input_tokens - cr)  (uncached new input)
//     out = output_tokens
//     tot = input_tokens + output_tokens
//     net = inp + out

import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import zlib from 'node:zlib';
import { normalizeTool } from '../sanitizer.mjs';

function walkFiles(dir, out = []) {
  if (!fs.existsSync(dir)) return out;
  let items = [];
  try {
    items = fs.readdirSync(dir, { withFileTypes: true });
  } catch {
    return out;
  }
  for (const it of items) {
    const p = path.join(dir, it.name);
    if (it.isDirectory()) walkFiles(p, out);
    else if (it.name.endsWith('.jsonl') || it.name.endsWith('.jsonl.zst')) out.push(p);
  }
  return out;
}

function readRolloutText(filePath) {
  if (filePath.endsWith('.jsonl.zst')) {
    if (typeof zlib.zstdDecompressSync !== 'function') {
      return null;
    }
    try {
      return zlib.zstdDecompressSync(fs.readFileSync(filePath)).toString('utf8');
    } catch {
      return null;
    }
  }
  try {
    return fs.readFileSync(filePath, 'utf8');
  } catch {
    return null;
  }
}

function classifyError(text) {
  const s = String(text || '').toLowerCase();
  if (/timeout|timed out|eof|network|connection|reset|502|503|504|rate.?limit/.test(s)) return 'network';
  if (/exit code|failed|error:|syntax|not found|denied/.test(s)) return 'command';
  return 'other';
}

function cleanUserPrompt(raw) {
  if (!raw) return '';
  const txt = String(raw).replace(/\s+/g, ' ').trim();
  if (!txt) return '';
  if (
    txt.startsWith('# AGENTS.md') ||
    txt.startsWith('<environment_context>') ||
    txt.startsWith('<INSTRUCTIONS>') ||
    txt.startsWith('<external_codex_apps_open_page>') ||
    txt.startsWith('<user_action>')
  ) {
    // Strip leading XML tags if there is meaningful text after
    const stripped = txt.replace(/<[^>]+>.*?<\/[^>]+>/g, '').replace(/<[^>]+>/g, '').trim();
    if (!stripped || stripped.length < 4) return '';
    return stripped.slice(0, 160);
  }
  return txt.slice(0, 160);
}

export async function collectCodex({ codexDir } = {}) {
  const dir = codexDir || path.join(os.homedir(), '.codex');
  const sessionsDir = path.join(dir, 'sessions');
  const archivedDir = path.join(dir, 'archived_sessions');
  if (!fs.existsSync(sessionsDir) && !fs.existsSync(archivedDir)) {
    return {
      platform: 'codex',
      available: false,
      tasks: new Map(),
      events: [],
      allConversations: [],
      errorCount: 0,
      errorBreakdown: { network: 0, command: 0, other: 0 },
      tools: new Map(),
      taskTools: new Map(),
      subagentIds: new Set(),
    };
  }

  // Load thread names from session_index.jsonl
  const indexTitles = new Map();
  const idxPath = path.join(dir, 'session_index.jsonl');
  if (fs.existsSync(idxPath)) {
    try {
      for (const line of fs.readFileSync(idxPath, 'utf8').split(/\r?\n/)) {
        if (!line) continue;
        try {
          const o = JSON.parse(line);
          if (o.id && (o.thread_name || o.title)) {
            indexTitles.set(o.id, String(o.thread_name || o.title).trim());
          }
        } catch {}
      }
    } catch {}
  }

  const files = [...walkFiles(sessionsDir), ...walkFiles(archivedDir)];
  const zstUnsupported = files.some((f) => f.endsWith('.zst')) && typeof zlib.zstdDecompressSync !== 'function';
  if (zstUnsupported) {
    console.warn('[codex] Current Node.js version lacks zlib.zstdDecompressSync; skipping .jsonl.zst rollouts.');
  }

  const tasks = new Map();
  const events = [];
  const seenResponseIds = new Set();
  const seenRootConv = new Map();
  const tools = new Map();
  const taskTools = new Map();
  const subagentIds = new Set();
  const errorBreakdown = { network: 0, command: 0, other: 0 };
  let errorCount = 0;

  for (const filePath of files) {
    const text = readRolloutText(filePath);
    if (!text) continue;

    const lines = text.split(/\r?\n/);
    let id = '';
    let rootId = '';
    let cwd = '';
    let curModel = 'codex-unknown';
    let isSubagent = false;
    let firstUser = '';
    let firstTs = '';
    let lastTs = '';
    let hasRec = false;
    const recEvents = [];
    const evtEvents = [];
    const fileToolCounts = new Map();
    let prevTotalTok = -1;

    for (const line of lines) {
      if (!line) continue;
      let o;
      try {
        o = JSON.parse(line);
      } catch {
        continue;
      }
      if (o.timestamp) {
        if (!firstTs) firstTs = o.timestamp;
        lastTs = o.timestamp;
      }
      if (o.type === 'session_meta' && o.payload) {
        id = o.payload.id || id;
        rootId = o.payload.session_id || id || rootId;
        cwd = o.payload.cwd || cwd;
        if (o.payload.source && typeof o.payload.source === 'object' && o.payload.source.subagent) {
          isSubagent = true;
        }
      } else if (o.type === 'turn_context' && o.payload?.model) {
        curModel = o.payload.model;
      } else if (
        o.type === 'response_item' &&
        (o.payload?.type === 'custom_tool_call' || o.payload?.type === 'function_call')
      ) {
        const rawToolName = o.payload.name || o.payload.tool || 'exec';
        const norm = normalizeTool(rawToolName);
        tools.set(norm.key, (tools.get(norm.key) || 0) + 1);
        fileToolCounts.set(norm.key, (fileToolCounts.get(norm.key) || 0) + 1);
      } else if (o.type === 'response_item' && o.payload?.type === 'message' && o.payload?.role === 'user' && !firstUser) {
        const rawTxt = (o.payload.content || []).map((c) => c.text || '').join(' ');
        const cleaned = cleanUserPrompt(rawTxt);
        if (cleaned) firstUser = cleaned;
      } else if (o.type === 'event_msg' && (o.payload?.type === 'error' || o.payload?.type === 'turn_aborted')) {
        errorCount++;
        const ek = classifyError(o.payload.message || o.payload.reason || o.payload.error);
        errorBreakdown[ek] = (errorBreakdown[ek] || 0) + 1;
      } else if (o.type === 'token_usage_record' && o.payload?.usage) {
        const rid = o.payload.response_id;
        if (rid && seenResponseIds.has(rid)) continue;
        if (rid) seenResponseIds.add(rid);
        hasRec = true;
        const u = o.payload.usage;
        const totInp = Number(u.input_tokens) || 0;
        const cr = Number(u.cached_input_tokens) || 0;
        const out = Number(u.output_tokens) || 0;
        const uncachedInp = Math.max(0, totInp - cr);
        recEvents.push({
          platform: 'codex',
          rootId: rootId || id || path.basename(filePath),
          convId: id || rootId || path.basename(filePath),
          ts: o.timestamp || firstTs,
          model: o.payload.model || curModel,
          inp: uncachedInp,
          cr,
          out,
          tot: totInp + out,
          net: uncachedInp + out,
        });
      } else if (
        o.type === 'event_msg' &&
        o.payload?.type === 'token_count' &&
        o.payload?.info?.last_token_usage
      ) {
        const cum = o.payload.info.total_token_usage?.total_tokens ?? -1;
        if (cum === prevTotalTok && cum >= 0) continue;
        prevTotalTok = cum;
        const u = o.payload.info.last_token_usage;
        const totInp = Number(u.input_tokens) || 0;
        const cr = Number(u.cached_input_tokens) || 0;
        const out = Number(u.output_tokens) || 0;
        const uncachedInp = Math.max(0, totInp - cr);
        evtEvents.push({
          platform: 'codex',
          rootId: rootId || id || path.basename(filePath),
          convId: id || rootId || path.basename(filePath),
          ts: o.timestamp || firstTs,
          model: curModel,
          inp: uncachedInp,
          cr,
          out,
          tot: totInp + out,
          net: uncachedInp + out,
        });
      }
    }

    const rId = rootId || id || path.basename(filePath);
    if (isSubagent && id) subagentIds.add(id);

    if (fileToolCounts.size > 0) {
      let tt = taskTools.get(rId);
      if (!tt) { tt = new Map(); taskTools.set(rId, tt); }
      for (const [k, v] of fileToolCounts.entries()) {
        tt.set(k, (tt.get(k) || 0) + v);
      }
    }

    const chosenEvents = hasRec ? recEvents : evtEvents;
    for (const ev of chosenEvents) {
      ev.rootId = rId;
      ev.isSubagent = isSubagent;
      events.push(ev);
    }

    const titleFromIndex = indexTitles.get(rId) || '';
    const existing = tasks.get(rId) || {
      platform: 'codex',
      id: rId,
      title: titleFromIndex,
      rawSummary: '',
      firstUser: '',
      tags: ['codex'],
      projectId: cwd || '',
      topPath: cwd || '',
      subagents: new Set(),
      isDeleted: false,
    };
    if (!isSubagent && titleFromIndex) existing.title = titleFromIndex;
    if (!isSubagent && !existing.title && firstUser) existing.title = firstUser.slice(0, 48);
    if (!isSubagent && !existing.title && cwd) existing.title = path.basename(cwd);
    if (!isSubagent && firstUser && !existing.firstUser) existing.firstUser = firstUser;
    if (!isSubagent && cwd && !existing.topPath) existing.topPath = cwd;
    if (isSubagent && id) existing.subagents.add(id);
    tasks.set(rId, existing);

    if (!isSubagent) {
      const prevConv = seenRootConv.get(rId);
      if (!prevConv) {
        seenRootConv.set(rId, {
          platform: 'codex',
          id: rId,
          createdAt: firstTs,
          updatedAt: lastTs,
          hasTokens: chosenEvents.length > 0,
          title: existing.title || `Codex 会话 ${rId.slice(0, 8)}`,
        });
      } else {
        if (firstTs && (!prevConv.createdAt || firstTs < prevConv.createdAt)) prevConv.createdAt = firstTs;
        if (lastTs && (!prevConv.updatedAt || lastTs > prevConv.updatedAt)) prevConv.updatedAt = lastTs;
        if (chosenEvents.length > 0) prevConv.hasTokens = true;
      }
    }
  }

  return {
    platform: 'codex',
    available: files.length > 0,
    totalFiles: files.length,
    tasks,
    events,
    allConversations: [...seenRootConv.values()],
    errorCount,
    errorBreakdown,
    tools,
    taskTools,
    subagentIds,
  };
}
