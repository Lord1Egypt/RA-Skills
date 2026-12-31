/**
 * Guarded HTTP transport for GEO scans.
 *
 * DSH's own `ctx.web.fetch` deliberately no longer restricts destinations, so
 * the plugin cannot delegate SSRF protection to it. This transport owns the
 * policy instead:
 *
 *  - HTTP(S) only, no embedded credentials, restricted ports unless the caller
 *    explicitly opts into private destinations (tests / local audits).
 *  - Hostnames are resolved once, every answer is checked against loopback,
 *    private, link-local, CGNAT, multicast, documentation and cloud-metadata
 *    ranges, and the connection is pinned to the validated address so DNS
 *    rebinding cannot slip a private target in after the check.
 *  - Every redirect hop is revalidated.
 *  - Response bodies are capped (both wire and decoded size), requests time
 *    out, and per-host requests are rate limited.
 */

import dns from 'node:dns/promises';
import http from 'node:http';
import https from 'node:https';
import zlib from 'node:zlib';

export const DEFAULT_USER_AGENT = 'DSHGeoBot/0.1 (DeepSeek Harness GEO audit tool)';
export const DEFAULT_PORTS = new Set([80, 443, 8080, 8443]);

const IPV4_BLOCKED = [
  ['0.0.0.0', 8],
  ['10.0.0.0', 8],
  ['100.64.0.0', 10], // carrier-grade NAT; includes Alibaba metadata 100.100.100.200
  ['127.0.0.0', 8],
  ['169.254.0.0', 16], // link-local; includes AWS/GCP/Azure metadata
  ['172.16.0.0', 12],
  ['192.0.0.0', 24],
  ['192.0.2.0', 24],
  ['192.168.0.0', 16],
  ['198.18.0.0', 15],
  ['198.51.100.0', 24],
  ['203.0.113.0', 24],
  ['192.88.99.0', 24],
  ['224.0.0.0', 4],
  ['240.0.0.0', 4],
];

const BLOCKED_HOSTNAMES = new Set([
  'localhost',
  'localhost.localdomain',
  'metadata',
  'metadata.google.internal',
  'instance-data',
  'metadata.azure.internal',
]);

// Cloud metadata endpoints stay blocked even when a caller opts into private
// targets: that opt-in is for local/staging audits, not for credential theft.
const METADATA_HOSTNAMES = new Set([
  'metadata',
  'metadata.google.internal',
  'instance-data',
  'metadata.azure.internal',
]);
const METADATA_ADDRESSES = new Set([
  '169.254.169.254',
  '100.100.100.200',
  'fd00:ec2::254',
]);

// IPv6 destinations that must never be reached: unspecified/loopback,
// discard, documentation, Teredo, NAT64, 6to4, unique-local, link-local,
// site-local, and multicast.
const IPV6_BLOCKED_PREFIXES = [
  ['::', 128],
  ['::1', 128],
  ['100::', 64],
  ['2001:db8::', 32],
  ['2001::', 32],
  ['64:ff9b::', 96],
  ['2002::', 16],
  ['fc00::', 7],
  ['fe80::', 10],
  ['fec0::', 10],
  ['ff00::', 8],
];

export class FetchError extends Error {
  /**
   * @param {string} code Stable, branchable code.
   * @param {string} message Human-readable detail.
   * @param {{url?: string, cause?: Error}} [context]
   */
  constructor(code, message, context = {}) {
    super(message);
    this.name = 'FetchError';
    this.code = code;
    this.url = context.url;
    this.cause = context.cause;
  }
}

function parseIpv6(value) {
  let address = String(value).toLowerCase();
  const zone = address.indexOf('%');
  if (zone !== -1) address = address.slice(0, zone);
  let tail = [];
  const v4 = /(\d+\.\d+\.\d+\.\d+)$/.exec(address);
  if (v4) {
    const int = ipv4ToInt(v4[1]);
    if (int === null) return null;
    tail = [(int >>> 16) & 0xffff, int & 0xffff];
    address = address.slice(0, -v4[1].length).replace(/:$/, '');
  }
  const compressed = address.includes('::');
  const [head = '', rest = ''] = address.split('::');
  const headParts = head ? head.split(':').filter(Boolean) : [];
  const restParts = rest ? rest.split(':').filter(Boolean) : [];
  let parts;
  if (compressed) {
    const fill = 8 - headParts.length - restParts.length - tail.length;
    if (fill < 0) return null;
    parts = [...headParts, ...Array(fill).fill('0'), ...restParts, ...tail.map((part) => part.toString(16))];
  } else {
    parts = [...headParts, ...tail.map((part) => part.toString(16))];
  }
  if (parts.length !== 8) return null;
  const numbers = parts.map((part) => Number.parseInt(part, 16));
  if (numbers.some((number) => !Number.isInteger(number) || number < 0 || number > 0xffff)) return null;
  return numbers;
}

