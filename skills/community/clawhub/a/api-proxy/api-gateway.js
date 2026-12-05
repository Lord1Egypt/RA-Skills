#!/usr/bin/env node
/**
 * API Gateway — Smart proxy for external API calls
 *
 * Modes:
 *   --call <provider> <endpoint> [body]     → Make API call with retry/caching
 *   --call --dry-run <provider> <endpoint>  → Preview call without executing
 *   --keys                                  → List configured API keys (masked)
 *   --keys add <provider> --stdin --allow-domain <hostname>...
 *                                            → Add API key with allowlist
 *   --keys remove <provider>                → Remove API key
 *   --cache                                 → Show cache status (metadata-only)
 *   --cache --clear                         → Clear cache
 *   --cache-full <provider>                 → Enable full-body caching for a provider
 *   --log                                   → Show request log (coarse)
 *   --log --clear                           → Clear request log
 *   --rate <provider>                       → Check rate limit status
 *   --fallback <provider> <fallback>        → Set fallback provider
 *   --status                                → Gateway status overview
 *   --retention <seconds>                   → Set cache/log lifetime and prune expired data
 *
 * Security model:
 *   - Plaintext API keys in keys.json with chmod 0600 (POSIX)
 *   - Strict domain allowlist per provider (NOT a string contains check)
 *   - Metadata-only response cache by default; full body caching is opt-in
 *   - Cache/rate-limit keys are SHA-256 digests: endpoint paths and request
 *     bodies are never written to disk in plaintext (only the provider name is)
 *   - Coarse request log: provider, path, status class, timestamp, attempt (no query strings)
 *   - Env var auto-detection: PROVIDER_API_KEY overrides disk storage
 *   - No outbound Authorization header unless the URL hostname matches the allowlist
 */

const fs = require('fs');
const path = require('path');
const https = require('https');
const os = require('os');
const crypto = require('crypto');
const cliArgs = process.argv.slice(2);
const cliDirIndex = require.main === module && cliArgs[0] === '--dir' ? 0 : -1;
const workspaceOverride = cliDirIndex === 0 ? cliArgs[1] : process.env.API_GATEWAY_DIR;
if (cliDirIndex === 0 && (!workspaceOverride || workspaceOverride.startsWith('--'))) {
  throw new Error('--dir requires a workspace path');
}

const WORKSPACE = (() => {
  if (workspaceOverride) return path.resolve(workspaceOverride);
  let dir = __dirname;
  for (let i = 0; i < 10; i++) {
    if (fs.existsSync(path.join(dir, 'MEMORY.md'))) return dir;
    dir = path.resolve(dir, '..');
  }
  return path.resolve(__dirname, '..', '..');
})();

const DATA_DIR = path.join(WORKSPACE, 'memory', 'api-gateway');
const KEYS_FILE = path.join(DATA_DIR, 'keys.json');
const FALLBACKS_FILE = path.join(DATA_DIR, 'fallbacks.json');
const CACHE_FILE = path.join(DATA_DIR, 'cache.json');
const RATE_FILE = path.join(DATA_DIR, 'rate-limits.json');
const LOG_FILE = path.join(DATA_DIR, 'request-log.json');
const CIRCUIT_FILE = path.join(DATA_DIR, 'circuit-state.json');
const FULL_CACHE_FILE = path.join(DATA_DIR, 'full-cache-providers.json');
const RETENTION_FILE = path.join(DATA_DIR, 'retention.json');

const DEFAULT_CACHE_TTL_MS = 5 * 60 * 1000; // 5 minutes
const DEFAULT_LOG_TTL_MS = 7 * 24 * 60 * 60 * 1000;
const MAX_RETENTION_SECONDS = 30 * 24 * 60 * 60;
const LOG_RETENTION_ENTRIES = 1000;
const CACHE_RETENTION_ENTRIES = 5000;

function ensureDir(dir) {
  checkStatePath(dir);
  fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
  if (!fs.lstatSync(dir).isDirectory()) throw new Error('Unsafe gateway data directory');
  if (process.platform !== 'win32') fs.chmodSync(dir, 0o700);
}

function checkStatePath(file) {
  let current = path.resolve(file);
  while (current !== path.dirname(current)) {
    const stat = fs.lstatSync(current, { throwIfNoEntry: false });
    if (stat?.isSymbolicLink() || (stat?.isFile() && stat.nlink !== 1)) {
      throw new Error('Linked gateway storage is not supported');
    }
    current = path.dirname(current);
  }
}

function loadJSON(file, fallback) {
  try {
    checkStatePath(file);
    if (!fs.lstatSync(file).isFile()) throw new Error('Unsafe gateway state file');
    if (process.platform !== 'win32') {
      fs.chmodSync(path.dirname(file), 0o700);
      fs.chmodSync(file, 0o600);
    }
    const data = fs.readFileSync(file, 'utf8');
    return JSON.parse(data);
  } catch (error) {
    if (error.code === 'ENOENT') return fallback;
    throw error;
  }
}

