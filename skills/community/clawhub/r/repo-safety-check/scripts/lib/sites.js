'use strict';
// Live web addresses connected to a repository: its GitHub Pages site and hosted helpers the code calls.
// Only HEAD and GET requests are made, with a 5 second limit. Redirects are never followed (the redirect status
// is reported instead), and an address whose host is, or resolves to, a loopback, private, link-local, shared
// (CGNAT), multicast or cloud-metadata address is never contacted.
//
// The host name is resolved exactly once. Every address it resolves to must be public; the request then connects
// to that checked address (a lookup that always answers with it), keeping the name only for the Host header and
// the TLS server name. A second DNS answer (DNS rebinding) is therefore never used.

const dns = require('node:dns');
const net = require('node:net');
const http = require('node:http');
const https = require('node:https');
const { safeText, plural, capList } = require('./util');

const TIMEOUT_MS = 5000;
const HOSTED_SUFFIX = /\.(onrender\.com|herokuapp\.com|vercel\.app|netlify\.app|workers\.dev|ngrok\.io|ngrok\.app|ngrok\.dev|ngrok-free\.app|ngrok-free\.dev|railway\.app|fly\.dev)$/i;
const INTERNAL_WORDS = '(staging|deploy|deployment|internal|drafts?|qa|sessions?|admin|tests?)';
const INTERNAL_PATH_RE = new RegExp(`(^|[/._-])${INTERNAL_WORDS}([/._-]|$)`, 'i');
const INTERNAL_TITLE_RE = new RegExp(`\\b${INTERNAL_WORDS}\\b`, 'i');

/** Status used when an address was refused before any request was made. */
const REFUSED = -1;

function ipv4Number(ip) {
  const parts = ip.split('.').map(Number);
  if (parts.length !== 4 || parts.some((n) => !Number.isInteger(n) || n < 0 || n > 255)) return null;
  return ((parts[0] << 24) >>> 0) + (parts[1] << 16) + (parts[2] << 8) + parts[3];
}

const BLOCKED_V4 = [
  ['0.0.0.0', 8], ['10.0.0.0', 8], ['100.64.0.0', 10], ['127.0.0.0', 8], ['169.254.0.0', 16], ['172.16.0.0', 12],
  ['192.0.0.0', 24], ['192.0.2.0', 24], ['192.168.0.0', 16], ['198.18.0.0', 15], ['198.51.100.0', 24],
  ['203.0.113.0', 24], ['224.0.0.0', 4], ['240.0.0.0', 4],
].map(([base, bits]) => [ipv4Number(base), bits]);

function blockedV4(ip) {
  const n = ipv4Number(ip);
  if (n === null) return true;
  return BLOCKED_V4.some(([base, bits]) => (n >>> (32 - bits)) === (base >>> (32 - bits)));
}

/** Expand an IPv6 address to 8 numbers, or null. */
function ipv6Words(ip) {
  let s = ip.toLowerCase().replace(/%.*$/, '');
  const v4 = /(\d+\.\d+\.\d+\.\d+)$/.exec(s);
  if (v4) {
    const n = ipv4Number(v4[1]);
    if (n === null) return null;
    s = s.slice(0, -v4[1].length) + `${(n >>> 16).toString(16)}:${(n & 0xffff).toString(16)}`;
  }
  const halves = s.split('::');
  if (halves.length > 2) return null;
  const head = halves[0] ? halves[0].split(':') : [];
  const tail = halves.length === 2 && halves[1] ? halves[1].split(':') : [];
  const fill = halves.length === 2 ? 8 - head.length - tail.length : 0;
  if (fill < 0) return null;
  const words = [...head, ...Array(fill).fill('0'), ...tail].map((w) => (/^[0-9a-f]{1,4}$/.test(w) ? parseInt(w, 16) : NaN));
  return words.length === 8 && words.every((w) => !Number.isNaN(w)) ? words : null;
}

