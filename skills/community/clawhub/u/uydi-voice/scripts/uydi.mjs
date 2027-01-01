#!/usr/bin/env node
/**
 * Uydi Voice CLI — 零依赖（Node 18+，仅内置模块 + 全局 fetch/FormData/Blob）。
 * 通过 OAuth（授权码 + PKCE，降级设备码流）登录 Uydi，之后用 Bearer token 调用全部 API。
 *
 * 用法：node uydi.mjs <command> [options]，详见 SKILL.md 或 `node uydi.mjs help`。
 */
import { rankVoices } from './voice-search.mjs';
import { createServer } from 'node:http';
import { asrAudio, asrModelId } from './asr-audio.mjs';
import { randomBytes, randomUUID, createHash } from 'node:crypto';
import { readFileSync, writeFileSync, mkdirSync, rmSync, existsSync } from 'node:fs';
import { homedir } from 'node:os';
import { join, basename, resolve } from 'node:path';
import { spawn } from 'node:child_process';

const BASE_URL = (process.env.UYDI_BASE_URL || 'https://uydi.com').replace(/\/+$/, '');
const CLIENT_ID = 'uydi-skill';
const CRED_DIR = process.env.UYDI_CONFIG_DIR || join(homedir(), '.uydi');
const CRED_FILE = join(CRED_DIR, 'credentials.json');
const CALLBACK_TIMEOUT_MS = 120_000;

// ---------- 凭证存取 ----------

function loadToken() {
  try {
    const data = JSON.parse(readFileSync(CRED_FILE, 'utf8'));
    if (data.baseUrl === BASE_URL && data.accessToken) return data.accessToken;
  } catch {}
  return null;
}

function saveToken(accessToken) {
  mkdirSync(CRED_DIR, { recursive: true, mode: 0o700 });
  writeFileSync(
    CRED_FILE,
    JSON.stringify({ baseUrl: BASE_URL, accessToken, savedAt: new Date().toISOString() }, null, 2),
    { mode: 0o600 }
  );
}

// ---------- HTTP 封装 ----------

async function api(path, { method = 'GET', json, form, wav, raw = false, auth = true, idempotencyKey } = {}) {
  const headers = { Accept: 'application/json' };
  if (auth) {
    const token = loadToken();
    if (!token) fail('Not logged in. Run: node uydi.mjs login');
    headers.Authorization = `Bearer ${token}`;
  }
  if (idempotencyKey) headers['Idempotency-Key'] = idempotencyKey;
  let body;
  if (json !== undefined) {
    headers['Content-Type'] = 'application/json';
    body = JSON.stringify(json);
  } else if (wav !== undefined) {
    headers['Content-Type'] = 'audio/wav';
    body = wav;
  } else if (form !== undefined) {
    body = form; // FormData 由 fetch 自动设置 Content-Type
  }
  const res = await fetch(`${BASE_URL}${path}`, { method, headers, body });
  if (res.status === 401) fail('Session expired or token revoked. Run: node uydi.mjs login');
  if (raw) {
    if (!res.ok) fail(`Request failed (HTTP ${res.status})`);
    return res;
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) fail(data.error || `Request failed (HTTP ${res.status})`);
  return data;
}

function fail(message) {
  console.error(`Error: ${message}`);
  process.exit(1);
}

// ---------- 参数解析 ----------

function parseArgs(argv) {
  const args = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const key = a.slice(2);
      const next = argv[i + 1];
      if (next !== undefined && !next.startsWith('--') && !(next.startsWith('-') && next.length === 2)) {
        args[key] = next;
        i++;
      } else {
        args[key] = true;
      }
    } else if (a === '-o') {
      args.output = argv[++i];
    } else {
      args._.push(a);
    }
  }
  return args;
}

// ---------- OAuth 登录 ----------

function b64url(buf) {
  return buf.toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

function openBrowser(url) {
  const cmd =
    process.platform === 'darwin' ? 'open' : process.platform === 'win32' ? 'start' : 'xdg-open';
  try {
    spawn(cmd, [url], { shell: process.platform === 'win32', stdio: 'ignore', detached: true }).unref();
  } catch {}
}

/** 授权码 + PKCE：本地起 loopback server 接收回调 */
async function loginPkce() {
  const verifier = b64url(randomBytes(32));
  const challenge = b64url(createHash('sha256').update(verifier).digest());
  const state = b64url(randomBytes(16));

  const { server, port } = await new Promise((res, rej) => {
    const srv = createServer();
    srv.once('error', rej);
    srv.listen(0, '127.0.0.1', () => res({ server: srv, port: srv.address().port }));
  });
  const redirectUri = `http://127.0.0.1:${port}/callback`;

  const authUrl = new URL(`${BASE_URL}/oauth/authorize`);
  authUrl.searchParams.set('client_id', CLIENT_ID);
  authUrl.searchParams.set('redirect_uri', redirectUri);
  authUrl.searchParams.set('state', state);
  authUrl.searchParams.set('code_challenge', challenge);
  authUrl.searchParams.set('code_challenge_method', 'S256');

  console.log('Opening your browser to authorize. If it does not open automatically, visit:\n');
  console.log(`  ${authUrl.toString()}\n`);
  openBrowser(authUrl.toString());

  const code = await new Promise((resolvePromise, rejectPromise) => {
    const timer = setTimeout(() => {
      server.close();
      rejectPromise(new Error('timeout'));
    }, CALLBACK_TIMEOUT_MS);
    server.on('request', (req, res) => {
      const url = new URL(req.url, `http://127.0.0.1:${port}`);
      if (url.pathname !== '/callback') {
        res.writeHead(404).end();
        return;
      }
      const err = url.searchParams.get('error');
      const gotCode = url.searchParams.get('code');
      const gotState = url.searchParams.get('state');
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      if (err || !gotCode || gotState !== state) {
        res.end('<h3>Authorization failed. You can close this tab.</h3>');
        clearTimeout(timer);
        server.close();
        rejectPromise(new Error(err || 'invalid callback'));
      } else {
        res.end('<h3>Authorized! You can close this tab and return to the terminal.</h3>');
        clearTimeout(timer);
        server.close();
        resolvePromise(gotCode);
      }
    });
  });

  const token = await api('/api/oauth/token', {
    method: 'POST',
    auth: false,
    json: {
      grant_type: 'authorization_code',
      client_id: CLIENT_ID,
      code,
      code_verifier: verifier,
      redirect_uri: redirectUri,
    },
  });
  return token.access_token;
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/** 设备授权流（RFC 8628）：终端出码，浏览器批准，本地轮询 */
async function loginDevice() {
  const dc = await api('/api/oauth/device/code', {
    method: 'POST',
    auth: false,
    json: { client_id: CLIENT_ID },
  });
  console.log('Open the URL below in a browser and enter the device code to authorize:\n');
  console.log(`  URL:  ${dc.verification_uri}`);
  console.log(`  Code: ${dc.user_code}\n`);
  console.log(`(or open ${dc.verification_uri_complete} directly)\nWaiting for authorization…`);
  openBrowser(dc.verification_uri_complete);

  let interval = (dc.interval || 5) * 1000;
  const deadline = Date.now() + dc.expires_in * 1000;
  while (Date.now() < deadline) {
    await sleep(interval);
    const res = await fetch(`${BASE_URL}/api/oauth/token`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        grant_type: 'urn:ietf:params:oauth:grant-type:device_code',
        client_id: CLIENT_ID,
        device_code: dc.device_code,
      }),
    });
    const data = await res.json().catch(() => ({}));
    if (res.ok) return data.access_token;
    if (data.error === 'authorization_pending') continue;
    if (data.error === 'slow_down') {
      interval += 5000;
      continue;
    }
    if (data.error === 'access_denied') fail('Authorization denied by the user');
    if (data.error === 'expired_token') break;
    fail(data.error || 'Device code polling failed');
  }
  fail('Device code expired. Run login again');
}