function saveJSON(file, data) {
  ensureDir(path.dirname(file));
  checkStatePath(file);
  const tmp = file + '.tmp.' + crypto.randomUUID();
  try {
    fs.writeFileSync(tmp, JSON.stringify(data, null, 2), { encoding: 'utf8', mode: 0o600, flag: 'wx' });
    fs.renameSync(tmp, file);
  } finally {
    fs.rmSync(tmp, { force: true });
  }
}

function getToday() {
  return new Date().toISOString().split('T')[0];
}

function maskKey(key) {
  return key ? '[configured]' : '[unset]';
}

// ─── PROVIDER ALLOWLIST (strict domain match) ─────────────────────────────

/**
 * Check whether the URL hostname matches any of the allowlist entries.
 * Allowlist entries can be:
 *   - exact hostnames: "api.openai.com"
 */
function hostnameMatchesAllowlist(hostname, allowlist) {
  return Array.isArray(allowlist) && allowlist.some(entry =>
    typeof entry === 'string' && entry.toLowerCase() === hostname.toLowerCase());
}

/**
 * Extract the hostname from a URL safely.
 */
function getHostname(url) {
  try {
    return new URL(url).hostname.toLowerCase();
  } catch {
    return '';
  }
}

/**
 * Decide whether to attach the Authorization header.
 * Requires:
 *   1. The provider has at least one allowlist entry
 *   2. The URL hostname matches that allowlist
 *
 * Returns { attach: bool, reason: string }.
 */
function shouldAttachAuth(provider, endpoint, keys) {
  const providerKey = keys[provider];
  if (!providerKey) {
    return { attach: false, reason: 'no_key' };
  }
  const allowlist = (typeof providerKey === 'object') ? (providerKey.allowDomains || []) : [];
  if (allowlist.length === 0) {
    return { attach: false, reason: 'no_allowlist' };
  }
  const hostname = getHostname(endpoint);
  if (!hostname) {
    return { attach: false, reason: 'invalid_url' };
  }
  if (!hostnameMatchesAllowlist(hostname, allowlist)) {
    return { attach: false, reason: 'hostname_not_in_allowlist' };
  }
  return { attach: true, reason: 'ok' };
}

/**
 * Resolve the actual key string for a provider.
 * Checks env var PROVIDER_API_KEY first, then stored key.
 */
function resolveKey(provider, keys) {
  const envKey = process.env[`${provider.toUpperCase()}_API_KEY`];
  if (envKey) {
    return { key: envKey, source: 'env' };
  }
  const stored = keys[provider];
  if (typeof stored === 'string') {
    return { key: stored, source: 'disk_legacy' };
  }
  if (stored && typeof stored === 'object' && stored.key) {
    return { key: stored.key, source: 'disk' };
  }
  return { key: null, source: null };
}

// ─── HTTP REQUEST ──────────────────────────────────────────────────────────

function makeRequest(target, authHeader, body, timeout = 30000) {
  return new Promise((resolve, reject) => {
    const req = https.request(target, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: authHeader },
      timeout,
      signal: AbortSignal.timeout(timeout)
    }, (res) => {
      const chunks = [];
      let bytes = 0;
      res.on('error', reject);
      res.on('data', chunk => {
        bytes += chunk.length;
        if (bytes > 4 * 1024 * 1024) {
          res.destroy(new Error('Response exceeds 4 MiB'));
          return;
        }
        chunks.push(chunk);
      });
      res.on('end', () => {
        const data = Buffer.concat(chunks, bytes).toString('utf8');
        try {
          resolve({ status: res.statusCode, headers: res.headers, body: JSON.parse(data) });
        } catch {
          resolve({ status: res.statusCode, headers: res.headers, body: data });
        }
      });
    });
    
    req.on('error', reject);
    req.on('timeout', () => { req.destroy(); reject(new Error('Request timeout')); });
    
    if (body && typeof body === 'object') req.write(JSON.stringify(body));
    req.end();
  });
}

// ─── CACHE KEY DERIVATION ──────────────────────────────────────────────────
// Cache and rate-limit keys are DERIVED BY HASHING, never by embedding caller
// data. Endpoint paths and request bodies routinely carry secrets, prompts,
// personal data, and proprietary payloads; a plaintext key would persist all of
// it to cache.json / rate-limits.json regardless of the metadata-only response
// policy. Only the provider name — already present in the request log — stays
// readable, so `--rate <provider>` and per-provider grouping still work.

