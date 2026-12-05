'use strict';
/**
 * HTTP client for plex.tv and the configured Plex Media Server. The token is sent only in the
 * X-Plex-Token header, never in a URL, and only to plex.tv or the configured server's origin.
 * Uses the built-in fetch (Node.js 18+). Nothing is sent on require.
 */
const { loadConfig, runtimeToken } = require('./config');
const { redactSecrets } = require('./output');

const HTTP_TIMEOUT_MS = 15000;
let plexTvResourcesUrl = 'https://plex.tv/api/resources';

// One HTTP request with the token in a header. Never throws: network errors come back as
// { stdout: '', status: 0 } so callers keep their existing "could not parse" handling.
// Redirects are refused: fetch would forward the X-Plex-Token header to the new location, even
// on another origin, and none of the Plex endpoints used here redirect.
const REDIRECT_REFUSED = 'The server answered with a redirect. Redirects are not followed, so the '
  + 'Plex token is not sent to another address. Check the configured URL.';

async function httpRequest(url, token, { method = 'GET', accept } = {}) {
  const headers = { 'X-Plex-Token': token };
  if (accept) headers.Accept = accept;
  try {
    const res = await fetch(url, { method, headers, redirect: 'error', signal: AbortSignal.timeout(HTTP_TIMEOUT_MS) });
    return { stdout: redactSecrets((await res.text()).trim(), token), stderr: '', status: res.status };
  } catch (e) {
    const redirected = /redirect/i.test(String(e.cause?.message || ''));
    return { stdout: '', stderr: redirected ? REDIRECT_REFUSED : redactSecrets(String(e.message), token), status: 0 };
  }
}

/**
 * The request URL for an endpoint on the configured server, or null. The endpoint must be an
 * absolute path, and the result must keep the server's origin with no user info, so nothing
 * (including values taken from server responses) can send the token anywhere else.
 */
function buildPlexUrl(base, endpoint) {
  if (typeof endpoint !== 'string' || !endpoint.startsWith('/') || endpoint.startsWith('//')
    || /[\s\\]/.test(endpoint)) return null;
  try {
    const origin = new URL(base);
    const url = new URL(base + endpoint);
    if (url.origin !== origin.origin || url.username || url.password) return null;
    return url.href;
  } catch (_) {
    return null;
  }
}

const ENDPOINT_REFUSED = 'Request refused: it would not go to the configured Plex server.';

// A request to the configured Plex Media Server (JSON unless rawXml is set).
async function plexApi(endpoint, method = 'GET', rawXml = false) {
  const config = loadConfig();
  const url = buildPlexUrl(config.plex_url, endpoint);
  if (!url) return { stdout: '', stderr: ENDPOINT_REFUSED, status: 0 };
  return httpRequest(url, runtimeToken(config), {
    method,
    accept: rawXml ? undefined : 'application/json'
  });
}

// List the account's devices from plex.tv. Returns the XML text or throws with a token-free message.
async function fetchResources(token) {
  // plex.tv lists a server's HTTPS (plex.direct) and relay connections only when asked to.
  const url = new URL(plexTvResourcesUrl);
  url.searchParams.set('includeHttps', '1');
  url.searchParams.set('includeRelay', '1');
  const result = await httpRequest(url.toString(), token);
  if (result.status === 401) throw new Error('plex.tv rejected the token (HTTP 401).');
  if (result.status < 200 || result.status >= 300) {
    throw new Error(result.status ? `plex.tv returned HTTP ${result.status}.` : `Could not reach plex.tv: ${result.stderr}`);
  }
  return result.stdout;
}

// Tests point discovery at a local mock server. Deliberately not configurable through the
// environment or argv, so nothing outside this process can redirect the token elsewhere.
function setPlexTvResourcesUrl(url) {
  plexTvResourcesUrl = url;
}

module.exports = { httpRequest, buildPlexUrl, plexApi, fetchResources, setPlexTvResourcesUrl };
