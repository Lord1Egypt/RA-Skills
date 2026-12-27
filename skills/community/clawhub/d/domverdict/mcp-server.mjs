#!/usr/bin/env node
// MCP wrapper prototype (stdio, one tool, zero dependencies).
// Wraps check.mjs: one tools/call -> JSON verdict + findings + screenshot(s).
//
// Protocol: JSON-RPC 2.0, newline-delimited on stdin/stdout; stdout carries
// ONLY MCP messages, all logging goes to stderr. Supports both lifecycles
// seen in the wild: the initialize -> notifications/initialized handshake
// (spec revisions up to 2025-11-25) and the stateless revision
// (2026-07-28: no handshake, per-request params._meta, server/discover).
// A client may use either; tools/list and tools/call work in both modes.
// Sources (checked 2026-12-16): scratchllm.com/learn/mcp,
// laoujin.github.io Atlas MCP fundamentals (2025-11-25), tecadmin.net
// "How MCP Works" (captured 2026-12-12, Python SDK 2.3.0).
//
// Usage: node mcp-server.mjs   (spawned by an MCP client over stdio)
import { spawn } from 'node:child_process';
import { existsSync, readFileSync, mkdirSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import readline from 'node:readline';

const here = dirname(fileURLToPath(import.meta.url));
const CHECK = join(here, 'check.mjs');
const SUPPORTED = ['2026-07-28', '2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05'];
const SERVER_INFO = { name: 'browser-qa-check', version: '0.1.0' };
const LOCAL_HOSTS = ['localhost', '127.0.0.1', '::1'];
// Checker worst case under load (30s browser start + several 20s CDP
// bounds) can pass 120s; 180s keeps the wrapper from killing a slow but
// healthy check. A timeout still returns a tool error, never a hang.
const CHECK_TIMEOUT_MS = 180_000;

const TOOL = {
  name: 'check_page',
  title: 'Check a web page (Browser QA proof)',
  description:
    'Load one URL in an already-installed Chromium/Chrome (downloads nothing) ' +
    'and return a QA verdict: pass, warn, fail, or unreachable, with findings ' +
    '(title/meta/h1, broken images, dead links, form problems, console errors, ' +
    'uncaught exceptions, network/HTTP failures, slow page, page weight, basic ' +
    'accessibility gaps) plus desktop and mobile screenshots. Optionally diff ' +
    'against a previous report.json (baseline) and, for localhost targets only, ' +
    'prove the first form really submits (submitTest). A fail verdict is a ' +
    'successful check result, not a tool error.',
  inputSchema: {
    type: 'object',
    properties: {
      url: { type: 'string', description: 'http(s) URL to check.' },
      outDir: {
        type: 'string',
        description: 'Directory for report.json + screenshots. Default: out/mcp-<timestamp> next to this server.',
      },
      baseline: {
        type: 'string',
        description: 'Path to a previous report.json; adds a baselineDiff section (regression/improvement).',
      },
      submitTest: {
        type: 'boolean',
        default: false,
        description: 'Fill and submit the first form with synthetic values to prove it reaches the server. LOCALHOST TARGETS ONLY; refused otherwise.',
      },
      includeScreenshots: {
        type: 'boolean',
        default: true,
        description: 'Return desktop + mobile PNG screenshots as image content. Set false to save tokens.',
      },
    },
    required: ['url'],
    additionalProperties: false,
  },
  outputSchema: {
    type: 'object',
    properties: {
      url: { type: 'string' },
      verdict: { type: 'string', enum: ['pass', 'warn', 'fail', 'unreachable'] },
      findings: { type: 'array', items: { type: 'object' } },
    },
    required: ['url', 'verdict', 'findings'],
  },
  annotations: { readOnlyHint: false, destructiveHint: false, openWorldHint: true },
};

function send(obj) {
  process.stdout.write(JSON.stringify(obj) + '\n');
}
function sendResult(id, result) {
  send({ jsonrpc: '2.0', id, result });
}
function sendError(id, code, message, data) {
  send({ jsonrpc: '2.0', id: id ?? null, error: { code, message, ...(data ? { data } : {}) } });
}

// Serialize checks: parallel Chrome launches on a small machine caused
// startup timeouts in earlier iterations, so one check at a time.
let queue = Promise.resolve();
function enqueue(fn) {
  const run = queue.then(fn, fn);
  queue = run.then(() => {}, () => {});
  return run;
}

function runChecker(args) {
  return new Promise((resolvePromise) => {
    // detached: own process group, so a timeout kill takes the checker's
    // Chrome with it. Killing only the checker orphaned a live Chrome
    // (found 2026-12-16, MCP test round 3 under VM load).
    const child = spawn(process.execPath, [CHECK, ...args], {
      cwd: here,
      stdio: ['ignore', 'pipe', 'pipe'],
      env: process.env,
      detached: true,
    });
    let out = '', err = '';
    const timer = setTimeout(() => {
      try { process.kill(-child.pid, 'SIGKILL'); }
      catch { try { child.kill('SIGKILL'); } catch {} }
    }, CHECK_TIMEOUT_MS);
    child.stdout.on('data', d => { out += d; });
    child.stderr.on('data', d => { err += d; });
    child.on('error', e => { clearTimeout(timer); resolvePromise({ code: null, out, err: String(e) }); });
    child.on('close', code => { clearTimeout(timer); resolvePromise({ code, out, err }); });
  });
}

async function callCheckPage(args) {
  if (!args || typeof args !== 'object' || typeof args.url !== 'string' || !args.url) {
    return { isError: true, content: [{ type: 'text', text: 'check_page: "url" (string) is required.' }] };
  }
  let parsed;
  try { parsed = new URL(args.url); } catch {
    return { isError: true, content: [{ type: 'text', text: `check_page: not a valid URL: ${args.url}` }] };
  }
  if (!['http:', 'https:'].includes(parsed.protocol)) {
    return { isError: true, content: [{ type: 'text', text: `check_page: only http(s) URLs are supported: ${args.url}` }] };
  }
  if (args.submitTest && !LOCAL_HOSTS.includes(parsed.hostname)) {
    return { isError: true, content: [{ type: 'text', text: 'check_page: submitTest only runs against localhost targets; refusing to submit anything to a real site.' }] };
  }
  if (args.baseline && !existsSync(args.baseline)) {
    return { isError: true, content: [{ type: 'text', text: `check_page: baseline file not found: ${args.baseline}` }] };
  }
  const outDir = args.outDir
    ? resolve(here, args.outDir)
    : join(here, 'out', `mcp-${new Date().toISOString().replace(/[:.]/g, '-')}`);
  mkdirSync(outDir, { recursive: true });
  const cliArgs = [args.url, outDir];
  if (args.baseline) cliArgs.push('--baseline', resolve(here, args.baseline));
  if (args.submitTest) cliArgs.push('--submit-test');

  const { code, out, err } = await enqueue(() => runChecker(cliArgs));
  let report = null;
  try { report = JSON.parse(out); } catch { /* fall through */ }
  if (!report) {
    // Checker contract is "always JSON"; reaching here means the wrapper
    // itself failed (spawn error, timeout kill). Surface it as a tool error.
    return {
      isError: true,
      content: [{ type: 'text', text: `check_page: checker produced no JSON report (exit ${code}). stderr tail: ${err.slice(-500)}` }],
    };
  }
  const content = [{ type: 'text', text: JSON.stringify(report, null, 2) }];
  if (args.includeScreenshots !== false) {
    for (const shot of [report.screenshot, report.screenshotMobile]) {
      if (shot && existsSync(shot)) {
        content.push({ type: 'image', data: readFileSync(shot).toString('base64'), mimeType: 'image/png' });
      }
    }
  }
  return { content, structuredContent: report, isError: false };
}

async function handle(msg) {
  const isRequest = msg && typeof msg === 'object' && 'id' in msg && msg.id !== null && msg.id !== undefined;
  const id = isRequest ? msg.id : null;
  const method = msg?.method;
  if (typeof method !== 'string') {
    if (isRequest) sendError(id, -32600, 'Invalid Request: missing method');
    return;
  }
  // Notifications (no id) never get a reply: notifications/initialized,
  // notifications/cancelled, etc. are accepted and ignored.
  if (!isRequest) return;

  switch (method) {
    case 'initialize': {
      const requested = msg.params?.protocolVersion;
      const version = SUPPORTED.includes(requested) ? requested : SUPPORTED[1];
      sendResult(id, {
        protocolVersion: version,
        capabilities: { tools: { listChanged: false } },
        serverInfo: SERVER_INFO,
      });
      return;
    }
    case 'server/discover': {
      sendResult(id, {
        supportedVersions: SUPPORTED,
        capabilities: { tools: { listChanged: false } },
        serverInfo: SERVER_INFO,
      });
      return;
    }
    case 'ping':
      sendResult(id, {});
      return;
    case 'tools/list':
      sendResult(id, { tools: [TOOL] });
      return;
    case 'tools/call': {
      const name = msg.params?.name;
      if (name !== TOOL.name) {
        sendError(id, -32602, `Unknown tool: ${name}`);
        return;
      }
      try {
        sendResult(id, await callCheckPage(msg.params?.arguments || {}));
      } catch (e) {
        sendResult(id, { isError: true, content: [{ type: 'text', text: `check_page failed: ${e?.message || e}` }] });
      }
      return;
    }
    default:
      sendError(id, -32601, `Method not found: ${method}`);
  }
}

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
rl.on('line', line => {
  const trimmed = line.trim();
  if (!trimmed) return;
  let msg;
  try { msg = JSON.parse(trimmed); } catch {
    sendError(null, -32700, 'Parse error: line is not valid JSON');
    return;
  }
  // JSON-RPC batching was removed from MCP in 2025-06-18; reject arrays.
  if (Array.isArray(msg)) {
    sendError(null, -32600, 'Invalid Request: batching is not supported');
    return;
  }
  handle(msg).catch(e => console.error('[mcp] handler error', e));
});
rl.on('close', () => process.exit(0));
console.error(`[mcp] ${SERVER_INFO.name} ${SERVER_INFO.version} ready on stdio (one tool: ${TOOL.name})`);
