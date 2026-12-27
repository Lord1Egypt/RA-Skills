#!/usr/bin/env node
// free-api-local-tools Skill 零依赖调用脚本（Node >= 20）。
// 默认自动拉起本仓 local_tools_mcp（stdio）；设置 LOCAL_TOOLS_MCP_URL 后改走 Streamable HTTP。
// 纯本地工具：不需要令牌、不占额度、不向任何外部服务发请求。
//
// 用法：
//   node scripts/local-tools-mcp.mjs list
//   node scripts/local-tools-mcp.mjs call <toolName> '<jsonArgs>'
//   node scripts/local-tools-mcp.mjs call <toolName> -   # 从 stdin 读取 JSON 参数
//   node scripts/local-tools-mcp.mjs help
//
// 环境变量：
//   LOCAL_TOOLS_MCP_DIR  可选；local_tools_mcp 包目录（默认从脚本位置向上三级推断）
//   LOCAL_TOOLS_MCP_URL  可选；如 http://127.0.0.1:8421/mcp；设置后走 HTTP，不拉起子进程
//   LOCAL_TOOLS_TIMEOUT_MS 可选，默认 60000

import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SCRIPT_DIR = path.dirname(fileURLToPath(import.meta.url));
const DEFAULT_PKG_DIR = path.resolve(SCRIPT_DIR, '../../..');
const PKG_DIR = process.env.LOCAL_TOOLS_MCP_DIR || DEFAULT_PKG_DIR;
const SERVER_ENTRY = path.join(PKG_DIR, 'src/index.js');
const HTTP_URL = process.env.LOCAL_TOOLS_MCP_URL || '';
const TIMEOUT_MS = Number(process.env.LOCAL_TOOLS_TIMEOUT_MS || 60000);

function usage() {
  console.log(`用法:
  node scripts/local-tools-mcp.mjs list
  node scripts/local-tools-mcp.mjs call <tool> '<jsonArgs>'
  node scripts/local-tools-mcp.mjs call <tool> -       # stdin 读 JSON

环境变量:
  LOCAL_TOOLS_MCP_URL    可选；设置后走 Streamable HTTP（如 http://127.0.0.1:8421/mcp）
  LOCAL_TOOLS_MCP_DIR    可选；local_tools_mcp 包目录（默认脚本向上三级）
  LOCAL_TOOLS_TIMEOUT_MS 可选；默认 60000

说明：不设置 LOCAL_TOOLS_MCP_URL 时自动以 stdio 拉起本地 MCP 服务；无需令牌、不扣额度。`);
}

function errorMessage(err) {
  if (err?.message) return err.message;
  return typeof err === 'string' ? err : JSON.stringify(err);
}

function createStdioClient() {
  if (!fs.existsSync(SERVER_ENTRY)) {
    throw new Error(`找不到本地 MCP 入口：${SERVER_ENTRY}；请设置 LOCAL_TOOLS_MCP_DIR 指向 local_tools_mcp 包目录`);
  }
  const child = spawn(process.execPath, [SERVER_ENTRY], {
    cwd: PKG_DIR,
    env: { ...process.env, MCP_TRANSPORT: 'stdio', LOG_LEVEL: 'error' },
    stdio: ['pipe', 'pipe', 'pipe'],
  });
  let nextId = 1;
  let buffer = '';
  let stderr = '';
  const pending = new Map();

  child.stderr.on('data', (chunk) => { stderr += chunk.toString(); });
  child.stdout.on('data', (chunk) => {
    buffer += chunk.toString();
    let idx;
    while ((idx = buffer.indexOf('\n')) >= 0) {
      const line = buffer.slice(0, idx).trim();
      buffer = buffer.slice(idx + 1);
      if (!line) continue;
      let msg;
      try { msg = JSON.parse(line); } catch { continue; }
      if (msg.id != null && pending.has(msg.id)) {
        const { resolve, reject } = pending.get(msg.id);
        pending.delete(msg.id);
        if (msg.error) reject(new Error(`[JSON-RPC ${msg.error.code ?? ''}] ${msg.error.message || JSON.stringify(msg.error)}`));
        else resolve(msg.result);
      }
    }
  });
  child.on('exit', (code) => {
    for (const { reject } of pending.values()) {
      reject(new Error(`本地 MCP 服务提前退出（code=${code}）：${stderr.trim().slice(-500)}`));
    }
    pending.clear();
  });

  return {
    rpc(method, params, { expectResult = true } = {}) {
      if (!expectResult) {
        child.stdin.write(`${JSON.stringify({ jsonrpc: '2.0', method, params })}\n`);
        return Promise.resolve(null);
      }
      return new Promise((resolve, reject) => {
        const id = nextId++;
        const timer = setTimeout(() => {
          pending.delete(id);
          reject(new Error(`调用 ${method} 超时（${TIMEOUT_MS}ms）`));
        }, TIMEOUT_MS);
        pending.set(id, {
          resolve: (value) => { clearTimeout(timer); resolve(value); },
          reject: (err) => { clearTimeout(timer); reject(err); },
        });
        child.stdin.write(`${JSON.stringify({ jsonrpc: '2.0', id, method, params })}\n`);
      });
    },
    async close() {
      try { child.stdin.end(); } catch { /* ignore */ }
      await new Promise((resolve) => {
        if (child.exitCode !== null) return resolve();
        const timer = setTimeout(() => { child.kill('SIGKILL'); resolve(); }, 1000);
        child.once('exit', () => { clearTimeout(timer); resolve(); });
        child.kill('SIGTERM');
      });
    },
  };
}

