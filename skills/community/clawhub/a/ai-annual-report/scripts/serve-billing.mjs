#!/usr/bin/env node
// Zero-dependency local HTTP server for the live Standard-Token API Cost Calculator.
// Re-scans local Antigravity, Codex, WorkBuddy, and Claude Code logs on demand.
//
// Usage:
//   node serve-billing.mjs [--year 2026] [--port 18899]

import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';
import os from 'node:os';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const COLLECT = path.resolve(__dirname, 'collect.mjs');
const TEMPLATE = path.resolve(__dirname, '..', 'resources', 'billing-template.html');

function parseArgs(argv) {
  const args = { year: String(new Date().getFullYear()), port: 18899, projectMap: '' };
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i], v = argv[i + 1];
    if (k === '--year' && v) { args.year = v; i++; }
    else if (k === '--port' && v) { args.port = Number(v) || 18899; i++; }
    else if (k === '--project-map' && v) { args.projectMap = v; i++; }
  }
  return args;
}

function safeJsonForHtml(obj) {
  return JSON.stringify(obj)
    .replace(/</g, '\\u003c')
    .replace(/>/g, '\\u003e')
    .replace(/\u2028/g, '\\u2028')
    .replace(/\u2029/g, '\\u2029');
}

function collectFresh(opts) {
  const tmp = path.join(os.tmpdir(), `ai-billing-live-${process.pid}-${Date.now()}.json`);
  const cliArgs = [COLLECT, '--year', opts.year, '--out', tmp];
  if (opts.projectMap && fs.existsSync(path.resolve(opts.projectMap))) {
    cliArgs.push('--project-map', path.resolve(opts.projectMap));
  }
  try {
    execFileSync(process.execPath, cliArgs, { stdio: 'ignore' });
    return JSON.parse(fs.readFileSync(tmp, 'utf8'));
  } finally {
    if (fs.existsSync(tmp)) fs.unlinkSync(tmp);
  }
}

const opts = parseArgs(process.argv);
let cached = collectFresh(opts);

const server = http.createServer((req, res) => {
  const url = (req.url || '/').split('?')[0];
  if (url === '/api/data') {
    try {
      cached = collectFresh(opts);
      res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
      res.end(JSON.stringify(cached));
    } catch (err) {
      res.writeHead(500, { 'Content-Type': 'application/json; charset=utf-8' });
      res.end(JSON.stringify({ error: err.message }));
    }
    return;
  }
  if (url === '/' || url === '/index.html') {
    const tpl = fs.readFileSync(TEMPLATE, 'utf8');
    const html = tpl
      .replace('/*__REPORT_DATA_PLACEHOLDER__*/null', () => safeJsonForHtml(cached))
      .replace('/*__LIVE_API_URL__*/""', () => JSON.stringify('/api/data'));
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' });
    res.end(html);
    return;
  }
  res.writeHead(404);
  res.end('Not found');
});

server.listen(opts.port, '127.0.0.1', () => {
  console.log(`Live billing server running at http://127.0.0.1:${opts.port}/ (year=${opts.year})`);
});
