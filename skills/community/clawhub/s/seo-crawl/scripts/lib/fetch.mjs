import http from "node:http";
import https from "node:https";
import net from "node:net";
import { lookup as dnsLookup } from "node:dns/promises";
import { Readable } from "node:stream";

const ACCEPT = "text/html,application/xhtml+xml,application/xml;q=0.9,text/plain;q=0.8,*/*;q=0.1";

// Hard ceiling on redirect hops, whatever the caller asks for.
export const MAX_REDIRECTS_CAP = 10;

// IPv4 ranges that must never be fetched unless the caller opts in with allowPrivateHosts.
// [base address, prefix length]
const BLOCKED_V4 = [
  ["0.0.0.0", 8], // "this network"
  ["10.0.0.0", 8], // private
  ["100.64.0.0", 10], // carrier-grade NAT
  ["127.0.0.0", 8], // loopback
  ["169.254.0.0", 16], // link-local, includes the 169.254.169.254 cloud metadata address
  ["172.16.0.0", 12], // private
  ["192.0.0.0", 24], // IETF protocol assignments
  ["192.0.2.0", 24], // documentation
  ["192.168.0.0", 16], // private
  ["198.18.0.0", 15], // benchmarking
  ["198.51.100.0", 24], // documentation
  ["203.0.113.0", 24], // documentation
  ["224.0.0.0", 4], // multicast
  ["240.0.0.0", 4], // reserved, includes broadcast
];

function v4ToInt(address) {
  return address.split(".").reduce((acc, part) => acc * 256 + Number(part), 0);
}

function isBlockedV4(address) {
  const value = v4ToInt(address);
  return BLOCKED_V4.some(([base, prefix]) => {
    const size = 2 ** (32 - prefix);
    const start = v4ToInt(base);
    return value >= start && value < start + size;
  });
}

// Expands an IPv6 literal to 16 bytes, or returns null when it cannot be parsed.
function v6ToBytes(address) {
  let text = address.split("%")[0].toLowerCase();
  let tail = [];
  const lastColon = text.lastIndexOf(":");
  if (text.slice(lastColon + 1).includes(".")) {
    const v4 = text.slice(lastColon + 1);
    if (!net.isIPv4(v4)) return null;
    tail = v4.split(".").map(Number);
    text = `${text.slice(0, lastColon + 1)}0:0`;
  }
  const halves = text.split("::");
  if (halves.length > 2) return null;
  const head = halves[0] ? halves[0].split(":") : [];
  const rest = halves.length === 2 && halves[1] ? halves[1].split(":") : [];
  const missing = 8 - head.length - rest.length;
  if ((halves.length === 1 && missing !== 0) || missing < 0) return null;
  const groups = [...head, ...Array(halves.length === 2 ? missing : 0).fill("0"), ...rest];
  if (groups.length !== 8) return null;
  const bytes = [];
  for (const group of groups) {
    const value = Number.parseInt(group || "0", 16);
    if (!Number.isInteger(value) || value < 0 || value > 0xffff) return null;
    bytes.push(value >> 8, value & 0xff);
  }
  if (tail.length === 4) bytes.splice(12, 4, ...tail);
  return bytes;
}

// True when the address is private, loopback, link-local, metadata, multicast or otherwise
// not a public unicast address. Unparseable input counts as blocked.
export function isBlockedAddress(address) {
  const text = String(address).replace(/^\[|\]$/g, "");
  if (net.isIPv4(text)) return isBlockedV4(text);
  if (!net.isIPv6(text)) return true;
  const b = v6ToBytes(text);
  if (!b) return true;
  const embeddedV4 = (offset) => b.slice(offset, offset + 4).join(".");
  if (b.every((byte) => byte === 0)) return true; // ::
  if (b.slice(0, 15).every((byte) => byte === 0) && b[15] === 1) return true; // ::1
  if (b.slice(0, 10).every((byte) => byte === 0) && b[10] === 0xff && b[11] === 0xff) {
    return isBlockedV4(embeddedV4(12)); // ::ffff:a.b.c.d
  }
  if (b.slice(0, 12).every((byte) => byte === 0)) return isBlockedV4(embeddedV4(12)); // ::a.b.c.d
  if (b[0] === 0x00 && b[1] === 0x64 && b[2] === 0xff && b[3] === 0x9b && b.slice(4, 12).every((x) => x === 0)) {
    return isBlockedV4(embeddedV4(12)); // 64:ff9b::/96 NAT64
  }
  if (b[0] === 0x20 && b[1] === 0x02) return isBlockedV4(embeddedV4(2)); // 6to4
  if (b[0] === 0xfe && (b[1] & 0xc0) === 0x80) return true; // fe80::/10 link-local
  if ((b[0] & 0xfe) === 0xfc) return true; // fc00::/7 unique local, includes fd00:ec2::254
  if (b[0] === 0xff) return true; // multicast
  if (b[0] === 0x20 && b[1] === 0x01 && b[2] === 0x0d && b[3] === 0xb8) return true; // documentation
  if (b[0] === 0x01 && b[1] === 0x00 && b.slice(2, 8).every((x) => x === 0)) return true; // 100::/64 discard
  return false;
}

