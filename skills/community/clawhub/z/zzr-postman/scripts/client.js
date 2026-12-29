'use strict';
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const http = require('node:http');
const https = require('node:https');
const zlib = require('node:zlib');
const crypto = require('node:crypto');
const P = require('./protocol');

const HOME = process.env.ZZR_POSTMAN_HOME || path.join(os.homedir(), '.zzr-postman');
const CONFIG = path.join(HOME, 'config.json');
const SESSIONS = path.join(HOME, 'sessions.json');

const AUTH_TYPES = {
  oms: { loginHost: 'login', loginPath: '/sso/login.do', returnHost: 'order', userType: 1, cookie: 'OMSTGC' },
  b2b: { loginHost: 'login', loginPath: '/sso/login.do', returnHost: 'b2b', userType: 2, cookie: 'B2BTGC', refreshPath: '/sso/refresh.do' },
  openPlatform: { loginHost: 'open', loginPath: '/openPlatform/login.do', refreshPath: '/openPlatform/refresh.do' },
};

const SERVICE_ALIASES = {
  oms: 'order', deal_order: 'order', fr_f_deal_order: 'order', intlorderprovider: 'order',
  fr_f_b2b: 'b2b',
  openplatformorder: 'openPlatformOrder', openplatform_order: 'openPlatformOrder',
  'open-order': 'openPlatformOrder', fr_openplatform_order: 'openPlatformOrder',
  openplatform: 'openPlatform', open: 'openPlatform',
  openplatformpolicy: 'openPlatformPolicy', 'open-policy': 'openPlatformPolicy',
};

class Fail extends Error {
  constructor(message, extra = {}) { super(message); this.extra = extra; }
}
const fail = (message, extra) => { throw new Fail(message, extra); };

function parseJson(text) {
  return JSON.parse(text, (k, v, ctx) =>
    typeof v === 'number' && Number.isInteger(v) && !Number.isSafeInteger(v) && ctx && ctx.source ? ctx.source : v);
}

function readJson(file, label = file) {
  let text;
  try { text = fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, ''); } catch { fail(`找不到文件：${label}`); }
  try { return JSON.parse(text); } catch { fail(`JSON 格式错误：${label}`); }
}

// Keep long integer literals from request files intact when they are sent back out.
const longs = new WeakMap();
function readRequest(file) {
  let text;
  try { text = fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, ''); } catch { fail(`找不到文件：${file}`); }
  try {
    return JSON.parse(text, function (k, v, ctx) {
      if (typeof v === 'number' && Number.isInteger(v) && !Number.isSafeInteger(v) && ctx && ctx.source) {
        if (!longs.has(this)) longs.set(this, {});
        longs.get(this)[k] = ctx.source;
      }
      return v;
    });
  } catch { fail(`JSON 格式错误：${file}`); }
}
const literal = (obj, k) => longs.get(obj)?.[k];
function stringify(v) {
  return JSON.stringify(v, function (k, val) {
    const l = literal(this, k);
    return l && JSON.rawJSON ? JSON.rawJSON(l) : val;
  });
}

function writeJson(file, data) {
  fs.mkdirSync(path.dirname(file), { recursive: true, mode: 0o700 });
  const tmp = `${file}.${process.pid}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(data, null, 2), { mode: 0o600 });
  fs.renameSync(tmp, file);
}

function init() {
  if (!fs.existsSync(CONFIG)) {
    fs.mkdirSync(HOME, { recursive: true, mode: 0o700 });
    fs.copyFileSync(path.join(__dirname, '..', 'config.example.json'), CONFIG, fs.constants.COPYFILE_EXCL);
  }
  return CONFIG;
}

function loadConfig(file = CONFIG) {
  if (!fs.existsSync(file)) fail(`未找到配置文件 ${file}，请先执行 init`);
  const cfg = readJson(file);
  cfg.env = cfg.env || 'deve';
  if (!/^(dev|beta)[a-z0-9]*$/.test(cfg.env)) fail('env 只能是测试环境，例如 deve');
  cfg.auth = cfg.auth || {};
  cfg.services = cfg.services || {};
  return cfg;
}

function hostUrl(cfg, host) {
  return cfg.env.startsWith('beta')
    ? `https://${host}.${cfg.env}.flightroutes24.com`
    : `https://${host}-${cfg.env}.flightroutes24.com`;
}

