'use strict';
/**
 * Strict shapes for every value that is stored or used to build a request. Pure functions.
 * Error messages that use them are fixed text: they may name an option this CLI defines, never
 * what the user typed.
 */

const HOSTNAME = /^(?=.{1,253}$)[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*$/;
const IPV4 = /^(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)$/;

// IPv4 address or hostname. All-numeric dotted names must be a valid IPv4 address.
function isHost(value) {
  if (typeof value !== 'string') return false;
  if (/^[\d.]+$/.test(value)) return IPV4.test(value);
  return HOSTNAME.test(value);
}

function isPort(value) {
  return /^\d{1,5}$/.test(String(value)) && Number(value) >= 1 && Number(value) <= 65535;
}

// http(s)://host[:port] and nothing else: no user info, path, query or fragment. That keeps a URL
// carrying X-Plex-Token (or anything else) out of the config, request URLs and argv.
function isPlexUrl(value) {
  if (typeof value !== 'string') return false;
  const m = /^https?:\/\/([^/?#@:\s]+|\[[0-9A-Fa-f:.]+\])(?::(\d{1,5}))?$/.exec(value);
  if (!m) return false;
  if (m[2] !== undefined && !isPort(m[2])) return false;
  if (!m[1].startsWith('[') && !isHost(m[1])) return false;
  // It must also be a URL fetch can use (this catches malformed IPv6 literals such as "[.]").
  try {
    const url = new URL(value);
    return url.pathname === '/' && !url.search && !url.hash && !url.username && !url.password;
  } catch (_) {
    return false;
  }
}

// Plex tokens (classic ~20-character tokens and JWT-style ones) use only URL-safe characters.
// Requiring that shape guarantees every accepted token is long enough for redactSecrets() and
// looks the same in a response whether it appears raw, URL-encoded, JSON- or XML-escaped.
const TOKEN_SHAPE_HELP = 'That does not look like a Plex token (8-512 letters, digits, ".", "_", "~" or "-"). '
  + 'Nothing was stored or sent.';
function isTokenShape(token) {
  return typeof token === 'string' && /^[A-Za-z0-9._~-]{8,512}$/.test(token);
}

module.exports = { isHost, isPort, isPlexUrl, isTokenShape, TOKEN_SHAPE_HELP };
