#!/usr/bin/env node
// Zero-dependency CLI for the Matcha Agent Bridge.
// Protocol: newline-delimited JSON over loopback TCP.
// Discovery file: %LOCALAPPDATA%\MatchaSearch\profile\agent.json
import { readFileSync, existsSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { connect } from 'node:net';
import { spawn } from 'node:child_process';

const PROTOCOL_VERSION = 1;

function discoveryPath() {
  const local = process.env.LOCALAPPDATA || join(homedir(), 'AppData', 'Local');
  return join(local, 'MatchaSearch', 'profile', 'agent.json');
}

function readDiscovery() {
  const path = discoveryPath();
  if (!existsSync(path)) return null;
  try {
    const data = JSON.parse(readFileSync(path, 'utf8'));
    if (data && Number.isInteger(data.port) && typeof data.token === 'string' && data.token) {
      if (data.protocolVersion && data.protocolVersion !== PROTOCOL_VERSION) return null;
      return data;
    }
  } catch {
    return null;
  }
  return null;
}

function candidateExes() {
  const candidates = [];
  if (process.env.MATCHA_EXE) candidates.push(process.env.MATCHA_EXE);
  const local = process.env.LOCALAPPDATA || join(homedir(), 'AppData', 'Local');
  candidates.push(join(local, 'Programs', 'Matcha Search', 'MatchaSearch.exe'));
  candidates.push(join(homedir(), 'Documents', 'Matcha-Search', 'src', 'MatchaSearch.App', 'bin', 'Release', 'net9.0-windows', 'MatchaSearch.exe'));
  return candidates;
}

function tryLaunch() {
  for (const exe of candidateExes()) {
    if (existsSync(exe)) {
      const child = spawn(exe, [], { detached: true, stdio: 'ignore', windowsHide: false });
      child.unref();
      return true;
    }
  }
  return false;
}

async function waitForDiscovery(timeoutMs = 15000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    const found = readDiscovery();
    if (found) return found;
    await new Promise((resolve) => setTimeout(resolve, 350));
  }
  return null;
}

function print(obj) {
  process.stdout.write(`${JSON.stringify(obj, null, 2)}\n`);
}

function fail(code, message) {
  print({ ok: false, error: code, message });
  process.exit(1);
}

async function callBridge(discovery, method, params = {}) {
  return new Promise((resolve, reject) => {
    const socket = connect({ host: '127.0.0.1', port: discovery.port });
    let buffer = '';
    let settled = false;
    const finish = (fn, value) => {
      if (settled) return;
      settled = true;
      try { socket.destroy(); } catch {}
      fn(value);
    };
    socket.setEncoding('utf8');
    socket.on('error', (err) => finish(reject, err));
    socket.on('timeout', () => finish(reject, new Error('bridge timeout')));
    socket.setTimeout(120000);
    socket.on('connect', () => {
      socket.write(`${JSON.stringify({ token: discovery.token, method, ...params })}\n`);
    });
    socket.on('data', (chunk) => {
      buffer += chunk;
      const newline = buffer.indexOf('\n');
      if (newline < 0) return;
      const line = buffer.slice(0, newline).trim();
      if (!line) return;
      try {
        finish(resolve, JSON.parse(line));
      } catch (err) {
        finish(reject, err);
      }
    });
  });
}

async function ensureBridge() {
  let discovery = readDiscovery();
  if (!discovery) {
    if (!tryLaunch()) {
      fail('bridge_unavailable', 'Matcha Search was not found. Install Matcha Search or set MATCHA_EXE to its executable path.');
    }
    discovery = await waitForDiscovery();
    if (!discovery) {
      fail('bridge_unavailable', 'Matcha Search started, but its agent bridge did not appear. Enable AI agent control in Privacy settings.');
    }
  }
  return discovery;
}

function usage() {
  print({
    ok: true,
    usage: [
      'node matcha.mjs ping',
      'node matcha.mjs tabs list',
      'node matcha.mjs tabs create --url https://example.com',
      'node matcha.mjs tabs activate --tab-id <id>',
      'node matcha.mjs tabs close --tab-id <id>',
      'node matcha.mjs goto --url https://example.com',
      'node matcha.mjs back | forward | reload | wait',
      'node matcha.mjs snapshot',
      'node matcha.mjs text',
      'node matcha.mjs screenshot [--path <file>]',
      'node matcha.mjs click --ref m3',
      'node matcha.mjs fill --ref m5 --value "hello"',
      'node matcha.mjs press --key Enter',
      'node matcha.mjs scroll [--direction up|down] [--amount 900]',
      'node matcha.mjs stop'
    ]
  });
}

function parseArgs(argv) {
  const out = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg.startsWith('--')) {
      const key = arg.slice(2);
      const next = argv[i + 1];
      if (next && !next.startsWith('--')) {
        out[key] = next;
        i++;
      } else {
        out[key] = true;
      }
    } else {
      out._.push(arg);
    }
  }
  return out;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const command = (args._[0] || '').toLowerCase();
  const sub = (args._[1] || '').toLowerCase();

  if (!command || command === 'help' || command === '--help') {
    usage();
    return;
  }

  const discovery = await ensureBridge();
  let method;
  let params = {};

  switch (command) {
    case 'ping':
      method = 'ping';
      break;
    case 'tabs':
      if (sub === 'list') method = 'tabs.list';
      else if (sub === 'create') { method = 'tabs.create'; params = { url: args.url }; }
      else if (sub === 'activate') { method = 'tabs.activate'; params = { tabId: args['tab-id'] || args.tabId }; }
      else if (sub === 'close') { method = 'tabs.close'; params = { tabId: args['tab-id'] || args.tabId }; }
      else fail('bad_usage', 'Use: tabs list | tabs create [--url <url>] | tabs activate --tab-id <id> | tabs close --tab-id <id>');
      break;
    case 'goto':
      method = 'goto'; params = { url: args.url };
      break;
    case 'back':
      method = 'back';
      break;
    case 'forward':
      method = 'forward';
      break;
    case 'reload':
      method = 'reload';
      break;
    case 'wait':
      method = 'wait_for';
      break;
    case 'snapshot':
      method = 'snapshot';
      break;
    case 'text':
      method = 'get_text';
      break;
    case 'screenshot':
      method = 'screenshot'; params = { path: args.path };
      break;
    case 'click':
      method = 'click'; params = { ref: args.ref };
      break;
    case 'fill':
      method = 'fill'; params = { ref: args.ref, value: args.value ?? '' };
      break;
    case 'press':
      method = 'press'; params = { key: args.key || 'Enter' };
      break;
    case 'scroll':
      method = 'scroll'; params = { direction: args.direction || 'down', amount: args.amount ? Number(args.amount) : undefined };
      break;
    case 'stop':
      method = 'stop';
      break;
    default:
      fail('bad_usage', `Unknown command: ${command}`);
  }

  let response;
  try {
    response = await callBridge(discovery, method, params);
  } catch (err) {
    fail('bridge_error', `Could not talk to the Matcha agent bridge: ${err.message}`);
  }

  if (!response || response.ok !== true) {
    fail(response?.error || 'bridge_error', response?.message || 'The bridge returned an error.');
  }

  print({ ok: true, result: response.result });
}

main().catch((err) => fail('internal', err.message || String(err)));
