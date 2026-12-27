'use strict';
// agent-card-writer 0.2.1 (fix run 2) — the compact context.
// R1, TC-S2-1, TC-S2-2: in the real containers the 0.2.0 context step printed a
// 146 KB index of 300 pages and the run ran out of time before submit. The
// context command now prints at most 60 pages, ranked by source_count desc then
// updated_at desc, each {slug, title, source_count, summary<=100 chars}, plus
// total_pages, existing, discarded and limits.

const { test } = require('node:test');
const assert = require('node:assert/strict');
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const { execFile } = require('node:child_process');

const lib = require('../scripts/lib');

const DIR = path.join(__dirname, '..');
const SCRIPT = path.join(DIR, 'scripts', 'agent-card-writer.js');
const TOKEN = 'gw-test-token-compact-71c2';

// 300 pages shaped like the real index (fields slug,type,title,summary,source_count,updated_at).
function bigContext() {
  const pages = [];
  for (let i = 0; i < 300; i += 1) {
    pages.push({
      slug: `page-${String(i).padStart(3, '0')}-${'x'.repeat(20)}`,
      type: i % 3 === 0 ? 'entity' : 'concept',
      title: `Page number ${i} about a fairly long subject title`,
      summary: `Summary ${i}: ${'This page describes something the person wrote down at length. '.repeat(6)}`,
      source_count: i % 17,
      updated_at: new Date(Date.UTC(2026, 0, 1) + i * 3600 * 1000).toISOString(),
    });
  }
  return {
    enabled: true,
    role: 'sharer',
    pages,
    existing: [{ dedup_key: 'hijavis', topic: 'HiJavis', summary: 'Knows HiJavis. Builds it.', status: 'pending' }],
    discarded: [{ topic: 'Cooking', topic_slug: 'cooking' }],
    limits: { summary_max_chars: 280, max_pages: 300 },
  };
}

test('R1 TC-S2-1 compact context: 300 pages -> at most 60, ranked source_count desc then updated_at desc', () => {
  const ctx = bigContext();
  const out = lib.compactContext(ctx);
  assert.equal(out.pages.length, 60);
  assert.equal(out.total_pages, 300);
  for (let i = 1; i < out.pages.length; i += 1) {
    const a = out.pages[i - 1];
    const b = out.pages[i];
    assert.ok(a.source_count >= b.source_count, `rank ${i}: source_count desc`);
  }
  // Expected order computed independently.
  const expected = ctx.pages.slice().sort((a, b) => (b.source_count - a.source_count)
    || (Date.parse(b.updated_at) - Date.parse(a.updated_at))).slice(0, 60).map((p) => p.slug);
  assert.deepEqual(out.pages.map((p) => p.slug), expected);
  assert.equal(out.pages[0].source_count, 16);
});

test('R1 R11 TC-S2-1 compact context: each page is {slug, title, source_count, summary, updated} with summary <= 100 chars', () => {
  const out = lib.compactContext(bigContext());
  for (const p of out.pages) {
    assert.deepEqual(Object.keys(p).sort(), ['slug', 'source_count', 'summary', 'title', 'updated']);
    assert.match(p.updated, /^\d{4}-\d{2}-\d{2}$/);
    assert.ok(Array.from(p.summary).length <= 100, `summary ${Array.from(p.summary).length} chars`);
  }
  assert.ok(out.pages[0].summary.endsWith('…'), 'a clipped summary is marked');
  const short = lib.compactContext({ enabled: true, pages: [{ slug: 'a', title: 'A', summary: '  Short   one. ', source_count: 2 }] });
  assert.equal(short.pages[0].summary, 'Short one.');
});

test('R1 TC-S2-1 compact context: keeps enabled, role, existing, discarded and limits', () => {
  const ctx = bigContext();
  const out = lib.compactContext(ctx);
  assert.equal(out.enabled, true);
  assert.equal(out.role, 'sharer');
  assert.deepEqual(out.existing, ctx.existing);
  assert.deepEqual(out.discarded, ctx.discarded);
  assert.equal(out.limits.summary_max_chars, 280);
  assert.equal(out.limits.pages_shown_max, 60);
  assert.equal(out.limits.page_summary_max_chars, 100);
});

