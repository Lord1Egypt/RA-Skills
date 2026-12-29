'use strict';
const crypto = require('node:crypto');

function hmac(keyHex, ...parts) {
  const h = crypto.createHmac('sm3', Buffer.from(keyHex, 'hex'));
  for (const p of parts) h.update(p);
  return h.digest('hex');
}

function sm4Block(key, block) {
  const c = crypto.createCipheriv('sm4-ecb', key, null);
  c.setAutoPadding(false);
  return Buffer.concat([c.update(block), c.final()]);
}

// GCM over SM4. Node exposes SM4 but not SM4-GCM.
function ghash(h, data) {
  const H = BigInt('0x' + h.toString('hex'));
  const R = 0xe1n << 120n;
  const mask = (1n << 128n) - 1n;
  let y = 0n;
  const absorb = (block) => {
    let x = y ^ BigInt('0x' + block.toString('hex'));
    let z = 0n;
    let v = H;
    for (let i = 0; i < 128; i++) {
      if ((x >> BigInt(127 - i)) & 1n) z ^= v;
      v = (v & 1n) ? (v >> 1n) ^ R : v >> 1n;
    }
    y = z & mask;
  };
  const padded = Buffer.alloc(Math.ceil(data.length / 16) * 16);
  data.copy(padded);
  for (let i = 0; i < padded.length; i += 16) absorb(padded.subarray(i, i + 16));
  const len = Buffer.alloc(16);
  len.writeBigUInt64BE(BigInt(data.length) * 8n, 8);
  absorb(len);
  return Buffer.from(y.toString(16).padStart(32, '0'), 'hex');
}

function gcmParts(keyHex, iv) {
  const key = Buffer.from(keyHex, 'hex');
  const j0 = Buffer.concat([iv, Buffer.from([0, 0, 0, 1])]);
  const ctr = Buffer.from(j0);
  ctr.writeUInt32BE(2, 12);
  return { key, j0, ctr, h: sm4Block(key, Buffer.alloc(16)) };
}

function tagOf(p, ciphertext) {
  const s = ghash(p.h, ciphertext);
  const e = sm4Block(p.key, p.j0);
  for (let i = 0; i < 16; i++) s[i] ^= e[i];
  return s;
}

function ctrCrypt(p, data) {
  const c = crypto.createCipheriv('sm4-ctr', p.key, p.ctr);
  return Buffer.concat([c.update(data), c.final()]);
}

function decryptPacket(packet, keyHex) {
  const text = String(packet || '').trim();
  if (text.length < 56 || text.length % 2 || !/^[0-9a-f]+$/i.test(text)) throw new Error('加密报文格式无效');
  const bytes = Buffer.from(text, 'hex');
  const iv = bytes.subarray(0, 12);
  const body = bytes.subarray(12, bytes.length - 16);
  const tag = bytes.subarray(bytes.length - 16);
  const p = gcmParts(keyHex, iv);
  if (!crypto.timingSafeEqual(tagOf(p, body), tag)) throw new Error('加密报文校验失败');
  return ctrCrypt(p, body).toString('utf8');
}

function encryptPacket(plain, keyHex) {
  const iv = crypto.randomBytes(12);
  const p = gcmParts(keyHex, iv);
  const body = ctrCrypt(p, Buffer.from(plain, 'utf8'));
  return Buffer.concat([iv, body, tagOf(p, body)]).toString('hex');
}

function unshiftKey(shifted) {
  if (!/^[1-9][0-9a-f]{32}$/i.test(shifted || '')) throw new Error('登录会话密钥格式无效');
  const n = Number(shifted[0]);
  return shifted.slice(1, n) + shifted[32] + shifted.slice(n, 32);
}

function readSession(extra, oldKey) {
  const key = oldKey || unshiftKey(extra && extra.key);
  const data = JSON.parse(decryptPacket(extra && extra.encrypted, key));
  const sessionKey = oldKey ? data.sessionKey : key;
  if (!data.accessToken || !data.refreshToken || !/^[0-9a-f]{32}$/i.test(sessionKey || '')) {
    throw new Error('登录会话内容无效');
  }
  return {
    accessToken: data.accessToken,
    refreshToken: data.refreshToken,
    sessionKey,
    accessExpiresAt: Number(data.accessExpiresAt),
    sessionExpiresAt: Number(data.sessionExpiresAt),
    clockOffset: Number(data.sessionExpiresAt) - Number(data.remainingMillis) - Date.now(),
    data: data.data,
  };
}

const responseKey = (sessionKey) => hmac(sessionKey, 'response-sm4-v1').slice(0, 32);

function refreshBody(path, session) {
  const timestamp = String(Date.now() + (session.clockOffset || 0));
  const nonce = crypto.randomBytes(16).toString('hex');
  const key = hmac(session.sessionKey, 'refresh-sign-v1');
  const sign = hmac(key, ['POST', path, session.refreshToken, timestamp, nonce].join('\n'));
  return { refreshToken: session.refreshToken, timestamp, nonce, sign };
}

function signRequest({ sessionKey, method, path, query = '', contentType = '', body = '', timestamp, offset }) {
  const ts = String(timestamp || Date.now());
  const off = String(offset || crypto.randomInt(1, 77)).padStart(2, '0');
  const type = String(contentType || '').split(';', 1)[0].trim().toLowerCase();
  const prefix = ['v1', method.toUpperCase(), path, query, type, ts, off, ''].join('\n');
  const digest = hmac(hmac(sessionKey, 'request-sign-v1'), prefix, Buffer.isBuffer(body) ? body : Buffer.from(body || '', 'utf8'));
  let mixed = '';
  for (let i = 0; i < 52; i += 4) mixed += digest.slice(i, i + 4) + ts[i / 4];
  mixed += digest.slice(52);
  const shift = Number(off);
  const packet = '1' + off + mixed.slice(-shift) + mixed.slice(0, -shift);
  return Buffer.from(packet, 'ascii').toString('base64url');
}

function totp(secret, now = Date.now()) {
  const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
  const clean = String(secret).toUpperCase().replace(/[\s=-]/g, '');
  let bits = '';
  for (const ch of clean) {
    const v = alphabet.indexOf(ch);
    if (v < 0) throw new Error('totpSecret 不是有效的 Base32');
    bits += v.toString(2).padStart(5, '0');
  }
  const key = Buffer.from(bits.match(/.{8}/g).map((b) => parseInt(b, 2)));
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(Math.floor(now / 30000)));
  const mac = crypto.createHmac('sha1', key).update(counter).digest();
  const o = mac[mac.length - 1] & 0xf;
  return String((mac.readUInt32BE(o) & 0x7fffffff) % 1000000).padStart(6, '0');
}

module.exports = { hmac, decryptPacket, encryptPacket, unshiftKey, readSession, responseKey, refreshBody, signRequest, totp };
