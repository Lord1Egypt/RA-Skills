#!/usr/bin/env node
// MCP wrapper (stdio, one tool, zero dependencies) for solarverdict.
// Spawns the compiled Rust binary: ./solarverdict, ./target/release/solarverdict, or PATH.
// Build first: cargo build --release
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import readline from 'node:readline';

const here = dirname(fileURLToPath(import.meta.url));
const SUPPORTED = ['2026-07-28', '2025-11-25', '2025-06-18', '2025-03-26', '2024-11-05'];
const TOOL = {
  name: 'design_solar',
  title: 'rooftop solar layout + yield estimate',
  description: "Design a rooftop solar layout from a JSON spec (roof, obstacles, panel, location, peak-sun-hours, tariff/cost). Returns panel count, kWp, monthly/yearly kWh estimate, bill offset, payback, DC/AC ratio, warnings, and a layout PNG. Use when a user asks how many solar panels fit on a roof or what a system would generate/pay back.",
  inputSchema: {
    type: 'object',
    properties: {
      path: { type: 'string', description: 'Path to a spec JSON file.' },
      specJson: { type: 'string', description: 'Spec JSON as a string (alternative to path).' },
    },
  },
};
function findBinary() {
  for (const p of [join(here, 'solarverdict'), join(here, 'target', 'release', 'solarverdict')]) {
    if (existsSync(p)) return p;
  }
  return 'solarverdict'; // fall back to PATH
}
const send = (obj) => process.stdout.write(JSON.stringify(obj) + '\n');
const sendResult = (id, result) => send({ jsonrpc: '2.0', id, result });
const sendError = (id, code, message) => send({ jsonrpc: '2.0', id, error: { code, message } });
function runBin(args) {
  return new Promise((resolve) => {
    const child = spawn(findBinary(), args, { stdio: ['ignore', 'pipe', 'pipe'] });
    let out = '', err = '';
    const timer = setTimeout(() => child.kill('SIGKILL'), 30_000);
    child.stdout.on('data', (d) => (out += d));
    child.stderr.on('data', (d) => (err += d));
    child.on('error', (e) => { clearTimeout(timer); resolve({ code: -1, out, err: String(e) }); });
    child.on('close', (code) => { clearTimeout(timer); resolve({ code, out, err }); });
  });
}
async function callTool(args = {}) {
  let path = args.path;
  const dir = mkdtempSync(join(tmpdir(), 'solarverdict-'));
  if (!path && args.specJson) { path = join(dir, 'spec.json'); writeFileSync(path, args.specJson); }
  if (!path) return { isError: true, content: [{ type: 'text', text: 'Provide path or specJson.' }] };
  const outPng = join(dir, 'layout.png');
  const cliArgs = ['design', path, '--out', outPng];
  const { code, out, err } = await runBin(cliArgs);
  let report;
  try { report = JSON.parse(out); } catch {
    return { isError: true, content: [{ type: 'text', text: `solarverdict failed (exit ${code}): ${err || out}. Build it first: cargo build --release` }] };
  }
  report.output_file = outPng;
  return { content: [{ type: 'text', text: JSON.stringify(report, null, 2) }], structuredContent: report };
}
async function handle(msg) {
  const isRequest = msg && typeof msg === 'object' && 'id' in msg && msg.id !== null && msg.id !== undefined;
  const id = isRequest ? msg.id : null;
  const method = msg?.method;
  if (method === 'initialize') {
    const requested = msg.params?.protocolVersion;
    return sendResult(id, { protocolVersion: SUPPORTED.includes(requested) ? requested : SUPPORTED[1],
      capabilities: { tools: {} }, serverInfo: { name: 'solarverdict', version: '0.1.0' } });
  }
  if (method === 'server/discover')
    return sendResult(id, { protocolVersions: SUPPORTED, capabilities: { tools: {} }, serverInfo: { name: 'solarverdict', version: '0.1.0' } });
  if (method === 'tools/list') return sendResult(id, { tools: [TOOL] });
  if (method === 'tools/call') {
    if (msg.params?.name !== TOOL.name) return sendError(id, -32602, `Unknown tool: ${msg.params?.name}`);
    return sendResult(id, await callTool(msg.params?.arguments));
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