function matchesIpv6Prefix(address, prefix, bits) {
  const candidate = parseIpv6(address);
  const base = parseIpv6(prefix);
  if (!candidate || !base) return false;
  let remaining = bits;
  for (let index = 0; index < 8 && remaining > 0; index += 1) {
    const width = Math.min(16, remaining);
    const mask = width === 16 ? 0xffff : (0xffff << (16 - width)) & 0xffff;
    if ((candidate[index] & mask) !== (base[index] & mask)) return false;
    remaining -= width;
  }
  return true;
}

function ipv4ToInt(address) {
  const parts = address.split('.').map(Number);
  if (parts.length !== 4 || parts.some((part) => !Number.isInteger(part) || part < 0 || part > 255)) return null;
  return ((parts[0] << 24) >>> 0) + (parts[1] << 16) + (parts[2] << 8) + parts[3];
}

function isBlockedIpv4(address) {
  const value = ipv4ToInt(address);
  if (value === null) return true;
  for (const [base, bits] of IPV4_BLOCKED) {
    const baseValue = ipv4ToInt(base);
    const mask = bits === 0 ? 0 : (0xffffffff << (32 - bits)) >>> 0;
    if ((value & mask) >>> 0 === (baseValue & mask) >>> 0) return true;
  }
  return false;
}

function normalizeIpv6(address) {
  const lower = address.toLowerCase().replace(/%.+$/, '');
  const mapped = /^::ffff:(\d+\.\d+\.\d+\.\d+)$/.exec(lower);
  if (mapped) return { kind: 'v4', address: mapped[1] };
  const hexMapped = /^::ffff:([0-9a-f]{1,4}):([0-9a-f]{1,4})$/.exec(lower);
  if (hexMapped) {
    const high = Number.parseInt(hexMapped[1], 16);
    const low = Number.parseInt(hexMapped[2], 16);
    const octets = [high >> 8, high & 0xff, low >> 8, low & 0xff];
    return { kind: 'v4', address: octets.join('.') };
  }
  return { kind: 'v6', address: lower };
}

function isBlockedIpv6(address) {
  const normalized = normalizeIpv6(address);
  if (normalized.kind === 'v4') return isBlockedIpv4(normalized.address);
  return IPV6_BLOCKED_PREFIXES.some(([prefix, bits]) => matchesIpv6Prefix(normalized.address, prefix, bits));
}

/**
 * True for addresses a public audit must never touch.
 * @param {string} address
 */
export function isBlockedAddress(address) {
  if (typeof address !== 'string' || !address) return true;
  if (address.includes(':')) return isBlockedIpv6(address);
  return isBlockedIpv4(address);
}

function isIpLiteral(hostname) {
  return /^\d{1,3}(?:\.\d{1,3}){3}$/.test(hostname) || hostname.includes(':');
}

function assertHttpUrl(rawUrl) {
  let url;
  try {
    url = new URL(rawUrl);
  } catch {
    throw new FetchError('FETCH_INVALID_URL', `Not a valid absolute URL: ${rawUrl}`, { url: rawUrl });
  }
  if (url.protocol !== 'http:' && url.protocol !== 'https:') {
    throw new FetchError('FETCH_INVALID_URL', `Only http(s) URLs are supported: ${url.protocol}//`, { url: url.href });
  }
  if (url.username || url.password) {
    throw new FetchError('FETCH_INVALID_URL', 'URLs with embedded credentials are refused', { url: url.href });
  }
  if (url.hostname.includes('%')) {
    throw new FetchError('FETCH_INVALID_URL', 'Percent-encoded hostnames are refused', { url: url.href });
  }
  return url;
}

