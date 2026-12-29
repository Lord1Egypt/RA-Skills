'use strict';
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const http = require('node:http');
const crypto = require('node:crypto');
const test = require('node:test');
const assert = require('node:assert/strict');

const home = fs.mkdtempSync(path.join(os.tmpdir(), 'zzr-postman-'));
process.env.ZZR_POSTMAN_HOME = home;
process.env.ZZR_POSTMAN_TEST = '1';
const P = require('./protocol');
const C = require('./client');
const { fromCollection } = require('./collection');

test('签名与服务端测试向量一致', () => {
  const sessionKey = '000102030405060708090a0b0c0d0e0f';
  const timestamp = 1798243200123;
  assert.equal(P.signRequest({ sessionKey, method: 'POST', path: '/test', query: 'a=1', contentType: 'text/plain', body: 'hello', timestamp, offset: 17 }),
    'MTE3OTE1ODMyMzdjOTRiYjQyYzA3OWRmMWYzODc3NDNkNzkyZjEzOGFmYWUyOTFkODRjNWJlMzdjZjcyZTJhZDBjYzQ3MDEwODQxY2IxYzI');
  assert.equal(P.signRequest({ sessionKey, method: 'POST', path: '/test', query: 'a=1', contentType: 'application/x-www-form-urlencoded;charset=UTF-8', body: 'z=%E4%B8%AD&z=', timestamp, offset: 76 }),
    'MTc2N2QzMWZlN2Q3N2JmZTljMzhjOGRlMzEyOTZiYTQyYmUyMzQwMDYyNjNhMDAyZGQ5MGEwNGMxMjExMzIwNzAzMzRmN2ViODBiMTM2YWE');
  assert.equal(P.signRequest({ sessionKey, method: 'GET', path: '/test', query: 'a=1', timestamp, offset: 3 }),
    'MTAzMTRhM2M5ODExMGQxNzQzZjc5NjJiZTg3NDA5MmI3ZTE0NjQ2ODMzMjU1Mjk4MjQwMGZjMzA5OTZiMTdjZGMyYWVlYTNkMmZmODA1ZDQ');
  assert.equal(P.signRequest({ sessionKey, method: 'POST', path: '/order/pay.do', contentType: 'application/json;charset=UTF-8', body: '{"orderNo":"123456","amount":1000}', timestamp, offset: 17 }),
    'MTE3YTE2ZDM2NjcwNjRiMGQ5Njc3ZWRhMWY4NTM3NWRkYzk0OTBjOGVmZTEyMDNjYzQwMDhhM2Y1NjkyOGNmZTA5NTVhMDQ1ZjAxNGIxMDI');
});

test('TOTP 与 RFC 6238 向量一致', () => {
  assert.equal(P.totp('GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ', 59000), '287082');
});

test('长整数不丢精度', () => {
  assert.equal(C.parseJson('{"id":1234567890123456789}').id, '1234567890123456789');
  const f = path.join(home, 'req.json');
  fs.writeFileSync(f, '{"form":{"id":1234567890123456789}}');
  assert.equal(C.encodeForm(C.readRequest(f).form), 'id=1234567890123456789');
});

function decodeSign(sign) {
  const raw = Buffer.from(sign, 'base64url').toString('ascii');
  const offset = raw.slice(1, 3);
  const n = Number(offset);
  const mixed = raw.slice(3 + n) + raw.slice(3, 3 + n);
  let ts = '', digest = '';
  for (let i = 0; i < 77; i++) { if (i < 65 && i % 5 === 4) ts += mixed[i]; else digest += mixed[i]; }
  return { offset, ts, digest };
}

