'use strict';
// agent-card-writer 0.2.0 — up to 3 topics per person (fix run 1).
// R1 TC-S2-1 multi-topic: submit takes {"topics": [...]} (strongest first, at most 3),
// writes one pending agent_card_summary row per topic (dedup_key = topic slug) in ONE
// upsert, keeps rows it did not resend (upsert never deletes), and refuses duplicate
// topics or a topic that is a sub-area of another. TC-S2-2: every topic's summary obeys
// the per-row rules (2-3 sentences, <= 280 chars, no personal data).
// Never calls a real server: every request goes to an http server on 127.0.0.1.

const { test } = require('node:test');
const assert = require('node:assert/strict');
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const { execFile } = require('node:child_process');

const lib = require('../scripts/lib');

const DIR = path.join(__dirname, '..');
const SCRIPT = path.join(DIR, 'scripts', 'agent-card-writer.js');
const TOKEN = 'gw-test-token-multi-77aa01';

const T1 = {
  topic: 'Local-first personal agent memory',
  summary: 'Builds a local-first memory layer for personal AI agents. Has written about wiki ingest, '
    + 'supersession and agent access.',
  wiki_pages: 22,
  notes: 61,
  source_page_ids: ['agent-brain', 'wiki-ingest'],
};
const T2 = {
  topic: 'Artificial intelligence and machine learning',
  summary: 'Follows AI and machine learning research closely. Has notes on speech recognition models '
    + 'and model evaluation.',
  wiki_pages: 15,
  notes: 40,
  source_page_ids: ['machine-learning', 'asr-models'],
};
const T3 = {
  topic: 'HiJavis',
  summary: 'Knows HiJavis from building it: the iOS app and the server. Has written about its skills '
    + 'and the earbud recording flow.',
  wiki_pages: 14,
  notes: 37,
  source_page_ids: ['hijavis'],
};

function startFake() {
  const requests = [];
  const server = http.createServer((req, res) => {
    let raw = '';
    req.on('data', (c) => { raw += c; });
    req.on('end', () => {
      requests.push({ method: req.method, url: req.url, headers: req.headers, body: raw ? JSON.parse(raw) : null });
      res.setHeader('Content-Type', 'application/json');
      if (req.method === 'POST' && req.url === '/api/skill/data') {
        const n = raw ? JSON.parse(raw).items.length : 0;
        res.end(JSON.stringify({ upserted: n, unchanged: 0, deleted: 0 }));
        return;
      }
      res.statusCode = 404;
      res.end('{}');
    });
  });
  return new Promise((resolve) => {
    server.listen(0, '127.0.0.1', () => {
      const url = `http://127.0.0.1:${server.address().port}`;
      resolve({ url, requests, close: () => new Promise((r) => server.close(r)) });
    });
  });
}

function run(args, { url, stdin } = {}) {
  const env = { PATH: process.env.PATH, NO_PROXY: '*', OPENCLAW_GATEWAY_TOKEN: TOKEN };
  if (url) env.JAVIS_SERVER_URL = url;
  return new Promise((resolve) => {
    const child = execFile(process.execPath, [SCRIPT, ...args], { env, timeout: 15000 }, (err, stdout, stderr) => {
      resolve({ code: err ? (typeof err.code === 'number' ? err.code : 1) : 0, stdout, stderr });
    });
    child.stdin.end(stdin == null ? '' : stdin);
  });
}

// ---- validation ----------------------------------------------------------------

test('R1 TC-S2-1 multi-topic: {"topics": [3 topics]} validates to 3 submissions, strongest first', () => {
  const subs = lib.validateSubmissions({ topics: [T1, T2, T3] });
  assert.equal(subs.length, 3);
  assert.deepEqual(subs.map((s) => s.topic_slug), [
    'local-first-personal-agent-memory',
    'artificial-intelligence-and-machine-learning',
    'hijavis',
  ]);
  assert.deepEqual(subs.map((s) => s.rank), [1, 2, 3]);
  assert.equal(subs[0].summary, T1.summary);
});