/**
 * Resolve and validate the destination of one URL.
 * @param {string} rawUrl
 * @param {{allowPrivate?: boolean, dnsLookup?: Function}} [options]
 * @returns {Promise<{url: URL, address: string, family: number}>}
 */
export async function validateDestination(rawUrl, options = {}) {
  const { allowPrivate = false, dnsLookup = dns.lookup } = options;
  const url = assertHttpUrl(rawUrl);
  const hostname = url.hostname.replace(/^\[|\]$/g, '').toLowerCase();

  if (METADATA_HOSTNAMES.has(hostname)) {
    throw new FetchError('FETCH_BLOCKED_METADATA', `Cloud metadata hostname refused: ${hostname}`, { url: url.href });
  }

  const port = url.port ? Number(url.port) : url.protocol === 'https:' ? 443 : 80;
  if (!allowPrivate && !DEFAULT_PORTS.has(port)) {
    throw new FetchError('FETCH_BLOCKED_PORT', `Port ${port} is not allowed for public scans`, { url: url.href });
  }

  if (!allowPrivate && (BLOCKED_HOSTNAMES.has(hostname) || hostname.endsWith('.localhost') || hostname.endsWith('.local') || hostname.endsWith('.internal'))) {
    throw new FetchError('FETCH_BLOCKED_HOST', `Private hostname refused: ${hostname}`, { url: url.href });
  }

  if (isIpLiteral(hostname)) {
    if (METADATA_ADDRESSES.has(hostname.toLowerCase())) {
      throw new FetchError('FETCH_BLOCKED_METADATA', `Cloud metadata address refused: ${hostname}`, { url: url.href });
    }
    if (!allowPrivate && isBlockedAddress(hostname)) {
      throw new FetchError('FETCH_BLOCKED_ADDRESS', `Private, loopback, or reserved address refused: ${hostname}`, { url: url.href });
    }
    const family = hostname.includes(':') ? 6 : 4;
    return { url, address: hostname, family, addresses: [{ address: hostname, family }] };
  }

  let answers;
  try {
    answers = await dnsLookup(hostname, { all: true, verbatim: true });
  } catch (error) {
    throw new FetchError('FETCH_DNS_ERROR', `Could not resolve ${hostname}: ${error?.code ?? error?.message}`, { url: url.href, cause: error });
  }
  const list = Array.isArray(answers) ? answers : answers ? [answers] : [];
  if (list.length === 0) {
    throw new FetchError('FETCH_DNS_ERROR', `No addresses for ${hostname}`, { url: url.href });
  }
  const metadataAnswer = list.find((answer) => METADATA_ADDRESSES.has(String(answer.address).toLowerCase()));
  if (metadataAnswer) {
    throw new FetchError('FETCH_BLOCKED_METADATA', `${hostname} resolves to a cloud metadata address: ${metadataAnswer.address}`, { url: url.href });
  }
  if (!allowPrivate) {
    const bad = list.find((answer) => isBlockedAddress(answer.address));
    if (bad) {
      throw new FetchError('FETCH_BLOCKED_ADDRESS', `${hostname} resolves to a blocked address: ${bad.address}`, { url: url.href });
    }
  }
  const addresses = list.map((answer) => ({
    address: answer.address,
    family: answer.family ?? (answer.address.includes(':') ? 6 : 4),
  }));
  return { url, address: addresses[0].address, family: addresses[0].family, addresses };
}

function decoderFor(encoding) {
  if (encoding === 'gzip' || encoding === 'x-gzip') return zlib.createGunzip();
  if (encoding === 'br') return zlib.createBrotliDecompress();
  if (encoding === 'deflate') return zlib.createInflate();
  return null;
}