async function cmdLogin(args) {
  let accessToken = null;
  if (!args.device) {
    try {
      accessToken = await loginPkce();
    } catch (err) {
      console.log(`\nBrowser authorization not completed (${err.message}); falling back to device code flow…\n`);
    }
  }
  if (!accessToken) accessToken = await loginDevice();
  saveToken(accessToken);
  const { user } = await api('/api/auth/me');
  console.log(`\n✅ Logged in as ${user.email} (token saved to ${CRED_FILE})`);
}

async function cmdLogout() {
  const token = loadToken();
  if (token) {
    await fetch(`${BASE_URL}/api/oauth/revoke`, {
      method: 'POST',
      headers: { Authorization: `Bearer ${token}` },
    }).catch(() => {});
  }
  if (existsSync(CRED_FILE)) rmSync(CRED_FILE);
  console.log('Logged out: token revoked and local credentials removed');
}

// ---------- 业务命令 ----------

async function cmdWhoami() {
  const { user } = await api('/api/auth/me');
  console.log(JSON.stringify(user, null, 2));
}

async function cmdCredits() {
  const c = await api('/api/v1/credits');
  console.log(`Plan: ${c.plan}    Balance: ${c.balance} credits`);
  console.log(
    `Pricing: design=${c.pricing.design}, clone=${c.pricing.clone}, tts=1 credit / ${c.pricing.ttsUnitChars} chars`
  );
  if (c.voiceQuota) console.log(`Personal voices: ${c.voiceQuota.used}/${c.voiceQuota.max} slots used`);
  if (c.canvasQuota) console.log(`Voice Canvas: ${c.canvasQuota.maxChars} characters per project`);
}

const fmtTime = (ts) => new Date(ts * 1000).toISOString().replace('T', ' ').slice(0, 19);

const AUDIO_4_MODEL = 'uydi-audio-4-tts';
// The API owns the live language list for each model and voice. Accept its dialect and accent codes.
function isLanguageCode(value) {
  return typeof value === 'string' && /^(?!all$)[a-z]{2,3}(?:-[a-z]{2,4}){0,2}$/.test(value);
}

function voiceModel(args) {
  const model = args.model;
  if (model !== undefined && (typeof model !== 'string' || model.length > 100 || !/^uydi-(?:audio|echo)-[a-z0-9.-]+$/.test(model))) {
    fail('Use a public voice --model ID from voice-models, for example uydi-audio-4-tts');
  }
  if (model === AUDIO_4_MODEL && args.language === 'nn') fail('Use --language no for Norwegian with UYDI 4');
  return model;
}

function enrollmentOptions(args) {
  const model = voiceModel(args);
  const provider = args.provider || (model?.startsWith('uydi-echo-') ? 'echo' : 'uydi');
  if (model && !(model.startsWith('uydi-echo-') ? ['echo', 'cosyvoice'] : ['uydi', 'qwen']).includes(provider))
    fail('Choose a --provider matching the selected --model');
  return { provider, ...(model ? { model } : {}) };
}

// Catalog discovery is read-only. Fetch every page before filtering/ranking so a
// voice on page 7 is just as discoverable as one on page 1.
function catalogFilters(args, defaultSource) {
  for (const flag of ['query', 'search', 'scenario', 'provider', 'kind', 'status', 'output', 'match']) {
    if (args[flag] !== undefined && typeof args[flag] !== 'string') fail(`--${flag} requires a value`);
  }
  const source = args.source || (args.all ? 'all' : defaultSource);
  if (!['all', 'system', 'user'].includes(source)) fail('--source must be all, system or user');
  if (args.match && !['all', 'any'].includes(args.match)) fail('--match must be all or any');
  if (args.language !== undefined && !isLanguageCode(args.language) && args.language !== 'all') fail('Unsupported --language');
  if (args.gender && !['male', 'female', 'unknown'].includes(args.gender)) fail('--gender must be male, female or unknown');
  if (args.age && !['child', 'young', 'adult', 'senior', 'unknown'].includes(args.age)) fail('--age must be child, young, adult, senior or unknown');
  for (const flag of ['min-age', 'max-age']) {
    if (args[flag] !== undefined && (typeof args[flag] === 'boolean' || !Number.isInteger(Number(args[flag])) || Number(args[flag]) < 0 || Number(args[flag]) > 120)) fail(`--${flag} must be an integer from 0 to 120`);
  }
  if (args['min-age'] !== undefined && args['max-age'] !== undefined && Number(args['min-age']) > Number(args['max-age'])) fail('--min-age must not exceed --max-age');
  if (args.limit !== undefined && (typeof args.limit === 'boolean' || !Number.isInteger(Number(args.limit)) || Number(args.limit) < 1)) fail('--limit must be a positive integer');
  return { source, model: voiceModel(args) || null, language: args.language || 'all', gender: args.gender || null, age: args.age || null,
    minAge: args['min-age'] === undefined ? null : Number(args['min-age']), maxAge: args['max-age'] === undefined ? null : Number(args['max-age']),
    scenario: args.scenario || null, provider: args.provider === 'qwen' ? 'uydi' : args.provider === 'cosyvoice' ? 'echo' : args.provider || null, kind: args.kind || null, status: args.status || null };
}

async function systemCatalog(language = 'all', extra = {}) {
  const entries = new Map();
  let cursor = 0, version, total, ranking;
  for (;;) {
    const params = new URLSearchParams({ language, limit: '100', cursor: String(cursor), ...extra });
    const page = await api(`/api/v1/system-voices?${params}`);
    if (extra.query) {
      checkRankedPage(page, extra.match);
      ranking = { queryTerms: page.queryTerms, matchMode: page.matchMode };
    }
    if (!Array.isArray(page.voices) || !Number.isInteger(page.total) || page.total < 0) fail('Invalid voice catalog response; no complete catalog was returned');
    if (version !== undefined && (page.version !== version || page.total !== total)) fail('Voice catalog changed while paging; retry the read-only command');
    version = page.version; total = page.total;
    for (const voice of page.voices) entries.set(voice.id, voice);
    if (page.nextCursor == null) break;
    if (!Number.isInteger(page.nextCursor) || page.nextCursor <= cursor || page.voices.length === 0) fail('Invalid voice catalog cursor; refusing to report a partial catalog as complete');
    cursor = page.nextCursor;
  }
  if (entries.size !== total) fail('Incomplete voice catalog; retry the read-only command');
  return { ...ranking, voices: [...entries.values()], version, total, nextCursor: null, completeCatalogRead: true };
}