/**
 * Decides whether one request target is allowed: http or https only, no embedded
 * credentials, and (unless allowPrivateHosts) every address the host resolves to is public.
 * Returns null when allowed, or { code, message } when not.
 */
export async function checkTarget(url, { allowPrivateHosts = false, lookupImpl = dnsLookup } = {}) {
  let parsed;
  try {
    parsed = new URL(url);
  } catch {
    return { code: "redirect", message: `invalid URL: ${url}` };
  }
  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
    return { code: "protocol", message: `refusing ${parsed.protocol} URL` };
  }
  if (parsed.username || parsed.password) {
    return { code: "blocked", message: "refusing a URL with embedded credentials" };
  }
  if (allowPrivateHosts) return null;

  const host = parsed.hostname.replace(/^\[|\]$/g, "");
  let addresses;
  if (net.isIP(host)) {
    addresses = [host];
  } else {
    try {
      const found = await lookupImpl(host, { all: true, verbatim: true });
      addresses = (Array.isArray(found) ? found : [found]).map((entry) => entry.address);
    } catch (error) {
      return { code: "network", message: `could not resolve ${host}: ${String(error?.message ?? error)}` };
    }
    if (addresses.length === 0) {
      return { code: "network", message: `could not resolve ${host}` };
    }
  }
  const bad = addresses.find((address) => isBlockedAddress(address));
  if (bad) {
    return {
      code: "blocked",
      message: `refusing ${host}: resolves to a private, loopback, link-local or metadata address (${bad}); pass allowPrivateHosts / --allow-private-hosts only for a site you own`,
    };
  }
  return null;
}

/**
 * The default fetch used by the crawler. It validates the addresses a host resolves to inside the
 * socket's own lookup, and connects to exactly those addresses, so a DNS answer that changes
 * between the pre-check and the connection (DNS rebinding) cannot reach a private address.
 * It never follows redirects (the caller does, hop by hop), and sends no cookies or credentials.
 */
export function createPinnedFetch({ allowPrivateHosts = false, lookupImpl = dnsLookup } = {}) {
  const pinnedLookup = (hostname, lookupOptions, callback) => {
    const done = typeof lookupOptions === "function" ? lookupOptions : callback;
    const wantsAll = typeof lookupOptions === "object" && lookupOptions?.all === true;
    Promise.resolve(lookupImpl(hostname, { all: true, verbatim: true })).then(
      (found) => {
        const list = (Array.isArray(found) ? found : [found]).map((entry) => ({
          address: entry.address,
          family: entry.family ?? (net.isIPv6(entry.address) ? 6 : 4),
        }));
        const bad = allowPrivateHosts ? undefined : list.find((entry) => isBlockedAddress(entry.address));
        if (list.length === 0 || bad) {
          const error = new Error(
            list.length === 0
              ? `could not resolve ${hostname}`
              : `refusing ${hostname}: resolved to a private, loopback, link-local or metadata address (${bad.address})`,
          );
          error.code = list.length === 0 ? "ENOTFOUND" : "EBLOCKED";
          done(error);
          return;
        }
        if (wantsAll) done(null, list);
        else done(null, list[0].address, list[0].family);
      },
      (error) => done(error),
    );
  };

  return (url, init = {}) =>
    new Promise((resolve, reject) => {
      const target = new URL(url);
      const transport = target.protocol === "https:" ? https : http;
      const signal = init.signal;
      const request = transport.request(
        target,
        { method: init.method ?? "GET", headers: init.headers ?? {}, lookup: pinnedLookup, signal },
        (response) => {
          const headers = new Headers();
          for (let index = 0; index < response.rawHeaders.length; index += 2) {
            try {
              headers.append(response.rawHeaders[index], response.rawHeaders[index + 1]);
            } catch {
              // skip header values the Headers class rejects
            }
          }
          const status = response.statusCode ?? 0;
          const bodyless = [101, 204, 205, 304].includes(status) || init.method === "HEAD";
          if (bodyless) response.resume();
          resolve(
            new Response(bodyless ? null : Readable.toWeb(response), {
              status,
              statusText: response.statusMessage,
              headers,
            }),
          );
        },
      );
      request.on("error", (error) => reject(signal?.aborted ? signal.reason ?? error : error));
      request.end();
    });
}