test('R1 TC-S2-1 compact context: printed JSON of a 300-page index is under 20 KB', () => {
  const text = lib.formatContext(lib.compactContext(bigContext()));
  const bytes = Buffer.byteLength(text, 'utf8');
  assert.ok(bytes < 20 * 1024, `printed ${bytes} bytes`);
  assert.equal(JSON.parse(text).pages.length, 60);
});

test('R1 TC-S2-2 compact context: disabled or empty index -> no pages, total_pages 0, never throws', () => {
  for (const ctx of [{ enabled: false }, { enabled: true, pages: [] }, null, {}]) {
    const out = lib.compactContext(ctx);
    assert.deepEqual(out.pages, []);
    assert.equal(out.total_pages, 0);
    assert.deepEqual(out.existing, []);
    assert.deepEqual(out.discarded, []);
  }
  assert.equal(lib.compactContext({ enabled: false }).enabled, false);
});

test('R1 TC-S2-2 compact context: bad source_count / updated_at sort last, ties keep a stable order', () => {
  const out = lib.compactContext({
    enabled: true,
    pages: [
      { slug: 'b', title: 'B', summary: 's', source_count: null, updated_at: 'nope' },
      { slug: 'a', title: 'A', summary: 's', source_count: 3 },
      { slug: 'c', title: 'C', summary: 's', source_count: 3, updated_at: '2026-11-01T00:00:00Z' },
    ],
  });
  assert.deepEqual(out.pages.map((p) => p.slug), ['c', 'a', 'b']);
  assert.equal(out.pages[2].source_count, 0);
});

function startFake(context) {
  const server = http.createServer((req, res) => {
    req.resume();
    req.on('end', () => {
      res.setHeader('Content-Type', 'application/json');
      if (req.method === 'GET' && req.url === '/api/a2a-match/skill/context') {
        res.end(JSON.stringify(context));
        return;
      }
      res.statusCode = 404;
      res.end('{}');
    });
  });
  return new Promise((resolve) => {
    server.listen(0, '127.0.0.1', () => {
      resolve({ url: `http://127.0.0.1:${server.address().port}`, close: () => new Promise((r) => server.close(r)) });
    });
  });
}

test('R1 TC-S2-1 context CLI: prints the compact index (<= 60 pages, < 20 KB) for a 300-page server answer', async () => {
  const fake = await startFake(bigContext());
  try {
    const env = { PATH: process.env.PATH, NO_PROXY: '*', JAVIS_SERVER_URL: fake.url, OPENCLAW_GATEWAY_TOKEN: TOKEN };
    const r = await new Promise((resolve) => {
      const child = execFile(process.execPath, [SCRIPT, 'context'], { env, timeout: 15000 }, (err, stdout, stderr) => {
        resolve({ code: err ? 1 : 0, stdout, stderr });
      });
      child.stdin.end('');
    });
    assert.equal(r.code, 0, r.stderr);
    assert.ok(Buffer.byteLength(r.stdout, 'utf8') < 20 * 1024);
    const out = JSON.parse(r.stdout);
    assert.equal(out.pages.length, 60);
    assert.equal(out.total_pages, 300);
    assert.ok(!r.stdout.includes(TOKEN));
  } finally { await fake.close(); }
});

test('R1 TC-S2-1 SKILL.md 0.2.1: one pass over the compact list, submit once, no extra listing', () => {
  const md = fs.readFileSync(path.join(DIR, 'SKILL.md'), 'utf8');
  assert.match(md, /at most 60/);
  assert.match(md, /total_pages/);
  assert.match(md, /one pass/i);
  assert.match(md, /submit.{0,20}once/i);
  assert.match(md, /do not list|never list/i);
  assert.doesNotMatch(md, /updated_at\}/, 'the compact page has no updated_at field');
});

test('R1 TC-S2-1 version 0.3.0 (compact context since 0.2.1): package.json, SKILL_VERSION and README', () => {
  const pkg = JSON.parse(fs.readFileSync(path.join(DIR, 'package.json'), 'utf8'));
  assert.equal(pkg.version, '0.3.0');
  assert.equal(lib.SKILL_VERSION, '0.3.0');
  const readme = fs.readFileSync(path.join(DIR, 'README.md'), 'utf8');
  assert.match(readme, /0\.2\.1/);
  assert.match(readme, /current version 0\.3\.0/);
  assert.match(readme, /60 pages/);
});