const KEY_DIGEST_LEN = 32; // hex chars (128 bits): collision-safe for a 5k-entry cache
// Anchored on the digest suffix only: provider names may legitimately contain ':'.
const HASHED_KEY_RE = new RegExp(`:[0-9a-f]{${KEY_DIGEST_LEN}}$`);

// Key order must not change the digest, or logically identical bodies miss.
function stableStringify(value) {
  if (value === null || typeof value !== 'object') return JSON.stringify(value) ?? 'null';
  if (Array.isArray(value)) return `[${value.map(stableStringify).join(',')}]`;
  return `{${Object.keys(value).sort()
    .map(k => `${JSON.stringify(k)}:${stableStringify(value[k])}`).join(',')}}`;
}

function digest(...parts) {
  return crypto.createHash('sha256')
    // NUL separator frames the parts: no path/body boundary ambiguity
    .update(parts.join('\u0000'))
    .digest('hex')
    .slice(0, KEY_DIGEST_LEN);
}

function cacheKeyFor(provider, pathOnly, body) {
  return `${provider}:${digest(pathOnly, stableStringify(body ?? null))}`;
}

function rateKeyFor(provider, pathOnly) {
  return `${provider}:${digest(pathOnly)}`;
}

// Versions <= 1.1.9 embedded the endpoint path and the full request body in the
// key. Drop those entries on load so previously persisted plaintext leaves disk
// instead of lingering until TTL eviction happens to run.
function loadHashedStore(file, label) {
  const store = loadJSON(file, {});
  const legacy = Object.keys(store).filter(k => !HASHED_KEY_RE.test(k));
  if (legacy.length > 0) {
    for (const k of legacy) delete store[k];
    saveJSON(file, store);
    console.log(`[api-gateway] Purged ${legacy.length} legacy ${label} ${legacy.length === 1 ? 'entry' : 'entries'} written by an older version — their keys embedded endpoint paths and request bodies in plaintext.`);
  }
  return store;
}

// ─── CACHE (metadata-only by default) ─────────────────────────────────────

function getFullCacheProviders() {
  return loadJSON(FULL_CACHE_FILE, []);
}

function isFullCacheEnabled(provider) {
  return getFullCacheProviders().includes(provider);
}

function redactHeaders(headers) {
  // Strip authorization, cookies, and other credential headers from cached headers
  const safe = { ...headers };
  for (const k of Object.keys(safe)) {
    if (/^(authorization|cookie|set-cookie|x-api-key|x-auth|password|secret|token)$/i.test(k)) {
      safe[k] = '[REDACTED]';
    }
  }
  return safe;
}

function evictExpiredCache(cache, ttl) {
  const now = Date.now();
  for (const k of Object.keys(cache)) {
    if (!Number.isFinite(cache[k]?.timestamp) || now - cache[k].timestamp >= ttl) {
      delete cache[k];
    }
  }
  return cache;
}

function capCacheSize(cache, maxEntries) {
  const keys = Object.keys(cache);
  if (keys.length <= maxEntries) return cache;
  // Evict oldest first
  keys.sort((a, b) => (cache[a].timestamp || 0) - (cache[b].timestamp || 0));
  const toRemove = keys.length - maxEntries;
  for (let i = 0; i < toRemove; i++) delete cache[keys[i]];
  return cache;
}

// ─── CIRCUIT BREAKER ─────────────────────────────────────────────────────

function getCircuitState(provider) {
  const state = loadJSON(CIRCUIT_FILE, {});
  const providerState = state[provider] || { state: 'CLOSED', failures: 0, lastFailure: null, cooldownUntil: null };
  
  if (providerState.state === 'OPEN' && providerState.cooldownUntil) {
    if (new Date(providerState.cooldownUntil) <= new Date()) {
      providerState.state = 'HALF-OPEN';
      providerState.failures = 0;
      saveJSON(CIRCUIT_FILE, state);
    }
  }
  
  return providerState;
}

function recordFailure(provider) {
  const state = loadJSON(CIRCUIT_FILE, {});
  const providerState = state[provider] || { state: 'CLOSED', failures: 0, lastFailure: null, cooldownUntil: null };
  
  providerState.failures++;
  providerState.lastFailure = new Date().toISOString();
  
  if (providerState.failures >= 5) {
    providerState.state = 'OPEN';
    providerState.cooldownUntil = new Date(Date.now() + 30000).toISOString();
    console.log(`[api-gateway] ⚠️ Circuit OPEN for ${provider} — ${providerState.failures} consecutive failures`);
  } else {
    console.log(`[api-gateway] Failure ${providerState.failures}/5 for ${provider}`);
  }
  
  state[provider] = providerState;
  saveJSON(CIRCUIT_FILE, state);
}

