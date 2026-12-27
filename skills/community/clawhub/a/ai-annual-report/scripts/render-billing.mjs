#!/usr/bin/env node
// Compiles report_data.json + resources/billing-template.html into a single,
// 100% offline, self-contained interactive standard-Token API cost calculator.

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DEFAULT_TEMPLATE = path.resolve(__dirname, '..', 'resources', 'billing-template.html');

function parseArgs(argv) {
  const args = { data: '', template: DEFAULT_TEMPLATE, out: './ai-cost-calculator.html' };
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i];
    const v = argv[i + 1];
    if (k === '--data' && v) { args.data = v; i++; }
    else if (k === '--template' && v) { args.template = v; i++; }
    else if (k === '--out' && v) { args.out = v; i++; }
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

function main() {
  const opts = parseArgs(process.argv);
  if (!opts.data) {
    console.error('Usage: node render-billing.mjs --data <report_data.json> --out <ai-cost-calculator.html>');
    process.exit(1);
  }
  const data = JSON.parse(fs.readFileSync(path.resolve(opts.data), 'utf8'));
  const tpl = fs.readFileSync(path.resolve(opts.template), 'utf8');
  const marker = '/*__REPORT_DATA_PLACEHOLDER__*/null';
  if (!tpl.includes(marker)) throw new Error('Billing template missing data placeholder marker.');
  const html = tpl.replace(marker, () => safeJsonForHtml(data));
  const outPath = path.resolve(opts.out);
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, html, 'utf8');
  console.log(`Rendered billing calculator: ${outPath} (${(Buffer.byteLength(html, 'utf8') / 1024).toFixed(1)} KB)`);
}

main();