function parseHttpBody(text) {
  const raw = text.trim();
  if (!raw) return null;
  if (raw.startsWith('{')) return JSON.parse(raw);
  for (const line of raw.split(/\r?\n/).reverse()) {
    if (line.startsWith('data:')) {
      const body = line.slice(5).trim();
      if (body && body !== '[DONE]') return JSON.parse(body);
    }
  }
  throw new Error(`无法解析响应：${raw.slice(0, 300)}`);
}

function createHttpClient() {
  let nextId = 1;
  async function rpc(method, params, { expectResult = true } = {}) {
    const body = { jsonrpc: '2.0', method, params };
    if (expectResult) body.id = nextId++;
    const res = await fetch(HTTP_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json, text/event-stream',
      },
      body: JSON.stringify(body),
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    const text = await res.text();
    if (!expectResult) return null;
    let data;
    try { data = parseHttpBody(text); } catch (e) {
      throw new Error(`HTTP ${res.status}: ${e.message}`);
    }
    if (!data) throw new Error(`HTTP ${res.status}: 空响应`);
    if (data.error) {
      const err = data.error;
      throw new Error(`[JSON-RPC ${err.code ?? ''}] ${err.message || JSON.stringify(err)}`);
    }
    if (!res.ok) throw new Error(`HTTP ${res.status}: ${text.slice(0, 300)}`);
    return data.result;
  }
  return { rpc, close: async () => {} };
}

async function readArgs(arg) {
  let raw = arg;
  if (raw === '-') {
    const chunks = [];
    for await (const chunk of process.stdin) chunks.push(chunk);
    raw = Buffer.concat(chunks).toString('utf8');
  }
  raw = (raw || '{}').trim();
  if (!raw) return {};
  let parsed;
  try {
    parsed = JSON.parse(raw);
  } catch (e) {
    throw new Error(`参数不是合法 JSON: ${e.message}`);
  }
  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
    throw new Error('参数必须是 JSON 对象');
  }
  return parsed;
}

function emitResult(result) {
  if (!result) {
    console.log('null');
    return 0;
  }
  if (result.isError) {
    const msg = (result.content || []).map((c) => c.text || '').filter(Boolean).join('\n');
    console.error(msg || JSON.stringify(result));
    return 1;
  }
  if (result.structuredContent !== undefined) {
    console.log(JSON.stringify(result.structuredContent, null, 2));
    return 0;
  }
  if (Array.isArray(result.content) && result.content[0] && typeof result.content[0].text === 'string') {
    console.log(result.content[0].text);
    return 0;
  }
  console.log(JSON.stringify(result, null, 2));
  return 0;
}

async function main() {
  const [cmd, ...rest] = process.argv.slice(2);
  if (!cmd || cmd === 'help' || cmd === '--help' || cmd === '-h') {
    usage();
    return 0;
  }
  const client = HTTP_URL ? createHttpClient() : createStdioClient();
  try {
    await client.rpc('initialize', {
      protocolVersion: '2025-06-18',
      capabilities: {},
      clientInfo: { name: 'free-api-local-tools-skill', version: '0.1.0' },
    });
    await client.rpc('notifications/initialized', undefined, { expectResult: false });

    if (cmd === 'list') {
      const result = await client.rpc('tools/list', {});
      const tools = result?.tools || [];
      for (const t of tools) {
        console.log(`${t.name}\t${t.title || ''}\t${(t.description || '').replace(/\s+/g, ' ').slice(0, 120)}`);
      }
      return 0;
    }
    if (cmd === 'call') {
      const [name, argsRaw] = rest;
      if (!name) {
        usage();
        return 2;
      }
      const args = await readArgs(argsRaw);
      const result = await client.rpc('tools/call', { name, arguments: args });
      return emitResult(result);
    }
    usage();
    return 2;
  } finally {
    await client.close().catch(() => {});
  }
}

main()
  .then((code) => process.exit(code))
  .catch((e) => {
    console.error(`[ERROR] ${errorMessage(e)}`);
    process.exit(1);
  });
