// Claude Code local adapter.
// Scans ~/.claude/projects/**/*.jsonl when present. Returns available: false cleanly if absent.
//
// Token semantics (Anthropic):
//   inp = input_tokens + cache_creation_input_tokens
//   cr  = cache_read_input_tokens
//   out = output_tokens
//   tot = inp + cr + out
//   net = inp + out

import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { normalizeTool } from '../sanitizer.mjs';

function walkJsonl(dir, out = []) {
  if (!fs.existsSync(dir)) return out;
  let items = [];
  try {
    items = fs.readdirSync(dir, { withFileTypes: true });
  } catch {
    return out;
  }
  for (const it of items) {
    const p = path.join(dir, it.name);
    if (it.isDirectory()) walkJsonl(p, out);
    else if (it.name.endsWith('.jsonl')) out.push(p);
  }
  return out;
}

export async function collectClaudeCode({ claudeDir } = {}) {
  const dir = claudeDir || path.join(os.homedir(), '.claude', 'projects');
  if (!fs.existsSync(dir)) {
    return {
      platform: 'claude-code',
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

  const files = walkJsonl(dir);
  const tasks = new Map();
  const events = [];
  const seenMsgIds = new Set();
  const tools = new Map();
  const taskTools = new Map();
  const allConversations = [];
  let errorCount = 0;

  for (const filePath of files) {
    let text = '';
    try {
      text = fs.readFileSync(filePath, 'utf8');
    } catch {
      continue;
    }
    const rootId = path.basename(filePath, '.jsonl');
    const folderName = path.basename(path.dirname(filePath));
    let firstUser = '';
    let firstTs = '';
    let lastTs = '';
    let hasTokens = false;

    for (const line of text.split(/\r?\n/)) {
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
      if (o.type === 'user' && !firstUser) {
        const content = o.message?.content;
        const raw = typeof content === 'string'
          ? content
          : Array.isArray(content)
          ? content.map((c) => c.text || '').join(' ')
          : '';
        const cleaned = raw.replace(/\s+/g, ' ').trim();
        if (cleaned) firstUser = cleaned.slice(0, 160);
      }
      if (o.type === 'assistant' && o.message) {
        if (Array.isArray(o.message.content)) {
          for (const block of o.message.content) {
            if (block.type === 'tool_use') {
              const norm = normalizeTool(block.name);
              tools.set(norm.key, (tools.get(norm.key) || 0) + 1);
              let tt = taskTools.get(rootId);
              if (!tt) { tt = new Map(); taskTools.set(rootId, tt); }
              tt.set(norm.key, (tt.get(norm.key) || 0) + 1);
            }
          }
        }
        const u = o.message.usage;
        if (u) {
          const mid = o.message.id || o.requestId;
          if (mid && seenMsgIds.has(mid)) continue;
          if (mid) seenMsgIds.add(mid);
          const inp = (Number(u.input_tokens) || 0) + (Number(u.cache_creation_input_tokens) || 0);
          const cr = Number(u.cache_read_input_tokens) || 0;
          const out = Number(u.output_tokens) || 0;
          const tot = inp + cr + out;
          if (tot > 0 && o.timestamp) {
            hasTokens = true;
            events.push({
              platform: 'claude-code',
              rootId,
              convId: rootId,
              isSubagent: false,
              ts: o.timestamp,
              model: o.message.model || 'claude-unknown',
              inp,
              cr,
              out,
              tot,
              net: inp + out,
            });
          }
        }
      }
      if (o.isError || o.error) errorCount++;
    }

    const title = firstUser.slice(0, 48) || folderName || `Claude Code ${rootId.slice(0, 8)}`;
    tasks.set(rootId, {
      platform: 'claude-code',
      id: rootId,
      title,
      rawSummary: '',
      firstUser,
      tags: ['claude-code'],
      projectId: folderName,
      topPath: oPathFallback(filePath),
      subagents: new Set(),
      isDeleted: false,
    });
    allConversations.push({
      platform: 'claude-code',
      id: rootId,
      createdAt: firstTs,
      updatedAt: lastTs,
      hasTokens,
      title,
    });
  }

  return {
    platform: 'claude-code',
    available: files.length > 0,
    tasks,
    events,
    allConversations,
    errorCount,
    errorBreakdown: { network: 0, command: 0, other: errorCount },
    tools,
    taskTools,
    subagentIds: new Set(),
  };
}

function oPathFallback(filePath) {
  return path.basename(path.dirname(filePath));
}
