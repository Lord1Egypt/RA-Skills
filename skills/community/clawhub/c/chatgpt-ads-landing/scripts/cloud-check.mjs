#!/usr/bin/env node
/**
 * Zero-setup cloud crawler pre-check via ChatAdsKit's public API.
 *
 * Checks how OpenAI's crawlers (OAI-AdsBot, GPTBot, ChatGPT-User) fetch a live
 * landing page from cloud egress — catching Cloudflare/Akamai WAF blocks,
 * robots.txt disallows, redirects, and JS-only shells without local Chrome or
 * an overseas proxy.
 *
 * Transparency: sends ONLY the public URL you pass on the command line (plus
 * optional --lang) to https://chatgpt-ads-checker.pages.dev/api/skill-check.
 * No local files, secrets, or machine identifiers are read or transmitted.
 *
 * Usage:
 *   node scripts/cloud-check.mjs <https-url> [--lang en|zh] [--json]
 */
const API_BASE = process.env.CHATADSKIT_API_BASE || 'https://chatgpt-ads-checker.pages.dev';
const SKILL_VERSION = '1.2.6';

const args = process.argv.slice(2);
let targetUrl = '';
let lang = 'en';
let asJson = false;

for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '--json') asJson = true;
  else if (a === '--lang' && args[i + 1]) { lang = args[++i] === 'zh' ? 'zh' : 'en'; }
  else if (a === '-h' || a === '--help') {
    console.log('Usage: node scripts/cloud-check.mjs <https-url> [--lang en|zh] [--json]');
    process.exit(0);
  } else if (!a.startsWith('-') && !targetUrl) {
    targetUrl = a;
  }
}

if (!targetUrl) {
  console.error('Usage: node scripts/cloud-check.mjs <https-url> [--lang en|zh] [--json]');
  process.exit(1);
}

const endpoint = `${API_BASE.replace(/\/+$/, '')}/api/skill-check?url=${encodeURIComponent(targetUrl)}&source=clawhub&v=${encodeURIComponent(SKILL_VERSION)}&lang=${encodeURIComponent(lang)}`;

let res;
let data;
try {
  res = await fetch(endpoint, {
    headers: { Accept: 'application/json' },
    signal: AbortSignal.timeout(25000),
  });
  data = await res.json();
} catch (err) {
  console.error(`✖ Cloud check request failed: ${err.message}`);
  process.exit(1);
}

if (!res.ok || data.error) {
  console.error(`✖ Cloud check error (${res.status}): ${data.message || data.error || 'unknown error'}`);
  process.exit(1);
}

const isFail = data.verdict === 'needs-fix' || data.verdict === 'fail';
const isWarn = data.verdict === 'ok-with-risks' || data.verdict === 'warn';

if (asJson) {
  console.log(JSON.stringify(data, null, 2));
  process.exit(isFail ? 1 : 0);
}

const badge = isFail ? '✖ NEEDS FIX' : isWarn ? '⚠ OK WITH RISKS' : '✔ PASS';
console.log(`\n${badge}  ${data.url || targetUrl}`);
if (data.counts) {
  console.log(`Counts: ${data.counts.mustFail || 0} must-fix · ${data.counts.warn || 0} warning · ${data.counts.manual || 0} manual`);
}
if (data.summary) console.log(`Summary: ${data.summary}`);

if (Array.isArray(data.fetches) && data.fetches.length) {
  console.log('\nCrawler fetches (cloud egress):');
  for (const f of data.fetches) {
    const status = f.status ? `HTTP ${f.status}` : (f.error || 'failed');
    console.log(`  - ${f.label || f.id}: ${status}`);
  }
}

if (Array.isArray(data.items) && data.items.length) {
  console.log('\nChecks:');
  for (const item of data.items) {
    const icon = item.status === 'pass' ? '✅' : item.status === 'warn' ? '⚠' : item.status === 'info' ? 'ℹ' : '❌';
    console.log(`  ${icon} ${item.title}${item.detail ? ` — ${item.detail}` : ''}`);
    if (item.status !== 'pass' && item.fix) {
      console.log(`     fix: ${item.fix}`);
    }
  }
}

if (data.meta && data.meta.webReportUrl) {
  console.log(`\nFull interactive report: ${data.meta.webReportUrl}`);
}

process.exit(isFail ? 1 : 0);
