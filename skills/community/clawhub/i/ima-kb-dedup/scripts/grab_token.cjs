#!/usr/bin/env node
'use strict';
// Capture the ima web login credential from browser localStorage and write ~/.config/ima/session.json
//
// Why: the ima web app stores its login token in localStorage under the key
// `ima-universal-local-storage-accountInfo`, then injects it into the `x-ima-cookie` header
// of every request. The user only needs to scan the QR code once to log in - no F12 copying.
//
// Usage:
//   node grab_token.cjs                       # default Chrome
//   node grab_token.cjs --browser edge        # use Edge
//   node grab_token.cjs --port 9222           # override debug port (default: read DevToolsActivePort)
//
// Prerequisite: the target browser is running with remote debugging enabled,
// and has a tab for ima.qq.com (the script reuses it, or opens one itself).
//
// SECURITY NOTE: remote debugging exposes the browser to other local processes.
// Use a dedicated browser profile for this step only, and close it right after.
//
// On success session.json contains { user_id, token, refresh_token } (mode 0600).

const fs = require('fs');
const os = require('os');
const path = require('path');

const BROWSER_DIRS = {
  chrome: path.join(os.homedir(), 'Library/Application Support/Google/Chrome'),
  edge: path.join(os.homedir(), 'Library/Application Support/Microsoft Edge'),
};
const SESSION_PATH = path.join(os.homedir(), '.config/ima/session.json');
const IMA_URL = 'https://ima.qq.com/wikis';
const ACCT_KEY = 'ima-universal-local-storage-accountInfo';
const EVAL_EXPR = `(function(){var a=JSON.parse(localStorage.getItem("${ACCT_KEY}")||"null");if(!a)return null;return JSON.stringify({token:a.token,refreshToken:a.refreshToken,uid:a.uid})})()`;

function parseArgs() {
  const a = process.argv.slice(2);
  const o = { browser: 'chrome', port: '' };
  for (let i = 0; i < a.length; i += 2) {
    if (a[i] === '--browser') o.browser = a[i + 1];
    else if (a[i] === '--port') o.port = a[i + 1];
  }
  return o;
}

function resolveEndpoint(o) {
  if (o.port) {
    const wsPath = fs.readFileSync(path.join(BROWSER_DIRS[o.browser], 'DevToolsActivePort'), 'utf8').trim().split('\n')[1];
    return { port: o.port, wsPath };
  }
  const f = path.join(BROWSER_DIRS[o.browser], 'DevToolsActivePort');
  if (!fs.existsSync(f)) throw new Error(`DevToolsActivePort not found at ${f} - is the browser running with remote debugging enabled?`);
  const [port, wsPath] = fs.readFileSync(f, 'utf8').trim().split('\n');
  return { port, wsPath };
}

async function main() {
  const o = parseArgs();
  const { port, wsPath } = resolveEndpoint(o);

  const ws = new WebSocket(`ws://127.0.0.1:${port}${wsPath}`);
  let seq = 0;
  const pending = new Map();
  const send = (m, p = {}, s) => new Promise((res, rej) => {
    const id = ++seq;
    pending.set(id, { res, rej });
    ws.send(JSON.stringify({ id, method: m, params: p, ...(s ? { sessionId: s } : {}) }));
  });
  ws.addEventListener('message', (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      const { res, rej } = pending.get(m.id);
      pending.delete(m.id);
      m.error ? rej(new Error(JSON.stringify(m.error))) : res(m.result);
    }
  });
  await new Promise((r, j) => {
    ws.addEventListener('open', r, { once: true });
    ws.addEventListener('error', j, { once: true });
  });

  const { targetInfos } = await send('Target.getTargets');
  let target = targetInfos.find((t) => t.type === 'page' && t.url.includes('ima.qq.com'));
  if (target) {
    console.log(`Reusing tab: ${target.url}`);
  } else {
    const r = await send('Target.createTarget', { url: IMA_URL });
    target = { targetId: r.targetId, url: IMA_URL };
    console.log('Opened a new tab with the login page');
    await new Promise((r2) => setTimeout(r2, 4000));
  }

  const { sessionId } = await send('Target.attachToTarget', { targetId: target.targetId, flatten: true });
  const out = await send('Runtime.evaluate', { expression: EVAL_EXPR, returnByValue: true }, sessionId);

  const raw = out.result && out.result.value;
  if (!raw) {
    console.error('No credential found. Make sure the browser is logged in at https://ima.qq.com/wikis (QR scan), then rerun.');
    ws.close();
    process.exit(2);
  }
  const { token, refreshToken, uid } = JSON.parse(raw);
  if (!token || !uid) {
    console.error('Incomplete credential (missing token or uid).');
    ws.close();
    process.exit(2);
  }

  let s = {};
  try { s = JSON.parse(fs.readFileSync(SESSION_PATH, 'utf8')); } catch {}
  s.user_id = uid;
  s.token = token;
  if (refreshToken) s.refresh_token = refreshToken;
  fs.mkdirSync(path.dirname(SESSION_PATH), { recursive: true });
  fs.writeFileSync(SESSION_PATH, JSON.stringify(s, null, 2), { mode: 0o600 });

  console.log(`Written to ${SESSION_PATH}`);
  console.log(`user_id=${uid} tokenLen=${token.length} refresh=${refreshToken ? 'yes' : 'no'}`);
  ws.close();
  process.exit(0);
}

main().catch((e) => {
  console.error(e.message || e);
  process.exit(1);
});