function emptyResult(url) {
  return {
    url,
    finalUrl: url,
    status: null,
    ok: false,
    contentType: null,
    charset: null,
    headers: {},
    body: null,
    bytes: 0,
    truncated: false,
    redirects: [],
    error: null,
  };
}

function parseCharset(contentType) {
  if (!contentType) return null;
  const match = /charset\s*=\s*"?([^";\s]+)"?/i.exec(contentType);
  return match ? match[1].toLowerCase() : null;
}

async function readBody(response, maxBytes) {
  if (!response.body) return { text: null, bytes: 0, truncated: false };
  const reader = response.body.getReader();
  const chunks = [];
  let total = 0;
  let truncated = false;

  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    if (total + value.byteLength > maxBytes) {
      const room = maxBytes - total;
      if (room > 0) chunks.push(value.subarray(0, room));
      total += room;
      truncated = true;
      await reader.cancel().catch(() => {});
      break;
    }
    chunks.push(value);
    total += value.byteLength;
    if (total === maxBytes) {
      const next = await reader.read();
      if (next.done) break;
      truncated = true;
      await reader.cancel().catch(() => {});
      break;
    }
  }

  const buffer = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    buffer.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return { buffer, bytes: total, truncated };
}

function decode(buffer, contentType) {
  const charset = parseCharset(contentType);
  try {
    return new TextDecoder(charset || "utf-8").decode(buffer);
  } catch {
    return new TextDecoder("utf-8").decode(buffer);
  }
}

export async function fetchResource(url, options = {}) {
  const {
    userAgent,
    timeoutMs = 10_000,
    maxBytes = 2_000_000,
    maxRedirects: requestedRedirects = 5,
    fetchImpl: suppliedFetch,
    allowPrivateHosts = false,
    lookupImpl = dnsLookup,
  } = options;
  const fetchImpl = suppliedFetch ?? createPinnedFetch({ allowPrivateHosts, lookupImpl });
  const maxRedirects = Math.min(Math.max(0, requestedRedirects), MAX_REDIRECTS_CAP);

  const result = emptyResult(url);
  let current = url;

  for (let hop = 0; hop <= maxRedirects; hop += 1) {
    // Re-validate every hop (the first URL and each redirect target) before connecting.
    const blocked = await checkTarget(current, { allowPrivateHosts, lookupImpl });
    if (blocked) {
      result.finalUrl = current;
      result.error = blocked;
      return result;
    }
    let response;
    try {
      response = await fetchImpl(current, {
        method: "GET",
        redirect: "manual",
        headers: { "user-agent": userAgent, accept: ACCEPT },
        signal: AbortSignal.timeout(timeoutMs),
      });
    } catch (error) {
      const aborted = error?.name === "TimeoutError" || error?.name === "AbortError";
      result.error = {
        code: aborted ? "timeout" : "network",
        message: aborted ? `request exceeded ${timeoutMs} ms` : String(error?.message ?? error),
      };
      result.finalUrl = current;
      return result;
    }

    const status = response.status;
    const location = response.headers.get("location");
    if (status >= 300 && status < 400 && location) {
      if (hop === maxRedirects) {
        result.status = status;
        result.finalUrl = current;
        result.headers = Object.fromEntries(response.headers);
        result.contentType = response.headers.get("content-type");
        result.error = { code: "redirects", message: `more than ${maxRedirects} redirects` };
        await response.body?.cancel().catch(() => {});
        return result;
      }
      let next;
      try {
        next = new URL(location, current);
      } catch {
        result.status = status;
        result.finalUrl = current;
        result.error = { code: "redirect", message: `invalid location: ${location}` };
        await response.body?.cancel().catch(() => {});
        return result;
      }
      if (next.protocol !== "http:" && next.protocol !== "https:") {
        result.status = status;
        result.finalUrl = current;
        result.error = { code: "protocol", message: `refusing to follow ${next.protocol} redirect` };
        await response.body?.cancel().catch(() => {});
        return result;
      }
      result.redirects.push({ from: current, to: next.href, status });
      current = next.href;
      await response.body?.cancel().catch(() => {});
      continue;
    }

    result.finalUrl = current;
    result.status = status;
    result.ok = status >= 200 && status < 300;
    result.contentType = response.headers.get("content-type");
    result.charset = parseCharset(result.contentType);
    result.headers = Object.fromEntries(response.headers);

    try {
      const { buffer, bytes, truncated } = await readBody(response, maxBytes);
      result.bytes = bytes;
      result.truncated = truncated;
      result.body = buffer ? decode(buffer, result.contentType) : null;
    } catch (error) {
      result.error = { code: "network", message: String(error?.message ?? error) };
    }
    return result;
  }

  return result;
}
