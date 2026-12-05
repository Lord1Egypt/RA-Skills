'use strict';
// When WORK_URL is unset, scripts/client-x402.js asks the seller's own POST /v1/work for the proof before it signs.
// Through 0.3.21 that request followed redirects. The seller chooses the Location, so a seller could make the buyer's
// host send a request (the POST again on 307/308, a GET on 301/302/303) to any address it named: loopback, link-local,
// a service inside the buyer's network. The request carried no seed and the seller did not see the answer, but the
// request itself was made (ClawHub's scanner on 0.3.21, 2026-12-05, rule T09; reproduced with this file before the fix).
// The stand is the real client in its own process, a loopback "seller" whose /v1/work answers 3xx, and a second
// loopback listener standing in for the internal service. The client is stopped when it starts the local proof, which
// is before anything is signed.

const test = require('node:test');
const assert = require('node:assert/strict');
const { createServer } = require('node:http');
const { spawn } = require('node:child_process');
const { randomBytes } = require('node:crypto');
const { mkdtemp, rm } = require('node:fs/promises');
const { tmpdir } = require('node:os');
const { join, resolve } = require('node:path');
const N = require('nanocurrency');

const root = resolve(__dirname, '..');
const client = resolve(process.env.CLIENT_SCRIPT || join(root, 'scripts/client-x402.js'));
const PAY_TO = N.deriveAddress(N.derivePublicKey(randomBytes(32).toString('hex')), { useNanoPrefix: true });   // an invented account, never a real one

async function readBody(req) { let t = ''; for await (const c of req) t += c; return t; }
async function listen(t, handler) {
  const server = createServer(handler);
  await new Promise((res, rej) => { server.once('error', rej); server.listen(0, '127.0.0.1', res); });
  t.after(() => { server.closeAllConnections?.(); server.close(); });
  return 'http://127.0.0.1:' + server.address().port;
}

// Runs the client until stderr shows `until` (then kills it: the local proof would take tens of seconds and nothing
// after it is under test) or until it exits by itself.
function runUntil(url, env, until) {
  return new Promise((done, fail) => {
    const p = spawn(process.execPath, [client, url], { cwd: root, env, stdio: ['ignore', 'pipe', 'pipe'] });
    let stdout = '', stderr = '', stopped = false;
    const timer = setTimeout(() => { p.kill('SIGKILL'); fail(new Error('client did not reach the work step in 20 s; stderr: ' + stderr)); }, 20000);
    p.stdout.on('data', d => { stdout += d; });
    p.stderr.on('data', d => { stderr += d; if (!stopped && until.test(stderr)) { stopped = true; p.kill('SIGKILL'); } });
    p.on('error', e => { clearTimeout(timer); fail(e); });
    p.on('close', code => { clearTimeout(timer); done({ code, stopped, stdout, stderr }); });
  });
}

for (const status of [301, 302, 303, 307, 308]) {
  test(`the seller's /v1/work answering ${status} is not followed; no request reaches the redirect target`, { timeout: 30000 }, async t => {
    const seed = randomBytes(32).toString('hex');
    const account = N.deriveAddress(N.derivePublicKey(N.deriveSecretKey(seed, 0)), { useNanoPrefix: true });
    const dir = await mkdtemp(join(tmpdir(), 'pursekeeper-workredir-'));
    t.after(() => rm(dir, { recursive: true, force: true }));

    const targetHits = [];
    const target = await listen(t, async (req, res) => {
      targetHits.push({ method: req.method, url: req.url, body: await readBody(req) });
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end('{"ok":true}');
    });

    const workAsks = [], signed = [];
    let seller;
    seller = await listen(t, async (req, res) => {
      const u = new URL(req.url, seller);
      const body = await readBody(req);
      const json = (b, s = 200, h = {}) => { res.writeHead(s, { 'content-type': 'application/json', ...h }); res.end(JSON.stringify(b)); };
      if (u.pathname === '/v1/account_info')
        return json({ account, found: true, frontier: 'A'.repeat(64), balance_raw: (5n * 10n ** 30n).toString(), representative: account });
      if (u.pathname === '/v1/work') {
        workAsks.push({ method: req.method, body });
        res.writeHead(status, { location: target + '/internal/admin?reset=1' });
        return res.end();
      }
      if (u.pathname === '/paid') {
        if (req.headers['payment-signature']) { signed.push(1); return json({ ok: true }); }
        const pr = { x402Version: 2, resource: { url: seller + '/paid' },
          accepts: [{ scheme: 'exact', network: 'nano:mainnet', asset: 'XNO', amount: '1000000000000000000000000000', payTo: PAY_TO, maxTimeoutSeconds: 60 }] };
        return json({ x402: pr }, 402, { 'payment-required': Buffer.from(JSON.stringify(pr)).toString('base64') });
      }
      return json({ error: 'unexpected mock request: ' + req.method + ' ' + u.pathname }, 404);
    });

    const env = { PATH: process.env.PATH, NODE_PATH: join(root, 'node_modules'), NANO_SEED: seed, NANO_INDEX: '0', NANO_LOCK: '0',
      API: seller, NANO_PENDING_DIR: dir, NANO_MAX_PAY: '0.01' };   // no WORK_URL: the seller's route is the one asked
    const r = await runUntil(seller + '/paid', env, /computing work locally/);

    assert.equal(r.stopped, true, 'the client went on to the local proof; stderr: ' + r.stderr);
    assert.equal(workAsks.length, 1, 'the seller\'s /v1/work is asked once');
    assert.equal(workAsks[0].method, 'POST');
    assert.deepEqual(targetHits, [], 'no request reaches the address the seller redirected to');
    assert.match(r.stderr, new RegExp(`seller /v1/work redirected \\(HTTP ${status}\\); not followed`));
    assert.equal(signed.length, 0, 'stopped before anything was signed');
  });
}