test('三类登录、调用、续期与失败处理', async (t) => {
  const md5 = crypto.createHash('md5').update('pw').digest('hex');
  const state = { logins: 0, refreshes: 0, sessions: {}, expireNext: false, mode: '' };
  const issue = (kind, data, old) => {
    const key = crypto.randomBytes(16).toString('hex');
    const access = `${kind}-${crypto.randomBytes(4).toString('hex')}`;
    const refresh = `r.${crypto.randomBytes(4).toString('hex')}`;
    const now = Date.now();
    state.sessions[access] = { key, refresh };
    const secret = { accessToken: access, refreshToken: refresh, data, accessExpiresAt: now + 600e3, sessionExpiresAt: now + 3600e3, remainingMillis: 3600e3 };
    if (old) return { encrypted: P.encryptPacket(JSON.stringify({ ...secret, sessionKey: key }), old) };
    return { key: '3' + key.slice(0, 2) + key.slice(3) + key[2], encrypted: P.encryptPacket(JSON.stringify(secret), key) };
  };
  const server = http.createServer(async (req, res) => {
    const chunks = [];
    for await (const c of req) chunks.push(c);
    const body = Buffer.concat(chunks);
    const [p, q = ''] = req.url.split('?');
    const json = (o, s = 200) => { res.statusCode = s; res.setHeader('Content-Type', 'application/json'); res.end(JSON.stringify(o)); };
    const form = Object.fromEntries(new URLSearchParams(body.toString()));
    if (p === '/sso/login.do') {
      state.logins++;
      if (form.passwd !== md5) return json({ code: 7, errMsg: 'bad' });
      if (form.userType === '1') {
        if (form.googleCode !== '012345') return json({ code: 14 });
        res.setHeader('Set-Cookie', ['OMSTGC_deve=oms1; Path=/; HttpOnly', 'UID_OMSTGC_deve=u; Path=/']);
        return json({ code: 0, extra: { tgc: '', utags: [{ id: 'UID_OMSTGC_deve', value: 'u' }] } });
      }
      return json({ code: 0, extra: issue('b2b', { tgc: '', utags: [{ id: 'UID_B2BTGC_deve', value: 'u' }] }) });
    }
    if (p === '/openPlatform/login.do') {
      state.logins++;
      const b = JSON.parse(body);
      if (b.password !== md5) return json({ code: 1001, errMsg: 'bad' });
      return json({ code: 0, extra: issue('open', {}) });
    }
    if (p.endsWith('/refresh.do')) {
      state.refreshes++;
      const b = p.startsWith('/openPlatform') ? JSON.parse(body) : form;
      const old = Object.values(state.sessions).find((s) => s.refresh === b.refreshToken);
      const sign = P.hmac(P.hmac(old.key, 'refresh-sign-v1'), ['POST', p, b.refreshToken, b.timestamp, b.nonce].join('\n'));
      if (sign !== b.sign) return json({ code: 1 }, 484);
      return json({ code: 0, extra: issue('next', null, old.key) });
    }
    res.setHeader('dev', 'trace-1');
    const cookies = Object.fromEntries((req.headers.cookie || '').split('; ').filter(Boolean).map((c) => c.split('=')));
    const page = { data: [{ id: 1 }], resultCount: 1 };
    if (p === '/order/pageData' && cookies.OMSTGC_deve) {
      if (cookies.OMSTGC_deve !== 'oms1' || state.mode === 'kick') { state.mode = ''; return json({ loginUrl: 'x' }, 484); }
      if (form['page.pageSize'] !== '10') return json({ code: 2 });
      return json({ code: 0, extra: { pb: { pageDTO: { code: 0, data: page } } } });
    }
    const token = cookies.B2BTGC_deve || req.headers['x-open-platform-token'];
    const s = state.sessions[token];
    if (!s) return json({ code: 1008 }, 484);
    if (state.expireNext) { state.expireNext = false; return json({ code: 483 }, 483); }
    const sig = decodeSign(req.headers.sign);
    const type = (req.headers['content-type'] || '').split(';')[0];
    const want = P.hmac(P.hmac(s.key, 'request-sign-v1'), ['v1', req.method, p, q, type, sig.ts, sig.offset, ''].join('\n'), body);
    if (want !== sig.digest) { res.statusCode = 403; return res.end(); }
    const payload = p === '/purchaseOrder/search.do' ? { code: 0, pb: page }
      : p === '/order/pageData' ? { code: 0, extra: page }
      : { code: state.mode === 'biz' ? 111403023 : 0, errMsg: 'x', extra: { echo: body.toString(), gray: req.headers.gray } };
    res.setHeader('Content-Type', 'text/plain');
    res.setHeader('transform', 'true');
    res.setHeader('X-Response-Cipher', 'SM4-GCM');
    res.end(P.encryptPacket(JSON.stringify(payload), P.responseKey(s.key)));
  });
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  t.after(() => { server.close(); fs.rmSync(home, { recursive: true, force: true }); });
  const base = `http://127.0.0.1:${server.address().port}`;
  const cfg = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'config.example.json'), 'utf8'));
  for (const a of Object.values(cfg.auth)) {
    Object.assign(a, { loginBaseUrl: base, returnUrl: base });
    if (a.accounts) Object.assign(a.accounts[a.default || Object.keys(a.accounts)[0]], { username: 'u', password: 'pw' });
    else Object.assign(a, { username: 'u', password: 'pw' });
  }
  for (const s of Object.values(cfg.services)) s.baseUrl = base;
  cfg.gray = 'zzr';

  for (const s of ['b2b', 'order', 'openPlatformOrder']) {
    const r = await C.smoke(cfg, s, s === 'order' ? '012345' : undefined);
    assert.equal(r.ok, true, JSON.stringify(r));
    assert.equal(r.rows, 1);
    assert.equal(r.traceId, 'trace-1');
  }
  assert.equal(state.logins, 3);
  assert.equal((await C.smoke(cfg, 'order')).ok, true);
  assert.equal(state.logins, 3);

  state.expireNext = true;
  const r = await C.call(cfg, { service: 'b2b', method: 'POST', path: '/x/y', query: { a: '中 文' }, json: { k: 'v' } });
  assert.equal(r.ok, true, JSON.stringify(r));
  assert.equal(r.retried, 'refresh');
  assert.equal(r.response.body.extra.echo, '{"k":"v"}');
  assert.equal(r.response.body.extra.gray, 'zzr');
  assert.equal(r.request.headers.Cookie, '***');
  assert.ok(r.request.url.includes('/x/y.do?'));

  state.expireNext = true;
  const g = await C.call(cfg, { service: 'openPlatform_order', method: 'GET', path: '/x', query: { a: 1 } });
  assert.equal(g.ok, true, JSON.stringify(g));
  assert.equal(state.refreshes, 2);

  state.mode = 'biz';
  const bad = await C.call(cfg, { service: 'b2b', path: '/x' });
  assert.equal(bad.ok, false);
  assert.equal(bad.response.code, 111403023);

  state.mode = 'kick';
  const again = await C.call(cfg, { service: 'order', path: '/order/pageData', form: { 'page.pageSize': 10 }, code: '012345' });
  assert.equal(again.retried, 'relogin');
  assert.equal(again.ok, true);

  C.saveSession('oms', null);
  await assert.rejects(C.call(cfg, { service: 'order', path: '/order/pageData' }), /动态验证码/);
  if (cfg.auth.b2b.accounts) cfg.auth.b2b.accounts[cfg.auth.b2b.default || 'default'].password = 'wrong';
  else cfg.auth.b2b.password = 'wrong';
  await assert.rejects(C.call(cfg, { service: 'b2b', path: '/x' }), /账号或密码错误/);
  await assert.rejects(C.call(cfg, { service: 'b2b', path: 'https://b2b.flightroutes24.com/x' }), /不一致/);
  cfg.services.order.baseUrl = 'https://order.flightroutes24.com';
  await assert.rejects(C.call(cfg, { service: 'order', path: '/x' }), /测试环境/);
});