function checkBase(cfg, raw) {
  let u;
  try { u = new URL(raw); } catch { fail(`地址无效：${raw}`); }
  const h = u.hostname.toLowerCase();
  const test = u.protocol === 'https:' && !u.port &&
    (h.endsWith(`-${cfg.env}.flightroutes24.com`) || h.endsWith(`.${cfg.env}.flightroutes24.com`));
  const local = process.env.ZZR_POSTMAN_TEST === '1' && u.protocol === 'http:' && h === '127.0.0.1';
  if (!(test || local) || u.username || u.password) fail(`只允许调用 ${cfg.env} 测试环境地址：${u.origin}`);
  return u.origin + u.pathname.replace(/\/+$/, '');
}

function serviceOf(cfg, name) {
  const key = cfg.services[name] ? name : SERVICE_ALIASES[String(name).toLowerCase()];
  const svc = cfg.services[key];
  if (!svc) fail(`未知服务 ${name}，可选：${Object.keys(cfg.services).join(', ')}`);
  const base = checkBase(cfg, svc.baseUrl || hostUrl(cfg, svc.host));
  return { ...svc, name: key, base };
}

function sharedAuth(raw) {
  const out = { ...raw };
  delete out.accounts;
  delete out.default;
  delete out.username;
  delete out.password;
  delete out.passwordIsMd5;
  delete out.totpSecret;
  delete out.browserFingerprint;
  return out;
}

function profilesOf(cfg) {
  const out = {};
  for (const [group, raw] of Object.entries(cfg.auth || {})) {
    const type = raw.type || group;
    const accounts = raw.accounts && typeof raw.accounts === 'object' ? raw.accounts : null;
    if (!accounts) {
      out[group] = { ...raw, type, name: group, group, account: group };
      continue;
    }
    const names = Object.keys(accounts);
    if (!names.length) fail(`auth.${group}.accounts 至少要有一个账号`);
    const chosen = raw.default || names[0];
    if (!accounts[chosen]) fail(`auth.${group}.default 指向了不存在的账号 ${chosen}`);
    for (const [account, item] of Object.entries(accounts)) {
      const profile = `${group}:${account}`;
      out[profile] = { ...sharedAuth(raw), ...item, type, name: profile, group, account };
    }
    out[group] = { ...out[`${group}:${chosen}`], name: group };
  }
  return out;
}

function resolveAuthName(cfg, requested, account) {
  if (!requested && !account) return null;
  const profiles = profilesOf(cfg);
  if (account) {
    const group = String(requested || '').split(':')[0];
    const profile = `${group}:${account}`;
    if (profiles[profile]) return profile;
    fail(`未知账号 ${profile}，可选：${Object.keys(profiles).filter((n) => n.includes(':')).join(', ') || '无'}`);
  }
  if (profiles[requested]) return requested;
  fail(`未知登录配置 ${requested}，可选：${Object.keys(profiles).join(', ')}`);
}

function authOf(cfg, name) {
  const profiles = profilesOf(cfg);
  const a = profiles[name];
  if (!a) fail(`未知登录配置 ${name}，可选：${Object.keys(profiles).join(', ')}`);
  const type = a.type || a.group || name;
  const def = AUTH_TYPES[type];
  if (!def) fail(`不支持的登录类型 ${type}`);
  const loginBase = checkBase(cfg, a.loginBaseUrl || hostUrl(cfg, def.loginHost));
  const returnUrl = def.returnHost ? checkBase(cfg, a.returnUrl || hostUrl(cfg, def.returnHost)) + '/' : '';
  return { ...a, name, type, def, loginBase, returnUrl };
}

function pairs(obj, prefix = '', out = []) {
  for (const [k, v] of Object.entries(obj || {})) {
    const key = prefix ? `${prefix}.${k}` : k;
    if (v === undefined || v === null) continue;
    if (Array.isArray(v)) v.forEach((item, i) => out.push([key, literal(v, String(i)) ?? String(item)]));
    else if (typeof v === 'object') pairs(v, key, out);
    else out.push([key, literal(obj, k) ?? String(v)]);
  }
  return out;
}