function recordSuccess(provider) {
  const state = loadJSON(CIRCUIT_FILE, {});
  const providerState = state[provider] || { state: 'CLOSED', failures: 0 };
  
  if (providerState.state === 'HALF-OPEN') {
    providerState.state = 'CLOSED';
    providerState.failures = 0;
    console.log(`[api-gateway] ✅ Circuit CLOSED for ${provider} (recovered)`);
  } else if (providerState.state === 'OPEN') {
    return;
  }
  
  providerState.failures = 0;
  state[provider] = providerState;
  saveJSON(CIRCUIT_FILE, state);
}

function getCircuitStatus() {
  const state = loadJSON(CIRCUIT_FILE, {});
  const entries = Object.entries(state);
  
  if (entries.length === 0) {
    console.log('[api-gateway] No circuit breaker state recorded.');
    return;
  }
  
  console.log('[api-gateway] Circuit breaker states:\n');
  for (const [provider, s] of entries) {
    const icon = s.state === 'CLOSED' ? '✅' : s.state === 'OPEN' ? '🔴' : '🟡';
    const cooldown = s.state === 'OPEN' && s.cooldownUntil 
      ? ` (cooldown until ${s.cooldownUntil})` 
      : '';
    console.log(`  ${icon} ${provider}: ${s.state}${cooldown} (${s.failures} failures)`);
  }
}

function resetCircuit(provider) {
  const state = loadJSON(CIRCUIT_FILE, {});
  if (!state[provider]) {
    console.log(`[api-gateway] No circuit state for: ${provider}`);
    return;
  }
  state[provider] = { state: 'CLOSED', failures: 0, lastFailure: null, cooldownUntil: null };
  saveJSON(CIRCUIT_FILE, state);
  console.log(`[api-gateway] ✅ Circuit reset for ${provider}`);
}

// ─── CALL ──────────────────────────────────────────────────────────────────

function stripQueryString(endpoint) {
  try {
    const u = new URL(endpoint);
    return u.origin + u.pathname;
  } catch {
    return endpoint;
  }
}

function statusClass(status) {
  if (status >= 200 && status < 300) return '2xx';
  if (status >= 300 && status < 400) return '3xx';
  if (status >= 400 && status < 500) return '4xx';
  if (status >= 500 && status < 600) return '5xx';
  return 'unknown';
}

