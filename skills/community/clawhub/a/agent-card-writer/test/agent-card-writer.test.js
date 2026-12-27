'use strict';
// agent-card-writer — context and submit against a local fake javis-server.
// R1 (one pending agent_card_summary row per account, topic + summary + counts),
// TC-S2-1 (the sharer's row), TC-S2-2 (the asker's row; summaries hold no
// personal data). R16: the row carries skill_version 0.3.0 (0.2.1 = fix run 2, compact context; 0.2.0 = fix run 1, multi-topic
// cases live in multi-topic.test.js). The 0.1.0 single-topic shape still submits.
// Never calls a real server: every request goes to an http server on 127.0.0.1.

const { test } = require('node:test');
const assert = require('node:assert/strict');
const http = require('node:http');
const path = require('node:path');
const { execFile } = require('node:child_process');

const lib = require('../scripts/lib');
const cli = require('../scripts/agent-card-writer');

const SCRIPT = path.join(__dirname, '..', 'scripts', 'agent-card-writer.js');
const TOKEN = 'gw-test-token-5f1e9c0a7b3d';

const CONTEXT = {
  enabled: true,
  role: 'sharer',
  pages: [
    { slug: 'hijavis', type: 'entity', title: 'HiJavis', summary: 'Voice app.', source_count: 12, updated_at: '2026-11-30T10:00:00Z' },
  ],
  existing: [],
  limits: { summary_max_chars: 280, max_pages: 300 },
};

const GOOD = {
  topic: 'HiJavis',
  summary: 'Knows HiJavis from building it: the iOS app, the server and the earbud recording flow. '
    + 'Has written about its skills, agent access and the A2A test switch.',
  wiki_pages: 14,
  notes: 37,
  source_page_ids: ['hijavis', 'hijavis-ios-app', 'agent-access'],
};