function blockedV6(ip) {
  const w = ipv6Words(ip);
  if (!w) return true;
  if (w.every((x) => x === 0)) return true; // ::
  if (w.slice(0, 7).every((x) => x === 0) && w[7] === 1) return true; // ::1
  if ((w[0] & 0xfe00) === 0xfc00) return true; // fc00::/7 unique local
  if ((w[0] & 0xffc0) === 0xfe80) return true; // fe80::/10 link-local
  if ((w[0] & 0xffc0) === 0xfec0) return true; // fec0::/10 old site-local
  if ((w[0] & 0xff00) === 0xff00) return true; // multicast
  if (w[0] === 0x2001 && w[1] === 0x0db8) return true; // documentation
  const embedded = `${w[6] >> 8}.${w[6] & 255}.${w[7] >> 8}.${w[7] & 255}`;
  if (w.slice(0, 5).every((x) => x === 0) && (w[5] === 0xffff || w[5] === 0)) return blockedV4(embedded); // ::ffff:a.b.c.d, ::a.b.c.d
  if (w[0] === 0x64 && w[1] === 0xff9b) return blockedV4(embedded); // NAT64
  if (w[0] === 0x2002) return blockedV4(`${w[1] >> 8}.${w[1] & 255}.${w[2] >> 8}.${w[2] & 255}`); // 6to4
  return false;
}

/** True when an IP address is loopback, private, link-local, CGNAT, metadata, multicast or otherwise not public. */
function isBlockedAddress(ip) {
  const kind = net.isIP(String(ip || ''));
  if (kind === 4) return blockedV4(ip);
  if (kind === 6) return blockedV6(ip);
  return true;
}

const defaultLookup = (host) => dns.promises.lookup(host, { all: true, verbatim: true });

/**
 * Resolve an address once and decide whether it may be contacted. Returns { verdict: 'ok', address, family },
 * { verdict: 'refused' } or { verdict: 'unresolved' }. Only http(s) on the default ports, a real host name (no
 * user name or password in the address), and every address the name resolves to must be public.
 */
async function resolveTarget(url, { lookupImpl = defaultLookup } = {}) {
  let u;
  try { u = new URL(url); } catch { return { verdict: 'refused' }; }
  if (u.protocol !== 'https:' && u.protocol !== 'http:') return { verdict: 'refused' };
  if (u.username || u.password || u.port) return { verdict: 'refused' };
  const host = u.hostname.replace(/^\[|\]$/g, '').replace(/\.$/, '').toLowerCase();
  if (!host || host === 'localhost' || host.endsWith('.localhost') || host.endsWith('.local') || host.endsWith('.internal')) return { verdict: 'refused' };
  if (net.isIP(host)) return isBlockedAddress(host) ? { verdict: 'refused' } : { verdict: 'ok', address: host, family: net.isIP(host) };
  let addrs;
  try { addrs = await lookupImpl(host); } catch { return { verdict: 'unresolved' }; }
  if (!Array.isArray(addrs) || !addrs.length) return { verdict: 'unresolved' };
  if (!addrs.every((a) => a && !isBlockedAddress(a.address))) return { verdict: 'refused' };
  const first = addrs[0];
  return { verdict: 'ok', address: first.address, family: net.isIP(first.address) };
}

/** True only when the address may be contacted (see resolveTarget). */
async function isPublicUrl(url, opts) {
  return (await resolveTarget(url, opts)).verdict === 'ok';
}

/** A DNS lookup that answers every question with the one address that was already checked. */
function pinnedLookup(address, family) {
  return (hostname, options, callback) => {
    if (typeof options === 'function') { callback = options; options = {}; }
    if (options && options.all) callback(null, [{ address, family }]);
    else callback(null, address, family);
  };
}

/** Request options that connect to `address` while keeping the host name for Host and TLS (SNI + certificate). */
function requestOptions(url, method, { address, family }) {
  const u = new URL(url);
  const host = u.hostname.replace(/^\[|\]$/g, '');
  return {
    protocol: u.protocol,
    hostname: host,
    port: u.protocol === 'https:' ? 443 : 80,
    path: `${u.pathname}${u.search}`,
    method,
    headers: { host: u.host, 'user-agent': 'repo-safety-check', accept: '*/*' },
    lookup: pinnedLookup(address, family),
    servername: net.isIP(host) ? undefined : host,
    agent: false, // no shared connection pool: each request opens its own connection to the checked address
  };
}