test('同一登录类型可切换多个账号', async (t) => {
  const md5 = crypto.createHash('md5').update('pw').digest('hex');
  const seen = [];
  const server = http.createServer(async (req, res) => {
    const chunks = [];
    for await (const c of req) chunks.push(c);
    const body = Buffer.concat(chunks).toString();
    const json = (o, s = 200) => { res.statusCode = s; res.setHeader('Content-Type', 'application/json'); res.end(JSON.stringify(o)); };
    if (req.url === '/sso/login.do') {
      const form = Object.fromEntries(new URLSearchParams(body));
      if (form.passwd !== md5 || form.googleCode !== '012345') return json({ code: 7 });
      const token = form.username === 'u2' ? 'oms2' : 'oms1';
      res.setHeader('Set-Cookie', [`OMSTGC_deve=${token}; Path=/; HttpOnly`, 'UID_OMSTGC_deve=u; Path=/']);
      return json({ code: 0, extra: { tgc: '', utags: [{ id: 'UID_OMSTGC_deve', value: 'u' }] } });
    }
    const cookies = Object.fromEntries((req.headers.cookie || '').split('; ').filter(Boolean).map((c) => c.split('=')));
    seen.push(cookies.OMSTGC_deve);
    res.setHeader('dev', 'trace-account');
    return json({ code: 0, extra: { pb: { pageDTO: { code: 0, data: { data: [{ id: 1 }], resultCount: 1 } } } } });
  });
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  t.after(() => server.close());
  const base = `http://127.0.0.1:${server.address().port}`;
  const cfg = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'config.example.json'), 'utf8'));
  cfg.auth.oms.accounts = {
    main: { username: 'u', password: 'pw' },
    second: { username: 'u2', password: 'pw' },
  };
  cfg.auth.oms.default = 'main';
  cfg.auth.oms.loginBaseUrl = base;
  cfg.auth.oms.returnUrl = base;
  cfg.services.order.baseUrl = base;
  cfg.services.order.auth = 'oms';

  const first = await C.call(cfg, { service: 'order', path: '/order/pageData', form: { 'page.pageSize': 10 }, code: '012345' });
  const second = await C.call(cfg, { service: 'order', path: '/order/pageData', form: { 'page.pageSize': 10 }, code: '012345', account: 'second' });
  assert.equal(first.ok, true, JSON.stringify(first));
  assert.equal(second.ok, true, JSON.stringify(second));
  assert.equal(first.auth, 'oms');
  assert.equal(second.auth, 'oms:second');
  assert.deepEqual(seen, ['oms1', 'oms2']);
});

test('读取 Postman 集合', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'zzr-col-'));
  const f = path.join(dir, 'c.json');
  fs.writeFileSync(f, JSON.stringify({ variable: [{ key: 'base', value: 'https://x' }], item: [{ name: 'g', item: [{ name: 'list', request: {
    method: 'POST', url: { raw: '{{base}}/order/pageData?a={{a}}' },
    header: [{ key: 'Cookie', value: '{{c}}' }, { key: 'Content-Type', value: 'application/json' }],
    body: { mode: 'raw', raw: '{"id":1}' } } }] }] }));
  const r = fromCollection(f, 'list', { a: '2' });
  assert.equal(r.path, '/order/pageData?a=2');
  assert.deepEqual(r.headers, {});
  assert.equal(r.contentType, 'application/json');
  fs.rmSync(dir, { recursive: true, force: true });
});