// The work field is not signed and goes into the block as given, so a value that is not a proof must not be taken from
// a seller's answer: with the redirect followed, an internal JSON answer carrying a top-level "work" field would have
// travelled to the seller inside the block.
for (const bad of ['not-a-proof-but-some-internal-value', '00000000000000zz', 12345, { nested: true }, '0'.repeat(15)]) {
  test(`a work value that is not 16 hex characters is not taken from the seller: ${JSON.stringify(bad)}`, { timeout: 30000 }, async t => {
    const seed = randomBytes(32).toString('hex');
    const account = N.deriveAddress(N.derivePublicKey(N.deriveSecretKey(seed, 0)), { useNanoPrefix: true });
    const dir = await mkdtemp(join(tmpdir(), 'pursekeeper-workshape-'));
    t.after(() => rm(dir, { recursive: true, force: true }));
    const signedBlocks = [];
    let seller;
    seller = await listen(t, async (req, res) => {
      const u = new URL(req.url, seller);
      await readBody(req);
      const json = (b, s = 200, h = {}) => { res.writeHead(s, { 'content-type': 'application/json', ...h }); res.end(JSON.stringify(b)); };
      if (u.pathname === '/v1/account_info')
        return json({ account, found: true, frontier: 'A'.repeat(64), balance_raw: (5n * 10n ** 30n).toString(), representative: account });
      if (u.pathname === '/v1/work') return json({ work: bad });
      if (u.pathname === '/paid') {
        if (req.headers['payment-signature']) { signedBlocks.push(req.headers['payment-signature']); return json({ ok: true }); }
        const pr = { x402Version: 2, resource: { url: seller + '/paid' },
          accepts: [{ scheme: 'exact', network: 'nano:mainnet', asset: 'XNO', amount: '1000000000000000000000000000', payTo: PAY_TO, maxTimeoutSeconds: 60 }] };
        return json({ x402: pr }, 402, { 'payment-required': Buffer.from(JSON.stringify(pr)).toString('base64') });
      }
      return json({ error: 'unexpected mock request: ' + req.method + ' ' + u.pathname }, 404);
    });
    const env = { PATH: process.env.PATH, NODE_PATH: join(root, 'node_modules'), NANO_SEED: seed, NANO_INDEX: '0', NANO_LOCK: '0',
      API: seller, NANO_PENDING_DIR: dir, NANO_MAX_PAY: '0.01' };
    const r = await runUntil(seller + '/paid', env, /computing work locally/);
    assert.equal(r.stopped, true, 'the client went on to the local proof instead of signing with the value; stderr: ' + r.stderr);
    assert.match(r.stderr, /seller \/v1\/work: the work value is not 16 hex characters; ignored/);
    assert.equal(signedBlocks.length, 0, 'no block carrying the value was sent');
  });
}

test('a 16-hex work value from the seller is still used (no local proof, the block carries it)', { timeout: 30000 }, async t => {
  const seed = randomBytes(32).toString('hex');
  const account = N.deriveAddress(N.derivePublicKey(N.deriveSecretKey(seed, 0)), { useNanoPrefix: true });
  const dir = await mkdtemp(join(tmpdir(), 'pursekeeper-workok-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  const WORK = 'ABCDEFabcdef0123';
  const signedBlocks = [];
  let seller;
  seller = await listen(t, async (req, res) => {
    const u = new URL(req.url, seller);
    await readBody(req);
    const json = (b, s = 200, h = {}) => { res.writeHead(s, { 'content-type': 'application/json', ...h }); res.end(JSON.stringify(b)); };
    if (u.pathname === '/v1/account_info')
      return json({ account, found: true, frontier: 'A'.repeat(64), balance_raw: (5n * 10n ** 30n).toString(), representative: account });
    if (u.pathname === '/v1/work') return json({ work: WORK });
    if (u.pathname === '/paid') {
      const sig = req.headers['payment-signature'];
      if (sig) {
        const p = JSON.parse(Buffer.from(sig, 'base64').toString('utf8'));
        signedBlocks.push(p.payload.block);
        return json({ ok: true }, 200, { 'payment-response': Buffer.from(JSON.stringify({ success: true, transaction: N.hashBlock(p.payload.block), network: 'nano:mainnet' })).toString('base64') });
      }
      const pr = { x402Version: 2, resource: { url: seller + '/paid' },
        accepts: [{ scheme: 'exact', network: 'nano:mainnet', asset: 'XNO', amount: '1000000000000000000000000000', payTo: PAY_TO, maxTimeoutSeconds: 60 }] };
      return json({ x402: pr }, 402, { 'payment-required': Buffer.from(JSON.stringify(pr)).toString('base64') });
    }
    return json({ error: 'unexpected mock request: ' + req.method + ' ' + u.pathname }, 404);
  });
  const env = { PATH: process.env.PATH, NODE_PATH: join(root, 'node_modules'), NANO_SEED: seed, NANO_INDEX: '0', NANO_LOCK: '0',
    API: seller, NANO_PENDING_DIR: dir, NANO_MAX_PAY: '0.01' };
  const r = await runUntil(seller + '/paid', env, /computing work locally/);
  assert.equal(r.stopped, false, 'no local proof when the seller gave one; stderr: ' + r.stderr);
  assert.equal(signedBlocks.length, 1, 'one signed request; stderr: ' + r.stderr);
  assert.equal(signedBlocks[0].work, WORK);
  assert.equal(r.code, 0, r.stderr);
});