/** Send one HEAD or GET to the checked address and return the status code. Redirects are not followed. */
function defaultSend({ url, method, address, family }) {
  return new Promise((resolve, reject) => {
    const opts = requestOptions(url, method, { address, family });
    const lib = opts.protocol === 'https:' ? https : http;
    const req = lib.request(opts, (res) => {
      const status = res.statusCode;
      res.destroy();
      resolve(status);
    });
    req.setTimeout(TIMEOUT_MS, () => req.destroy(new Error('timeout')));
    req.on('error', reject);
    req.end();
  });
}

/** One request to an already checked target. */
async function httpStatus(url, target, { method = 'GET', sendImpl = defaultSend } = {}) {
  if (!target || target.verdict !== 'ok') return target && target.verdict === 'unresolved' ? 0 : REFUSED;
  if (method !== 'HEAD' && method !== 'GET') return REFUSED;
  try {
    const status = await sendImpl({ url, method, address: target.address, family: target.family });
    return Number.isInteger(status) ? status : 0;
  } catch {
    return 0;
  }
}

/** Resolve once; HEAD first, and since some hosts refuse HEAD, fall back to one GET to the same address. */
async function probe(url, { sendImpl, lookupImpl } = {}) {
  const target = await resolveTarget(url, { lookupImpl });
  if (target.verdict === 'refused') return REFUSED;
  if (target.verdict === 'unresolved') return 0; // the name does not resolve: reported as "no answer", nothing is sent
  let status = await httpStatus(url, target, { method: 'HEAD', sendImpl });
  if (status === 0 || status === 405 || status === 501 || status === 400 || status === 403) {
    const again = await httpStatus(url, target, { method: 'GET', sendImpl });
    if (again !== 0) status = again;
  }
  return status;
}

function statusWords(status) {
  if (status === REFUSED) return 'not contacted: the address is not a public internet address';
  if (status === 0) return 'no answer within 5 seconds';
  if (status >= 200 && status < 300) return `live (HTTP ${status})`;
  if (status >= 300 && status < 400) return `answers with a redirect (HTTP ${status})`;
  if (status === 404) return 'answers "not found" (HTTP 404): probably gone, or an API with no front page';
  if (status === 401 || status === 403) return `answers, access restricted (HTTP ${status})`;
  return `answers (HTTP ${status})`;
}

function titleOf(buf) {
  if (!buf) return '';
  const m = /<title[^>]*>([^<]{0,300})/i.exec(buf.subarray(0, 65536).toString('utf8'));
  return m ? m[1] : '';
}

/**
 * pages: from github.pagesInfo. files: Map path -> oid of the branch the site is built from.
 * readBlob(oid) returns a Buffer. network=false (--no-site-probes) lists without contacting anything.
 */