function normalizeCatalogVoice(v, type) {
  const description = (type === 'system' ? v.description || v.traits : v.voicePrompt)?.trim() || null;
  return {
    id: v.id, voiceType: type, name: v.name, nativeName: v.nativeName ?? null, kind: v.kind, provider: type === 'system' ? 'uydi' : v.provider,
    model: v.model ?? v.targetModel ?? null, speechCapabilities: v.speechCapabilities ?? null,
    description, descriptionAvailable: description !== null,
    traits: v.traits || null, scenario: v.scenario || null,
    languages: type === 'system' ? v.languages || [] : v.supportedLanguages || [],
    gender: v.gender || 'unknown', age: v.age ?? null, ageGroup: v.ageGroup || 'unknown',
    status: type === 'system' ? 'ready' : v.status, previewUrl: v.previewUrl || null,
  };
}

function checkRankedPage(page, mode = 'all') {
  if (page.matchMode !== mode || !Array.isArray(page.queryTerms) || !Array.isArray(page.voices)
      || !page.voices.every(v => Array.isArray(v.matchEvidence))) {
    fail('This API did not confirm ranked search. Use find-voices for local ranking.');
  }
}

function catalogMatches(v, filters) {
  if (filters.model && v.model !== filters.model) return false;
  if (filters.language !== 'all' && !v.languages.includes(filters.language)) return false;
  if (filters.gender && v.gender !== filters.gender) return false;
  if (filters.age && v.ageGroup !== filters.age) return false;
  if (filters.minAge !== null && (v.age === null || v.age < filters.minAge)) return false;
  if (filters.maxAge !== null && (v.age === null || v.age > filters.maxAge)) return false;
  if (filters.scenario && !String(v.scenario || '').toLocaleLowerCase().includes(filters.scenario.toLocaleLowerCase())) return false;
  if (filters.provider && v.provider !== filters.provider) return false;
  if (filters.kind && v.kind !== filters.kind) return false;
  return !filters.status || v.status === filters.status;
}

async function discoverVoices(args, searching = false) {
  const filters = catalogFilters(args, searching ? 'all' : 'user');
  const query = args.query || args.search || args._.join(' ');
  if (searching && !query && !Object.entries(filters).some(([key, value]) => !['source', 'language'].includes(key) && value !== null) && filters.language === 'all') fail('Use --query, --language, or another voice filter');
  if (query && (!query.trim() || query.trim().length > 240)) fail('Use 1 to 240 characters for --query');
  if (args.match && !query) fail('--match requires a query');
  const matchMode = args.match || 'all';
  const voices = [];
  let catalogVersion = null;
  if (filters.source !== 'user') {
    const catalog = await systemCatalog(filters.language, filters.model ? { model: filters.model } : {});
    catalogVersion = catalog.version;
    voices.push(...catalog.voices.map((v) => normalizeCatalogVoice(v, 'system')));
  }
  if (filters.source !== 'system') {
    const result = await api('/api/v1/voices');
    voices.push(...result.voices.map((v) => normalizeCatalogVoice(v, 'user')));
  }
  const filtered = voices.filter(v => catalogMatches(v, filters));
  const { voices: matches, queryTerms } = query
    ? rankVoices(filtered, query, matchMode)
    : { voices: filtered, queryTerms: [] };
  const limit = args.limit === undefined ? (searching ? 10 : matches.length) : Number(args.limit);
  const output = { source: filters.source, catalogVersion, filters, query: query || null, matchMode, queryTerms,
    scannedTotal: voices.length, total: matches.length, returned: Math.min(limit, matches.length), truncated: matches.length > limit, completeCatalogRead: true, voices: matches.slice(0, limit) };
  if (args.output) {
    const file = resolve(args.output);
    writeFileSync(file, JSON.stringify(output, null, 2) + '\n', { mode: 0o600 });
    console.log(JSON.stringify({ ...output, voices: undefined, file }, null, 2));
    return;
  }
  if (args.json || searching) console.log(JSON.stringify(output, null, 2));
  else {
    console.log(`${output.returned}/${output.total} matching voices; ${output.scannedTotal} read${output.truncated ? ' (output limited; remove --limit for all matches)' : ''}`);
    for (const v of output.voices) {
      console.log(`${v.id}  [${v.voiceType}/${v.kind}/${v.provider}]  ${v.name}  (${v.status})  model=${v.model || 'unknown'}  languages=${v.languages.join(',')}`);
      console.log(`  ${v.description || '(No description provided)'}\n  gender=${v.gender}; age=${v.age ?? 'unknown'}; ageGroup=${v.ageGroup}; scenario=${v.scenario || 'unknown'}`);
    }
  }
}

async function cmdVoices(args) { return discoverVoices(args); }
async function cmdFindVoices(args) { return discoverVoices(args, true); }

async function cmdDeleteVoice(args) {
  const id = args._[0];
  if (!id) fail('Usage: delete-voice <voiceId>');
  await api(`/api/v1/voices/${id}`, { method: 'DELETE' });
  console.log(`Deleted voice ${id}`);
}

/** 用 Bearer 下载站内音频（如 /api/v1/audio/xxx）到本地文件 */
async function downloadAudio(urlPath, outPath) {
  const res = await api(urlPath, { raw: true });
  writeFileSync(outPath, Buffer.from(await res.arrayBuffer()));
  console.log(`Audio saved: ${resolve(outPath)}`);
}

async function cmdDesign(args) {
  if (!args.name || !args.prompt || !args['preview-text']) {
    fail('Usage: design --name <name> --prompt <voice description> --preview-text <text> [--provider uydi] [-o preview.wav]');
  }
  const options = enrollmentOptions(args);
  if (options.model === AUDIO_4_MODEL || options.model?.includes('-realtime-'))
    fail('This model does not support voice design. Use a system voice or clone, or design with UYDI 3.1 Flash.');
  console.log('Designing voice (takes ~10-30s, consumes credits)…');
  const { voice } = await recoverableSpeech('design', {
    ...options,
    name: args.name,
    voicePrompt: args.prompt,
    previewText: args['preview-text'],
    ...(args.language ? { language: args.language } : {}),
  });
  console.log(`✅ Voice created: ${voice.id} (${voice.name})`);
  if (args.output && voice.previewUrl) await downloadAudio(voice.previewUrl, args.output);
}