function sniffCharset(buffer, contentType) {
  const header = /charset\s*=\s*"?([^";\s]+)"?/i.exec(contentType ?? '');
  if (header) {
    const value = header[1].toLowerCase();
    return value === 'gb2312' ? 'gbk' : value;
  }
  if (buffer.length >= 3 && buffer[0] === 0xef && buffer[1] === 0xbb && buffer[2] === 0xbf) return 'utf-8';
  if (buffer.length >= 2 && buffer[0] === 0xff && buffer[1] === 0xfe) return 'utf-16le';
  if (buffer.length >= 2 && buffer[0] === 0xfe && buffer[1] === 0xff) return 'utf-16be';
  if (/html|xml/i.test(contentType ?? '')) {
    // No header charset: browsers honour <meta charset> in the first 4 KB.
    const head = buffer.subarray(0, 4096).toString('latin1');
    const meta = /<meta[^>]+charset\s*=\s*["']?\s*([\w.-]+)/i.exec(head)
      ?? /<meta[^>]+content\s*=\s*["'][^"']*charset\s*=\s*([\w.-]+)/i.exec(head);
    if (meta) {
      const value = meta[1].toLowerCase();
      return value === 'gb2312' ? 'gbk' : value;
    }
  }
  return 'utf-8';
}

/**
 * Decode a response body using the header charset, a BOM, or (for HTML) the
 * document's own <meta charset>. Export for tests.
 */
export function decodeBody(buffer, contentType) {
  const charset = sniffCharset(buffer, contentType);
  let bytes = buffer;
  if (charset === 'utf-8' && bytes.length >= 3 && bytes[0] === 0xef && bytes[1] === 0xbb && bytes[2] === 0xbf) {
    bytes = bytes.subarray(3);
  } else if (charset === 'utf-16le' && bytes.length >= 2 && bytes[0] === 0xff && bytes[1] === 0xfe) {
    bytes = bytes.subarray(2);
  } else if (charset === 'utf-16be' && bytes.length >= 2 && bytes[0] === 0xfe && bytes[1] === 0xff) {
    bytes = bytes.subarray(2);
  }
  try {
    return new TextDecoder(charset).decode(bytes);
  } catch {
    return new TextDecoder('utf-8').decode(bytes);
  }
}

function flattenHeaders(rawHeaders) {
  const headers = {};
  for (let i = 0; i + 1 < rawHeaders.length; i += 2) {
    const key = rawHeaders[i].toLowerCase();
    const value = rawHeaders[i + 1];
    headers[key] = headers[key] ? `${headers[key]}, ${value}` : value;
  }
  return headers;
}

function readBody(stream, headers, maxBytes) {
  return new Promise((resolve, reject) => {
    const encodings = (headers['content-encoding'] ?? '')
      .toLowerCase()
      .split(',')
      .map((value) => value.trim())
      .filter((value) => value && value !== 'identity')
      .reverse();

    const layers = [];
    let source = stream;
    for (const encoding of encodings) {
      const decoder = decoderFor(encoding);
      if (!decoder) {
        stream.destroy();
        reject(new Error(`Unsupported content-encoding: ${encoding}`));
        return;
      }
      layers.push(decoder);
      source = source.pipe(decoder);
    }
    const chunks = [];
    let bytes = 0;
    let truncated = false;
    let ended = false;
    let settled = false;

    const done = (error) => {
      if (settled) return;
      settled = true;
      if (error) reject(error);
      else resolve({ buffer: Buffer.concat(chunks), truncated });
    };

    const stop = () => {
      truncated = true;
      for (const layer of layers) {
        try { layer.destroy(); } catch { /* stream already closed */ }
      }
      try { source.destroy(); } catch { /* stream already closed */ }
      try { stream.destroy(); } catch { /* stream already closed */ }
    };

    source.on('data', (chunk) => {
      if (truncated) return;
      const remaining = maxBytes - bytes;
      if (remaining <= 0) {
        stop();
        return;
      }
      if (chunk.length > remaining) {
        chunks.push(chunk.subarray(0, remaining));
        bytes = maxBytes;
        stop();
        return;
      }
      chunks.push(chunk);
      bytes += chunk.length;
    });
    source.on('end', () => {
      ended = true;
      done();
    });
    for (const layer of layers) {
      layer.on('error', (error) => {
        if (truncated) done();
        else done(error);
      });
    }
    source.on('error', (error) => {
      if (truncated) done();
      else done(error);
    });
    source.on('close', () => {
      if (ended || settled) return;
      if (truncated) done();
      else done(new Error('response closed before the body ended'));
    });
    stream.on('error', (error) => {
      if (truncated) done();
      else done(error);
    });
    stream.on('aborted', () => {
      if (truncated) done();
      else done(new Error('response aborted'));
    });
  });
}

/**
 * Try each validated address in resolver order. Every attempt connects to an
 * address that already passed the SSRF check (still pinned), so a broken IPv6
 * record cannot silently turn into "site unreachable".
 */
async function requestWithFallback(target, options) {
  const attempts = target.addresses?.length ? target.addresses : [{ address: target.address, family: target.family }];
  let lastError = null;
  for (const candidate of attempts) {
    try {
      return await requestOnce({ url: target.url, address: candidate.address, family: candidate.family }, options);
    } catch (error) {
      lastError = error;
      const retryable = error.code === 'FETCH_NETWORK_ERROR' || error.code === 'FETCH_TIMEOUT';
      if (!retryable) throw error;
    }
  }
  throw lastError;
}

function requestOnce(target, options) {
  const { url, address, family } = target;
  const isHttps = url.protocol === 'https:';
  const transport = isHttps ? https : http;
  const port = url.port ? Number(url.port) : isHttps ? 443 : 80;

  const requestOptions = {
    // Never let NODE_USE_ENV_PROXY / HTTP(S)_PROXY replace the pinned socket:
    // a proxy would resolve and connect on our behalf, defeating the pin.
    agent: false,
    protocol: url.protocol,
    hostname: url.hostname.replace(/^\[|\]$/g, ''),
    port,
    path: `${url.pathname}${url.search}`,
    method: 'GET',
    headers: {
      'user-agent': options.userAgent,
      accept: 'text/html,application/xhtml+xml,application/xml;q=0.9,text/plain;q=0.8,*/*;q=0.5',
      'accept-language': 'zh-CN,zh;q=0.9,en;q=0.8',
      'accept-encoding': 'gzip, deflate, br',
      connection: 'close',
    },
    lookup: (hostname, lookupOptions, callback) => {
      const options = typeof lookupOptions === 'function' ? {} : lookupOptions ?? {};
      const done = typeof lookupOptions === 'function' ? lookupOptions : callback;
      // Pinning to the validated address is what defeats DNS rebinding.
      if (options.all === true) return done(null, [{ address, family }]);
      return done(null, address, family);
    },
    rejectUnauthorized: options.insecureTls ? false : undefined,
    timeout: options.timeoutMs,
    servername: isHttps && !isIpLiteral(url.hostname) ? url.hostname : undefined,
  };

  return new Promise((resolve, reject) => {
    let settled = false;
    let deadline = null;
    let request = null;

    const settle = (payload) => {
      if (settled) return;
      settled = true;
      if (deadline) clearTimeout(deadline);
      resolve(payload);
    };
    const fail = (error) => {
      if (settled) return;
      settled = true;
      if (deadline) clearTimeout(deadline);
      reject(error);
    };

    try {
      request = transport.request(requestOptions, (response) => {
        const status = response.statusCode ?? 0;
        const headers = flattenHeaders(response.rawHeaders);

        if (status >= 300 && status < 400 && headers.location) {
          response.resume();
          settle({ status, headers, location: headers.location, buffer: Buffer.alloc(0), truncated: false, finalUrl: url.href });
          return;
        }

        readBody(response, headers, options.maxBytes).then(({ buffer, truncated }) => {
          settle({ status, headers, buffer, truncated, finalUrl: url.href });
        }).catch((error) => fail(new FetchError('FETCH_BODY_ERROR', `Could not decode body: ${error.message}`, { url: url.href, cause: error })));
      });
    } catch (error) {
      fail(new FetchError('FETCH_INVALID_REQUEST', `Could not build request: ${error.message}`, { url: url.href, cause: error }));
      return;
    }

    // A socket timeout only catches inactivity; the deadline bounds the whole
    // request so a server trickling one byte at a time cannot hold us forever.
    deadline = setTimeout(() => {
      request?.destroy(new FetchError('FETCH_TIMEOUT', `Exceeded ${options.timeoutMs}ms total`, { url: url.href }));
    }, options.timeoutMs);
    deadline.unref?.();

    request.on('timeout', () => {
      request.destroy(new FetchError('FETCH_TIMEOUT', `Timed out after ${options.timeoutMs}ms`, { url: url.href }));
    });
    request.on('error', (error) => {
      if (error instanceof FetchError) return fail(error);
      fail(new FetchError('FETCH_NETWORK_ERROR', `${error.code ?? 'network error'}: ${error.message}`, { url: url.href, cause: error }));
    });

    if (options.signal) {
      if (options.signal.aborted) {
        request.destroy();
        fail(new FetchError('FETCH_ABORTED', 'Fetch aborted', { url: url.href }));
        return;
      }
      options.signal.addEventListener('abort', () => {
        request.destroy();
        fail(new FetchError('FETCH_ABORTED', 'Fetch aborted', { url: url.href }));
      }, { once: true });
    }

    request.end();
  });
}

/**
 * Create a transport. The returned `fetch` never throws for non-2xx responses;
 * HTTP status is part of the result. Transport failures throw FetchError.
 *
 * @param {object} [options]
 * @param {boolean} [options.allowPrivate=false] Allow loopback/private targets (tests and explicit local audits only).
 * @param {boolean} [options.insecureTls=false] Skip TLS verification (tests only).
 * @param {string} [options.userAgent]
 * @param {number} [options.timeoutMs=10000]
 * @param {number} [options.maxBytes=1500000]
 * @param {number} [options.rateLimitMs=250]
 * @param {number} [options.maxRedirects=5]
 * @param {Function} [options.dnsLookup] Injectable resolver, used by tests.
 */
export function createTransport(options = {}) {
  const settings = {
    allowPrivate: options.allowPrivate ?? false,
    insecureTls: options.insecureTls ?? false,
    userAgent: options.userAgent ?? DEFAULT_USER_AGENT,
    timeoutMs: options.timeoutMs ?? 10_000,
    maxBytes: options.maxBytes ?? 1_500_000,
    rateLimitMs: options.rateLimitMs ?? 250,
    maxRedirects: options.maxRedirects ?? 5,
    dnsLookup: options.dnsLookup ?? dns.lookup,
  };

  const nextSlot = new Map();

  async function waitForSlot(hostname) {
    const now = Date.now();
    const slot = nextSlot.get(hostname) ?? 0;
    if (slot > now) await new Promise((resolve) => setTimeout(resolve, slot - now));
    nextSlot.set(hostname, Date.now() + settings.rateLimitMs);
  }

  async function fetch(url, overrides = {}) {
    const maxBytes = overrides.maxBytes ?? settings.maxBytes;
    const timeoutMs = overrides.timeoutMs ?? settings.timeoutMs;
    const signal = overrides.signal;
    const followRedirects = overrides.followRedirects ?? true;
    let current = String(url);
    const redirects = [];

    for (let hop = 0; hop <= settings.maxRedirects; hop += 1) {
      const target = await validateDestination(current, {
        allowPrivate: settings.allowPrivate,
        dnsLookup: settings.dnsLookup,
      });
      await waitForSlot(target.url.hostname);
      const response = await requestWithFallback(target, {
        // A caller may probe as a specific crawler; that must not change the
        // rate limiter or the destination checks.
        userAgent: overrides.userAgent ?? settings.userAgent,
        timeoutMs,
        maxBytes,
        insecureTls: settings.insecureTls,
        signal,
      });

      if (response.location) {
        let nextUrl;
        try {
          nextUrl = new URL(response.location, current).href;
        } catch {
          throw new FetchError('FETCH_INVALID_REDIRECT', `Invalid Location header: ${String(response.location).slice(0, 200)}`, { url: current });
        }
        redirects.push({ from: current, to: nextUrl, status: response.status });
        if (!followRedirects) {
          return {
            url: current,
            status: response.status,
            headers: response.headers,
            contentType: response.headers['content-type'] ?? '',
            body: '',
            bytes: 0,
            truncated: false,
            redirects,
            location: nextUrl,
          };
        }
        if (hop === settings.maxRedirects) {
          throw new FetchError('FETCH_TOO_MANY_REDIRECTS', `More than ${settings.maxRedirects} redirects`, { url: url });
        }
        current = nextUrl;
        continue;
      }

      const contentType = response.headers['content-type'] ?? '';
      return {
        url: response.finalUrl,
        status: response.status,
        headers: response.headers,
        contentType,
        body: decodeBody(response.buffer, contentType),
        bytes: response.buffer.length,
        truncated: response.truncated || response.buffer.length >= maxBytes,
        redirects,
      };
    }

    throw new FetchError('FETCH_TOO_MANY_REDIRECTS', 'Redirect loop', { url: url });
  }

  return { fetch, settings };
}