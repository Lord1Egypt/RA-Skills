#!/usr/bin/env node
'use strict';
// ima knowledge-base "delete entry" script (Cookie auth channel).
// Usage: node del_knowledge.cjs <knowledge_base_id> <media_id> [more_media_id...] [--token IMA-TOKEN] [--uid IMA-UID]
// Example: node del_knowledge.cjs 0019ec81108013a7 img_xxxxxxxx_0019ec81108013a7
//          node del_knowledge.cjs 0019ec81108013a7 media_a media_b media_c   (batch: API accepts an array)
// Credential priority: CLI --token/--uid > env IMA_TOKEN/IMA_UID > ~/.config/ima/session.json
// On expired token, auto-renews via auth_login/refresh and writes the new token back to session.json.
//
// -- Endpoint & params (confirmed 2026-09-22 via ima web bundle + live probing) --
//   Endpoint: POST https://ima.qq.com/cgi-bin/knowledge_tab_writer/del_knowledge
//   WARNING: the prefix is knowledge_tab_writer, NOT knowledge. A wrong prefix
//   returns HTTP 404 with an empty body - 404 only means "this path does not exist",
//   never "the feature was removed".
//   Params: {"knowledgeBaseId": "<kb_id>", "mediaIds": ["<media_id>"]} (camelCase; snake_case also accepted)
//   knowledgeBaseId is REQUIRED; mediaIds alone returns {"code":51,"msg":"parameter error"}.
//   Response: { results: { "<media_id>": { retCode: 0, mediaId: "..." } } }; retCode 0 = success.
//
// -- Probing param format without credentials (safe) --
//   The server validates params BEFORE auth. A fake media_id reveals the field format:
//     code 51 parameter error  -> field name/structure wrong (keep trying)
//     code 41 busy/login fail  -> param format is correct, only credentials missing
//   This avoids spinning on wrong params and never touches real files.

const fs = require('fs');
const os = require('os');
const path = require('path');

const BASE = 'https://ima.qq.com/cgi-bin/';
const DEL_ENDPOINT = 'knowledge_tab_writer/del_knowledge';
const SESSION_PATH = path.join(os.homedir(), '.config/ima/session.json');
const EXPIRY_CODES = new Set([41, 100001, 100002, -1001, -1002]);

function bknHash(token) {
  let h = 5381;
  for (const c of token) h += (h << 5) + c.charCodeAt(0);
  return (h & 0x7fffffff) >>> 0;
}

function loadSession() {
  let token = process.env.IMA_TOKEN || '';
  let uid = process.env.IMA_UID || '';
  let refresh = process.env.IMA_REFRESH_TOKEN || '';
  try {
    const s = JSON.parse(fs.readFileSync(SESSION_PATH, 'utf8'));
    token = token || s.token || s.IMA_TOKEN || '';
    uid = uid || s.user_id || s.IMA_UID || '';
    refresh = refresh || s.refresh_token || s.IMA_REFRESH_TOKEN || '';
  } catch {}
  return { token, uid, refresh };
}

function saveSession({ uid, token, refresh }) {
  try {
    let s = {};
    try { s = JSON.parse(fs.readFileSync(SESSION_PATH, 'utf8')); } catch {}
    if (uid) s.user_id = uid;
    if (token) s.token = token;
    if (refresh) s.refresh_token = refresh;
    fs.writeFileSync(SESSION_PATH, JSON.stringify(s, null, 2), { mode: 0o600 });
  } catch {}
}

function buildCookie(uid, token) {
  return [
    'PLATFORM=H5',
    'CLIENT-TYPE=256053',
    'WEB-VERSION=999.999.999',
    uid ? `IMA-UID=${uid}` : '',
    `IMA-TOKEN=${token}`,
    'UID-TYPE=2',
    'TOKEN-TYPE=14',
  ].filter(Boolean).join('; ');
}

function headers(uid, token) {
  return {
    'Content-Type': 'application/json',
    'x-ima-cookie': buildCookie(uid, token),
    'x-ima-bkn': String(bknHash(token)),
    'from_browser_ima': '1',
  };
}

async function post(path_, body, uid, token) {
  const res = await fetch(BASE + path_, { method: 'POST', headers: headers(uid, token), body: JSON.stringify(body) });
  const text = await res.text();
  let json;
  try { json = JSON.parse(text); } catch { json = { raw: text }; }
  return { status: res.status, text, json };
}

async function refreshToken(uid, refresh) {
  if (!uid || !refresh) return null;
  const r = await post('auth_login/refresh', { user_id: uid, refresh_token: refresh }, uid, '');
  const code = r.json && r.json.code;
  const data = r.json && (r.json.data || r.json);
  const newToken = data && data.token;
  if (code === 0 && newToken) {
    saveSession({ uid: data.user_id || uid, token: newToken, refresh: data.refresh_token || refresh });
    return { token: newToken, uid: data.user_id || uid, refresh: data.refresh_token || refresh };
  }
  return null;
}

function parseArgs() {
  const args = process.argv.slice(2);
  const kbId = args[0];
  const mediaIds = [];
  const opt = { token: '', uid: '' };
  for (let i = 1; i < args.length; i++) {
    if (args[i] === '--token') opt.token = args[++i];
    else if (args[i] === '--uid') opt.uid = args[++i];
    else mediaIds.push(args[i]);
  }
  return { kbId, mediaIds, ...opt };
}

async function main() {
  const { kbId, mediaIds, token: argToken, uid: argUid } = parseArgs();
  if (!kbId || mediaIds.length === 0) {
    console.error('Usage: node del_knowledge.cjs <knowledge_base_id> <media_id> [more_media_id...] [--token IMA-TOKEN] [--uid IMA-UID]');
    process.exit(1);
  }
  const sess = loadSession();
  let token = argToken || sess.token;
  let uid = argUid || sess.uid;
  let refresh = sess.refresh;
  if (!token) {
    console.error('Missing IMA-TOKEN. Provide it via --token, env IMA_TOKEN, or ~/.config/ima/session.json.');
    process.exit(1);
  }

  const body = { knowledgeBaseId: kbId, mediaIds };
  let r = await post(DEL_ENDPOINT, body, uid, token);
  if (r.json && EXPIRY_CODES.has(r.json.code)) {
    const renewed = await refreshToken(uid, refresh);
    if (renewed) {
      token = renewed.token; uid = renewed.uid; refresh = renewed.refresh;
      r = await post(DEL_ENDPOINT, body, uid, token);
    }
  }
  console.log(`HTTP ${r.status}`);
  console.log(r.text);
}

if (require.main === module) {
  main().catch((e) => {
    console.error(e);
    process.exit(1);
  });
}

module.exports = { bknHash, loadSession, DEL_ENDPOINT };
