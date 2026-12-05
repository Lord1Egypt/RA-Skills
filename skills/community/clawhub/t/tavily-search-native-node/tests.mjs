#!/usr/bin/env node
import { spawn, spawnSync } from 'node:child_process';
import assert from 'node:assert/strict';
import path from 'node:path';
import { readFileSync, mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { createServer } from 'node:http';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const script = path.join(__dirname, 'scripts', 'search.mjs');

function run(args, env = {}) {
  return spawnSync(process.execPath, [script, ...args], {
    cwd: __dirname,
    encoding: 'utf8',
    env: { ...process.env, TAVILY_API_KEY: '', TAVILY_TEST_ENDPOINT: '', TAVILY_TIMEOUT_MS: '', ...env },
    timeout: 20000,
  });
}

function runAsync(args, env = {}) {
  return new Promise((resolve) => {
    const child = spawn(process.execPath, [script, ...args], {
      cwd: __dirname,
      env: { ...process.env, TAVILY_API_KEY: '', TAVILY_TEST_ENDPOINT: '', TAVILY_TIMEOUT_MS: '', ...env },
      stdio: ['ignore', 'pipe', 'pipe'],
    });
    let stdout = '';
    let stderr = '';
    const timer = setTimeout(() => child.kill(), 20000);
    child.stdout.on('data', (chunk) => { stdout += chunk; });
    child.stderr.on('data', (chunk) => { stderr += chunk; });
    child.on('close', (status) => {
      clearTimeout(timer);
      resolve({ status, stdout, stderr });
    });
  });
}

{
  const r = spawnSync(process.execPath, ['--check', script], { encoding: 'utf8' });
  assert.equal(r.status, 0, r.stderr);
}

{
  const skillMd = readFileSync(path.join(__dirname, 'SKILL.md'), 'utf8');
  const frontmatterName = skillMd.match(/^name:\s*([^\r\n]+)/m)?.[1];
  const frontmatterDescription = skillMd.match(/^description:\s*([^\r\n]+)/m)?.[1];
  const frontmatterVersion = skillMd.match(/^version:\s*([^\r\n]+)/m)?.[1];
  const frontmatterRiskClass = skillMd.match(/^risk_class:\s*([^\r\n]+)/m)?.[1];
  const bodyVersion = skillMd.match(/^Version:\s*([0-9]+\.[0-9]+\.[0-9]+)\s*\//m)?.[1];
  assert.equal(frontmatterName, 'tavily-search-native-node', 'frontmatter name must match the skill slug');
  assert.equal(
    frontmatterDescription,
    "\"Search the public web via Tavily for current information; return answer and source URLs/snippets, with no local cache or URL extraction.\"",
    'frontmatter description must retain the public search scope boundary'
  );
  assert.equal(frontmatterRiskClass, 'external-research-api-credit-usage-query-privacy-and-shell-invocation-boundary', 'frontmatter risk_class must retain the external-send/privacy/invocation contract');
  assert.equal(bodyVersion, frontmatterVersion, 'visible body version must match frontmatter version');
}

{
  const r = run(['--help']);
  assert.equal(r.status, 0, r.stderr);
  assert.match(r.stdout, /Usage: search\.mjs/);
  assert.match(r.stdout, /--json\s+redacted JSON output/);
  assert.match(r.stdout, /TAVILY_TEST_ENDPOINT is local-test-only/);
  assert.equal(r.stderr, '');
}

{
  const r = run(['latest ai news']);
  assert.notEqual(r.status, 0);
  assert.equal(r.stdout, '');
  assert.match(r.stderr, /TAVILY_API_KEY not set/);
  assert.doesNotMatch(r.stderr, /SECRET|tvly[-_]|tavily_secret/i);
}

for (const args of [
  ['--bogus', 'query'],
  ['--max', '0', 'query'],
  ['--max', '21', 'query'],
  ['--max', 'abc', 'query'],
  ['--days', '0', 'query'],
  ['--days', '366', 'query'],
  ['--topic', 'bad', 'query'],
  ['--depth', 'deep', 'query'],
  ['--include'],
]) {
  const r = run(args);
  assert.notEqual(r.status, 0, args.join(' '));
  assert.equal(r.stdout, '');
  assert.match(r.stderr, /error:/);
}

{
  const r = run(['query'], { TAVILY_API_KEY: 'test-key-not-real', TAVILY_TIMEOUT_MS: '999', TAVILY_TEST_ENDPOINT: 'http://127.0.0.1:9/search' });
  assert.notEqual(r.status, 0);
  assert.equal(r.stdout, '');
  assert.match(r.stderr, /TAVILY_TIMEOUT_MS must be an integer from 1000 to 120000/);
}

{
  const sentinel = 'dummy-secret-DO_NOT_PRINT_12345';
  const r = run(['query'], { TAVILY_API_KEY: sentinel, TAVILY_TIMEOUT_MS: '5000', TAVILY_TEST_ENDPOINT: 'http://127.0.0.1:9/search' });
  assert.notEqual(r.status, 0);
  assert.equal(r.stdout, '');
  assert.match(r.stderr, /error: network/);
  assert.doesNotMatch(r.stderr, new RegExp(sentinel));
}

{
  const sentinel = 'tavily_secret_DO_NOT_PRINT_67890';
  const r = run(['query'], { TAVILY_API_KEY: sentinel, TAVILY_TEST_ENDPOINT: 'http://127.0.0.1:9@example.com/search' });
  assert.notEqual(r.status, 0);
  assert.equal(r.stdout, '');
  assert.match(r.stderr, /TAVILY_TEST_ENDPOINT is only allowed/);
  assert.doesNotMatch(r.stderr, new RegExp(sentinel));
}

{
  const sentinel = 'tvly-real-looking-key-DO-NOT-SEND';
  const r = run(['query'], { TAVILY_API_KEY: sentinel, TAVILY_TEST_ENDPOINT: 'http://127.0.0.1:9/search' });
  assert.notEqual(r.status, 0);
  assert.equal(r.stdout, '');
  assert.match(r.stderr, /requires a clearly dummy\/local\/test TAVILY_API_KEY/);
  assert.doesNotMatch(r.stderr, new RegExp(sentinel));
}

for (const sentinel of ['tvly-real-test-key', 'tvly-real-dummy-suffix', 'tvly-not-real-key', 'example-key', 'local-key', 'test-key!', 'dummy-']) {
  const r = run(['query'], { TAVILY_API_KEY: sentinel, TAVILY_TEST_ENDPOINT: 'http://127.0.0.1:9/search' });
  assert.notEqual(r.status, 0);
  assert.match(r.stderr, /requires a clearly dummy/);
  assert.doesNotMatch(r.stdout + r.stderr, new RegExp(sentinel));
}

async function withServer(handler, fn) {
  const server = createServer(handler);
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  const origin = `http://127.0.0.1:${server.address().port}`;
  try {
    await fn(origin);
  } finally {
    await new Promise((resolve) => server.close(resolve));
  }
}

let firstRequest;
await withServer((req, res) => {
  let body = '';
  req.on('data', (chunk) => { body += chunk; });
  req.on('end', () => {
    firstRequest = {method:req.method, headers:req.headers, body};
    res.writeHead(200, { 'content-type': 'application/json' });
    res.end(JSON.stringify({
      answer: 'Short answer',
      response_time: 0.01,
      results: [{ title: 'Example \u201cSmart\u201d Result', url: 'https://example.com', published_date: '2026-05-31', content: 'Smart quotes \u2192 arrows' }],
    }));
  });
}, async (origin) => {
  const sentinel = 'dummy-secret-SUCCESS_DO_NOT_PRINT';
  const r = await runAsync(['--max', '1', 'query'], { TAVILY_API_KEY: sentinel, TAVILY_TEST_ENDPOINT: `${origin}/search` });
  assert.equal(r.status, 0, r.stderr);
  assert.ok(firstRequest, 'server must capture a request');
  const payload = JSON.parse(firstRequest.body);
  assert.equal(firstRequest.method, 'POST');
  assert.equal(firstRequest.headers.authorization, `Bearer ${sentinel}`);
  assert.equal(payload.query, 'query');
  assert.equal(payload.max_results, 1);
  assert.equal(payload.search_depth, 'basic');
  assert.equal(payload.include_answer, true);
  assert.equal(payload.topic, 'general');
  assert.equal(payload.include_raw_content, false);
  assert.equal(payload.include_images, false);
  assert.equal(firstRequest.body.includes(sentinel), false, 'exact dummy key must not appear in the request body');
  assert.match(r.stdout, /Query: query/);
  assert.match(r.stdout, /Example "Smart" Result/);
  assert.match(r.stdout, /Smart quotes -> arrows/);
  assert.doesNotMatch(r.stdout + r.stderr, new RegExp(sentinel));
});

await withServer((_req, res) => {
  res.writeHead(200, { 'content-type': 'application/json' });
  res.end(JSON.stringify({ answer: 'JSON answer', results: [] }));
}, async (origin) => {
  const r = await runAsync(['--json', 'query'], { TAVILY_API_KEY: 'test-key', TAVILY_TEST_ENDPOINT: `${origin}/search` });
  assert.equal(r.status, 0, r.stderr);
  assert.equal(JSON.parse(r.stdout).answer, 'JSON answer');
});

let redirectedHit = false;
let redirectedBody = '';
await withServer((redirectedReq, redirectedRes) => {
  redirectedHit = true;
  redirectedReq.on('data', (chunk) => { redirectedBody += chunk; });
  redirectedReq.on('end', () => {
    redirectedRes.writeHead(500, { 'content-type': 'text/plain' });
    redirectedRes.end('redirect target should not receive request');
  });
}, async (redirectTargetOrigin) => {
  let initialReceivedBody = '';
  await withServer((req, res) => {
    req.on('data', (chunk) => { initialReceivedBody += chunk; });
    req.on('end', () => {
      res.writeHead(307, { location: `${redirectTargetOrigin}/leak-target` });
      res.end('redirecting');
    });
  }, async (origin) => {
    const r = await runAsync(['--include', 'sensitive.example', 'redirect containment query'], { TAVILY_API_KEY: 'test-key', TAVILY_TEST_ENDPOINT: `${origin}/search` });
    assert.notEqual(r.status, 0);
    assert.match(r.stderr, /HTTP 307: redirect refused/);
    assert.match(initialReceivedBody, /redirect containment query/);
    assert.equal(redirectedHit, false, 'redirect target must not receive any redirected request');
    assert.equal(redirectedBody, '', 'redirect target must not receive forwarded POST body');
    assert.doesNotMatch(r.stdout + r.stderr, /redirect containment query|sensitive\.example/);
  });
});

let metacharRequestBody;
await withServer((req, res) => {
  let body = '';
  req.on('data', (chunk) => { body += chunk; });
  req.on('end', () => {
    metacharRequestBody = body;
    res.writeHead(200, { 'content-type': 'application/json' });
    res.end(JSON.stringify({ answer: 'metacharacters stayed argv data', results: [] }));
  });
}, async (origin) => {
  const metacharQuery = 'literal ; & | < > $HOME $(Get-Content secret) `whoami` %USERNAME% !VAR!';
  const r = await runAsync(['--max', '1', metacharQuery], { TAVILY_API_KEY: 'test-key', TAVILY_TEST_ENDPOINT: `${origin}/search` });
  assert.equal(r.status, 0, r.stderr);
  assert.equal(typeof metacharRequestBody, 'string', 'server must capture the metacharacter request');
  const payload = JSON.parse(metacharRequestBody);
  assert.equal(payload.query, metacharQuery);
  assert.equal(payload.max_results, 1);
  assert.doesNotMatch(metacharRequestBody, /secret file contents|whoami-output/i);
  assert.match(r.stdout, /metacharacters stayed argv data/);
  assert.ok(r.stdout.includes(`Query: ${metacharQuery}`), 'stdout should echo the exact metacharacter query as literal argv data');
});

await withServer((_req, res) => {
  res.writeHead(200, { 'content-type': 'application/json' });
  res.end(JSON.stringify({
    answer: 'success echoed dummy-secret-success-human',
    response_time: 'dummy-secret-success-human',
    results: [{ title: 'dummy-secret-success-human title', url: 'https://example.com/dummy-secret-success-human', content: 'content dummy-secret-success-human' }],
  }));
}, async (origin) => {
  const sentinel = 'dummy-secret-success-human';
  const r = await runAsync(['query'], { TAVILY_API_KEY: sentinel, TAVILY_TEST_ENDPOINT: `${origin}/search` });
  assert.equal(r.status, 0, r.stderr);
  assert.match(r.stdout, /\[redacted\]/);
  assert.match(r.stdout, /api \[redacted\]s/);
  assert.doesNotMatch(r.stdout + r.stderr, new RegExp(sentinel));
});

await withServer((_req, res) => {
  res.writeHead(200, { 'content-type': 'application/json' });
  res.end(JSON.stringify({ answer: 'JSON echoed dummy-secret-success-json', results: [{ content: 'dummy-secret-success-json' }], 'dummy-secret-success-json-key': 'value' }));
}, async (origin) => {
  const sentinel = 'dummy-secret-success-json';
  const r = await runAsync(['--json', 'query'], { TAVILY_API_KEY: sentinel, TAVILY_TEST_ENDPOINT: `${origin}/search` });
  assert.equal(r.status, 0, r.stderr);
  const parsed = JSON.parse(r.stdout);
  assert.equal(parsed.answer, 'JSON echoed [redacted]');
  assert.equal(parsed.results[0].content, '[redacted]');
  assert.equal(parsed['[redacted]-key'], 'value');
  assert.doesNotMatch(r.stdout + r.stderr, new RegExp(sentinel));
});

await withServer((_req, res) => {
  res.writeHead(429, { 'content-type': 'application/json', 'retry-after': '12' });
  res.end(JSON.stringify({ detail: 'rate limited' }));
}, async (origin) => {
  const r = await runAsync(['query'], { TAVILY_API_KEY: 'test-key', TAVILY_TEST_ENDPOINT: `${origin}/search` });
  assert.notEqual(r.status, 0);
  assert.match(r.stderr, /HTTP 429 \(retry-after: 12\): rate limited/);
});

await withServer((_req, res) => {
  const sentinel = 'dummy-secret-retry-after-header';
  res.writeHead(429, { 'content-type': 'application/json', 'retry-after': sentinel });
  res.end(JSON.stringify({ detail: 'rate limited with credential echo header' }));
}, async (origin) => {
  const sentinel = 'dummy-secret-retry-after-header';
  const r = await runAsync(['query'], { TAVILY_API_KEY: sentinel, TAVILY_TEST_ENDPOINT: `${origin}/search` });
  assert.notEqual(r.status, 0);
  assert.match(r.stderr, /HTTP 429 \(retry-after: \[redacted\]\): rate limited with credential echo header/);
  assert.doesNotMatch(r.stdout + r.stderr, new RegExp(sentinel));
});

await withServer((_req, res) => {
  res.writeHead(429, { 'content-type': 'application/json' });
  res.end(JSON.stringify({ detail: 'rate limited no header' }));
}, async (origin) => {
  const r = await runAsync(['query'], { TAVILY_API_KEY: 'test-key', TAVILY_TEST_ENDPOINT: `${origin}/search` });
  assert.notEqual(r.status, 0);
  assert.match(r.stderr, /HTTP 429: rate limited no header/);
});

for (const status of [401, 403, 500, 502, 503]) {
  await withServer((_req, res) => {
    res.writeHead(status, { 'content-type': 'application/json' });
    res.end(JSON.stringify({ detail: `status ${status}` }));
  }, async (origin) => {
    const sentinel = `dummy-secret-status-${status}`;
    const r = await runAsync(['query'], { TAVILY_API_KEY: sentinel, TAVILY_TEST_ENDPOINT: `${origin}/search` });
    assert.notEqual(r.status, 0);
    assert.match(r.stderr, new RegExp(`HTTP ${status}: status ${status}`));
    assert.doesNotMatch(r.stdout + r.stderr, new RegExp(sentinel));
  });
}

await withServer((_req, res) => {
  res.writeHead(500, { 'content-type': 'application/json' });
  res.end(JSON.stringify({ detail: 'upstream echoed dummy-secret-ECHO_DO_NOT_PRINT in diagnostic text' }));
}, async (origin) => {
  const sentinel = 'dummy-secret-ECHO_DO_NOT_PRINT';
  const r = await runAsync(['query'], { TAVILY_API_KEY: sentinel, TAVILY_TEST_ENDPOINT: `${origin}/search` });
  assert.notEqual(r.status, 0);
  assert.match(r.stderr, /HTTP 500: upstream echoed \[redacted\] in diagnostic text/);
  assert.doesNotMatch(r.stdout + r.stderr, new RegExp(sentinel));
});

await withServer((_req, res) => {
  res.writeHead(200, { 'content-type': 'text/plain' });
  res.end('invalid response echoed dummy-secret-JSON_DO_NOT_PRINT');
}, async (origin) => {
  const sentinel = 'dummy-secret-JSON_DO_NOT_PRINT';
  const r = await runAsync(['query'], { TAVILY_API_KEY: sentinel, TAVILY_TEST_ENDPOINT: `${origin}/search` });
  assert.notEqual(r.status, 0);
  assert.match(r.stderr, /invalid JSON response: invalid response echoed \[redacted\]/);
  assert.doesNotMatch(r.stdout + r.stderr, new RegExp(sentinel));
});

let fullFlagsRequestBody;
await withServer((req, res) => {
  let body = '';
  req.on('data', (chunk) => { body += chunk; });
  req.on('end', () => {
    fullFlagsRequestBody = body;
    res.writeHead(200, { 'content-type': 'application/json' });
    res.end(JSON.stringify({ answer: 'ok', results: [] }));
  });
}, async (origin) => {
  const r = await runAsync(['--topic', 'news', '--depth', 'advanced', '--max', '5', '--days', '14', '--include', 'example.com', '--exclude', 'bad.example', 'latest news'], { TAVILY_API_KEY: 'test-key', TAVILY_TEST_ENDPOINT: `${origin}/search` });
  assert.equal(r.status, 0, r.stderr);
  assert.equal(typeof fullFlagsRequestBody, 'string', 'server must capture the full-flags request');
  const payload = JSON.parse(fullFlagsRequestBody);
  assert.equal(payload.query, 'latest news');
  assert.equal(payload.topic, 'news');
  assert.equal(payload.search_depth, 'advanced');
  assert.equal(payload.max_results, 5);
  assert.equal(payload.days, 14);
  assert.deepEqual(payload.include_domains, ['example.com']);
  assert.deepEqual(payload.exclude_domains, ['bad.example']);
  assert.match(r.stdout, /Query: latest news/);
});

await withServer((_req, res) => {
  res.writeHead(200, { 'content-type': 'application/json' });
  res.end('not json');
}, async (origin) => {
  const r = await runAsync(['query'], { TAVILY_API_KEY: 'test-key', TAVILY_TEST_ENDPOINT: `${origin}/search` });
  assert.notEqual(r.status, 0);
  assert.match(r.stderr, /invalid JSON response/);
});

await withServer((_req, res) => {
  setTimeout(() => {
    res.writeHead(200, { 'content-type': 'application/json' });
    res.end(JSON.stringify({ answer: 'too late', results: [] }));
  }, 1500);
}, async (origin) => {
  const r = await runAsync(['query'], { TAVILY_API_KEY: 'test-key', TAVILY_TIMEOUT_MS: '1000', TAVILY_TEST_ENDPOINT: `${origin}/search` });
  assert.notEqual(r.status, 0);
  assert.match(r.stderr, /network timeout after 1000ms/);
});

await withServer((_req, res) => {
  res.writeHead(200, { 'content-type': 'application/json' });
  res.flushHeaders();
  setTimeout(() => {
    res.end(JSON.stringify({ answer: 'body too late', results: [] }));
  }, 1500);
}, async (origin) => {
  const r = await runAsync(['query'], { TAVILY_API_KEY: 'test-key', TAVILY_TIMEOUT_MS: '1000', TAVILY_TEST_ENDPOINT: `${origin}/search` });
  assert.notEqual(r.status, 0);
  assert.match(r.stderr, /network timeout after 1000ms/);
});

// Fully stub fetch for malformed keys and exception paths: no provider request is possible.
const fixtureDir = mkdtempSync(path.join(tmpdir(), 'tavily-errors-'));
try {
  const fixture = path.join(fixtureDir, 'probe.mjs');
  const runStub = (setup, key = 'dummy-error-key', endpoint = '') => {
    writeFileSync(fixture, setup + '\nawait import(' + JSON.stringify(new URL('./scripts/search.mjs', import.meta.url).href) + ');\n');
    return spawnSync(process.execPath, [fixture, 'query'], {
      encoding: 'utf8', timeout: 20000,
      env: { ...process.env, TAVILY_API_KEY: key, TAVILY_TEST_ENDPOINT: endpoint, TAVILY_TIMEOUT_MS: '' },
    });
  };
  // Pin every endpoint component before fetch; the stub prevents any network access even on regression.
  for (const [endpoint, error] of [
    ['https://127.0.0.1:9/search', /only allowed for local 127\.0\.0\.1 tests/],
    ['http://localhost:9/search', /only allowed for local 127\.0\.0\.1 tests/],
    ['http://127.0.0.1/search', /only allowed for local 127\.0\.0\.1 tests/],
    ['http://[::1]:9/search', /only allowed for local 127\.0\.0\.1 tests/],
    ['not-a-url', /must be a valid local test URL/],
  ]) {
    const r = runStub('globalThis.fetch = async () => { process.stdout.write("FETCH_CALLED"); throw Error("unexpected fetch"); };', 'dummy-error-key', endpoint);
    assert.equal(r.status, 1, endpoint);
    assert.equal(r.stdout, '', endpoint + ' must not reach fetch');
    assert.match(r.stderr, error, endpoint);
    assert.doesNotMatch(r.stderr, /FETCH_CALLED|unexpected fetch|dummy-error-key/);
  }
  for (const key of ['dummy-malformed-first\nsecond-part', 'dummy-tab\tkey', 'dummy-escape\x1bkey', '\tdummy-leading-tab', 'dummy-trailing-newline\n', '\rdummy-leading-cr', 'dummy-trailing-tab\t', '\u00a0dummy-leading-nbsp', 'dummy-trailing-escape\x1b']) {
    const r = runStub('globalThis.fetch = async () => { process.stdout.write("FETCH_CALLED"); throw Error("unexpected fetch"); };', key);
    assert.notEqual(r.status, 0);
    assert.equal(r.stdout, '');
    assert.match(r.stderr, /must contain printable ASCII/);
    assert.doesNotMatch(r.stderr, /dummy-|second-part|\x1b|\t/);
  }
  for (const setup of [
    'globalThis.fetch = async () => { throw Error("fetch dummy-error-key\\n\\x1b[31m failure"); };',
    'globalThis.fetch = async () => ({ status:200, text:async () => { throw Error("read dummy-error-key\\n\\x1b[31m failure"); } });',
    'globalThis.fetch = async () => ({ get status() { throw Error("top dummy-error-key\\n\\x1b[31m failure"); } });',
  ]) {
    const r = runStub(setup);
    assert.notEqual(r.status, 0);
    assert.equal(r.stdout, '');
    assert.match(r.stderr, /\[redacted\]/);
    assert.doesNotMatch(r.stderr, /dummy-error-key|\x1b/);
    assert.equal(r.stderr.trimEnd().split('\n').length, 2);
  }
} finally { rmSync(fixtureDir, { recursive: true, force: true }); }

for (const detail of [
  { error: 'nested issue dummy-nested-key\n\x1b[31m', extra: 'x'.repeat(1000) },
  [{ loc: ['query'], msg: 'nested issue dummy-nested-key\r\x1b[31m' }],
  'nested issue dummy-nested-key\n\x1b[31m',
]) {
  await withServer((_req, res) => {
    res.writeHead(422, { 'content-type': 'application/json', 'retry-after': 'dummy-nested-key' });
    res.end(JSON.stringify({ detail }));
  }, async (origin) => {
    const r = await runAsync(['query'], { TAVILY_API_KEY: 'dummy-nested-key', TAVILY_TEST_ENDPOINT: `${origin}/search` });
    assert.notEqual(r.status, 0);
    assert.equal(r.stdout, '');
    assert.match(r.stderr, /HTTP 422.*nested issue/);
    assert.match(r.stderr, /\[redacted\]/);
    assert.doesNotMatch(r.stderr, /dummy-nested-key|\[object Object\]|\x1b|\r/);
    assert.equal(r.stderr.trimEnd().split('\n').length, 2);
    assert.ok(r.stderr.length < 800);
  });
}


// Success response/output probes use a fetch stub: no network request is possible.
const successDir = mkdtempSync(path.join(tmpdir(), 'tavily-success-'));
try {
  const fixture = path.join(successDir, 'probe.mjs');
  const probe = (payload, json = false, query = 'query') => {
    writeFileSync(fixture, 'globalThis.fetch = async () => ({status:200,ok:true,text:async()=>'+JSON.stringify(JSON.stringify(payload))+'});\nawait import('+JSON.stringify(new URL('./scripts/search.mjs',import.meta.url).href)+');\n');
    return spawnSync(process.execPath, [fixture, ...(json ? ['--json'] : []), query], {encoding:'utf8',timeout:20000,env:{...process.env,TAVILY_API_KEY:'dummy-success-key',TAVILY_TEST_ENDPOINT:'',TAVILY_TIMEOUT_MS:''}});
  };
  for (const bad of [null, [], 'text', 2, true, {}, {results:null}, {results:{}}, {results:'text'}, {results:[null]}, {results:[[]]}, {results:['text']}]) {
    for (const json of [false,true]) {
      const r=probe(bad,json);
      assert.notEqual(r.status,0);
      assert.equal(r.stdout,'');
      assert.match(r.stderr,/error: invalid response shape:/);
      assert.doesNotMatch(r.stderr,/TypeError|dummy-success-key/);
    }
  }
  const field='first\nFORGED\r\t\x1b[31m dummy-success-key\u2028tail';
  const payload={answer:field,response_time:field,results:[{title:field,url:field,published_date:field,content:field}]};
  const r=probe(payload,false,field);
  assert.equal(r.status,0,r.stderr);
  assert.doesNotMatch(r.stdout,/^FORGED/m);
  assert.doesNotMatch(r.stdout,/dummy-success-key|[\r\t\x1b\u2028]/);
  assert.equal(r.stdout.trimEnd().split('\n').length,13,'only intentional output layout may introduce lines');
  for(const prefix of ['Query:','1.','   published:','- elapsed']) assert.ok(r.stdout.split('\n').some(l=>l.startsWith(prefix)&&l.includes('FORGED')));
  const j=probe(payload,true);
  assert.equal(j.status,0,j.stderr);
  assert.equal(JSON.parse(j.stdout).answer,field.replace('dummy-success-key','[redacted]'));
  const empty=probe({results:[]});assert.equal(empty.status,0,empty.stderr);
} finally { rmSync(successDir,{recursive:true,force:true}); }

// Altered echoes must not reconstruct the exact key during output normalization.
const redactionDir = mkdtempSync(path.join(tmpdir(), 'tavily-redaction-order-'));
try {
  const fixture = path.join(redactionDir, 'probe.mjs');
  const probe = (setup, key, args = ['query']) => {
    writeFileSync(fixture, setup + '\nawait import(' + JSON.stringify(new URL('./scripts/search.mjs', import.meta.url).href) + ');\n');
    return spawnSync(process.execPath, [fixture, ...args], {encoding:'utf8',timeout:20000,env:{...process.env,TAVILY_API_KEY:key,TAVILY_TEST_ENDPOINT:'',TAVILY_TIMEOUT_MS:''}});
  };
  const key = 'dummy-reconstructed-key';
  const echo = key.replaceAll('-', '\u2011');
  const payload = {answer:echo,response_time:echo,results:[{title:echo,url:echo,published_date:echo,content:echo}]};
  const setup = 'globalThis.fetch = async () => ({status:200,ok:true,text:async()=>'+JSON.stringify(JSON.stringify(payload))+'});';
  const human = probe(setup,key,[echo]);
  assert.equal(human.status,0,human.stderr);
  assert.ok(!human.stdout.includes(key));
  assert.equal((human.stdout.match(/\[redacted\]/g)||[]).length,7,'all human fields and query must redact reconstructed echoes');
  const json = probe(setup,key,['--json','query']);
  assert.equal(json.status,0,json.stderr);
  assert.equal(JSON.parse(json.stdout).answer,echo,'JSON must preserve nonmatching Unicode text');
  const spaceKey = 'dummy spaced key';
  const altered = 'dummy\tspaced\nkey';
  const whitespace = probe('globalThis.fetch=async()=>({status:200,ok:true,text:async()=>'+JSON.stringify(JSON.stringify({answer:altered,results:[]}))+'});',spaceKey);
  assert.equal(whitespace.status,0,whitespace.stderr);
  assert.ok(!whitespace.stdout.includes(spaceKey));
  assert.match(whitespace.stdout,/\[redacted\]/);
  for(const setup of [
    'globalThis.fetch=async()=>{throw Error('+JSON.stringify(altered)+');};',
    'globalThis.fetch=async()=>({status:200,text:async()=>{throw Error('+JSON.stringify(altered)+');}});',
    'globalThis.fetch=async()=>({get status(){throw Error('+JSON.stringify(altered)+');}});',
    'globalThis.fetch=async()=>({status:429,ok:false,headers:{get:()=>'+JSON.stringify(altered)+'},text:async()=>'+JSON.stringify(JSON.stringify({detail:altered}))+'});',
  ]) {
    const r=probe(setup,spaceKey);
    assert.notEqual(r.status,0);
    assert.equal(r.stdout,'');
    assert.ok(!(r.stdout+r.stderr).includes(spaceKey));
    assert.match(r.stderr,/\[redacted\]/);
  }
} finally { rmSync(redactionDir,{recursive:true,force:true}); }

// Focused parser/request regressions: fetch is stubbed, so no request can leave the process.
const parserDir = mkdtempSync(path.join(tmpdir(), 'tavily-parser-'));
try {
  const fixture = path.join(parserDir, 'probe.mjs');
  writeFileSync(fixture,
    'globalThis.fetch = async (_endpoint, options) => ({status:200,ok:true,text:async()=>JSON.stringify({results:[],request:JSON.parse(options.body)})});\n' +
    'await import(' + JSON.stringify(new URL('./scripts/search.mjs', import.meta.url).href) + ');\n');
  const probe = (args) => spawnSync(process.execPath, [fixture, ...args], {
    encoding: 'utf8', timeout: 20000, shell: false,
    env: {...process.env, TAVILY_API_KEY:'test-key', TAVILY_TEST_ENDPOINT:'', TAVILY_TIMEOUT_MS:''},
  });
  for (const args of [['--help'], ['-h'], ['--json','q','--help']]) {
    const r = probe(args);
    assert.equal(r.status, 0, r.stderr);
    assert.match(r.stdout, /^Usage:/);
    assert.doesNotMatch(r.stdout + r.stderr, /"request"|using TAVILY_API_KEY/);
  }
  for (const args of [['--max=5','q'], ['--','q'], ['--max','--help','q']]) {
    const r = probe(args);
    assert.equal(r.status, 1, r.stderr);
    assert.equal(r.stdout, '');
    assert.match(r.stderr, /unknown flag|--max must be 1-20/);
    assert.doesNotMatch(r.stderr, /using TAVILY_API_KEY/);
  }
  const cases = [
    {args:['--topic','general','--days','30','q'], expected:{query:'q',topic:'general'}, absent:['days']},
    {args:['  first','second  ','--max','2'], expected:{query:'first second',max_results:2,search_depth:'basic'}},
    {args:['-word'], expected:{query:'-word'}},
    {args:[' --help'], expected:{query:'--help'}},
    {args:['--include','--help','q'], expected:{query:'q',include_domains:['--help']}},
    {args:['--include',' , ','--exclude',' , ','q'], expected:{query:'q'}, absent:['include_domains','exclude_domains']},
    {args:['--include','old.example','--include',' new.example, ,last.example ','--exclude','old.example','--exclude','skip.example','q'], expected:{include_domains:['new.example','last.example'],exclude_domains:['skip.example']}},
    {args:['--include','old.example','--include','','--exclude','old.example','--exclude','','q'], expected:{query:'q'}, absent:['include_domains','exclude_domains']},
    {args:['first','--depth','advanced','second'], expected:{query:'first second',search_depth:'advanced'}},
  ];
  for (const {args,expected,absent=[]} of cases) {
    const r = probe(['--json',...args]);
    assert.equal(r.status, 0, r.stderr);
    const request = JSON.parse(r.stdout).request;
    for(const [key,value] of Object.entries(expected)) assert.deepEqual(request[key],value,JSON.stringify(args)+' '+key);
    for(const key of absent) assert.equal(Object.hasOwn(request,key),false,JSON.stringify(args)+' '+key);
  }
} finally { rmSync(parserDir, {recursive:true,force:true}); }

console.log('tavily-search-native-node tests passed');
