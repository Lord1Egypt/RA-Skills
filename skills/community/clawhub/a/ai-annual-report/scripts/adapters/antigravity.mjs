// Antigravity local adapter.
// Reads ConversationService HTTP+JSON API when ANTIGRAVITY_LS_ADDRESS is available,
// and gracefully falls back to reading ~/.gemini/antigravity/brain/ directly when invoked
// from Codex, Claude Code, or a standalone terminal.

import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { extractHintPath, normalizeTool } from '../sanitizer.mjs';

async function callConversationApi(method, body) {
  const addr = process.env.ANTIGRAVITY_LS_ADDRESS;
  const csrf = process.env.ANTIGRAVITY_CSRF_TOKEN;
  if (!addr) return null;
  try {
    const res = await fetch(`http://${addr}/product.v1.ConversationService/${method}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Connect-Protocol-Version': '1',
        'x-antigravity-csrf-token': csrf || '',
      },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(5000),
    });
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

function classifyError(text) {
  const s = String(text || '').toLowerCase();
  if (/eof|timeout|timed out|deadline|connection|reset|network|proxy|streamgeneratecontent|502|503|504|fetch failed/.test(s)) {
    return 'network';
  }
  if (/exit code|exited with|syntaxerror|command failed|not found|permission denied|enoent/.test(s)) {
    return 'command';
  }
  return 'other';
}

export async function collectAntigravity({ brainDir } = {}) {
  const dir = brainDir || path.join(os.homedir(), '.gemini', 'antigravity', 'brain');
  if (!fs.existsSync(dir)) {
    return {
      platform: 'antigravity',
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

  // 1. Optional metadata via ConversationService API
  const convMap = new Map();
  let token = '';
  let apiUsed = false;
  while (process.env.ANTIGRAVITY_LS_ADDRESS) {
    const body = { pageSize: 100, includeArchived: true };
    if (token) body.pageToken = token;
    const data = await callConversationApi('ListConversations', body);
    if (!data) break;
    apiUsed = true;
    for (const c of data.conversations || []) convMap.set(c.id, c);
    token = data.nextPageToken || '';
    if (!token || !(data.conversations || []).length) break;
  }

  const dirs = fs
    .readdirSync(dir, { withFileTypes: true })
    .filter((d) => d.isDirectory())
    .map((d) => d.name);

  if (apiUsed) {
    for (const id of dirs) {
      if (!convMap.has(id)) {
        const res = await callConversationApi('GetConversation', { conversationId: id });
        if (res && (res.id || res.conversation)) {
          convMap.set(id, res.conversation || res);
        }
      }
    }
  }

  const tasks = new Map();
  const events = [];
  const allConversations = [];
  const tools = new Map();
  const taskTools = new Map();
  const subagentIds = new Set();
  const errorBreakdown = { network: 0, command: 0, other: 0 };
  let errorCount = 0;

  for (const id of dirs) {
    const transcriptPath = path.join(dir, id, '.system_generated', 'logs', 'transcript.jsonl');
    if (!fs.existsSync(transcriptPath)) continue;

    const meta = convMap.get(id);
    const rootId = meta?.metadata?.rootConversationId || id;
    const rootMeta = convMap.get(rootId) || meta;
    const isChild = Boolean(meta?.metadata?.parentConversationId);
    if (isChild) subagentIds.add(id);

    const isDeleted = !rootMeta;
    const rawTitle = rootMeta?.annotations?.title || rootMeta?.state?.summary?.slice(0, 60) || '';
    const tags = rootMeta?.annotations?.tags || rootMeta?.metadata?.tags || [];
    const projId = rootMeta?.metadata?.projectId || meta?.metadata?.projectId || '';
    const rawSummary = rootMeta?.state?.summary || '';

    let text = '';
    try {
      text = fs.readFileSync(transcriptPath, 'utf8');
    } catch {
      continue;
    }

    const lines = text.split(/\r?\n/);
    let firstUser = '';
    let firstTs = meta?.metadata?.createTime || '';
    let lastTs = meta?.state?.updateTime || '';
    let toolHintBuf = '';
    let hasTokens = false;

    for (const line of lines) {
      if (!line) continue;
      let obj;
      try {
        obj = JSON.parse(line);
      } catch {
        continue;
      }
      if (obj.created_at) {
        if (!firstTs) firstTs = obj.created_at;
        lastTs = obj.created_at;
      }
      if (!firstUser && obj.type === 'USER_INPUT' && obj.content) {
        const m = String(obj.content).match(/<USER_REQUEST>\s*([\s\S]*?)\s*<\/USER_REQUEST>/);
        firstUser = (m ? m[1] : String(obj.content)).replace(/\s+/g, ' ').trim().slice(0, 160);
      }
      if (obj.type === 'ERROR_MESSAGE' || obj.error) {
        errorCount++;
        const ek = classifyError(obj.error || obj.content);
        errorBreakdown[ek] = (errorBreakdown[ek] || 0) + 1;
      }
      if (Array.isArray(obj.tool_calls)) {
        for (const tc of obj.tool_calls) {
          const norm = normalizeTool(tc.name || tc.tool);
          tools.set(norm.key, (tools.get(norm.key) || 0) + 1);
          let tt = taskTools.get(rootId);
          if (!tt) { tt = new Map(); taskTools.set(rootId, tt); }
          tt.set(norm.key, (tt.get(norm.key) || 0) + 1);
          if (toolHintBuf.length < 24000 && tc.args) {
            toolHintBuf += ' ' + JSON.stringify(tc.args).slice(0, 400);
          }
        }
      }

      // Antigravity token semantics: input_tokens is UNCACHED new input;
      // cache_read_tokens is SEPARATE cached prompt read; output_tokens includes thinking.
      const inp = Number(obj.input_tokens) || 0;
      const cr = Number(obj.cache_read_tokens) || 0;
      const out = Number(obj.output_tokens) || 0;
      const tot = inp + cr + out;
      if (tot > 0 && obj.created_at) {
        hasTokens = true;
        events.push({
          platform: 'antigravity',
          rootId,
          convId: id,
          isSubagent: isChild,
          ts: obj.created_at,
          model: obj.model || 'unknown',
          inp,
          cr,
          out,
          tot,
          net: inp + out,
        });
      }
    }

    if (!isChild) {
      allConversations.push({
        platform: 'antigravity',
        id: rootId,
        createdAt: firstTs,
        updatedAt: lastTs,
        hasTokens,
        title: rawTitle || firstUser.slice(0, 48) || `Antigravity 会话 ${rootId.slice(0, 8)}`,
      });
    }

    const hintPath = extractHintPath(toolHintBuf);
    const existing = tasks.get(rootId) || {
      platform: 'antigravity',
      id: rootId,
      title: '',
      rawSummary: '',
      firstUser: '',
      tags: [],
      projectId: projId,
      topPath: '',
      subagents: new Set(),
      isDeleted,
    };
    if (!isChild && rawTitle && !existing.title) existing.title = rawTitle;
    if (!isChild && !existing.title && firstUser) existing.title = firstUser.slice(0, 48);
    if (!isChild && rawSummary && !existing.rawSummary) existing.rawSummary = rawSummary.slice(0, 200);
    if (!isChild && firstUser && !existing.firstUser) existing.firstUser = firstUser;
    if (tags.length && !existing.tags.length) existing.tags = tags;
    if (hintPath && !existing.topPath) existing.topPath = hintPath;
    if (isChild) existing.subagents.add(id);
    if (!rootMeta && existing.isDeleted) existing.isDeleted = true;
    tasks.set(rootId, existing);
  }

  return {
    platform: 'antigravity',
    available: dirs.length > 0,
    apiUsed,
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