async function makeCall(provider, endpoint, body = null, dryRun = false, tried = new Set()) {
  if (!/^[a-z0-9][a-z0-9_-]{0,63}$/i.test(provider) || Object.hasOwn(Object.prototype, provider) || tried.has(provider)) {
    return { error: 'Invalid provider or fallback cycle' };
  }
  tried.add(provider);
  let target;
  try { target = new URL(endpoint); } catch { return { error: 'Invalid endpoint URL' }; }
  if (target.protocol !== 'https:' || target.username || target.password || target.port) {
    return { error: 'Refused unsafe endpoint: use HTTPS on the default port for credentials' };
  }
  const keys = loadJSON(KEYS_FILE, {});
  const authDecision = shouldAttachAuth(provider, target.href, keys);
  if (!authDecision.attach) {
    return { error: `Allowlist check failed; request not sent (${authDecision.reason})` };
  }
  const { key: apiKey, source: keySource } = resolveKey(provider, keys);
  if (!apiKey) return { error: `No API key for ${provider}` };
  const authHeader = `Bearer ${apiKey}`;
  if (dryRun) {
    console.log(`[api-gateway] Would call: ${target.origin}`);
    console.log(`[api-gateway] Provider: ${provider}; key source: ${keySource}`);
    if (body) console.log('[api-gateway] Request has a body (omitted)');
    return { dryRun: true };
  }
  const circuitState = getCircuitState(provider);
  if (circuitState.state === 'OPEN') {
    console.log(`[api-gateway] 🔴 Circuit OPEN for ${provider} — skipping request`);
    return { error: `Circuit open for ${provider} — try again in ~30s` };
  }
  if (circuitState.state === 'HALF-OPEN') {
    console.log(`[api-gateway] 🟡 Circuit HALF-OPEN for ${provider} — testing`);
  }
  const fallbacks = loadJSON(FALLBACKS_FILE, {});
  const { cache } = pruneRequestState();
  const rateLimits = loadHashedStore(RATE_FILE, 'rate-limit');

  // Check rate limits (key is provider + digest of the pathname, no query string)
  const pathOnly = stripQueryString(endpoint);
  const key = rateKeyFor(provider, pathOnly);
  if (rateLimits[key]) {
    const { resetAt, remaining } = rateLimits[key];
    if (new Date(resetAt) > new Date()) {
      if (remaining <= 0) {
        console.log(`[api-gateway] Rate limited: ${provider} — resets at ${resetAt}`);
        if (fallbacks[provider]) {
          console.log(`[api-gateway] Using fallback: ${fallbacks[provider]}`);
          return makeCall(fallbacks[provider], endpoint, body, dryRun, tried);
        }
        return { error: 'Rate limited, no fallback available' };
      }
    }
  }
  
  const fullAtStart = isFullCacheEnabled(provider);
  const cacheKey = cacheKeyFor(provider, target.href, { body, credential: authHeader });
  const cached = cache[cacheKey];
  if (fullAtStart && cached?.fullBody === true) {
    return cached.response;
  }
  
  // Make the call with retry
  let lastError;
  const maxRetries = 3;
  
  for (let attempt = 1; attempt <= maxRetries; attempt++) {
    let completedResponse;
    try {
      const response = await makeRequest(target, authHeader, body);
      completedResponse = response;
      
      // Update rate limit tracking
      if (response.headers['x-ratelimit-remaining']) {
        rateLimits[key] = {
          remaining: parseInt(response.headers['x-ratelimit-remaining']),
          resetAt: new Date().toISOString()
        };
      }
      saveJSON(RATE_FILE, rateLimits);
      
      // Cache response: metadata-only by default, full body if opted-in
      const { cache: currentCache, log } = pruneRequestState();
      const fullBody = fullAtStart && isFullCacheEnabled(provider);
      const cacheEntry = fullBody
        ? { timestamp: Date.now(), fullBody: true, response: { ...response, headers: redactHeaders(response.headers) } }
        : {
            timestamp: Date.now(),
            response: {
              status: response.status,
              headers: redactHeaders(response.headers),
              bodyLength: typeof response.body === 'string' ? response.body.length : JSON.stringify(response.body).length,
              bodyPreview: '[metadata-only: full body not cached]'
            }
          };
      if (response.status >= 200 && response.status < 300) currentCache[cacheKey] = cacheEntry;
      saveJSON(CACHE_FILE, capCacheSize(currentCache, CACHE_RETENTION_ENTRIES));
      
      // Log request metadata without endpoint paths or request/response bodies.
      log.push({
        timestamp: new Date().toISOString(),
        provider,
        statusClass: statusClass(response.status),
        attempt
      });
      if (log.length > LOG_RETENTION_ENTRIES) log.splice(0, log.length - LOG_RETENTION_ENTRIES);
      saveJSON(LOG_FILE, log);
      
      console.log(`[api-gateway] Response: ${provider} → ${target.origin} (${response.status}, ${fullBody ? 'cached full' : 'cached metadata'})`);
      recordSuccess(provider);
      return response;
    } catch (err) {
      if (completedResponse) {
        console.warn('[api-gateway] Received a response but could not save local gateway state.');
        return completedResponse;
      }
      lastError = err;
      if (attempt < maxRetries) {
        console.log(`[api-gateway] Attempt ${attempt}/${maxRetries} failed: ${err.message}`);
        await new Promise(r => setTimeout(r, 1000 * attempt));
      } else {
        recordFailure(provider);
      }
    }
  }
  
  if (fallbacks[provider]) {
    console.log(`[api-gateway] All retries failed. Using fallback: ${fallbacks[provider]}`);
    return makeCall(fallbacks[provider], endpoint, body, dryRun, tried);
  }
  
  console.log(`[api-gateway] Failed after ${maxRetries} attempts: ${lastError.message}`);
  return { error: lastError.message };
}

// ─── KEYS ──────────────────────────────────────────────────────────────────

function listKeys() {
  const keys = loadJSON(KEYS_FILE, {});
  const entries = Object.entries(keys);
  
  if (entries.length === 0) {
    console.log('[api-gateway] No provider entries configured.');
    return;
  }
  
  console.log(`[api-gateway] Configured API keys:\n`);
  console.log(`${'Provider'.padEnd(25)} ${'Key'.padEnd(25)} ${'Source'.padEnd(12)} ${'Allowlist'.padEnd(30)}`);
  console.log('-'.repeat(95));
  
  for (const [provider, stored] of entries) {
    let keyStr, allowStr;
    if (typeof stored === 'string') {
      keyStr = maskKey(stored);
      allowStr = '⚠️  none (legacy)';
    } else {
      keyStr = maskKey(stored.key);
      const domains = stored.allowDomains || [];
      allowStr = domains.length > 0 ? domains.join(', ') : '⚠️  none';
    }
    console.log(`${provider.padEnd(25)} ${keyStr.padEnd(25)} disk        ${allowStr}`);
  }
  
}