test('R1 TC-S2-1 multi-topic: one or two topics are fine; an empty list or {"topic": null} writes nothing', () => {
  assert.equal(lib.validateSubmissions({ topics: [T2] }).length, 1);
  assert.equal(lib.validateSubmissions({ topics: [T1, T3] }).length, 2);
  assert.deepEqual(lib.validateSubmissions({ topics: [] }), []);
  assert.deepEqual(lib.validateSubmissions({ topic: null }), []);
});

test('R1 TC-S2-1 multi-topic: the single-topic 0.1.0 shape still works as a list of one', () => {
  const subs = lib.validateSubmissions(T3);
  assert.equal(subs.length, 1);
  assert.equal(subs[0].topic_slug, 'hijavis');
  assert.equal(subs[0].rank, 1);
});

test('R1 TC-S2-1 multi-topic: more than 3 topics is refused', () => {
  const T4 = { ...T3, topic: 'Obsidian note taking', source_page_ids: ['obsidian'] };
  assert.throws(() => lib.validateSubmissions({ topics: [T1, T2, T3, T4] }), /at most 3/);
});

test('R1 TC-S2-1 multi-topic: topics must be an array of objects', () => {
  assert.throws(() => lib.validateSubmissions({ topics: 'HiJavis' }), /topics/);
  assert.throws(() => lib.validateSubmissions({ topics: [null] }), /topics\[0\]/);
  assert.throws(() => lib.validateSubmissions({ topics: [T1, { ...T2, topic: null }] }), /topics\[1\]/);
  assert.throws(() => lib.validateSubmissions([T1]), /object/);
});

test('R1 TC-S2-1 multi-topic: two topics with the same slug are refused', () => {
  assert.throws(() => lib.validateSubmissions({ topics: [T3, { ...T1, topic: 'hijavis!' }] }), /same topic|duplicate/i);
});

test('R1 TC-S2-1 multi-topic: a topic that is a sub-area of another is refused', () => {
  assert.throws(
    () => lib.validateSubmissions({ topics: [T3, { ...T1, topic: 'HiJavis iOS app' }] }),
    /sub-area/,
  );
  assert.throws(
    () => lib.validateSubmissions({ topics: [{ ...T2, topic: 'Machine learning' }, T2] }),
    /sub-area/,
  );
  // Sharing a word is not a sub-area.
  assert.equal(lib.validateSubmissions({ topics: [
    { ...T1, topic: 'Agent memory' },
    { ...T2, topic: 'Agent protocols' },
  ] }).length, 2);
});

test('R1 TC-S2-2 multi-topic: each topic obeys the per-row rules; the error names the topic index', () => {
  assert.throws(() => lib.validateSubmissions({ topics: [T1, { ...T2, summary: 'x'.repeat(300) }] }), /topics\[1\].*280/);
  assert.throws(() => lib.validateSubmissions({ topics: [T1, T2, { ...T3, summary: 'Only one sentence here.' }] }), /topics\[2\].*sentence/);
  assert.throws(() => lib.validateSubmissions({ topics: [{ ...T1, summary: 'Knows it. Mail sam@example.com now.' }] }), /topics\[0\].*email/);
  assert.throws(() => lib.validateSubmissions({ topics: [T1, { ...T2, summary: 'Knows AI. Call +1 415 555 0100 today.' }] }), /topics\[1\].*phone/);
});

// ---- the POST body -------------------------------------------------------------

