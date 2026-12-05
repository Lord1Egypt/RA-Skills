'use strict';

const dns = require('node:dns');
const http = require('node:http');
const https = require('node:https');
const { BlockList, isIP } = require('node:net');

const blocked = new BlockList();
for (const [address, bits] of [
  ['0.0.0.0', 8], ['10.0.0.0', 8], ['100.64.0.0', 10], ['127.0.0.0', 8],
  ['169.254.0.0', 16], ['172.16.0.0', 12], ['192.0.0.0', 24], ['192.0.2.0', 24],
  ['192.88.99.0', 24], ['192.168.0.0', 16], ['198.18.0.0', 15], ['198.51.100.0', 24],
  ['203.0.113.0', 24], ['224.0.0.0', 3]
]) blocked.addSubnet(address, bits, 'ipv4');
for (const [address, bits] of [
  ['2001::', 23], ['2001:db8::', 32], ['2002::', 16], ['3fff::', 20]
]) blocked.addSubnet(address, bits, 'ipv6');
const globalV6 = new BlockList();
globalV6.addSubnet('2000::', 3, 'ipv6');

function isPublic(address) {
  const family = isIP(address);
  if (family === 4) return !blocked.check(address, 'ipv4');
  if (family === 6) return globalV6.check(address, 'ipv6') && !blocked.check(address, 'ipv6');
  return false;
}

function publicUrl(input) {
  const url = new URL(input);
  if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password) {
    throw new Error('Only public HTTP(S) URLs without embedded credentials are supported');
  }
  const host = url.hostname.replace(/^\[|\]$/g, '').replace(/\.$/, '');
  if (isIP(host) ? !isPublic(host) :
    !host.includes('.') || /\.(?:localhost|local|internal|home\.arpa)$/i.test(host)) {
    throw new Error('Non-public destination blocked');
  }
  url.hash = '';
  return url;
}

function publicLookup(hostname, options, callback) {
  dns.lookup(hostname, { all: true }, (error, records) => {
    if (error) return callback(error);
    if (!records.length || records.some(record => !isPublic(record.address))) {
      return callback(new Error('DNS resolved to a non-public destination'));
    }
    // The socket uses these exact vetted addresses. There is no second lookup.
    if (options.all) return callback(null, records);
    callback(null, records[0].address, records[0].family);
  });
}

function requestPage(url, signal, maxBytes) {
  return new Promise((resolve, reject) => {
    const client = url.protocol === 'https:' ? https : http;
    const request = client.get(url, {
      signal, lookup: publicLookup, agent: false,
      headers: { 'User-Agent': 'OpenClaw public web reader', 'Accept-Encoding': 'identity' }
    }, response => {
      response.on('error', reject);
      if ([301, 302, 303, 307, 308].includes(response.statusCode) && response.headers.location) {
        resolve({ redirect: response.headers.location });
        response.destroy();
        return;
      }
      if (response.statusCode !== 200 || Number(response.headers['content-length']) > maxBytes ||
          (response.headers['content-encoding'] && response.headers['content-encoding'] !== 'identity')) {
        reject(new Error('Response status, encoding, or size is unsupported'));
        response.destroy();
        return;
      }
      const chunks = [];
      let bytes = 0;
      response.on('data', chunk => {
        bytes += chunk.length;
        if (bytes > maxBytes) {
          response.destroy(new Error('Response exceeds byte limit'));
          return;
        }
        chunks.push(chunk);
      });
      response.on('end', () => resolve({ text: Buffer.concat(chunks, bytes).toString('utf8') }));
    });
    request.on('error', reject);
  });
}

async function fetchPublicText(input, { timeout = 10000, maxBytes = 1024 * 1024 } = {}) {
  let url = publicUrl(input);
  const signal = AbortSignal.timeout(timeout);
  for (let redirects = 0; redirects <= 5; redirects++) {
    const result = await requestPage(url, signal, maxBytes);
    if (!result.redirect) return result.text;
    url = publicUrl(new URL(result.redirect, url));
  }
  throw new Error('Too many redirects');
}

module.exports = { fetchPublicText, publicUrl };