function addKey(provider, key, allowDomains) {
  if (!/^[a-z0-9][a-z0-9_-]{0,63}$/i.test(provider) || Object.hasOwn(Object.prototype, provider) ||
      !allowDomains.length || allowDomains.some(host => !/^[a-z0-9-]+(?:\.[a-z0-9-]+)*$/i.test(host))) {
    throw new Error('Provide a valid provider name and one or more exact allowlisted hostnames');
  }
  const keys = loadJSON(KEYS_FILE, {});
  keys[provider] = {
    key,
    allowDomains: allowDomains || [],
    addedAt: new Date().toISOString()
  };
  saveJSON(KEYS_FILE, keys);
  // Explicit user warning: keys are stored in PLAINTEXT on disk (chmod 0600).
  console.log(`[api-gateway] ⚠️  SECURITY WARNING: the API key for '${provider}' is written to disk in PLAINTEXT at ${KEYS_FILE} (file perms 0600).`);
  console.log(`[api-gateway]    Anyone with shell access as this user can read it. For higher assurance use an env var: ${provider.toUpperCase()}_API_KEY=sk-... (no disk storage).`);
  if (allowDomains && allowDomains.length > 0) {
    console.log(`[api-gateway] Added key: ${provider} → ${maskKey(key)} (allowlist: ${allowDomains.join(', ')})`);
  } else {
    console.log(`[api-gateway] Added key: ${provider} → ${maskKey(key)} (NO ALLOWLIST — calls will fail until you add one)`);
  }
}

function removeKey(provider) {
  const keys = loadJSON(KEYS_FILE, {});
  if (keys[provider]) {
    delete keys[provider];
    saveJSON(KEYS_FILE, keys);
    console.log(`[api-gateway] Removed key: ${provider}`);
  } else {
    console.log(`[api-gateway] No key for: ${provider}`);
  }
}

// ─── CACHE / LOG ───────────────────────────────────────────────────────────

function showCache() {
  const { cache } = pruneRequestState();
  const entries = Object.entries(cache);
  const fullCacheProviders = getFullCacheProviders();

  console.log(`[api-gateway] Cache: ${entries.length} entries`);
  console.log(`  Keys: provider + SHA-256 digest of endpoint path and request body (neither is stored in plaintext)`);
  if (fullCacheProviders.length > 0) {
    console.log(`  Full-body caching enabled for: ${fullCacheProviders.join(', ')}`);
  } else {
    console.log(`  Mode: metadata-only (use --cache-full <provider> to enable body caching)`);
  }
  for (const [key, data] of entries) {
    const age = Math.floor((Date.now() - data.timestamp) / 1000);
    const bodyInfo = data.response.bodyLength !== undefined
      ? `body=${data.response.bodyLength}B`
      : 'body=cached';
    console.log(`  ${key} (${age}s ago, ${bodyInfo})`);
  }
}

function clearCache() {
  saveJSON(FULL_CACHE_FILE, []);
  saveJSON(CACHE_FILE, {});
  console.log('[api-gateway] Cache cleared; full-body caching disabled for all providers.');
}

function pruneRequestState() {
  const options = loadJSON(RETENTION_FILE, {});
  const ttl = Number.isInteger(options.seconds) && options.seconds >= 1 &&
    options.seconds <= MAX_RETENTION_SECONDS ? options.seconds * 1000 : null;
  const savedCache = loadHashedStore(CACHE_FILE, 'cache');
  const savedCount = Object.keys(savedCache).length;
  const cache = evictExpiredCache(savedCache, ttl ?? DEFAULT_CACHE_TTL_MS);
  const allowed = new Set(getFullCacheProviders());
  for (const [key, entry] of Object.entries(cache)) {
    // Legacy full-body entries also lack the metadata-only bodyLength marker.
    if ((entry.fullBody || entry.response?.bodyLength === undefined) &&
        !allowed.has(key.slice(0, key.indexOf(':')))) delete cache[key];
  }
  if (Object.keys(cache).length !== savedCount) saveJSON(CACHE_FILE, cache);
  const savedLog = loadJSON(LOG_FILE, []);
  const cutoff = Date.now() - (ttl ?? DEFAULT_LOG_TTL_MS);
  const log = savedLog.filter(entry => Date.parse(entry.timestamp) > cutoff);
  if (log.length !== savedLog.length) saveJSON(LOG_FILE, log);
  return { cache, log };
}

function showLog() {
  const { log } = pruneRequestState();
  console.log(`[api-gateway] Request log: ${log.length} entries (coarse: provider, status class, timestamp — no endpoint paths stored)`);
  const recent = log.slice(-10);
  console.log(`\n  Recent (last 10):`);
  for (const r of recent) {
    console.log(`    ${r.timestamp} ${r.provider} → ${r.statusClass} (attempt ${r.attempt})`);
  }
}

function clearLog() {
  saveJSON(LOG_FILE, []);
  console.log('[api-gateway] Request log cleared.');
}