async function pagesFindings({ repo, pages, files, readBlob, network, sendImpl, lookupImpl }) {
  if (!pages.enabled) return [];
  const base = /^https?:\/\/[^\s]+$/.test(pages.url) ? pages.url.replace(/\/?$/, '/') : '';
  const prefix = pages.buildType === 'legacy' && pages.path && pages.path !== '/' ? pages.path.replace(/^\/|\/$/g, '') + '/' : '';
  const internal = [];
  for (const [p, oid] of files || []) {
    if (!p.startsWith(prefix)) continue;
    const rel = p.slice(prefix.length);
    const isHtml = /\.html?$/i.test(rel);
    const isMd = pages.buildType === 'legacy' && /\.(md|markdown)$/i.test(rel);
    if (!isHtml && !isMd) continue;
    if (/(^|\/)(node_modules|vendor)\//.test(rel)) continue;
    let reason = '';
    const pathHit = INTERNAL_PATH_RE.exec(rel.replace(/\.[^.]+$/, ''));
    if (pathHit) reason = `path contains "${pathHit[2].toLowerCase()}"`;
    else if (isHtml) {
      const titleHit = INTERNAL_TITLE_RE.exec(titleOf(readBlob(oid)));
      if (titleHit) reason = `page title contains "${titleHit[1].toLowerCase()}"`;
    }
    if (reason) internal.push({ rel: isMd ? rel.replace(/\.(md|markdown)$/i, '.html') : rel, reason });
  }
  const status = network && base ? await probe(base, { sendImpl, lookupImpl }) : null;
  const liveWords = status === null ? 'not contacted (--no-site-probes)' : statusWords(status);
  const findings = [];
  findings.push({
    check: 'live-sites', severity: 'tidy',
    title: `This repository publishes a website with GitHub Pages; make sure you still mean it to be online.`,
    where: [`${safeText(base || '(address unknown)', 200)} : ${liveWords}`],
    fix: `Nothing to do if the site is intended. To take it offline, on GitHub: Settings > Pages > Unpublish site (https://github.com/${repo}/settings/pages).`,
  });
  if (internal.length) {
    const where = [];
    for (const page of internal.slice(0, 10)) {
      let line = `${safeText(page.rel, 120)} (${page.reason})`;
      if (network && base) {
        const url = base + page.rel.split('/').map(encodeURIComponent).join('/');
        line += `: ${statusWords(await probe(url, { sendImpl, lookupImpl }))}`;
      }
      where.push(line);
    }
    if (internal.length > 10) where.push(`…and ${internal.length - 10} more`);
    if (pages.buildType === 'workflow') where.push('The site is built by a workflow, so this list is a guess from the HTML files in the repository.');
    findings.push({
      check: 'live-sites', severity: 'look',
      title: `${plural(internal.length, 'page')} on the live site ${internal.length === 1 ? 'looks' : 'look'} internal (staging, drafts, admin, test and so on); anyone with the address can open ${internal.length === 1 ? 'it' : 'them'}.`,
      where,
      fix: 'Remove or move the pages you did not mean to publish (git rm -- <file>, commit, push), then check that the address answers "not found".',
    });
  }
  return findings;
}

async function serviceFindings({ acc, network, sendImpl, lookupImpl }) {
  const findings = [];
  const hosts = [...acc.hosted.map.keys()].filter((h) => HOSTED_SUFFIX.test(h) && /^[a-z0-9.-]+$/.test(h)).sort();
  if (hosts.length) {
    const live = [];
    const quiet = [];
    for (const host of hosts.slice(0, 15)) {
      const placeText = acc.hosted.where(host, 2).join('; ');
      if (!network) { quiet.push(`https://${host} : not contacted (--no-site-probes); used in ${placeText}`); continue; }
      const status = await probe(`https://${host}/`, { sendImpl, lookupImpl });
      const line = `https://${host} : ${statusWords(status)}; used in ${placeText}`;
      if (status > 0 && status !== 404) live.push(line);
      else quiet.push(line);
    }
    if (hosts.length > 15) quiet.push(`…and ${hosts.length - 15} more addresses that were not contacted`);
    if (live.length) findings.push({
      check: 'live-sites', severity: 'look',
      title: `The code calls ${plural(live.length, 'hosted service')} that still ${live.length === 1 ? 'answers' : 'answer'}; a helper you forgot may still be running, and it may hold an API key that strangers can now spend.`,
      where: live,
      fix: 'Sign in to the hosting provider. If you no longer need the service, delete it there. If you do, make sure it does not accept requests from just anyone on behalf of your key.',
    });
    if (quiet.length) findings.push({
      check: 'live-sites', severity: 'tidy',
      title: `The code mentions ${plural(quiet.length, 'hosted service address', 'hosted service addresses')} that ${network ? 'did not answer or answered "not found"' : 'were not contacted'}; a still-running helper may hold an API key.`,
      where: quiet,
      fix: 'If the service is gone, remove the dead address from the code. If you are not sure, check the dashboard of the hosting provider.',
    });
  }
  if (acc.localhost.size) findings.push({
    check: 'live-sites', severity: 'tidy',
    title: `The code mentions ${plural(acc.localhost.size, 'address', 'addresses')} on "localhost"; that is normal for a development server, but if the published project depends on something running on your machine it will not work for anyone else.`,
    where: capList([...acc.localhost.map.keys()].sort().map((k) => `${safeText(k, 60)} in ${acc.localhost.where(k, 2).join('; ')}`), 5),
    fix: 'Make the address a setting (an environment variable with a documented default), or say in the README what has to be running locally.',
  });
  return findings;
}

module.exports = { probe, httpStatus, resolveTarget, pinnedLookup, requestOptions, defaultSend, statusWords, isBlockedAddress, isPublicUrl, REFUSED, pagesFindings, serviceFindings, INTERNAL_PATH_RE, HOSTED_SUFFIX };