const encodeForm = (obj) => new URLSearchParams(pairs(obj)).toString();

function send(url, { method = 'GET', headers = {}, body, timeoutMs = 30000 }) {
  const u = new URL(url);
  const lib = u.protocol === 'https:' ? https : http;
  const data = body == null ? null : Buffer.isBuffer(body) ? body : Buffer.from(body, 'utf8');
  const h = { 'User-Agent': 'zzr-postman/1.0', 'Accept-Encoding': 'gzip, deflate', ...headers };
  if (data) h['Content-Length'] = data.length;
  else if (method === 'POST' || method === 'PUT') h['Content-Length'] = 0;
  const started = Date.now();
  return new Promise((resolve, reject) => {
    const req = lib.request({
      protocol: u.protocol, hostname: u.hostname, port: u.port || undefined,
      method, path: u.pathname + u.search, headers: h,
    }, (res) => {
      const chunks = [];
      res.on('data', (c) => chunks.push(c));
      res.on('end', () => {
        let buf = Buffer.concat(chunks);
        const enc = String(res.headers['content-encoding'] || '').toLowerCase();
        try {
          if (enc === 'gzip') buf = zlib.gunzipSync(buf);
          else if (enc === 'deflate') buf = zlib.inflateSync(buf);
          else if (enc === 'br') buf = zlib.brotliDecompressSync(buf);
        } catch { /* keep raw */ }
        resolve({ status: res.statusCode, headers: res.headers, text: buf.toString('utf8'), ms: Date.now() - started });
      });
      res.on('error', reject);
    });
    req.setTimeout(timeoutMs, () => req.destroy(new Error('请求超时')));
    req.on('error', (e) => reject(new Fail(`网络请求失败：${e.code || e.message}`, { stage: 'network', url: u.origin + u.pathname })));
    if (data) req.write(data);
    req.end();
  });
}

function tryJson(text) {
  try { return parseJson(text); } catch { return undefined; }
}

function commonHeaders(cfg, gray) {
  const h = { 'X-Requested-With': 'XMLHttpRequest', Accept: 'application/json, text/plain, */*' };
  const g = gray ?? cfg.gray;
  if (g) h.gray = g;
  return h;
}

const FORM = 'application/x-www-form-urlencoded;charset=UTF-8';
const JSON_TYPE = 'application/json;charset=UTF-8';

function fingerprint(a) {
  return crypto.createHash('sha256').update([a.type, a.loginBase, a.returnUrl, a.username, a.password].join('\0')).digest('hex');
}

function loadSessions() {
  try { return JSON.parse(fs.readFileSync(SESSIONS, 'utf8')); } catch { return {}; }
}
function saveSession(name, s) {
  const all = loadSessions();
  if (s) all[name] = s; else delete all[name];
  writeJson(SESSIONS, all);
}

function setCookies(res) {
  const out = {};
  for (const line of res.headers['set-cookie'] || []) {
    const [pair] = line.split(';');
    const i = pair.indexOf('=');
    if (i > 0) out[pair.slice(0, i).trim()] = pair.slice(i + 1).trim();
  }
  return out;
}

function safeCookie(name, value) {
  return /^[\w.-]+$/.test(name) && typeof value === 'string' && value && !/[;\r\n]/.test(value);
}

function loginHint(type, code) {
  const sso = {
    5: '登录回跳地址不在该账号的授权域名内，可在登录配置中调整 returnUrl',
    7: '账号或密码错误',
    14: '动态验证码错误或已过期',
    15: '设备未绑定，可在登录配置中填写已绑定的 browserFingerprint',
    16: '该账号需要二次验证码，请通过 --code 传入',
    22: '该账号需要谷歌动态验证码，请通过 --code 传入',
  };
  const open = {
    1030: '该账号需要邮箱验证码，请通过 --code 传入',
    1037: '该账号需要谷歌动态验证码，请通过 --code 传入',
  };
  return (type === 'openPlatform' ? open : sso)[code];
}