function enableFullCache(provider) {
  const list = getFullCacheProviders();
  if (!list.includes(provider)) {
    list.push(provider);
    saveJSON(FULL_CACHE_FILE, list);
    console.log(`[api-gateway] ⚠️  SECURITY WARNING: full-body caching ENABLED for '${provider}'.`);
    console.log(`[api-gateway]    COMPLETE response bodies (which may contain secrets, tokens, personal data, or proprietary content) will be written to ${CACHE_FILE} on disk.`);
    console.log(`[api-gateway]    This is a local data-exposure risk if the host/workspace is shared or later exfiltrated. Disable with --cache --clear, or avoid --cache-full for sensitive providers.`);
  } else {
    console.log(`[api-gateway] Full-body caching already enabled for: ${provider}`);
  }
}

// ─── FALLBACK ──────────────────────────────────────────────────────────────

function setFallback(provider, fallback) {
  const fallbacks = loadJSON(FALLBACKS_FILE, {});
  fallbacks[provider] = fallback;
  saveJSON(FALLBACKS_FILE, fallbacks);
  console.log(`[api-gateway] Fallback set: ${provider} → ${fallback}`);
}

function listFallbacks() {
  const fallbacks = loadJSON(FALLBACKS_FILE, {});
  const entries = Object.entries(fallbacks);
  if (entries.length === 0) {
    console.log('[api-gateway] No fallbacks configured.');
    return;
  }
  console.log('[api-gateway] Fallback providers:');
  for (const [provider, fallback] of entries) {
    console.log(`  ${provider} → ${fallback}`);
  }
}

// ─── STATUS ────────────────────────────────────────────────────────────────

function showStatus() {
  const keys = loadJSON(KEYS_FILE, {});
  const fallbacks = loadJSON(FALLBACKS_FILE, {});
  const { cache, log } = pruneRequestState();
  const fullCacheProviders = getFullCacheProviders();
  
  // Count keys with allowlists
  const keyList = Object.entries(keys);
  const keysWithAllowlist = keyList.filter(([_, v]) => 
    typeof v === 'object' && v.allowDomains && v.allowDomains.length > 0
  ).length;
  
  console.log('[api-gateway] Status:\n');
  console.log(`  API keys configured: ${keyList.length} (${keysWithAllowlist} with allowlist)`);
  console.log(`  Fallback providers: ${Object.keys(fallbacks).length}`);
  console.log(`  Cache entries: ${Object.keys(cache).length} (mode: ${fullCacheProviders.length > 0 ? 'mixed (full for: ' + fullCacheProviders.join(',') + ')' : 'metadata-only'})`);
  console.log(`  Request log entries: ${log.length} (coarse)`);
  
  if (log.length > 0) {
    const recent = log.slice(-5);
    console.log('\n  Recent requests:');
    for (const r of recent) {
      console.log(`    ${r.provider} → ${r.statusClass}`);
    }
  }
}

// ─── CLI ───────────────────────────────────────────────────────────────────

function parseCLI() {
  const args = cliDirIndex === 0 ? cliArgs.slice(2) : cliArgs;
  const result = {
    mode: 'status',
    positional: [],
    flags: {
      dryRun: false,
      clear: false,
      allowDomains: [],
      circuitStatus: false
    }
  };
  
  // Two-pass: first identify the primary mode, then parse modifiers
  // Pass 1: find the first recognized mode-flag (left-to-right)
  for (let i = 0; i < args.length; i++) {
    const arg = args[i];
    if (arg === '--call') { result.mode = 'call'; break; }
    else if (arg === '--keys') { result.mode = 'keys'; break; }
    else if (arg === '--cache') { result.mode = 'cache'; break; }
    else if (arg === '--log') { result.mode = 'log'; break; }
    else if (arg === '--rate') { result.mode = 'rate'; break; }
    else if (arg === '--fallback') { result.mode = 'fallback'; break; }
    else if (arg === '--status') { result.mode = 'status'; break; }
    else if (arg === '--circuit') { result.mode = 'circuit'; break; }
    else if (arg === '--cache-full') { result.mode = 'cache-full'; break; }
    else if (arg === '--retention') { result.mode = 'retention'; break; }
  }
  
  // Pass 2: collect positionals and flags (don't re-set mode)
  for (let i = 0; i < args.length; i++) {
    const arg = args[i];
    if (arg === '--dry-run') result.flags.dryRun = true;
    else if (arg === '--clear') result.flags.clear = true;
    else if (arg === '--allow-domain') {
      i++;
      if (i < args.length) result.flags.allowDomains.push(args[i]);
    }
    else if (arg === '--reset') result.flags.circuitReset = true;
    else if (arg === '--status' && result.mode === 'circuit') result.flags.circuitStatus = true;
    else if (arg === '--dir') throw new Error('Place --dir before the gateway command');
    else if (arg === '--stdin') result.flags.stdin = true;
    else if (arg === '--retention') {
      if (result.mode !== 'retention' || result.flags.retention !== undefined ||
          !/^\d+$/.test(args[i + 1] ?? '')) throw new Error('Use --retention <seconds> as a standalone command');
      result.flags.retention = Number(args[++i]);
    }
    else if (!arg.startsWith('--')) {
      // Detect --keys add/remove as sub-modes (consume the verb, don't push to positional)
      if (result.mode === 'keys' && (arg === 'add' || arg === 'remove')) {
        result.mode = (arg === 'add') ? 'keys-add' : 'keys-remove';
        result.verb = arg;
      } else {
        result.positional.push(arg);
      }
    }
    // Skip mode-flag args (already processed in pass 1)
    else if (['--call','--keys','--cache','--log','--rate','--fallback','--status','--circuit','--cache-full'].includes(arg)) {
      continue;
    }
  }
  
  return result;
}