// A fake javis-server: records every request, answers context and skill/data.
function startFake({ contextStatus = 200, postStatus = 200 } = {}) {
  const requests = [];
  const server = http.createServer((req, res) => {
    let raw = '';
    req.on('data', (c) => { raw += c; });
    req.on('end', () => {
      requests.push({ method: req.method, url: req.url, headers: req.headers, body: raw ? JSON.parse(raw) : null });
      res.setHeader('Content-Type', 'application/json');
      if (req.method === 'GET' && req.url === '/api/a2a-match/skill/context') {
        res.statusCode = contextStatus;
        res.end(JSON.stringify(contextStatus === 200 ? CONTEXT : { detail: 'nope' }));
        return;
      }
      if (req.method === 'POST' && req.url === '/api/skill/data') {
        res.statusCode = postStatus;
        res.end(JSON.stringify(postStatus === 200 ? { upserted: 1, unchanged: 0, deleted: 0 } : { detail: 'bad' }));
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

// Run the CLI as a child process (async, so the in-process fake keeps serving).
function run(args, { url, stdin, token = TOKEN } = {}) {
  const env = { PATH: process.env.PATH, NO_PROXY: '*' };
  if (url) env.JAVIS_SERVER_URL = url;
  if (token) env.OPENCLAW_GATEWAY_TOKEN = token;
  return new Promise((resolve) => {
    const child = execFile(process.execPath, [SCRIPT, ...args], { env, timeout: 15000 }, (err, stdout, stderr) => {
      resolve({ code: err ? (typeof err.code === 'number' ? err.code : 1) : 0, stdout, stderr });
    });
    child.stdin.end(stdin == null ? '' : stdin);
  });
}

// ---- context ----------------------------------------------------------------

test('context [R1, TC-S2-1]: GETs /api/a2a-match/skill/context with the gateway bearer and prints the compact JSON', async () => {
  const fake = await startFake();
  try {
    const r = await run(['context'], { url: fake.url });
    assert.equal(r.code, 0, r.stderr);
    assert.equal(fake.requests.length, 1);
    const [req] = fake.requests;
    assert.equal(req.method, 'GET');
    assert.equal(req.url, '/api/a2a-match/skill/context');
    assert.equal(req.headers.authorization, `Bearer ${TOKEN}`);
    // 0.2.1: the printed JSON is the compact form (see compact-context.test.js).
    assert.deepEqual(JSON.parse(r.stdout), lib.compactContext(CONTEXT));
    assert.deepEqual(JSON.parse(r.stdout).pages, [
      { slug: 'hijavis', title: 'HiJavis', source_count: 12, summary: 'Voice app.', updated: '2026-11-30' },
    ]);
  } finally { await fake.close(); }
});

test('context [R1]: an HTTP error exits non-zero with one line and never prints the token', async () => {
  const fake = await startFake({ contextStatus: 403 });
  try {
    const r = await run(['context'], { url: fake.url });
    assert.notEqual(r.code, 0);
    assert.equal(r.stderr.trim().split('\n').length, 1, 'one-line error');
    assert.match(r.stderr, /403/);
    assert.ok(!(r.stdout + r.stderr).includes(TOKEN));
  } finally { await fake.close(); }
});

test('context [R1]: without OPENCLAW_GATEWAY_TOKEN it exits non-zero and sends nothing', async () => {
  const fake = await startFake();
  try {
    const r = await run(['context'], { url: fake.url, token: null });
    assert.notEqual(r.code, 0);
    assert.match(r.stderr, /OPENCLAW_GATEWAY_TOKEN/);
    assert.equal(fake.requests.length, 0);
  } finally { await fake.close(); }
});

test('server url [R1]: defaults to http://javis-server:8000, JAVIS_SERVER_URL overrides it', () => {
  const saved = process.env.JAVIS_SERVER_URL;
  try {
    delete process.env.JAVIS_SERVER_URL;
    assert.equal(lib.serverUrl(), 'http://javis-server:8000');
    process.env.JAVIS_SERVER_URL = 'http://example.test:9/';
    assert.equal(lib.serverUrl(), 'http://example.test:9');
  } finally {
    if (saved === undefined) delete process.env.JAVIS_SERVER_URL; else process.env.JAVIS_SERVER_URL = saved;
  }
});

// ---- the slug rule -----------------------------------------------------------

test('topic_slug [R1, TC-S2-1]: lowercase, non-alphanumerics become "-", trimmed, at most 60', () => {
  assert.equal(lib.topicSlug('HiJavis'), 'hijavis');
  assert.equal(lib.topicSlug('  HiJavis  iOS app! '), 'hijavis-ios-app');
  assert.equal(lib.topicSlug('A2A / agent-to-agent (step 2)'), 'a2a-agent-to-agent-step-2');
  assert.equal(lib.topicSlug('--Café & Crème--'), 'cafe-creme');
  const long = lib.topicSlug('word '.repeat(40));
  assert.ok(long.length <= 60, `got ${long.length}`);
  assert.doesNotMatch(long, /^-|-$/);
  assert.match(long, /^[a-z0-9-]+$/);
});

test('topic_slug [R1]: a topic with no ASCII letters still gets a stable, non-empty slug', () => {
  const a = lib.topicSlug('智能耳机');
  assert.match(a, /^topic-[0-9a-f]{12}$/);
  assert.equal(lib.topicSlug('智能耳机'), a);
  assert.notEqual(lib.topicSlug('语音助手'), a);
});

// ---- submit validation --------------------------------------------------------

function rejects(sub, re) {
  assert.throws(() => lib.validateSubmission(sub), re);
}

test('submit validation [R1, TC-S2-2]: a good submission passes and is normalised', () => {
  const v = lib.validateSubmission({ ...GOOD, topic: '  HiJavis ' });
  assert.equal(v.topic, 'HiJavis');
  assert.equal(v.topic_slug, 'hijavis');
  assert.equal(v.summary, GOOD.summary);
  assert.equal(v.wiki_pages, 14);
  assert.equal(v.notes, 37);
  assert.deepEqual(v.source_page_ids, GOOD.source_page_ids);
});

test('submit validation [R1]: {"topic": null} means nothing to write', () => {
  assert.equal(lib.validateSubmission({ topic: null }), null);
});

test('submit validation [R1]: topic must be a non-empty string of at most 120 chars, or null', () => {
  rejects({ ...GOOD, topic: '' }, /topic/);
  rejects({ ...GOOD, topic: '   ' }, /topic/);
  rejects({ ...GOOD, topic: 7 }, /topic/);
  rejects({ ...GOOD, topic: 'x'.repeat(121) }, /topic/);
  const { topic, ...noTopic } = GOOD;
  rejects(noTopic, /topic/);
  assert.equal(lib.validateSubmission({ ...GOOD, topic: 'x'.repeat(120) }).topic.length, 120);
});

test('submit validation [R1, TC-S2-2]: summary longer than 280 chars is refused', () => {
  const long = `${'a'.repeat(150)}. ${'b'.repeat(150)}.`;
  rejects({ ...GOOD, summary: long }, /280/);
  rejects({ ...GOOD, summary: '' }, /summary/);
  rejects({ ...GOOD, summary: null }, /summary/);
});

test('submit validation [R1, TC-S2-2]: summary must be 2-3 sentences', () => {
  rejects({ ...GOOD, summary: 'Knows HiJavis well from building it.' }, /sentence/);
  rejects({ ...GOOD, summary: 'One. Two. Three. Four.' }, /sentence/);
  assert.ok(lib.validateSubmission({ ...GOOD, summary: 'Knows HiJavis. Built the app v0.6.6.3 and the server. Ships often.' }));
  assert.equal(lib.countSentences('他做了 HiJavis。也写了服务器。'), 2);
  assert.equal(lib.countSentences('Built v0.6.6.3 of it! Really? Yes'), 3);
});

test('submit validation [R1, TC-S2-2]: an email or phone number in the topic or summary is refused', () => {
  rejects({ ...GOOD, summary: 'Knows HiJavis. Reach him at sam@example.com for more.' }, /email/);
  rejects({ ...GOOD, summary: 'Knows HiJavis. Call +1 415 555 0100 for more.' }, /phone/);
  rejects({ ...GOOD, summary: 'Knows HiJavis. Call (415) 555-0100 for more.' }, /phone/);
  rejects({ ...GOOD, summary: 'Knows HiJavis. 手机 13812345678 随时打。' }, /phone/);
  rejects({ ...GOOD, topic: 'mail sam@example.com' }, /email/);
  // Versions, years, dates and counts are not phone numbers.
  assert.ok(lib.validateSubmission({
    ...GOOD,
    summary: 'Shipped HiJavis 0.6.6.3 on 2026-12-01 after 2025-2026 work. Wrote 1,500 notes and 300 pages.',
  }));
});

test('submit validation [R1]: wiki_pages and notes are ints >= 0, source_page_ids at most 50 strings', () => {
  rejects({ ...GOOD, wiki_pages: -1 }, /wiki_pages/);
  rejects({ ...GOOD, wiki_pages: 1.5 }, /wiki_pages/);
  rejects({ ...GOOD, notes: '3' }, /notes/);
  rejects({ ...GOOD, notes: undefined }, /notes/);
  rejects({ ...GOOD, source_page_ids: 'hijavis' }, /source_page_ids/);
  rejects({ ...GOOD, source_page_ids: [1, 2] }, /source_page_ids/);
  rejects({ ...GOOD, source_page_ids: Array.from({ length: 51 }, (_, i) => `p${i}`) }, /source_page_ids/);
  assert.ok(lib.validateSubmission({ ...GOOD, wiki_pages: 0, notes: 0, source_page_ids: [] }));
  assert.equal(lib.validateSubmission({ ...GOOD, source_page_ids: Array.from({ length: 50 }, (_, i) => `p${i}`) }).source_page_ids.length, 50);
});

// ---- the exact POST body ------------------------------------------------------

test('submit body [R1, R16, TC-S2-1]: one pending agent_card_summary upsert, keyed by the topic slug', () => {
  const body = lib.buildBody(lib.validateSubmission(GOOD), { now: '2026-12-01T09:00:00.000Z' });
  assert.deepEqual(body, {
    skill: 'agent-card-writer',
    type: 'agent_card_summary',
    merge: 'upsert',
    items: [{
      dedup_key: 'hijavis',
      status: 'pending',
      payload: {
        topic: 'HiJavis',
        topic_slug: 'hijavis',
        summary: GOOD.summary,
        wiki_pages: 14,
        notes: 37,
        source_page_ids: ['hijavis', 'hijavis-ios-app', 'agent-access'],
        written_at: '2026-12-01T09:00:00.000Z',
        skill_version: '0.3.0',
      },
    }],
  });
});

test('submit [R1, TC-S2-1, TC-S2-2]: POSTs the exact body with the bearer and prints the server counts', async () => {
  const fake = await startFake();
  try {
    const r = await run(['submit'], { url: fake.url, stdin: JSON.stringify(GOOD) });
    assert.equal(r.code, 0, r.stderr);
    assert.equal(fake.requests.length, 1);
    const [req] = fake.requests;
    assert.equal(req.method, 'POST');
    assert.equal(req.url, '/api/skill/data');
    assert.equal(req.headers.authorization, `Bearer ${TOKEN}`);
    assert.match(req.headers['content-type'], /application\/json/);
    const written = req.body.items[0].payload.written_at;
    assert.match(written, /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/);
    assert.deepEqual(req.body, lib.buildBodyMany(lib.validateSubmissions(GOOD), { now: written }));
    assert.equal(req.body.items.length, 1);
    assert.equal(req.body.items[0].payload.rank, 1);
    const out = JSON.parse(r.stdout);
    assert.deepEqual(out, { upserted: 1, unchanged: 0, deleted: 0 });
  } finally { await fake.close(); }
});

test('submit [R1]: {"topic": null} prints "nothing to write", exits 0 and sends nothing', async () => {
  const fake = await startFake();
  try {
    const r = await run(['submit'], { url: fake.url, stdin: '{"topic": null}' });
    assert.equal(r.code, 0, r.stderr);
    assert.match(r.stdout, /nothing to write/);
    assert.equal(fake.requests.length, 0);
  } finally { await fake.close(); }
});

test('submit [R1, TC-S2-2]: an invalid summary exits non-zero with one line and sends nothing', async () => {
  const fake = await startFake();
  try {
    for (const bad of [
      { ...GOOD, summary: 'x'.repeat(300) },
      { ...GOOD, summary: 'One. Two. Three. Four.' },
      { ...GOOD, summary: 'Knows HiJavis. Mail sam@example.com.' },
      'not json',
      '',
    ]) {
      const r = await run(['submit'], { url: fake.url, stdin: typeof bad === 'string' ? bad : JSON.stringify(bad) });
      assert.notEqual(r.code, 0, `should fail: ${JSON.stringify(bad).slice(0, 60)}`);
      assert.equal(r.stderr.trim().split('\n').length, 1, 'one-line error');
    }
    assert.equal(fake.requests.length, 0);
  } finally { await fake.close(); }
});

test('submit [R1]: a server error exits non-zero with one line', async () => {
  const fake = await startFake({ postStatus: 422 });
  try {
    const r = await run(['submit'], { url: fake.url, stdin: JSON.stringify(GOOD) });
    assert.notEqual(r.code, 0);
    assert.match(r.stderr, /422/);
    assert.equal(r.stderr.trim().split('\n').length, 1);
  } finally { await fake.close(); }
});

// ---- the token is never printed ----------------------------------------------

test('token [R1, TC-S2-1]: no command ever prints the gateway token', async () => {
  const fake = await startFake({ contextStatus: 500, postStatus: 500 });
  const ok = await startFake();
  try {
    const outs = [
      await run(['context'], { url: ok.url }),
      await run(['submit'], { url: ok.url, stdin: JSON.stringify(GOOD) }),
      await run(['context'], { url: fake.url }),
      await run(['submit'], { url: fake.url, stdin: JSON.stringify(GOOD) }),
      await run(['submit'], { url: ok.url, stdin: JSON.stringify({ ...GOOD, summary: TOKEN }) }),
      await run(['submit'], { url: ok.url, stdin: `{"topic": "${TOKEN}"` }),
      await run(['nope'], { url: ok.url }),
      await run(['context'], { url: 'http://127.0.0.1:1' }),
    ];
    for (const r of outs) assert.ok(!(r.stdout + r.stderr).includes(TOKEN), 'token leaked');
  } finally { await fake.close(); await ok.close(); }
});

test('cli [R1]: an unknown command prints usage and exits non-zero', async () => {
  const r = await run(['bogus']);
  assert.notEqual(r.code, 0);
  assert.match(r.stdout + r.stderr, /context/);
  assert.match(r.stdout + r.stderr, /submit/);
});

test('cli module [R1]: exports main for in-process use', () => {
  assert.equal(typeof cli.main, 'function');
});