async function login(cfg, name, { code } = {}) {
  const a = authOf(cfg, name);
  if (!a.username || !a.password) fail(`请先在 ${CONFIG} 中填写 auth.${name} 的 username 和 password`, { stage: 'config' });
  const password = a.passwordIsMd5 ? a.password : crypto.createHash('md5').update(a.password).digest('hex');
  const otp = code || (a.totpSecret ? P.totp(a.totpSecret) : '');
  const headers = commonHeaders(cfg, a.gray ?? '');
  let body;
  if (a.type === 'openPlatform') {
    headers['Content-Type'] = JSON_TYPE;
    body = JSON.stringify({ accountName: a.username, password, ...(otp ? { secondaryVerificationCode: otp } : {}) });
  } else {
    if (a.type === 'oms' && !otp && a.requireCode !== false) {
      fail(`auth.${name} 需要谷歌动态验证码：请传入 --code 六位验证码，或在配置中填写 totpSecret`, { stage: 'login', needCode: true, auth: name });
    }
    headers['Content-Type'] = FORM;
    const form = { username: a.username, passwd: password, type: 1, userType: a.def.userType, url: a.returnUrl };
    if (otp) form[a.type === 'oms' ? 'googleCode' : 'secondaryVerificationCode'] = otp;
    if (a.browserFingerprint) form.browserFingerprint = a.browserFingerprint;
    body = encodeForm(form);
  }
  const res = await send(a.loginBase + a.def.loginPath, { method: 'POST', headers, body, timeoutMs: cfg.timeoutMs });
  const j = tryJson(res.text);
  if (res.status !== 200 || !j || Number(j.code) !== 0) {
    const c = j && j.code;
    fail(`auth.${name} 登录失败：${loginHint(a.type, c) || (j && j.errMsg) || `HTTP ${res.status}`}`,
      { stage: 'login', auth: name, status: res.status, code: c, errMsg: j && j.errMsg, traceId: res.headers.dev });
  }

  const s = { fp: fingerprint(a), type: a.type, createdAt: Date.now(), cookies: {} };
  const extra = j.extra;
  const issued = setCookies(res);
  let data = extra;
  if (extra && typeof extra === 'object' && extra.encrypted) {
    const sec = P.readSession(extra);
    data = sec.data;
    delete sec.data;
    Object.assign(s, sec);
  } else if (a.type === 'openPlatform' && typeof extra === 'string' && extra) {
    s.accessToken = extra;
    s.accessExpiresAt = s.sessionExpiresAt = Date.now() + 3600e3;
  }

  if (a.type !== 'openPlatform') {
    const tags = (data && data.utags) || [];
    for (const t of tags) if (safeCookie(t.id, t.value)) s.cookies[t.id] = t.value;
    const uid = tags.map((t) => t.id).find((id) => String(id).startsWith('UID_'));
    const cookieName = uid ? uid.slice(4) : `${a.def.cookie}_${cfg.env}`;
    const token = s.accessToken || (data && data.tgc) || issued[cookieName];
    if (!safeCookie(cookieName, token)) fail(`auth.${name} 登录成功但未拿到会话凭证`, { stage: 'login', auth: name });
    s.cookieName = cookieName;
    s.cookies[cookieName] = token;
    if (!s.sessionKey) s.accessExpiresAt = s.sessionExpiresAt = Date.now() + 11 * 3600e3;
  } else if (!s.accessToken) {
    fail(`auth.${name} 登录成功但未拿到会话凭证`, { stage: 'login', auth: name });
  }
  saveSession(name, s);
  return s;
}

async function refresh(cfg, name, s) {
  const a = authOf(cfg, name);
  const proof = P.refreshBody(a.def.refreshPath, s);
  const json = a.type === 'openPlatform';
  const headers = { ...commonHeaders(cfg, a.gray ?? ''), 'Content-Type': json ? JSON_TYPE : FORM };
  const res = await send(a.loginBase + a.def.refreshPath, {
    method: 'POST', headers, body: json ? JSON.stringify(proof) : encodeForm(proof), timeoutMs: cfg.timeoutMs,
  });
  const j = tryJson(res.text);
  if (res.status !== 200 || !j || Number(j.code) !== 0) { saveSession(name, null); return null; }
  const next = P.readSession(j.extra, s.sessionKey);
  delete next.data;
  Object.assign(s, next);
  if (s.cookieName) s.cookies[s.cookieName] = s.accessToken;
  saveSession(name, s);
  return s;
}

