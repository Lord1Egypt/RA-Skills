// WorkBuddy local adapter.
// Reads ~/.workbuddy/projects/**/*.jsonl (including nested subagents/)
// and optionally enriches metadata from ~/.workbuddy/workbuddy.db via Node native node:sqlite.
//
// VERIFIED TOKEN SEMANTICS (WorkBuddy):
//   input_tokens + output_tokens === total_tokens
//   input_tokens ALREADY INCLUDES cache_read_input_tokens (prompt_cache_hit_tokens)
//   So:
//     cr  = cache_read_input_tokens || providerData.rawUsage.prompt_cache_hit_tokens || 0
//     inp = Math.max(0, input_tokens - cr)
//     out = output_tokens
//     tot = total_tokens || (input_tokens + output_tokens)
//     net = inp + out

import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import crypto from 'node:crypto';
import { normalizeTool } from '../sanitizer.mjs';

function walkJsonl(dir, depth = 0, out = []) {
  if (!fs.existsSync(dir)) return out;
  let items = [];
  try {
    items = fs.readdirSync(dir, { withFileTypes: true });
  } catch {
    return out;
  }
  for (const it of items) {
    const p = path.join(dir, it.name);
    if (it.isDirectory()) walkJsonl(p, depth + 1, out);
    else if (it.name.endsWith('.jsonl')) out.push({ filePath: p, depth });
  }
  return out;
}

function hash8(text) {
  return crypto.createHash('sha1').update(String(text || '')).digest('hex').slice(0, 8);
}

function classifyError(text) {
  const s = String(text || '').toLowerCase();
  if (/timeout|timed out|eof|network|connection|reset|502|503|504|rate.?limit|fetch failed/.test(s)) return 'network';
  if (/exit code|failed|error:|syntax|not found|denied|enoent/.test(s)) return 'command';
  return 'other';
}

function cleanUserText(raw) {
  if (!raw) return '';
  let txt = String(raw);
  txt = txt.replace(/<system-reminder[\s\S]*?<\/system-reminder>/gi, ' ');
  const qm = txt.match(/<user_query>\s*([\s\S]*?)\s*<\/user_query>/i);
  if (qm) txt = qm[1];
  else txt = txt.replace(/<[^>]+>/g, ' ');
  txt = txt.replace(/\s+/g, ' ').trim();
  return txt.slice(0, 160);
}

async function loadWorkBuddyDbMeta(dbPath) {
  const sessMeta = new Map();
  if (!fs.existsSync(dbPath)) return sessMeta;
  try {
    const sqlite = await import('node:sqlite');
    if (typeof sqlite.DatabaseSync !== 'function') return sessMeta;
    const db = new sqlite.DatabaseSync(dbPath, { readOnly: true });
    try {
      const rows = db.prepare(
        'SELECT id, cwd, title, custom_title, model, created_at, updated_at, is_background_automation FROM sessions'
      ).all();
      for (const r of rows) {
        if (r?.id) sessMeta.set(r.id, r);
      }
    } finally {
      db.close();
    }
  } catch {
    // Gracefully degrade on Node < 22.5 or locked SQLite file
  }
  return sessMeta;
}