test('R1 TC-S2-1 multi-topic: one upsert body with one pending row per topic, keyed by topic slug, in rank order', () => {
  const body = lib.buildBodyMany(lib.validateSubmissions({ topics: [T1, T2, T3] }), { now: '2026-12-02T09:00:00.000Z' });
  assert.equal(body.skill, 'agent-card-writer');
  assert.equal(body.type, 'agent_card_summary');
  assert.equal(body.merge, 'upsert');
  assert.equal(body.items.length, 3);
  assert.deepEqual(body.items.map((i) => i.dedup_key), [
    'local-first-personal-agent-memory',
    'artificial-intelligence-and-machine-learning',
    'hijavis',
  ]);
  for (const [i, item] of body.items.entries()) {
    assert.equal(item.status, 'pending');
    assert.equal(item.payload.rank, i + 1);
    assert.equal(item.payload.topic_slug, item.dedup_key);
    assert.equal(item.payload.skill_version, '0.2.1');
    assert.equal(item.payload.written_at, '2026-12-02T09:00:00.000Z');
  }
  assert.deepEqual(body.items[1].payload, {
    topic: T2.topic,
    topic_slug: 'artificial-intelligence-and-machine-learning',
    summary: T2.summary,
    wiki_pages: 15,
    notes: 40,
    source_page_ids: ['machine-learning', 'asr-models'],
    rank: 2,
    written_at: '2026-12-02T09:00:00.000Z',
    skill_version: '0.2.1',
  });
});

test('R1 TC-S2-1 multi-topic: submit POSTs all topics in ONE request and prints the counts', async () => {
  const fake = await startFake();
  try {
    const r = await run(['submit'], { url: fake.url, stdin: JSON.stringify({ topics: [T1, T2, T3] }) });
    assert.equal(r.code, 0, r.stderr);
    assert.equal(fake.requests.length, 1);
    const [req] = fake.requests;
    assert.equal(req.url, '/api/skill/data');
    assert.equal(req.headers.authorization, `Bearer ${TOKEN}`);
    assert.equal(req.body.merge, 'upsert', 'upsert: rows for topics not resent are kept');
    assert.deepEqual(req.body.items.map((i) => i.dedup_key), [
      'local-first-personal-agent-memory',
      'artificial-intelligence-and-machine-learning',
      'hijavis',
    ]);
    assert.deepEqual(JSON.parse(r.stdout), { upserted: 3, unchanged: 0, deleted: 0 });
    assert.ok(!(r.stdout + r.stderr).includes(TOKEN));
  } finally { await fake.close(); }
});

test('R1 TC-S2-1 multi-topic: {"topics": []} prints "nothing to write" and sends nothing', async () => {
  const fake = await startFake();
  try {
    const r = await run(['submit'], { url: fake.url, stdin: '{"topics": []}' });
    assert.equal(r.code, 0, r.stderr);
    assert.match(r.stdout, /nothing to write/);
    assert.equal(fake.requests.length, 0);
  } finally { await fake.close(); }
});

test('R1 TC-S2-2 multi-topic: one bad topic refuses the whole submit, one-line error, nothing sent', async () => {
  const fake = await startFake();
  try {
    const r = await run(['submit'], { url: fake.url, stdin: JSON.stringify({ topics: [T1, { ...T2, summary: 'One. Two. Three. Four.' }] }) });
    assert.notEqual(r.code, 0);
    assert.equal(r.stderr.trim().split('\n').length, 1);
    assert.match(r.stderr, /topics\[1\]/);
    assert.equal(fake.requests.length, 0);
  } finally { await fake.close(); }
});

// ---- SKILL.md / package --------------------------------------------------------

test('R1 TC-S2-1 multi-topic: SKILL.md asks for up to 3 distinct topics, strongest first, and the topics list', () => {
  const md = fs.readFileSync(path.join(DIR, 'SKILL.md'), 'utf8');
  assert.match(md, /up to 3 topics/i);
  assert.match(md, /strongest first/i);
  assert.match(md, /sub-area/i);
  assert.match(md, /"topics": \[/);
  assert.match(md, /discarded/);
  assert.doesNotMatch(md, /the ONE topic/);
});

test('R1 TC-S2-1 multi-topic: package.json, SKILL_VERSION and README say 0.2.1 (multi-topic since 0.2.0)', () => {
  const pkg = JSON.parse(fs.readFileSync(path.join(DIR, 'package.json'), 'utf8'));
  assert.equal(pkg.version, '0.2.1');
  assert.equal(lib.SKILL_VERSION, '0.2.1');
  assert.match(pkg.description, /up to 3 topics/i);
  const readme = fs.readFileSync(path.join(DIR, 'README.md'), 'utf8');
  assert.match(readme, /up to 3 topics/i);
  assert.match(readme, /0\.2\.0/);
});