async function session(cfg, name, opts = {}) {
  const a = authOf(cfg, name);
  let s = loadSessions()[name];
  if (s && s.fp === fingerprint(a)) {
    const now = Date.now() + (s.clockOffset || 0);
    if (now < s.accessExpiresAt - 30e3) return { s, cached: true };
    if (s.sessionKey && now < s.sessionExpiresAt - 30e3) {
      s = await refresh(cfg, name, s);
      if (s) return { s, cached: true };
    }
  }
  return { s: await login(cfg, name, opts), cached: false };
}

function buildRequest(svc, r) {
  const method = String(r.method || 'POST').toUpperCase();
  if (!['GET', 'POST', 'PUT', 'DELETE', 'PATCH'].includes(method)) fail(`不支持的请求方法 ${method}`);
  let target = String(r.path || '');
  if (/^https?:\/\//i.test(target)) {
    const u = new URL(target);
    if (u.origin !== new URL(svc.base).origin) fail(`请求地址 ${u.origin} 与服务 ${svc.name} 的地址 ${svc.base} 不一致`);
    target = u.pathname + u.search;
    svc = { ...svc, base: u.origin };
  }
  if (!target.startsWith('/') || target.startsWith('//')) fail('path 必须以 / 开头');
  const [rawPath, rawQuery = ''] = target.split(/\?(.*)/s);
  let p = rawPath;
  if (svc.suffix && !/\.[A-Za-z0-9]+$/.test(p.split('/').pop())) p += svc.suffix;
  const q = [rawQuery, encodeForm(r.query)].filter(Boolean).join('&');
  const u = new URL(svc.base + p + (q ? `?${q}` : ''));

  const kinds = ['form', 'json', 'raw'].filter((k) => r[k] !== undefined);
  if (kinds.length > 1) fail('form、json、raw 只能选择一种');
  let body, contentType = '';
  if (r.form !== undefined) { body = encodeForm(r.form); contentType = FORM; }
  else if (r.json !== undefined) { body = typeof r.json === 'string' ? r.json : stringify(r.json); contentType = JSON_TYPE; }
  else if (r.raw !== undefined) { body = String(r.raw); contentType = r.contentType || 'text/plain;charset=UTF-8'; }
  else if (method === 'POST') { body = ''; contentType = FORM; }
  return { method, url: u, body, contentType };
}

function sessionExpired(type, res, j) {
  if (res.status === 484) return true;
  if (res.status >= 300 && res.status < 400 && /login/i.test(res.headers.location || '')) return true;
  if (type === 'openPlatform' && j && [401, 489, 1005, 1006, 1007, 1008].includes(Number(j.code))) return true;
  return false;
}

async function dispatch(cfg, svc, req, r, s) {
  const headers = { ...commonHeaders(cfg, r.gray), ...(svc.headers || {}), ...(r.headers || {}) };
  for (const k of Object.keys(headers)) {
    if (/^(cookie|sign|x-open-platform-token|content-length|host)$/i.test(k) && s) delete headers[k];
    else if (/^content-type$/i.test(k)) delete headers[k];
  }
  if (req.contentType) headers['Content-Type'] = req.contentType;
  const cookies = { ...(svc.cookies || {}) };
  if (s) {
    Object.assign(cookies, s.cookies);
    if (s.type === 'openPlatform') headers['X-Open-Platform-Token'] = s.accessToken;
    if (s.sessionKey) {
      headers.sign = P.signRequest({
        sessionKey: s.sessionKey, method: req.method, path: req.url.pathname, query: req.url.search.slice(1),
        contentType: req.contentType, body: req.body || '', timestamp: Date.now() + (s.clockOffset || 0),
      });
    }
  }
  const cookie = Object.entries(cookies).filter(([, v]) => v).map(([k, v]) => `${k}=${v}`).join('; ');
  if (cookie) headers.Cookie = cookie;
  const res = await send(req.url.href, { method: req.method, headers, body: req.body, timeoutMs: r.timeoutMs || cfg.timeoutMs });
  let text = res.text;
  let decryptError;
  if (res.headers['x-response-cipher'] === 'SM4-GCM' && text) {
    try { text = P.decryptPacket(text, P.responseKey(s.sessionKey)); } catch (e) { decryptError = e.message; }
  } else if (res.headers.transform === 'true' && text) {
    decryptError = '响应被旧版加密，无法解析';
  }
  return { res, text, j: decryptError ? undefined : tryJson(text), decryptError, headers };
}

