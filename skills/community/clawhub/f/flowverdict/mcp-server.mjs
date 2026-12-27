#!/usr/bin/env node
// MCP wrapper (stdio, one tool, zero dependencies) for flowverdict.mjs.
// Tool: check_workflow { path } or { workflowJson } -> verdict + findings.
// stdout carries ONLY MCP messages; logging goes to stderr.
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import readline from 'node:readline';

const here = dirname(fileURLToPath(import.meta.url));
const DOCTOR = join(here, 'flowverdict.mjs');
const SUPPORTED = ['2026-07-28', '2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05'];

const TOOL = {
  name: 'check_workflow',
  title: 'Check an n8n workflow (production-readiness doctor)',
  description:
    'Audit one n8n workflow JSON offline, before import or client handoff. ' +
    'Returns a pass/warn/fail verdict with findings: credential leaks, ' +
    'import-breaking defects (duplicate names, broken connections, missing ' +
    'types), silent failures (no error workflow, continue-on-fail, disabled ' +
    'nodes), unauthenticated webhooks, HTTP timeout/retry gaps, expressions ' +
    'missing "=", and a labelled running-cost estimate. Optionally apply ' +
    'safe auto-fixes (fix) and write a client-ready report (report). ' +
    'A fail verdict is a successful check result, not a tool error.',
  inputSchema: {
    type: 'object',
    properties: {
      path: { type: 'string', description: 'Path to a workflow JSON file.' },
      workflowJson: { type: 'string', description: 'Workflow JSON as a string (alternative to path).' },
      fix: { type: 'boolean', default: false, description: 'Write a .fixed.json with safe auto-fixes applied.' },
      report: { type: 'boolean', default: false, description: 'Write a client-ready .report.md.' },
    },
  },
};

const send = (obj) => process.stdout.write(JSON.stringify(obj) + '\n');
const sendResult = (id, result) => send({ jsonrpc: '2.0', id, result });
const sendError = (id, code, message) => send({ jsonrpc: '2.0', id, error: { code, message } });

function runDoctor(args) {
  return new Promise((resolve) => {
    const child = spawn(process.execPath, [DOCTOR, ...args], { stdio: ['ignore', 'pipe', 'pipe'] });
    let out = '', err = '';
    const timer = setTimeout(() => child.kill('SIGKILL'), 30_000);
    child.stdout.on('data', (d) => (out += d));
    child.stderr.on('data', (d) => (err += d));
    child.on('close', (code) => { clearTimeout(timer); resolve({ code, out, err }); });
  });
}

async function callCheckWorkflow(args = {}) {
  let path = args.path;
  if (!path && args.workflowJson) {
    const dir = mkdtempSync(join(tmpdir(), 'n8n-doctor-'));
    path = join(dir, 'workflow.json');
    writeFileSync(path, args.workflowJson);
  }
  if (!path) return { isError: true, content: [{ type: 'text', text: 'Provide path or workflowJson.' }] };
  const cliArgs = [path];
  if (args.fix) cliArgs.push('--fix');
  if (args.report) cliArgs.push('--report');
  const { code, out, err } = await runDoctor(cliArgs);
  let report;
  try { report = JSON.parse(out); } catch {
    return { isError: true, content: [{ type: 'text', text: `doctor failed (exit ${code}): ${err || out}` }] };
  }
  return {
    content: [{ type: 'text', text: JSON.stringify(report, null, 2) }],
    structuredContent: report,
  };
}

async function handle(msg) {
  const isRequest = msg && typeof msg === 'object' && 'id' in msg && msg.id !== null && msg.id !== undefined;
  const id = isRequest ? msg.id : null;
  const method = msg?.method;
  if (method === 'initialize') {
    const requested = msg.params?.protocolVersion;
    return sendResult(id, {
      protocolVersion: SUPPORTED.includes(requested) ? requested : SUPPORTED[1],
      capabilities: { tools: {} },
      serverInfo: { name: 'flowverdict', version: '0.1.0' },
    });
  }
  if (method === 'server/discover')
    return sendResult(id, { protocolVersions: SUPPORTED, capabilities: { tools: {} }, serverInfo: { name: 'flowverdict', version: '0.1.0' } });
  if (method === 'tools/list') return sendResult(id, { tools: [TOOL] });
  if (method === 'tools/call') {
    if (msg.params?.name !== TOOL.name) return sendError(id, -32602, `Unknown tool: ${msg.params?.name}`);
    return sendResult(id, await callCheckWorkflow(msg.params?.arguments));
  }
  if (method === 'ping') return sendResult(id, {});
  if (isRequest) return sendError(id, -32601, `Method not found: ${method}`);
}

const rl = readline.createInterface({ input: process.stdin });
let queue = Promise.resolve();
rl.on('line', (line) => {
  if (!line.trim()) return;
  let msg;
  try { msg = JSON.parse(line); } catch { return; }
  queue = queue.then(() => handle(msg)).catch((e) => console.error(e));
});