if (require.main === module) (async () => {
  const parsed = parseCLI();
  const { mode, positional, flags } = parsed;
  
  switch (mode) {
    case 'call': {
      const provider = positional[0];
      const endpoint = positional[1];
      const body = positional[2] ? JSON.parse(positional[2]) : null;
      if (!provider || !endpoint) {
        console.log('Usage: api-gateway.js --call <provider> <endpoint> [body]');
      } else {
        const result = await makeCall(provider, endpoint, body, flags.dryRun);
        if (result.error) {
          console.error(result.error);
          process.exitCode = 1;
        } else if (!flags.dryRun) {
          console.log(JSON.stringify(result.body));
        }
      }
      break;
    }
    case 'keys': {
      if (flags.clear) {
        // No-op, just informational
        console.log('Use --keys add/remove to modify keys.');
      } else {
        listKeys();
      }
      break;
    }
    case 'keys-add': {
      if (positional.length !== 1 || !flags.stdin || process.stdin.isTTY) {
        throw new Error('Pipe the key into --keys add <provider> --stdin --allow-domain <exact-host>');
      } else {
        const key = fs.readFileSync(0, 'utf8').trim();
        if (!key || /[\x00-\x20\x7f]/.test(key)) throw new Error('Invalid API key input');
        addKey(positional[0], key, flags.allowDomains);
      }
      break;
    }
    case 'keys-remove': {
      if (positional.length < 1) {
        console.log('Usage: api-gateway.js --keys remove <provider>');
      } else {
        removeKey(positional[0]);
      }
      break;
    }
    case 'cache': {
      if (flags.clear) clearCache();
      else showCache();
      break;
    }
    case 'log': {
      if (flags.clear) clearLog();
      else showLog();
      break;
    }
    case 'cache-full': {
      if (positional.length < 1) {
        console.log('Usage: api-gateway.js --cache-full <provider>');
      } else {
        enableFullCache(positional[0]);
      }
      break;
    }
    case 'retention': {
      const seconds = flags.retention;
      if (positional.length || !Number.isInteger(seconds) || seconds < 1 || seconds > MAX_RETENTION_SECONDS) {
        throw new Error(`Retention must be between 1 and ${MAX_RETENTION_SECONDS} seconds`);
      }
      saveJSON(RETENTION_FILE, { seconds });
      pruneRequestState();
      console.log(`[api-gateway] Cache and log retention set to ${seconds} seconds.`);
      break;
    }
    case 'rate': {
      if (positional.length < 1) {
        console.log('Usage: api-gateway.js --rate <provider>');
      } else {
        const rateLimits = loadHashedStore(RATE_FILE, 'rate-limit');
        const matching = Object.entries(rateLimits).filter(([k]) => k.startsWith(positional[0] + ':'));
        if (matching.length === 0) {
          console.log(`[api-gateway] No rate limit data for: ${positional[0]}`);
        } else {
          // Keys are provider + endpoint digest; the endpoint itself is not stored.
          for (const [k, data] of matching) {
            console.log(`  ${k}: ${data.remaining} remaining, resets ${data.resetAt}`);
          }
        }
      }
      break;
    }
    case 'fallback': {
      if (positional.length >= 2) {
        setFallback(positional[0], positional[1]);
      } else {
        listFallbacks();
      }
      break;
    }
    case 'circuit': {
      if (flags.circuitReset && positional[0]) {
        resetCircuit(positional[0]);
      } else {
        getCircuitStatus();
      }
      break;
    }
    default:
      showStatus();
      break;
  }
})().catch(error => { console.error(error.message); process.exitCode = 1; });

module.exports = {
  makeCall, maskKey, getCircuitState, recordFailure, recordSuccess, getCircuitStatus,
  addKey, removeKey, listKeys, showCache, clearCache, setFallback, listFallbacks, showStatus
};