async function call(cfg, r) {
  const svc = serviceOf(cfg, r.service);
  const req = buildRequest(svc, r);
  const authName = r.noAuth ? null : resolveAuthName(cfg, r.auth || svc.auth || null, r.account);
  let s = null, cached = false;
  if (authName) ({ s, cached } = await session(cfg, authName, { code: r.code }));
  let out = await dispatch(cfg, svc, req, r, s);
  let retried;
  if (s && out.res.status === 483 && s.sessionKey) {
    s = (await refresh(cfg, authName, s)) || (await login(cfg, authName, { code: r.code }));
    retried = 'refresh';
    out = await dispatch(cfg, svc, req, r, s);
  } else if (s && cached && sessionExpired(s.type, out.res, out.j)) {
    saveSession(authName, null);
    s = await login(cfg, authName, { code: r.code });
    retried = 'relogin';
    out = await dispatch(cfg, svc, req, r, s);
  }
  const { res, j } = out;
  const code = j && typeof j === 'object' && !Array.isArray(j) ? j.code : undefined;
  const httpOk = res.status >= 200 && res.status < 300;
  const bizOk = code === undefined || Number(code) === 0;
  const shownHeaders = {};
  for (const [k, v] of Object.entries(out.headers)) {
    shownHeaders[k] = /^(cookie|sign|x-open-platform-token|authorization|dev-key)$/i.test(k) ? '***' : v;
  }
  const result = {
    ok: httpOk && bizOk && !out.decryptError,
    service: svc.name,
    auth: authName,
    request: {
      method: req.method,
      url: req.url.href,
      headers: shownHeaders,
      body: r.form !== undefined ? r.form : r.json !== undefined ? (tryJson(req.body) ?? req.body) : (req.body || undefined),
    },
    response: {
      status: res.status,
      ms: res.ms,
      traceId: res.headers.dev || undefined,
      code,
      errMsg: j && (j.errMsg || j.msg || j.message) || undefined,
      location: res.headers.location,
      body: j !== undefined ? j : out.text,
    },
  };
  if (retried) result.retried = retried;
  if (out.decryptError) result.error = out.decryptError;
  else if (s && sessionExpired(s.type, res, j)) result.error = '登录态无效';
  else if (res.status === 403) result.error = '请求被拒绝（403），可能是签名校验失败或无权限';
  else if (res.status === 488) result.error = '当前账号无权限访问该接口';
  return result;
}

const SMOKE = {
  b2b: { path: '/purchaseOrder/search', form: { currentPage: 1, pageSize: 10 }, pick: (b) => b.pb },
  order: { path: '/order/pageData', form: { 'page.currentPage': 1, 'page.pageSize': 10 }, pick: (b) => b.extra?.pb?.pageDTO?.data },
  openPlatformOrder: { path: '/order/pageData', form: { 'page.currentPage': 1, 'page.pageSize': 10 }, pick: (b) => b.extra },
};

async function smoke(cfg, service, code) {
  const name = serviceOf(cfg, service).name;
  const t = SMOKE[name];
  if (!t) fail(`${name} 没有内置分页验证`);
  const r = await call(cfg, { service: name, method: 'POST', path: t.path, form: t.form, code });
  const page = r.ok ? t.pick(r.response.body) : null;
  const rows = page && Array.isArray(page.data) ? page.data : null;
  const valid = !!page && (rows !== null || Number(page.resultCount) === 0);
  return {
    ok: r.ok && valid,
    service: name,
    url: r.request.url,
    status: r.response.status,
    code: r.response.code,
    ms: r.response.ms,
    traceId: r.response.traceId,
    total: page ? page.resultCount : undefined,
    rows: valid ? (rows ? rows.length : 0) : undefined,
    error: r.error || (r.ok ? (valid ? undefined : '分页结构不符合预期') : (r.response.errMsg || '接口返回失败')),
  };
}

module.exports = { HOME, CONFIG, Fail, init, loadConfig, call, login, smoke, saveSession, loadSessions, serviceOf, profilesOf, resolveAuthName, readJson, readRequest, parseJson, encodeForm };