export async function collectWorkBuddy({ workbuddyDir } = {}) {
  const dir = workbuddyDir || path.join(os.homedir(), '.workbuddy');
  const projectsDir = path.join(dir, 'projects');
  const dbPath = path.join(dir, 'workbuddy.db');

  if (!fs.existsSync(projectsDir) && !fs.existsSync(dbPath)) {
    return {
      platform: 'workbuddy',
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

  const sessMeta = await loadWorkBuddyDbMeta(dbPath);
  const files = walkJsonl(projectsDir);

  const tasks = new Map();
  const events = [];
  const allConversations = [];
  const tools = new Map();
  const taskTools = new Map();
  const subagentIds = new Set();
  const seenMsgIds = new Set();
  const seenConvIds = new Set();
  const errorBreakdown = { network: 0, command: 0, other: 0 };
  let errorCount = 0;

  for (const { filePath, depth } of files) {
    const rel = path.relative(projectsDir, filePath);
    const parts = rel.split(path.sep);
    const isSubagent = depth >= 2;
    const sessionId = isSubagent
      ? (parts[1] || path.basename(path.dirname(path.dirname(filePath))))
      : path.basename(filePath, '.jsonl');
    const subId = isSubagent ? path.basename(filePath, '.jsonl') : '';

    const meta = sessMeta.get(sessionId) || null;
    const metaTitle = (meta?.custom_title || meta?.title || '').trim();
    const isAuto = Boolean(meta?.is_background_automation === 1 && metaTitle);
    const rId = isAuto ? `auto:${hash8(metaTitle)}` : sessionId;

    if (isSubagent && subId) subagentIds.add(`${sessionId}:${subId}`);

    let text = '';
    try {
      text = fs.readFileSync(filePath, 'utf8');
    } catch {
      continue;
    }

    let fileModel = meta?.model || '';
    let aiTitle = '';
    let firstUser = '';
    let firstCwd = meta?.cwd || '';
    let firstTs = meta?.created_at || '';
    let lastTs = meta?.updated_at || '';
    let hasTokens = false;
    const fileToolCounts = new Map();

    for (const line of text.split(/\r?\n/)) {
      if (!line) continue;
      let o;
      try {
        o = JSON.parse(line);
      } catch {
        continue;
      }

      if (o.timestamp) {
        if (!firstTs || o.timestamp < firstTs) firstTs = o.timestamp;
        if (!lastTs || o.timestamp > lastTs) lastTs = o.timestamp;
      }
      if (!firstCwd && o.cwd) firstCwd = o.cwd;

      if (o.type === 'session-meta' && o.model) {
        fileModel = o.model;
      } else if (o.type === 'ai-title' && o.title && !aiTitle) {
        aiTitle = String(o.title).trim();
      } else if (!isSubagent && o.type === 'message' && o.role === 'user' && !firstUser) {
        const raw = typeof o.content === 'string'
          ? o.content
          : Array.isArray(o.content)
          ? o.content.map((c) => c.text || '').join(' ')
          : '';
        const cleaned = cleanUserText(raw);
        if (cleaned) firstUser = cleaned;
      } else if (o.type === 'function_call' && o.name) {
        const norm = normalizeTool(o.name);
        tools.set(norm.key, (tools.get(norm.key) || 0) + 1);
        fileToolCounts.set(norm.key, (fileToolCounts.get(norm.key) || 0) + 1);
      } else if (
        o.type === 'function_call_result' &&
        (o.isError || o.error || o.status === 'error')
      ) {
        errorCount++;
        const ek = classifyError(o.error || o.output || o.status);
        errorBreakdown[ek] = (errorBreakdown[ek] || 0) + 1;
      }

      const u = o.usage || o.message?.usage;
      if (u) {
        const mid = o.providerData?.messageId;
        if (mid && seenMsgIds.has(mid)) continue;
        if (mid) seenMsgIds.add(mid);

        const totInp = Number(u.input_tokens) || 0;
        const cr = Number(u.cache_read_input_tokens) || Number(o.providerData?.rawUsage?.prompt_cache_hit_tokens) || 0;
        const out = Number(u.output_tokens) || 0;
        const tot = Number(u.total_tokens) || (totInp + out);
        if (tot > 0) {
          hasTokens = true;
          const inp = Math.max(0, totInp - cr);
          const net = inp + out;
          const model = o.providerData?.model || o.providerData?.requestModelId || o.model || o.message?.model || fileModel || 'workbuddy-unknown';
          const ts = typeof o.timestamp === 'number' ? o.timestamp : (o.timestamp || meta?.created_at || Date.now());
          events.push({
            platform: 'workbuddy',
            rootId: rId,
            convId: sessionId,
            isSubagent,
            ts,
            model,
            inp,
            cr,
            out,
            tot,
            net,
          });
        }
      }
    }

    if (fileToolCounts.size > 0) {
      let tt = taskTools.get(rId);
      if (!tt) { tt = new Map(); taskTools.set(rId, tt); }
      for (const [k, v] of fileToolCounts.entries()) {
        tt.set(k, (tt.get(k) || 0) + v);
      }
    }

    const bestTitle = metaTitle || aiTitle || firstUser.slice(0, 48) || `WorkBuddy 会话 ${sessionId.slice(0, 8)}`;
    const existing = tasks.get(rId) || {
      platform: 'workbuddy',
      id: rId,
      title: bestTitle,
      rawSummary: isAuto ? `定时自动化任务「${metaTitle}」，已自动归并多次运行记录。` : '',
      firstUser: '',
      tags: isAuto ? ['workbuddy', 'automation'] : ['workbuddy'],
      projectId: firstCwd || '',
      topPath: firstCwd || '',
      subagents: new Set(),
      isDeleted: false,
    };
    if (!isSubagent && bestTitle && (!existing.title || existing.title.startsWith('WorkBuddy 会话 '))) {
      existing.title = bestTitle;
    }
    if (!isSubagent && firstUser && !existing.firstUser) existing.firstUser = firstUser;
    if (!isSubagent && firstCwd && !existing.topPath) existing.topPath = firstCwd;
    if (isSubagent && subId) existing.subagents.add(`${sessionId}:${subId}`);
    tasks.set(rId, existing);

    if (!isSubagent && !seenConvIds.has(sessionId)) {
      seenConvIds.add(sessionId);
      allConversations.push({
        platform: 'workbuddy',
        id: sessionId,
        createdAt: firstTs,
        updatedAt: lastTs,
        hasTokens,
        title: bestTitle,
      });
    }
  }

  return {
    platform: 'workbuddy',
    available: files.length > 0,
    totalFiles: files.length,
    tasks,
    events,
    allConversations,
    errorCount,
    errorBreakdown,
    tools,
    taskTools,
    subagentIds,
  };
}