/** Save only a key, scoped to the credentials and input. Keep it until the result is delivered. */
async function recoverableSpeech(operation, input, { key: requestedKey, timeout = 180, deliver } = {}) {
  const validKey = (key) => typeof key === 'string' && /^[A-Za-z0-9._:-]{8,200}$/.test(key);
  if (requestedKey !== undefined && !validKey(requestedKey))
    fail('Use 8–200 letters, digits or . _ : - for --key');
  const token = loadToken();
  if (!token) fail('Not logged in. Run: node uydi.mjs login');
  const fingerprint = createHash('sha256').update(JSON.stringify([BASE_URL, token, operation, input])).digest('hex');
  const directory = join(CRED_DIR, 'operations');
  const file = join(directory, `${operation}-${fingerprint}.json`);
  mkdirSync(directory, { recursive: true, mode: 0o700 });
  const resuming = existsSync(file);
  let key;
  if (resuming) {
    try { key = JSON.parse(readFileSync(file, 'utf8')).key; } catch { fail(`Cannot read the pending ${operation} operation. Check your local configuration before retrying.`); }
    if (!validKey(key)) fail(`Invalid pending ${operation} key. Check your local configuration before retrying.`);
    if (requestedKey !== undefined && requestedKey !== key)
      fail(`This input already has a pending operation. Resume it with --key ${key}.`);
  } else {
    key = requestedKey ?? randomUUID();
    writeFileSync(file, JSON.stringify({ key }), { mode: 0o600, flag: 'wx' });
  }
  console.log(`Idempotency-Key: ${key}`);
  const headers = { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' };
  const lookup = `/api/v1/operations/${operation}/${encodeURIComponent(key)}`;
  const endpoint = operation === 'design' ? '/api/v1/voices/design' : '/api/v1/synthesize';
  const field = operation === 'design' ? 'voice' : 'synthesis';
  let shouldPost = !resuming;
  let pending = false;
  const deadline = Date.now() + timeout * 1000;
  while (Date.now() < deadline) {
    const posting = shouldPost;
    shouldPost = false;
    let response, data;
    try {
      response = await fetch(`${BASE_URL}${posting ? endpoint : lookup}`, {
        method: posting ? 'POST' : 'GET',
        headers: posting ? { ...headers, 'Idempotency-Key': key } : headers,
        ...(posting ? { body: JSON.stringify(input) } : {}),
        signal: AbortSignal.timeout(Math.max(1, Math.ceil(Math.min(deadline - Date.now(), posting ? 120_000 : 10_000)))),
      });
      data = await response.json();
    } catch {
      // A lost response may already have charged the account. Look up the original operation first.
      await sleep(Math.min(1500, deadline - Date.now()));
      continue;
    }
    if (response.status === 401 || response.status === 403)
      fail(data.error || `This account cannot access the pending ${operation} operation.`);
    if (!posting && response.status === 404) { shouldPost = true; continue; }
    if (response.ok && data.status === 'pending' && !pending) {
      pending = true;
      console.log('Request pending. Checking the saved operation until it finishes…');
    }
    const result = posting ? data : (data.status === 'completed' ? data.response : null);
    if (response.ok && result?.[field]) {
      if (deliver) await deliver(result);
      rmSync(file, { force: true });
      return result;
    }
    if (!posting && response.ok && data.status === 'failed') {
      rmSync(file, { force: true });
      fail(data.response?.error || `${operation} failed (HTTP ${data.responseStatus})`);
    }
    const retryAfter = Number(response.headers.get('retry-after'));
    if (posting && response.status >= 400 && response.status < 500 && !(response.status === 429 && retryAfter > 0)) {
      rmSync(file, { force: true });
      fail(data.error || `${operation} failed (HTTP ${response.status})`);
    }
    await sleep(Math.min(Math.max(1500, retryAfter * 1000 || 0), deadline - Date.now()));
  }
  fail(`${operation} is still unresolved. Run the same command again to resume with the saved key ${key}.`);
}

async function cmdClone(args) {
  if (!args.name || !args.file) {
    fail('Usage: clone --name <name> --file <audio> --rights-basis self|authorized-adult --confirm-rights [--provider uydi] [--language code]');
  }
  if (!['self', 'authorized-adult'].includes(args['rights-basis']))
    fail('--rights-basis must be self or authorized-adult');
  if (args['confirm-rights'] !== true)
    fail('--confirm-rights is required and confirms adult status, explicit authorization, and Uydi acceptable-use rules');
  const options = enrollmentOptions(args);
  if (!options.model && ['uydi', 'qwen'].includes(options.provider)) options.model = AUDIO_4_MODEL;
  if (options.model === AUDIO_4_MODEL && args.language === 'nn') fail('Use --language no for Norwegian with UYDI 4');
  if (!existsSync(args.file)) fail(`File not found: ${args.file}`);
  console.log('Uploading sample and cloning voice (takes ~10-60s, consumes credits)…');
  const form = new FormData();
  for (const [key, value] of Object.entries(options)) form.set(key, value);
  form.set('name', args.name);
  if (args.language !== undefined && !isLanguageCode(args.language)) fail('Unsupported language code');
  if (args.language) form.set('language', args.language);
  form.set('rightsBasis', args['rights-basis'] === 'self' ? 'self' : 'authorized_adult');
  form.set('voiceOwnerAdult', 'true');
  form.set('authorizationConfirmed', 'true');
  form.set('acceptableUseConfirmed', 'true');
  form.set('file', new Blob([readFileSync(args.file)]), basename(args.file));
  const { voice } = await api('/api/v1/voices/clone', {
    method: 'POST',
    form,
    idempotencyKey: randomUUID(),
  });
  console.log(`✅ Voice cloned: ${voice.id} (${voice.name})`);
}

function validateVoiceControls(voiceId, voiceType, language, model, settings, text) {
  const stock4 = voiceId.startsWith('q4-');
  const audio4 = stock4 || model === AUDIO_4_MODEL;
  if (stock4 && (voiceType !== 'system' || (model && model !== AUDIO_4_MODEL)))
    fail('A q4- voice is a UYDI 4 system voice');
  if (audio4 && language === 'nn') fail('Use --language no for Norwegian with UYDI 4');
  if (settings.duration !== undefined && (!Number.isFinite(settings.duration) || settings.duration < 0 || settings.duration > 60))
    fail('Target --duration must be between 0 and 60 seconds');
  if (settings.speechMode !== undefined && !['prosody', 'similarity'].includes(settings.speechMode))
    fail('--speech-mode must be prosody or similarity');
  if (voiceType === 'system' && settings.speechMode === 'similarity')
    fail('Similarity mode requires a voice cloned with UYDI 4');
  const emphasis = /<\/?strong>/.test(text);
  const needs4 = settings.duration > 0 || settings.speechMode === 'similarity' || emphasis;
  if ((model && model !== AUDIO_4_MODEL && needs4) || (voiceType === 'system' && !stock4 && (audio4 || needs4)))
    fail('Choose a UYDI 4 voice for target duration, emphasis or similarity');
  if (emphasis && /<\/?strong>/.test(text.replace(/<strong>([^<>]*)<\/strong>/g, (match, phrase) => phrase.trim() ? '' : match)))
    fail('Wrap each emphasized phrase in a matching <strong> and </strong> pair');
  if ((audio4 || needs4) && settings.instruction && Array.from(settings.instruction)
      .reduce((n, char) => n + (/\p{Script=Han}/u.test(char) ? 2 : 1), 0) > 100)
    fail('UYDI 4 accepts up to 100 instruction units. Each Han character counts as two.');
}

function ttsSettings(args) {
  const settings = {};
  for (const [name, min, max] of [['duration', 0, 60], ['rate', 0.5, 2], ['pitch', 0.5, 2], ['volume', 0, 100]]) {
    if (args[name] === undefined) continue;
    const n = Number(args[name]);
    if (typeof args[name] !== 'string' || !args[name].trim() || !Number.isFinite(n) || n < min || n > max)
      fail(`--${name} must be between ${min} and ${max}`);
    settings[name] = n;
  }
  if (args['speech-mode'] !== undefined) settings.speechMode = args['speech-mode'];
  if (args.instruction !== undefined) {
    if (typeof args.instruction !== 'string' || args.instruction.trim().length > 500) fail('--instruction needs up to 500 characters');
    settings.instruction = args.instruction.trim();
  }
  if (args['input-mode'] !== undefined) {
    if (!['text', 'ssml'].includes(args['input-mode'])) fail('--input-mode must be text or ssml');
    settings.inputMode = args['input-mode'];
  }
  if (args['word-timestamps'] !== undefined) {
    if (args['word-timestamps'] !== true) fail('--word-timestamps is a flag without a value');
    settings.wordTimestamps = true;
  }
  return settings;
}

async function cmdTts(args) {
  if (typeof args.voice !== 'string' || !args.voice.trim() || (args.text === undefined) === (args.file === undefined))
    fail('Usage: tts --voice <voiceId> (--text "text to speak" | --file script.txt) [--key saved-key] -o out.wav');
  if (args.file !== undefined && typeof args.file !== 'string') fail('--file requires a UTF-8 text file');
  const rawText = args.file === undefined ? args.text : readFileSync(args.file, 'utf8');
  if (typeof rawText !== 'string' || !rawText.trim()) fail('Provide non-empty text to synthesize');
  const text = rawText.trim();
  const model = voiceModel(args);
  const voiceType = args['voice-type'] || (/^(?:q4-|q3[01]-(?:rt-)?(?:flash|plus)-|qwen3:)/.test(args.voice) ? 'system' : undefined);
  if (voiceType && !['user', 'system'].includes(voiceType)) fail('--voice-type must be user or system');
  if (voiceType === 'system' && !args.language) fail('System voices require --language (for example, en)');
  const realtime = model?.includes('-realtime-') || /^q3[01]-rt-/.test(args.voice);
  if (realtime && text.length > 2000) fail('Use at most 2000 characters per Realtime message');
  if (text.length > 20000) fail('Use at most 20000 characters per TTS request');
  if (args.language !== undefined && !isLanguageCode(args.language)) fail('Unsupported --language');
  const settings = ttsSettings(args);
  validateVoiceControls(args.voice, voiceType, args.language, model, settings, text);
  if (args.timeout === true) fail('--timeout requires seconds');
  const timeout = positiveNumber(args.timeout, 1800, 'timeout');
  const out = args.output || 'out.wav';
  console.log('Synthesizing speech (1 credit / 10 chars)…');
  await recoverableSpeech('synthesize', {
    voiceId: args.voice, text, ...(voiceType ? { voiceType } : {}), ...(args.language ? { language: args.language } : {}),
    ...(model ? { model } : {}), ...(Object.keys(settings).length ? { settings } : {}),
  }, {
    key: args.key,
    timeout,
    async deliver({ synthesis }) {
      console.log(`✅ Synthesis complete: ${synthesis.id} (${synthesis.chars} chars)`);
      if (synthesis.timestamps) console.log(JSON.stringify({ timestamps: synthesis.timestamps }));
      await downloadAudio(synthesis.audioUrl, out);
    },
  });
}

async function cmdHistory(args) {
  const limit = Number(args.limit || 20);
  const { syntheses } = await api('/api/v1/syntheses');
  if (!syntheses.length) {
    console.log('(no synthesis history yet)');
    return;
  }
  for (const s of syntheses.slice(0, limit)) {
    const text = s.text.length > 40 ? `${s.text.slice(0, 40)}…` : s.text;
    console.log(`${s.id}  [${s.voiceName}]  ${fmtTime(s.createdAt)}  "${text}"`);
  }
}

// ---------- Voice Canvas ----------

function positionalId(args, usage) {
  const id = args._[0];
  if (!id) fail(`Usage: ${usage}`);
  return encodeURIComponent(id);
}

function positiveNumber(value, fallback, label) {
  const number = Number(value ?? fallback);
  if (!Number.isFinite(number) || number <= 0) fail(`${label} must be a positive number`);
  return number;
}

function loadCanvasDocument(file) {
  if (!file) fail('Usage: canvas-save <projectId> --file <canvas.json>');
  if (!existsSync(file)) fail(`File not found: ${file}`);
  let document;
  try {
    document = JSON.parse(readFileSync(file, 'utf8'));
  } catch {
    fail(`Invalid JSON file: ${file}`);
  }
  if (!document || typeof document !== 'object' || Array.isArray(document)) fail('Canvas JSON must be an object');
  if (!Number.isInteger(document.version)) fail('Canvas JSON must include the current integer project version');
  if (!Array.isArray(document.nodes) || document.nodes.length < 1) fail('Canvas JSON must include at least one node');
  for (let index = 0; index < document.nodes.length; index++) {
    const node = document.nodes[index];
    if (!node || typeof node !== 'object') fail(`Node ${index + 1} must be an object`);
    if (!isLanguageCode(node.language)) fail(`Node ${index + 1} has an unsupported language code`);
    if (node.languageSource !== 'auto' && node.languageSource !== 'manual') fail(`Node ${index + 1} needs languageSource auto or manual`);
    if (typeof node.text !== 'string' || node.text.length > 600) fail(`Node ${index + 1} text must be 0-600 characters`);
    const pause = node.pauseAfterMs ?? 300;
    if (!Number.isInteger(pause) || pause < 0 || pause > 3000) fail(`Node ${index + 1} pauseAfterMs must be an integer from 0 to 3000`);
    if (node.voice !== null && (typeof node.voice !== 'object' || !['system', 'user'].includes(node.voice.type) || typeof node.voice.id !== 'string' || !node.voice.id)) {
      fail(`Node ${index + 1} voice must be null or { type: "system"|"user", id, name }`);
    }
    if (node.voice) validateVoiceControls(node.voice.id, node.voice.type, node.language, node.voice.model, node.settings ?? {}, node.text);
  }
  return document;
}

async function cmdSystemVoices(args) {
  const language = args.language || 'all';
  catalogFilters({ ...args, source: 'system' }, 'system');
  if (args.query !== undefined && (!args.query.trim() || args.query.trim().length > 240)) fail('Use 1 to 240 characters for --query');
  if (args.match && !args.query) fail('--match requires --query');
  const extra = Object.fromEntries(['model', 'search', 'gender', 'age', 'scenario', 'query', 'match'].filter((key) => args[key]).map((key) => [key, args[key]]));
  if (args.all) {
    console.log(JSON.stringify(await systemCatalog(language, extra), null, 2));
    return;
  }
  const params = new URLSearchParams({ language, limit: String(Math.min(100, Number(args.limit ?? 50))), ...extra });
  if (args.cursor) params.set('cursor', args.cursor);
  const result = await api(`/api/v1/system-voices?${params}`);
  if (extra.query) checkRankedPage(result, extra.match);
  console.log(JSON.stringify(result, null, 2));
}

async function cmdCanvasList() {
  const { projects } = await api('/api/v1/dubbing/projects');
  if (!projects.length) {
    console.log('(no Voice Canvas projects yet — create one with canvas-create)');
    return;
  }
  for (const project of projects) {
    console.log(`${project.id}  v${project.version}  [${project.status}]  ${project.title}  (${fmtTime(project.updatedAt)})`);
  }
}

async function cmdCanvasCreate(args) {
  const result = await api('/api/v1/dubbing/projects', {
    method: 'POST',
    json: { title: typeof args.title === 'string' ? args.title : undefined },
  });
  console.log(JSON.stringify(result, null, 2));
}

async function cmdCanvasShow(args) {
  const id = positionalId(args, 'canvas-show <projectId>');
  console.log(JSON.stringify(await api(`/api/v1/dubbing/projects/${id}`), null, 2));
}

async function cmdCanvasSave(args) {
  const id = positionalId(args, 'canvas-save <projectId> --file <canvas.json>');
  const document = loadCanvasDocument(args.file);
  const result = await api(`/api/v1/dubbing/projects/${id}/nodes`, {
    method: 'PUT',
    json: { version: document.version, title: document.title, nodes: document.nodes },
  });
  console.log(JSON.stringify(result, null, 2));
}

async function cmdCanvasDelete(args) {
  const id = positionalId(args, 'canvas-delete <projectId>');
  await api(`/api/v1/dubbing/projects/${id}`, { method: 'DELETE' });
  console.log(`Deleted Voice Canvas project ${args._[0]}`);
}

async function currentCanvasVersion(projectId) {
  const detail = await api(`/api/v1/dubbing/projects/${encodeURIComponent(projectId)}`);
  return detail;
}

async function canvasEstimate(projectId, version) {
  return api(`/api/v1/dubbing/projects/${encodeURIComponent(projectId)}/render-estimate?version=${encodeURIComponent(version)}`);
}

async function cmdCanvasEstimate(args) {
  const projectId = args._[0];
  if (!projectId) fail('Usage: canvas-estimate <projectId> [--version n]');
  const detail = await currentCanvasVersion(projectId);
  const version = args.version === undefined ? detail.project.version : Number(args.version);
  if (!Number.isInteger(version)) fail('version must be an integer');
  console.log(JSON.stringify(await canvasEstimate(projectId, version), null, 2));
}

async function waitForCanvasRender(renderId, timeoutSeconds) {
  const deadline = Date.now() + timeoutSeconds * 1000;
  let lastProgress = '';
  while (Date.now() < deadline) {
    const detail = await api(`/api/v1/dubbing/renders/${encodeURIComponent(renderId)}`);
    const render = detail.render;
    const progress = `${render.status}:${render.completedNodes}/${render.totalNodes}`;
    if (progress !== lastProgress) {
      console.log(`Render ${render.status}: ${render.completedNodes}/${render.totalNodes} nodes`);
      lastProgress = progress;
    }
    if (render.status === 'completed') return detail;
    if (render.status === 'failed') fail(render.error || `Voice Canvas render ${renderId} failed`);
    await sleep(2000);
  }
  fail(`Render is still running after ${timeoutSeconds} seconds. Check it with: canvas-status ${renderId}`);
}

function defaultCanvasOutput(title) {
  const safe = String(title || 'voice-canvas').replace(/[^a-z0-9 _-]/gi, '').trim();
  return `${safe || 'voice-canvas'}.wav`;
}

async function cmdCanvasRender(args) {
  const projectId = args._[0];
  if (!projectId) fail('Usage: canvas-render <projectId> [--version n] [--key idempotency-key] [--no-wait] [--timeout seconds] [-o output.wav]');
  const detail = await currentCanvasVersion(projectId);
  const version = args.version === undefined ? detail.project.version : Number(args.version);
  if (!Number.isInteger(version)) fail('version must be an integer');
  const estimate = await canvasEstimate(projectId, version);
  console.log(`Estimate: ${estimate.estimatedCost} credits, balance ${estimate.balance}, ${estimate.totalChars}/${estimate.characterLimit} characters, ${estimate.reusedNodes} nodes reused`);
  if (!estimate.sufficient) fail(`Insufficient credits: ${estimate.estimatedCost} needed, ${estimate.balance} available`);

  const key = typeof args.key === 'string' ? args.key : randomUUID();
  console.log(`Idempotency-Key: ${key}`);
  let started;
  try {
    started = await api(`/api/v1/dubbing/projects/${encodeURIComponent(projectId)}/renders`, {
      method: 'POST',
      json: { version },
      idempotencyKey: key,
    });
  } catch {
    fail(`Connection lost while submitting. The render may already exist. Recover with the same request: canvas-render ${projectId} --version ${version} --key ${key}. Do not start a new render with a different key.`);
  }
  console.log(`Render started: ${started.renderId} (${started.status})`);
  if (args['no-wait']) {
    console.log(JSON.stringify(started, null, 2));
    return;
  }
  const completed = await waitForCanvasRender(started.renderId, positiveNumber(args.timeout, 1800, 'timeout'));
  const out = args.output || defaultCanvasOutput(detail.project.title);
  await downloadAudio(`${completed.render.audioUrl}?download=1`, out);
  console.log(`✅ Voice Canvas complete: ${completed.render.id} (${completed.render.durationMs ?? 0} ms, ${completed.render.totalCost} credits)`);
}

async function cmdCanvasStatus(args) {
  const renderId = args._[0];
  if (!renderId) fail('Usage: canvas-status <renderId> [--wait] [--timeout seconds] [-o output.wav]');
  const detail = args.wait
    ? await waitForCanvasRender(renderId, positiveNumber(args.timeout, 1800, 'timeout'))
    : await api(`/api/v1/dubbing/renders/${encodeURIComponent(renderId)}`);
  console.log(JSON.stringify(detail, null, 2));
  if (args.output) {
    if (detail.render.status !== 'completed' || !detail.render.audioUrl) fail('The render is not complete yet');
    await downloadAudio(`${detail.render.audioUrl}?download=1`, args.output);
  }
}

async function cmdCanvasRenders(args) {
  const limit = Math.floor(positiveNumber(args.limit, 20, 'limit'));
  const { renders } = await api('/api/v1/dubbing/renders');
  console.log(JSON.stringify(renders.slice(0, limit), null, 2));
}

// ---------- Freestyle Sound Scenes ----------

function loadSceneDocument(file) {
  if (!file) fail('Usage: scene-create|scene-save <projectId> --file <scene.json>');
  if (!existsSync(file)) fail(`File not found: ${file}`);
  let document;
  try { document = JSON.parse(readFileSync(file, 'utf8')); } catch { fail(`Invalid JSON file: ${file}`); }
  if (!document || typeof document !== 'object' || Array.isArray(document)) fail('Scene JSON must be an object');
  const project = document.project && typeof document.project === 'object' ? document.project : document;
  const draft = document.suggestion?.draft || project.draft || document.draft || document;
  if (!draft || typeof draft !== 'object' || !['zh', 'en'].includes(draft.language)) fail('Scene draft must specify language "zh" or "en"');
  return { version: project.version ?? document.version, draft };
}

async function cmdSceneOptimize(args) {
  if (!['zh', 'en'].includes(args.language) || !args.idea) fail('Usage: scene-optimize --language zh|en --idea <idea> [--draft-file <scene.json>]');
  const draft = args['draft-file'] ? loadSceneDocument(args['draft-file']).draft : undefined;
  const result = await api('/api/v1/scenes/optimize', { method: 'POST', json: { language: args.language, idea: args.idea, ...(draft ? { draft } : {}) } });
  console.log(JSON.stringify(result, null, 2));
}

async function cmdSceneList() {
  const { projects } = await api('/api/v1/scenes/projects');
  if (!projects.length) { console.log('(no Sound Scenes yet — create one with scene-create)'); return; }
  for (const project of projects) console.log(`${project.id}  v${project.version}  ${project.draft.title}  (${fmtTime(project.updatedAt)})`);
}

async function cmdSceneCreate(args) {
  const { draft } = loadSceneDocument(args.file);
  console.log(JSON.stringify(await api('/api/v1/scenes/projects', { method: 'POST', json: { draft } }), null, 2));
}

async function cmdSceneShow(args) {
  const id = positionalId(args, 'scene-show <projectId>');
  console.log(JSON.stringify(await api(`/api/v1/scenes/projects/${id}`), null, 2));
}

async function cmdSceneSave(args) {
  const id = positionalId(args, 'scene-save <projectId> --file <scene.json>');
  const document = loadSceneDocument(args.file);
  if (!Number.isSafeInteger(document.version) || document.version < 1) fail('Scene JSON must include the current integer project version');
  console.log(JSON.stringify(await api(`/api/v1/scenes/projects/${id}`, { method: 'PUT', json: { version: document.version, draft: document.draft } }), null, 2));
}

async function cmdSceneEstimate(args) {
  const id = args._[0];
  if (!id) fail('Usage: scene-estimate <projectId> [--version n]');
  const { project } = await api(`/api/v1/scenes/projects/${encodeURIComponent(id)}`);
  const version = args.version === undefined ? project.version : Number(args.version);
  if (!Number.isSafeInteger(version) || version < 1) fail('version must be a positive integer');
  const { estimate } = await api(`/api/v1/scenes/projects/${encodeURIComponent(id)}/estimate`, { method: 'POST', json: { version } });
  console.log(JSON.stringify({ projectId: id, title: project.draft.title, ...estimate }, null, 2));
}

async function waitForSceneRender(renderId, timeoutSeconds) {
  const deadline = Date.now() + timeoutSeconds * 1000; let last = '';
  while (Date.now() < deadline) {
    const detail = await api(`/api/v1/scenes/renders/${encodeURIComponent(renderId)}`); const render = detail.render;
    if (render.status !== last) { console.log(`Scene ${render.status}`); last = render.status; }
    if (render.status === 'completed') return detail;
    if (render.status === 'failed') fail(render.error || `Sound Scene render ${renderId} failed`);
    await new Promise(resolve => setTimeout(resolve, 2000));
  }
  fail(`Render is still running after ${timeoutSeconds} seconds. Check it with: scene-status ${renderId}`);
}

async function cmdSceneGenerate(args) {
  const projectId = args._[0];
  if (!projectId || args['quoted-credits'] === undefined) fail('Usage: scene-generate <projectId> --quoted-credits <exact-estimate> [--key idempotency-key] [--no-wait] [--timeout seconds] [-o scene.wav]');
  const { project } = await api(`/api/v1/scenes/projects/${encodeURIComponent(projectId)}`);
  const version = args.version === undefined ? project.version : Number(args.version);
  if (!Number.isSafeInteger(version) || version < 1) fail('version must be a positive integer');
  const { estimate } = await api(`/api/v1/scenes/projects/${encodeURIComponent(projectId)}/estimate`, { method: 'POST', json: { version } });
  const quotedCredits = Number(args['quoted-credits']);
  if (!Number.isSafeInteger(quotedCredits) || quotedCredits !== estimate.totalCost) fail(`Quote changed or not confirmed: current estimate is ${estimate.totalCost} credits. Review it, then pass --quoted-credits ${estimate.totalCost}`);
  console.log(`Confirmed quote: ${estimate.totalCost} credits · balance ${estimate.balance}`);
  if (!estimate.canGenerate) fail('Insufficient credits for this scene.');
  const idempotencyKey = typeof args.key === 'string' ? args.key : randomUUID();
  console.log(`Idempotency-Key: ${idempotencyKey}`);
  const { render } = await api(`/api/v1/scenes/projects/${encodeURIComponent(projectId)}/generate`, { method: 'POST', json: { version, idempotencyKey, quotedCredits } });
  console.log(`Scene render ${render.status}: ${render.id}`);
  if (args['no-wait']) { console.log(JSON.stringify({ render }, null, 2)); return; }
  const completed = await waitForSceneRender(render.id, positiveNumber(args.timeout, 1800, 'timeout'));
  const out = args.output || `${String(project.draft.title || 'sound-scene').replace(/[^a-z0-9 _-]/gi, '').trim() || 'sound-scene'}.wav`;
  await downloadAudio(completed.render.audioUrl, out);
  console.log(`✅ Sound Scene complete: ${completed.render.id} (${completed.render.durationMs ?? 0} ms, ${completed.render.totalCost} credits)`);
}

async function cmdSceneStatus(args) {
  const id = args._[0];
  if (!id) fail('Usage: scene-status <renderId> [--wait] [--timeout seconds] [-o scene.wav]');
  const detail = args.wait ? await waitForSceneRender(id, positiveNumber(args.timeout, 1800, 'timeout')) : await api(`/api/v1/scenes/renders/${encodeURIComponent(id)}`);
  console.log(JSON.stringify(detail, null, 2));
  if (args.output) {
    if (detail.render.status !== 'completed' || !detail.render.audioUrl) fail('The scene render is not complete yet');
    await downloadAudio(detail.render.audioUrl, args.output);
  }
}

async function cmdSceneRenders(args) {
  const limit = Math.floor(positiveNumber(args.limit, 20, 'limit'));
  const { renders } = await api('/api/v1/scenes/renders');
  console.log(JSON.stringify(renders.slice(0, limit), null, 2));
}

async function cmdSceneDelete(args) {
  const id = positionalId(args, 'scene-delete <projectId>');
  await api(`/api/v1/scenes/projects/${id}`, { method: 'DELETE' });
  console.log(`Deleted Sound Scenes project ${args._[0]}`);
}

async function cmdAsrQuote(args) {
  if (!args.model || typeof args.file !== 'string') fail('Usage: asr-quote --model message|file --file <local-media>');
  const model = asrModelId(args.model);
  const wav = await asrAudio(args.file, model);
  const quote = await api('/api/v1/transcriptions/quote?model=' + encodeURIComponent(model), { method: 'POST', wav });
  console.log(JSON.stringify(quote, null, 2));
}

async function cmdAsrSubmit(args) {
  const quoteId = positionalId(args, 'asr-submit <quoteId> --quoted-credits <n> --key <saved-key>');
  const quotedCredits = Number(args['quoted-credits']);
  if (typeof args['quoted-credits'] !== 'string' || !Number.isSafeInteger(quotedCredits) || quotedCredits < 1)
    fail('Pass the exact positive integer returned as quote.credits with --quoted-credits.');
  if (typeof args.key !== 'string' || !/^[A-Za-z0-9._:-]{8,200}$/.test(args.key))
    fail('Pass a saved 8–200 character --key. Retry a lost response with the same quote ID, credit amount and key.');
  const result = await api('/api/v1/transcriptions', {
    method: 'POST', idempotencyKey: args.key, json: { quoteId, quotedCredits },
  });
  console.log(JSON.stringify(result, null, 2));
}

async function cmdAsrStatus(args) {
  const id = positionalId(args, 'asr-status <transcriptionId> [--wait] [--timeout seconds]');
  const deadline = Date.now() + positiveNumber(args.timeout, 600, 'timeout') * 1000;
  let interval = 2000;
  for (;;) {
    const result = await api('/api/v1/transcriptions/' + encodeURIComponent(id));
    if (!args.wait || result.transcription.status !== 'processing') {
      console.log(JSON.stringify(result, null, 2));
      return;
    }
    if (Date.now() >= deadline) fail('Still processing. Resume with: asr-status ' + id + ' --wait');
    await sleep(Math.min(interval, deadline - Date.now()));
    interval = Math.min(interval * 2, 10000);
  }
}

// ---------- 入口 ----------

const HELP = `Uydi Voice CLI — voice design / cloning / TTS / transcription / Sound Scenes / Voice Canvas (${BASE_URL})

Usage: node uydi.mjs <command> [options]

  login [--device]        OAuth login (browser flow by default; --device forces device code flow)
  logout                  Revoke token and delete local credentials
  whoami                  Current account
  credits                 Credit balance and pricing
  voice-models            List current models, capabilities, languages and default (UYDI 4)
  voices [--all | --source user|system|all] [--json] [-o catalog.json] [--model id] [--language code] [--search text] [--limit n]
                          List voices and full descriptions (--all reads every system page plus my voices)
  find-voices [--query "warm narrator"] [--source all|system|user] [--model id] [--language code]
    [--gender male|female|unknown] [--age child|young|adult|senior|unknown] [--min-age n] [--max-age n]
    [--scenario text] [--kind value] [--provider uydi|echo] [--status ready] [--match all|any] [--limit n]
                          Rank voices by role, use and delivery with evidence in the catalog (English/Chinese)
  delete-voice <id>       Delete a voice
  design --name <n> --prompt <desc> --preview-text <t> [--provider uydi] [--model id] [-o preview.wav]
    New voice designs default to compatible UYDI 3.1 Flash. UYDI 4 does not support design.
  clone --name <n> --file <audio> --rights-basis self|authorized-adult --confirm-rights [--provider uydi] [--model id] [--language code]
    New clones default to UYDI 4. Existing clones and designs retain their saved model.
  tts --voice <voiceId> (--text "text" | --file script.txt) -o out.wav [--voice-type system|user] [--language code] [--model id]
    [--key saved-key] [--timeout seconds]  Up to 20000 characters for TTS or 2000 for Realtime.
    Repeat the same command to resume an interrupted request. Keep the same key and input.
    [--rate 0.5-2] [--pitch 0.5-2] [--volume 0-100] [--instruction text] [--input-mode text|ssml] [--word-timestamps]
    UYDI 4 (uydi-audio-4-tts) accepts --duration 0-60 in seconds and <strong>emphasis</strong>.
    Use --speech-mode prosody|similarity for UYDI 4 clones. System voices need --language.
  asr-models              Available transcription models, duration limits and pricing
  asr-quote --model message|file --file <local-media>  Upload audio and obtain a free quote
  asr-submit <quoteId> --quoted-credits <n> --key <saved-key>
  asr-status <transcriptionId> [--wait] [--timeout seconds]  Read the transcript and timed segments
  asr-history             Recent transcriptions
  history [--limit n]     Synthesis history
  system-voices [--model id] [--language <code|all>] [--all] [--search text] [--query brief] [--match all|any] [--gender value] [--age value] [--scenario value] [--limit n]
  canvas-list             List Voice Canvas projects
  canvas-create [--title text]
  canvas-show <projectId>
  canvas-save <projectId> --file <canvas.json>
  canvas-estimate <projectId> [--version n]
  canvas-render <projectId> [--version n] [--key value] [--no-wait] [--timeout seconds] [-o output.wav]
  canvas-status <renderId> [--wait] [--timeout seconds] [-o output.wav]
  canvas-renders [--limit n]
  canvas-delete <projectId>
  scene-optimize --language zh|en --idea <text> [--draft-file file.json]
  scene-list
  scene-create --file <scene.json>
  scene-show <projectId>
  scene-save <projectId> --file <scene.json>
  scene-estimate <projectId> [--version n]
  scene-generate <projectId> --quoted-credits <exact-estimate> [--key value] [--no-wait] [-o scene.wav]
  scene-status <renderId> [--wait] [--timeout seconds] [-o scene.wav]
  scene-renders [--limit n]
  scene-delete <projectId>

Env: UYDI_BASE_URL overrides the service URL (default https://uydi.com)`;

const COMMANDS = {
  'voice-models': async () => console.log(JSON.stringify(await api('/api/v1/voices/models'), null, 2)),
  'asr-models': async () => console.log(JSON.stringify(await api('/api/v1/transcriptions/config'), null, 2)),
  'asr-quote': cmdAsrQuote,
  'asr-submit': cmdAsrSubmit,
  'asr-status': cmdAsrStatus,
  'asr-history': async () => console.log(JSON.stringify(await api('/api/v1/transcriptions'), null, 2)),
  login: cmdLogin,
  logout: cmdLogout,
  whoami: cmdWhoami,
  credits: cmdCredits,
  voices: cmdVoices,
  'find-voices': cmdFindVoices,
  'delete-voice': cmdDeleteVoice,
  design: cmdDesign,
  clone: cmdClone,
  tts: cmdTts,
  history: cmdHistory,
  'system-voices': cmdSystemVoices,
  'canvas-list': cmdCanvasList,
  'canvas-create': cmdCanvasCreate,
  'canvas-show': cmdCanvasShow,
  'canvas-save': cmdCanvasSave,
  'canvas-estimate': cmdCanvasEstimate,
  'canvas-render': cmdCanvasRender,
  'canvas-status': cmdCanvasStatus,
  'canvas-renders': cmdCanvasRenders,
  'canvas-delete': cmdCanvasDelete,
  'scene-optimize': cmdSceneOptimize,
  'scene-list': cmdSceneList,
  'scene-create': cmdSceneCreate,
  'scene-show': cmdSceneShow,
  'scene-save': cmdSceneSave,
  'scene-estimate': cmdSceneEstimate,
  'scene-generate': cmdSceneGenerate,
  'scene-status': cmdSceneStatus,
  'scene-renders': cmdSceneRenders,
  'scene-delete': cmdSceneDelete,
};

const [cmd, ...rest] = process.argv.slice(2);
if (!cmd || cmd === 'help' || cmd === '--help') {
  console.log(HELP);
  process.exit(0);
}
const handler = COMMANDS[cmd];
if (!handler) {
  console.error(`Unknown command: ${cmd}\n`);
  console.log(HELP);
  process.exit(1);
}
handler(parseArgs(rest)).catch((err) => fail(err.message));
