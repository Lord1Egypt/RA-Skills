#!/usr/bin/env node
// 3deck verify: open a built deck in Chrome, Edge or another Chromium browser and check it before anyone sees it.
//
// usage: node verify.mjs <built.html> --source <flat deck.html> [--out <dir>] [--headed] [--shots-only] [--all]
//                        [--dpr N] [--skip calm,depth,clear,frame,contrast,bleed,path,comfort,place,read,carrier,sync,focus]
//
// Checks (each prints PASS/FAIL; exit code 1 if any fails):
//   text      every slide's words equal the flat deck's (after the config's renumber pairs)
//   walk      every slide and every build step is reachable with → alone, no console errors
//   settle    after the walk nothing is left half-way (one .active slide, no .leaving, camera at rest)
//   rapid     25 presses 40 ms apart, then the same as settle
//   fallback  with WebGL switched off the deck still renders and navigates
//   fps       frames per second while the camera travels (headless numbers are indicative only; use --headed)
//   calm      ambient motion is small: with the camera drift off, two 3D-only frames 1.5 s apart barely differ
//   depth     no two faces fight for the same depth (z-fighting, which flickers as the camera moves), on every slide
//   clear     the scene's subject (view().subject) is not hidden behind text cards (SKIP when a scene gives none)
//   frame     every slide shows a world: the scene's things stand at least ~a third of the frame's height, not a thin strip
//   contrast  words with no card under them (cover, end, bare titles, words on the ground or in the sky) stand clear of the
//             scene behind them (3:1 for large type, 4.5:1 for smaller lines on the ground or sky), and no sign of the scene
//             shows its own lettering right behind them
//   bleed     on a 21:9 and a 4:3 window the scene runs on past the stage with no line drawn at the stage's edge (a shade or
//             a plate cut off there), and no words stand outside the stage
//   path      camera moves between zones stay continuous: no flat/dark frame, no jump in average colour
//   comfort   every page turn's camera move stays under the comfort limits (turn rate, travel, subject swing); long moves
//             dissolve, and at most 60% of the page turns may (unless the scene says cuts: true)
//   place     with "text": "world", every content page anchors its words (data-on / data-at), leans back (data-lean), is a chart or cues the scene, or says data-float
//   read      anchored text is at least 14 px at 1280x720
//   carrier   a page on a carrier (data-on) is shot in its surroundings (its words cover at most ~half the frame), its words
//             fill the face (at least half its height, 30% of it), nothing in the scene stands in front of its words, and in a
//             space one of the station's things (what the page is about) is in the picture beside them
//   sync      arriving at a callout page, each callout box comes in with its words, not while the camera is still flying
//   focus     with a real mouse: pointing at a linked element (data-cue, a chart row) or at its point in the scene focuses it
//             and sets its cues; a click pins the focus, a click on nothing lets it go
// Output in --out (default ./3deck-verify): report.json, sheet.png (cover, each zone's first page, end,
// and a 5-frame filmstrip of the longest move), plus each screenshot.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import http from 'node:http';
import crypto from 'node:crypto';
import { spawn } from 'node:child_process';
import { pathToFileURL } from 'node:url';

const argv = process.argv.slice(2);
const opt = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const built = argv[0] && !argv[0].startsWith('--') ? path.resolve(argv[0]) : null;
if (!built) { console.error('usage: node verify.mjs <built.html> --source <deck.html> [--out dir] [--headed] [--shots-only]'); process.exit(2); }
const source = opt('--source') ? path.resolve(opt('--source')) : null;
const out = path.resolve(opt('--out', '3deck-verify'));
const headed = argv.includes('--headed');
const shotsOnly = argv.includes('--shots-only');
const dpr = Math.max(1, +opt('--dpr', 1) || 1);    // device pixel ratio; 2 shows what a Retina GPU draws
const skip = new Set(String(opt('--skip', '')).split(',').map(x => x.trim()).filter(Boolean));
const only = opt('--only') ? String(opt('--only')).split(',').map(x => x.trim()) : null;   // just these visual checks, for iterating
const VISUAL = ['calm', 'depth', 'clear', 'frame', 'contrast', 'bleed', 'path', 'comfort', 'place', 'read', 'carrier', 'sync', 'focus'];
const byOnly = new Set(); if (only) for (const n of VISUAL) if (!only.includes(n)) { skip.add(n); byOnly.add(n); }
const allShots = argv.includes('--all');   // screenshot every slide, not just the first page of each zone
fs.mkdirSync(out, { recursive: true });

// ---------- a Chromium browser over CDP, no dependencies ----------
// Chrome, Edge, Chromium or Brave, whichever is installed first in this order; CHROME=/path picks one. Edge comes with every
// Windows 10/11, so a Windows machine without Chrome still verifies. Per-user installs (%LOCALAPPDATA%) count too.
const browserPath = () => {
  const roots = [process.env.PROGRAMFILES, process.env['PROGRAMFILES(X86)'], process.env.LOCALAPPDATA].filter(Boolean);
  const c = [process.env.CHROME,
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge', '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser',
    '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/snap/bin/chromium',
    '/usr/bin/microsoft-edge', '/usr/bin/microsoft-edge-stable', '/usr/bin/brave-browser',
    ...['Google\\Chrome', 'Microsoft\\Edge', 'Chromium', 'BraveSoftware\\Brave-Browser'].flatMap(app =>
      roots.map(r => `${r}\\${app}\\Application\\${app.startsWith('Microsoft') ? 'msedge' : app.startsWith('Brave') ? 'brave' : 'chrome'}.exe`)),
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
    'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe'].filter(Boolean);
  const hit = c.find(p => fs.existsSync(p));
  if (!hit) {
    console.error('verify: no Chrome, Edge or Chromium found; set CHROME=/path/to/browser (any Chromium browser works).\n' +
      'With no such browser on this machine verify cannot run: do not patch the skill\'s scripts. Deliver the built file, say in the\n' +
      'report that verify did not run and why, and give the command to run it on a machine with Chrome or Edge (SKILL.md, step 5).');
    process.exit(2);
  }
  return hit;
};
const sleep = ms => new Promise(r => setTimeout(r, ms));
const bin = browserPath();
const browserName = /edge/i.test(bin) ? 'Edge' : /brave/i.test(bin) ? 'Brave' : /chromium/i.test(bin) ? 'Chromium' : 'Chrome';
// DevTools over a pipe (the browser reads fd 3, writes fd 4, one JSON message per NUL) where that works, else over a WebSocket on a
// local port. Windows uses the port: there the pipe does not come up for every browser (Edge). Node's built-in WebSocket drops the
// whole connection on any message over 4 MiB, and a leafy deck's screenshot at --dpr 2 or its contact sheet is bigger, so the
// socket is a small client of our own (wsOpen below). THREEDECK_CDP=pipe|port forces one way; otherwise a pipe that brings no
// page up in 20 s is dropped and the port is tried.
const forced = /^(pipe|port)$/.test(process.env.THREEDECK_CDP || '') ? process.env.THREEDECK_CDP : null;
let how = forced || (process.platform === 'win32' ? 'port' : 'pipe');
let profile = null, chrome = null, write = null, hangUp = () => {};
// the browser is never left running: not when verify is stopped (Ctrl-C, a tool's timeout) and not when it stalls.
// It keeps writing its profile for a moment after the kill, so a plain delete fails with ENOTEMPTY and every run
// would leave ~16 MB in the temp dir; wait for the exit, then delete with retries
const rmProfile = (dir = profile) => { if (dir) try { fs.rmSync(dir, { recursive: true, force: true, maxRetries: 20, retryDelay: 50 }); } catch {} };
const cleanup = () => { try { chrome?.kill('SIGKILL'); } catch {} rmProfile(); };
const closeChrome = (p = chrome, dir = profile) => new Promise(res => {
  if (!p || p.exitCode !== null || p.signalCode) { rmProfile(dir); return res(); }
  const t = setTimeout(() => { rmProfile(dir); res(); }, 3000);
  p.once('exit', () => { clearTimeout(t); rmProfile(dir); res(); });
  try { p.kill('SIGKILL'); } catch {}
});
process.on('exit', cleanup);
for (const sig of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(sig, () => { console.error(`verify: stopped (${sig})`); cleanup(); process.exit(130); });
let seq = 0, session = null, gone = null; const pend = {}; const errors = []; const notes = new Set();
// every request the built file makes besides itself: it must be one self-contained file
const external = new Set(); let watch = false; const builtUrl = pathToFileURL(built).href;
const onMessage = m => {
  if (m.id && pend[m.id]) { pend[m.id](m); delete pend[m.id]; }
  if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
  if (m.method === 'Network.requestWillBeSent' && watch) {
    const u = m.params.request.url;
    if (!/^(data:|blob:|about:)/.test(u) && u.split('#')[0] !== builtUrl) external.add(u);
  }
  if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') errors.push(m.params.args.map(a => a.value ?? a.description).join(' '));
  // the engine's own advice (text too small, a travel that misses its end, a missing surface): listed at the end, not a failure
  if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'warning') { const t = m.params.args.map(a => a.value ?? a.description).join(' '); if (/^\[3deck\]/.test(t)) notes.add(t); }
};
// the pipe: one JSON message per NUL
const pipeReader = (stream, take) => {
  let inbox = [];
  stream.on('data', buf => {
    let at = 0, z;
    while ((z = buf.indexOf(0, at)) >= 0) { inbox.push(buf.subarray(at, z)); const t = Buffer.concat(inbox).toString('utf8'); inbox = []; at = z + 1; take(t); }
    if (at < buf.length) inbox.push(buf.subarray(at));
  });
};
// the port: a WebSocket client (RFC 6455) with no size limit. Frames out are masked, as a client's must be; frames in are
// joined across fragments, pings answered. No Origin header is sent, so the browser needs no --remote-allow-origins.
const wsOpen = url => new Promise((res, rej) => {
  const u = new URL(url);
  const req = http.request({ host: u.hostname, port: u.port, path: u.pathname, headers: {
    Connection: 'Upgrade', Upgrade: 'websocket', 'Sec-WebSocket-Version': '13', 'Sec-WebSocket-Key': crypto.randomBytes(16).toString('base64') } });
  req.on('upgrade', (_, sock, head) => res({ sock, head }));
  req.on('response', r => rej(new Error(`DevTools refused the WebSocket (HTTP ${r.statusCode})`)));
  req.on('error', rej);
  req.end();
});
const wsFrame = (op, data) => {
  const p = Buffer.isBuffer(data) ? data : Buffer.from(data, 'utf8'), n = p.length, h = n < 126 ? 2 : n < 65536 ? 4 : 10;
  const f = Buffer.alloc(h + 4 + n);
  f[0] = 0x80 | op;
  if (n < 126) f[1] = 0x80 | n; else if (n < 65536) { f[1] = 0x80 | 126; f.writeUInt16BE(n, 2); } else { f[1] = 0x80 | 127; f.writeBigUInt64BE(BigInt(n), 2); }
  const mask = crypto.randomBytes(4); mask.copy(f, h);
  for (let i = 0; i < n; i++) f[h + 4 + i] = p[i] ^ mask[i & 3];
  return f;
};
const wsReader = (sock, head, take) => {
  // chunks are only joined once a whole frame is there: a 20 MB screenshot arrives in thousands of chunks
  let chunks = head?.length ? [head] : [], have = head?.length || 0, need = 2, parts = [];
  const eat = () => {
    if (have < need) return;
    let b = chunks.length === 1 ? chunks[0] : Buffer.concat(chunks);
    for (;;) {
      need = 2; if (b.length < need) break;
      const l7 = b[1] & 0x7f, mk = b[1] & 0x80 ? 4 : 0, at = 2 + (l7 === 126 ? 2 : l7 === 127 ? 8 : 0) + mk;
      need = at; if (b.length < need) break;
      need = at + (l7 === 126 ? b.readUInt16BE(2) : l7 === 127 ? Number(b.readBigUInt64BE(2)) : l7); if (b.length < need) break;
      const op = b[0] & 0x0f, fin = b[0] & 0x80;
      let p = b.subarray(at, need);
      if (mk) { const m = b.subarray(at - 4, at); p = Buffer.from(p); for (let i = 0; i < p.length; i++) p[i] ^= m[i & 3]; }
      b = b.subarray(need);
      if (op === 8) { sock.end(); b = Buffer.alloc(0); break; }
      if (op === 9) { sock.write(wsFrame(10, p)); continue; }
      if (op > 2) continue;
      parts.push(p);
      if (fin) { const t = Buffer.concat(parts).toString('utf8'); parts = []; take(t); }
    }
    chunks = b.length ? [b] : []; have = b.length;
  };
  sock.on('data', d => { chunks.push(d); have += d.length; eat(); });
  eat();
};
// the browser gone (crashed, killed, out of memory): every waiting call fails at once, with the reason, instead of after CALL_MS
const drop = () => { for (const k of Object.keys(pend)) { pend[k](null); delete pend[k]; } };
const lost = why => { if (gone) return; gone = why; drop(); };
// start the browser the current way (how); returns once DevTools can be written to, or throws why not. A launch that was
// given up on (gen moved on) reports nothing more.
let gen = 0;
const launch = async () => {
  const me = ++gen;
  gone = null;
  profile = fs.mkdtempSync(path.join(os.tmpdir(), '3deck-'));
  const p = chrome = spawn(bin, [
    ...(headed ? [] : ['--headless=new']), how === 'pipe' ? '--remote-debugging-pipe' : '--remote-debugging-port=0', `--user-data-dir=${profile}`,
    '--no-first-run', '--no-default-browser-check', '--hide-scrollbars', '--mute-audio',
    '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--window-size=1280,720', 'about:blank'
  ], { stdio: how === 'pipe' ? ['ignore', 'ignore', 'ignore', 'pipe', 'pipe'] : 'ignore' });
  const take = t => { if (me === gen) onMessage(JSON.parse(t)); };
  const lostHere = why => { if (me === gen) lost(why); };
  p.on('error', e => lostHere(`${browserName} could not be started (${e.message})`));
  p.on('exit', (code, sig) => lostHere(`${browserName} exited (${sig || 'code ' + code})`));
  if (how === 'pipe') {
    p.stdio[3].on('error', () => {});   // a write after the browser died; 'exit' says why
    pipeReader(p.stdio[4], take);
    p.stdio[4].on('close', () => lostHere(`${browserName} closed the DevTools connection (it crashed or was killed)`));
    write = t => p.stdio[3].write(t + '\0');
    hangUp = () => { try { p.stdio[3].end(); } catch {} };
    return;
  }
  // with port 0 the browser picks a free port and writes it, and its WebSocket path, to DevToolsActivePort in the profile
  let at = null;
  for (let k = 0; k < 300 && !at && !gone; k++) {
    await sleep(100);
    try { const [port, ws] = fs.readFileSync(path.join(profile, 'DevToolsActivePort'), 'utf8').split(/\r?\n/); if (+port && ws) at = { port, ws }; } catch {}
  }
  if (!at) throw new Error(gone || `${browserName} wrote no DevToolsActivePort in 30 s`);
  const { sock, head } = await wsOpen(`ws://127.0.0.1:${at.port}${at.ws}`);
  sock.setNoDelay(true);
  sock.on('error', () => {});
  sock.on('close', () => lostHere(`${browserName} closed the DevTools connection (it crashed or was killed)`));
  wsReader(sock, head, take);
  write = t => sock.write(wsFrame(1, t));
  hangUp = () => { try { sock.end(wsFrame(8, Buffer.alloc(0))); } catch {} };
};
// a call the browser never answers (a --headed run with no screen to draw on, a hung page) fails loudly instead of waiting forever
const CALL_MS = 90000;
const send = (method, params = {}) => new Promise((r, j) => {
  const i = ++seq;
  const t = setTimeout(() => { delete pend[i]; j(new Error(`${browserName} did not answer ${method} in ${CALL_MS / 1000} s` + (headed ? '; --headed needs a display that is awake (run it on the presenting machine, not over ssh or in a sandbox)' : ''))); }, CALL_MS);
  pend[i] = m => { clearTimeout(t); if (m) r(m); else j(new Error(gone || 'DevTools connection closed')); };
  if (gone || !write) return pend[i](null);
  write(JSON.stringify({ id: i, method, params, ...(session && !method.startsWith('Target.') ? { sessionId: session } : {}) }));
});
// the page the browser opened, as a flat session: every later call goes to it. The way not taken first is the fallback.
{
  const ways = forced ? [how] : [how, how === 'pipe' ? 'port' : 'pipe'];
  let pg = null, why = null;
  for (const way of ways) {
    how = way; why = null;
    const last = way === ways[ways.length - 1], until = Date.now() + (last ? 60000 : 20000);
    try {
      await launch();
      while (!pg && !gone && Date.now() < until) {
        const r = await Promise.race([send('Target.getTargets'), sleep(3000).then(() => null)]).catch(() => null);
        pg = r?.result?.targetInfos?.find(t => t.type === 'page');
        if (!pg) await sleep(100);
      }
    } catch (e) { why = e.message; }
    if (pg) break;
    why = gone || why || `no page in ${last ? 60 : 20} s`;
    const old = chrome, dir = profile;
    ++gen; drop(); hangUp(); write = null; await closeChrome(old, dir);
    if (!last) console.error(`verify: DevTools over the ${way} did not come up (${why}); trying the ${ways[ways.indexOf(way) + 1]}`);
  }
  if (!pg) { console.error(`verify: ${browserName} did not start` + (headed ? ' (--headed needs a display; run it on the presenting machine)' : '') + (why ? ': ' + why : '') + `\n  browser: ${bin}`); chrome = null; profile = null; process.exit(2); }
  session = (await send('Target.attachToTarget', { targetId: pg.targetId, flatten: true })).result.sessionId;
}
const js = async (expr) => {
  const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true });
  if (r.result?.exceptionDetails) throw new Error(r.result.exceptionDetails.exception?.description || r.result.exceptionDetails.text);
  return r.result?.result?.value;
};
const shot = async (name) => {
  const r = await send('Page.captureScreenshot', { format: 'png' });
  const f = path.join(out, name + '.png');
  fs.writeFileSync(f, Buffer.from(r.result.data, 'base64'));
  return f;
};
const open = async (file) => {
  await send('Page.navigate', { url: 'about:blank' });
  await sleep(100);
  watch = file === built;
  await send('Page.navigate', { url: pathToFileURL(file).href + '#1' });
  for (let k = 0; k < 100; k++) { await sleep(100); if (await js('!!(window.deck && document.readyState === "complete")').catch(() => false)) break; }
  await sleep(300);
};
const settle = async (extra = 900) => {
  for (let k = 0; k < 80; k++) { if (!(await js('window.__3deck ? window.__3deck.state().moving : false'))) break; await sleep(100); }
  await sleep(extra);
};
await send('Page.enable'); await send('Runtime.enable'); await send('Network.enable');
await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: dpr, mobile: false });

const results = [];
const check = (name, ok, detail, ms) => {
  const skipped = ok === 'skip';
  results.push({ name, ok: skipped ? true : ok, ...(skipped ? { skipped: true } : {}), detail, ...(ms != null ? { ms } : {}) });
  console.log(`${skipped ? 'SKIP' : ok ? 'PASS' : 'FAIL'}  ${name.padEnd(9)} ${detail || ''}${ms != null ? `  [${(ms / 1000).toFixed(1)}s]` : ''}`);
};

// ---------- visual checks: calm, clear, path ----------
// All three look at the 3D picture only. Thresholds were calibrated on the demo decks; see references/qa.md.
const ENGINE = 8;   // the stage.js hook level this verify.mjs needs (window.__3deck.v)
const T = {
  calmMs: 2400,        // calm: observation window (the first frame is dropped: scene easing may still be arriving)
  calmFrames: 7,       // calm: screenshots in the window
  moverPx: 3,          // calm A: an unmanaged object that moves this many screen px (1280x720) in the window fails
  rangeLvl: 6,         // calm B: a cell 'moved' when its luminance range over the window exceeds this (0..255, after 3x3 blur)
  blobMax: 0.03,       // calm B: ...and the largest connected patch of such cells exceeds this share of the frame
  longSteps: [4, 5],   // calm C: scene seconds advanced between the compared frames (frame 7, +4 s, +9 s)
  longLvl: 16,          // calm C: luminance range over the three frames that counts as moved
  longMax: 0.04,       // calm C: largest connected patch of moved cells, share of the frame
  flickStep: 1.5,      // calm B: a step between frames counts toward a reversal above this
  flickAmp: 5,         // calm B: flicker: >= 2 direction reversals and a range above this
  flickMax: 0.010,     // calm B: flicker: share of the frame
  comfortSlack: 1.05,  // comfort: the deck's own pace limits (look.camera, from __3deck.comfort) plus rounding
  comfortAng: 63,      // comfort: hard ceiling on the view's angular speed (deg/s), whatever the pace says (lively is 60)
  comfortTr: 3.15,     // comfort: hard ceiling on camera travel, target distances per second (lively is 3)
  comfortFx: 0.63,     // comfort: hard ceiling on the subject's swing across the screen, widths per second
  comfortPitch: 80,    // comfort: view pitch beyond this tilts the horizon
  readPx: 14,          // read: smallest anchored text, px at 1280x720
  carrierArea: 0.5,    // carrier: the words of a data-on page cover at most this share of the frame (else it reads as a flat slide)
  syncMs: 400,         // sync: a callout's box may show at most this long before its first line of text
  zfight: 0.0002,     // depth: a patch decided by depth rounding bigger than this share of the frame (about 180 px) fails
  carrierCover: 0.08,  // carrier: at most this share of the words' area may be hidden by something in front
  clearMax: 0.30,      // clear: share of the subject's rectangle covered by text
  frameDetail: 10,     // frame: a cell holds scene when luminance varies by more than this across its 3x3 neighbourhood (0..255)
  frameOff: 40,        // frame: ...or its colour is this far (RGB distance) from the frame's most common colour
  framePiece: 0.003,   // frame: a connected patch smaller than this share of the frame is a speck (a star), not a thing
  frameTall: 0.35,     // frame: the scene's things together span at least this share of the frame's height (demos: 49% and up)
  dissolveMax: 0.6,    // comfort: at most this share of page turns may dissolve instead of flying, unless the scene says cuts: true
  carrierFill: 0.3,    // carrier: the box round the words covers at least this share of their board or screen...
  carrierSpan: 0.5,    // carrier: ...and reaches down at least this share of its height (else: a strip of words on a bare board)
  carrierSeen: 0.5,    // carrier: in a space, one of the station's things stands this well in the picture beside the words (shot.with)
  contrast: 3,         // contrast: the cover's and the end's words against the scene behind them (WCAG ratio, large text)
  signBehind: 0.05,    // contrast: share of a line's box with a scene sign's own lettering behind it (two texts on top of each other)
  contrastBody: 4.5,   // contrast: a smaller line (under 29 px high: 24 px type) on the ground or in the sky (WCAG ratio, body text)
  bleedStep: 10,       // bleed: a step this big (0..255) across the stage's edge, flat on both sides, is a drawn line...
  bleedRows: 0.4,      // bleed: ...when it runs along at least this share of that edge
  flatAbs: 1.5,        // path: luminance std-dev under this is flat whatever the ends look like
  flatRel: 0.35,       // path: ...or a sample whose std-dev is under this fraction of the flatter end view's
  flatBand: 0.70,      // path: ...or >70% of cells within +-flatBandW of one value, and 25 points more than either end
  flatBandW: 6,
  jump: 60,            // path: RGB distance of the average colour from the colour range of the two ends (0..441)
  jumpDetail: 0.55,    // path: ...and only when the sample's std-dev is under this fraction of the flatter end's
};
// in-page helpers: hide everything but the canvas, reduce a screenshot to a small RGB grid
const HELP = `(() => {
  if (window.__v) return;
  const st = document.createElement('style'); st.id = 'v-style'; st.setAttribute('data-3deck', ''); st.textContent = '';
  document.head.appendChild(st);
  window.__v = {
    hide(on) { st.textContent = on ? 'body > *:not(#d3-gl) { visibility: hidden !important; } #stage, #stage * { visibility: hidden !important; }' : ''; },
    noAnim(on) { st.textContent = on ? '#stage .slide, #stage .slide * { animation: none !important; transition: none !important; }' : ''; },
    async grid(b64, w, h) {
      const im = new Image(); im.src = 'data:image/jpeg;base64,' + b64; await im.decode();
      const c = document.createElement('canvas'); c.width = w; c.height = h;
      const g = c.getContext('2d', { willReadFrequently: true }); g.imageSmoothingQuality = 'high'; g.drawImage(im, 0, 0, w, h);
      const d = g.getImageData(0, 0, w, h).data, o = new Array(w * h * 3);
      for (let k = 0, j = 0; k < d.length; k += 4) { o[j++] = d[k]; o[j++] = d[k + 1]; o[j++] = d[k + 2]; }
      return o;
    }
  };
})()`;
const grab = async () => (await send('Page.captureScreenshot', { format: 'jpeg', quality: 70 })).result.data;
const gridOf = async (w, h) => js(`__v.grid(${JSON.stringify(await grab())}, ${w}, ${h})`);
const lumOf = rgb => { const o = new Array(rgb.length / 3); for (let k = 0; k < o.length; k++) o[k] = 0.299 * rgb[3 * k] + 0.587 * rgb[3 * k + 1] + 0.114 * rgb[3 * k + 2]; return o; };
const meanRGB = rgb => { const n = rgb.length / 3, m = [0, 0, 0]; for (let k = 0; k < rgb.length; k++) m[k % 3] += rgb[k] / n; return m; };
const std = a => { const m = a.reduce((x, y) => x + y, 0) / a.length; return Math.sqrt(a.reduce((x, y) => x + (y - m) ** 2, 0) / a.length); };
// the share of cells within +-w of the most common value
const bandShare = (a, w) => { const h = new Array(256).fill(0); a.forEach(v => h[Math.round(v)]++); let best = 0;
  for (let c = 0; c < 256; c++) { let s = 0; for (let k = Math.max(0, c - w); k <= Math.min(255, c + w); k++) s += h[k]; best = Math.max(best, s); } return best / a.length; };
const REG = [['upper left', 'upper', 'upper right'], ['left', 'centre', 'right'], ['lower left', 'lower', 'lower right']];
const regionOf = (diff, w, h) => {
  const sum = [[0, 0, 0], [0, 0, 0], [0, 0, 0]], cnt = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const r = Math.min(2, Math.floor(y * 3 / h)), c = Math.min(2, Math.floor(x * 3 / w)); sum[r][c] += diff[y * w + x]; cnt[r][c]++; }
  let best = [0, 0, -1]; for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) { const m = sum[r][c] / cnt[r][c]; if (m > best[2]) best = [r, c, m]; }
  return REG[best[0]][best[1]];
};
const zname = (meta, a) => a.kind === 'cover' ? 'cover' : `zone ${(meta.zones[a.zone] || {}).label || a.zone + 1}`;

// calm: ambient motion is small. Two parts, measured together over 2.4 s with the idle drift off and api.motion.spin and along frozen:
//  A  scene-graph audit: every visible object that moves by itself (not through api.motion or kit.walkPath) is named, with where it is
//     on screen and how far it travels (stage.js __3deck.audit)
//  B  pixels: 7 frames, 3D only, 160x90, 3x3 blur. Catches what is not a transform: shader motion (sliding water bands), lights that blink
//  C  scene time 4 s and 9 s later: slow but wide shader motion. B and C sample one moment, so a zone fails on them only when a
//     second look 1.7 s later fails too
const grid3 = (a, w, h) => {
  const o = new Array(a.length);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let s = 0, n = 0;
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) if (x + i >= 0 && x + i < w && y + j >= 0 && y + j < h) { s += a[(y + j) * w + x + i]; n++; }
    o[y * w + x] = s / n; }
  return o;
};
const largest = (mask, w, h) => {   // biggest 4-connected blob in a boolean mask, as a share of the frame
  const seen = new Uint8Array(mask.length); let best = 0;
  for (let i = 0; i < mask.length; i++) { if (!mask[i] || seen[i]) continue; let n = 0; const st = [i]; seen[i] = 1;
    while (st.length) { const j = st.pop(); n++; const x = j % w, y = (j / w) | 0;
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const xx = x + dx, yy = y + dy; if (xx < 0 || yy < 0 || xx >= w || yy >= h) continue; const q = yy * w + xx; if (mask[q] && !seen[q]) { seen[q] = 1; st.push(q); } } }
    best = Math.max(best, n); }
  return best / mask.length;
};
const pixelStats = (frames, w, h) => {
  const G = frames.map(f => grid3(f, w, h)), n = G[0].length, R = new Array(n), rev = new Array(n).fill(0), amp = new Array(n).fill(0);
  for (let i = 0; i < n; i++) {
    let lo = 1e9, hi = -1e9, last = 0, r = 0;
    for (let k = 0; k < G.length; k++) { const v = G[k][i]; lo = Math.min(lo, v); hi = Math.max(hi, v);
      if (k) { const d = v - G[k - 1][i]; if (Math.abs(d) > T.flickStep) { const sg = d > 0 ? 1 : -1; if (last && sg !== last) r++; last = sg; } } }
    R[i] = hi - lo; rev[i] = r; amp[i] = hi - lo;
  }
  const out = { R, rev };
  out.share = th => R.filter(v => v > th).length / n;
  out.blob = th => largest(R.map(v => v > th), w, h);
  out.flick = rev.map((r, i) => r >= 2 && amp[i] > T.flickAmp);
  out.flickShare = out.flick.filter(Boolean).length / n;
  out.flickBlob = largest(out.flick, w, h);
  return out;
};
async function calmCheck(meta, targets) {
  const t0 = Date.now(), W = 160, H = 90, bad = [], rows = [], seenObj = new Map();
  await js(HELP); await js('__v.hide(true); __3deck.freezeSpin && __3deck.freezeSpin(true)');
  // one look at the zone: B over 2.4 s of real time, then C over 9 s of scene time; returns what crossed a limit
  const look = async (k, label, audit) => {
    if (audit) await js(`window.__v.aud = __3deck.audit(${T.calmMs}, 11); 0`);
    const shots = [], t1 = Date.now();
    for (let f = 0; f < T.calmFrames; f++) {
      const due = t1 + f * T.calmMs / (T.calmFrames - 1);
      await sleep(Math.max(0, due - Date.now()));
      shots.push(await grab());
    }
    const frames = []; for (const g of shots) frames.push(lumOf(await js(`__v.grid(${JSON.stringify(g)}, ${W}, ${H})`)));
    const aud = audit ? await js('window.__v.aud') : [];
    // C: scene time 4 s and 9 s later, without waiting: a large shader motion that is slow but wide shows up here
    const longF = [frames[frames.length - 1]];
    for (const sec of T.longSteps) { await js(`__3deck.advance(${sec})`); await sleep(220); longF.push(lumOf(await js(`__v.grid(${JSON.stringify(await grab())}, ${W}, ${H})`))); }
    const G3 = longF.map(f => grid3(f, W, H)), R3 = G3[0].map((_, i) => Math.max(...G3.map(g => g[i])) - Math.min(...G3.map(g => g[i])));
    const longBlob = largest(R3.map(v => v > T.longLvl), W, H), st = pixelStats(frames.slice(1), W, H), msgs = [];
    if (process.env.VERIFY_DEBUG) fs.writeFileSync(path.join(out, `calm-${k + 1}${audit ? '' : 'b'}.json`), JSON.stringify({ frames, aud, longF }));
    if (longBlob > T.longMax) msgs.push(`${label} (slide ${k + 1}): the ${regionOf(R3.map(v => +(v > T.longLvl)), W, H)} keeps changing over ~${T.longSteps.reduce((a, b) => a + b, 0)} s of scene time (patch ${(longBlob * 100).toFixed(0)}% of the frame): a shader moves a large area too far; keep shader motion of large areas under about 0.5 units with periods over 8 s (pitfalls.md)`);
    // B: pixels
    const sh = st.share(T.rangeLvl), blob = st.blob(T.rangeLvl), fl = st.flickShare, reg = mask => regionOf(mask.map(v => +v), W, H);
    if (blob > T.blobMax) msgs.push(`${label} (slide ${k + 1}): a ${(blob * 100).toFixed(0)}% patch of the picture, in the ${reg(st.R.map(v => v > T.rangeLvl))}, drifts by more than ${T.rangeLvl} levels in ${(T.calmMs / 1000).toFixed(1)} s with nothing in the scene graph moving it: shader motion (sliding water or cloud bands, a light that fades). Slow it so edges move under about 0.5 units and periods are over 8 s`);
    if (fl > T.flickMax) msgs.push(`${label} (slide ${k + 1}): something blinks faster than once every 3 s, in the ${reg(st.flick)} (${(fl * 100).toFixed(1)}% of the frame): a light or glow flickers. Use api.motion.pulse with period >= 3 s and amp <= 0.15`);
    return { aud, msgs, row: `long ${(longBlob * 100).toFixed(1)}%, range>${T.rangeLvl} ${(sh * 100).toFixed(1)}% (blob ${(blob * 100).toFixed(1)}%), flicker ${(fl * 100).toFixed(1)}%` };
  };
  for (const k of targets) {
    await js(`__3deck.seek(${k}, ${k}, 1); deck.go(${k}); __3deck.release(); __3deck.drift(false)`);
    await sleep(1200);      // scene-side easing (lights, exposure) arrives
    const label = zname(meta, meta.at[k]), one = await look(k, label, true);
    // A: named movers
    const movers = one.aud.filter(a => a.px > T.moverPx);
    for (const m of movers) {
      const key = m.id || (m.name + '|' + (m.at || []).join(',')); const prev = seenObj.get(key);
      if (!prev || prev.px < m.px) seenObj.set(key, { ...m, label, slide: k + 1 });
    }
    // B and C sample one moment of the motion. Slow, lawful motion (a pulse caught across its peak and its trough, near grass in
    // the wind at its steepest, beads running down a line) can cross a limit in one window and not the next; a fast blink or a
    // wide sliding shader crosses it in every window. A limit counts when a second look, 1.7 s later, crosses it too.
    let row = `${label}: ${movers.length} movers, ${one.row}`, msgs = one.msgs;
    if (msgs.length) { await sleep(1700); const two = await look(k, label, false); msgs = two.msgs; row += `; again: ${two.row}`; }
    rows.push(row); bad.push(...msgs);
  }
  const FIX = { sway: 'it swings back and forth by hand: use api.motion.sway(obj, { axis, amp, speed }) (amp <= 0.03 rad)', bob: 'it bobs up and down by hand: use api.motion.bob(obj, { amp })',
    turn: 'it turns by hand: for a continuous turn use api.motion.spin(obj, { axis, speed }) (speed <= 1.2 rad/s), for a swing back and forth api.motion.sway(obj, { axis, amp, speed }) (amp <= 0.03 rad)',
    travel: 'it travels by hand: use api.motion.along(obj, points, speed) for things, kit.walkPath(person, points) for people',
    breathe: 'its scale changes by hand: use api.motion.breathe(obj) (at most 1%)' };
  for (const m of seenObj.values()) {
    const where = regionOf2(m.cx, m.cy), amount = m.kind === 'sway' || m.kind === 'turn' ? `${m.deg} deg` : `${m.move} units`;
    bad.push(`${m.label} (slide ${m.slide}): "${m.name}" at world (${(m.at || []).join(', ')}), size ${m.size}, moves ${m.px > 500 ? '500+' : m.px} px (${where}, ${amount} in ${(T.calmMs / 1000).toFixed(1)} s) - ${FIX[m.kind]}`);
  }
  if (process.env.VERIFY_DEBUG) console.log('  calm rows:', rows.join(' | '));
  await js('__3deck.drift(true); __v.hide(false); __3deck.freezeSpin && __3deck.freezeSpin(false)');
  check('calm', !bad.length, bad.length ? bad.join(' | ') : `drift off, spin and along frozen, 7 frames over ${T.calmMs / 1000} s + scene-graph audit: ${rows.join('; ')}`, Date.now() - t0);
}
const regionOf2 = (cx, cy) => REG[Math.min(2, Math.max(0, Math.floor(cy * 3)))][Math.min(2, Math.max(0, Math.floor(cx * 3)))];

// clear: after revealing every build step, the subject's rectangle must not sit under text
// contrast: the cover, the end and a page's own title (h1/h2 not on a carrier) stand on the scene with no card. For each line of those words, the letters' colour
// against what is behind them, stretch by stretch about two letters wide (the shade stage.js lays under them included, the letters themselves hidden);
// the worst line per slide must reach T.contrast. Text shadows are not counted: they help, they are not a floor.
async function contrastCheck(meta) {
  const t0 = Date.now(), bad = [], rows = [], W = 320, H = 180;
  const full = (meta.at || []).map((a, k) => [a, k]).filter(([a]) => a.kind === 'cover' || a.kind === 'end').map(([, k]) => k);
  // and the own title (h1/h2 straight under the slide, not on a carrier) of every other page: it stands on the scene too
  const titled = (await js(`deck.slides.map((sl, k) => sl.querySelector(':scope > h1, :scope > h2') ? k : -1).filter(k => k >= 0)`)).filter(k => !full.includes(k));
  // and words printed on the ground or written in the sky: no board behind them either
  const bare = await js(`deck.slides.map((sl, k) => sl.querySelector('.d3-skin-floor, .d3-skin-sky') ? k : -1).filter(k => k >= 0)`);
  const ks = [...new Set(full.concat(titled, bare))].sort((a, b) => a - b);
  if (!ks.length) return check('contrast', 'skip', 'no cover, end, bare title or words on the ground or sky', Date.now() - t0);
  await js(HELP);
  for (const k of ks) {
    await js(`__3deck.seek(${k}, ${k}, 1); deck.go(${k}); (() => { const sl = deck.slides[${k}]; while (sl._s < sl._max) deck.next(); })()`);
    await settle(1300);
    // let any entrance (a leaning crawl) finish, then the stage's own shade fit (stage.js shadeFit) run
    await js(`Promise.all(deck.slides[${k}].getAnimations({ subtree: true }).filter(a => isFinite(a.effect?.getComputedTiming().endTime)).map(a => a.finished.catch(() => 0)))`);
    await settle(400);
    const lines = await js(`(() => {
      const sl = deck.slides[${k}], out = [], r = document.createRange();
      const lin = c => { c /= 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
      const roots = [], own = ${full.includes(k) ? 'sl' : "sl.querySelector(':scope > h1, :scope > h2')"};
      if (own) roots.push([own, '[data-3deck], .foot, .glass, .card, [data-on], [data-at]']);
      sl.querySelectorAll('.d3-skin-floor, .d3-skin-sky').forEach(e => roots.push([e, '[data-3deck]']));
      for (const [root, skipSel] of roots) for (let tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), n; (n = tw.nextNode());) {
        const e = n.parentElement;
        if (!n.nodeValue.trim() || e.closest(skipSel)) continue;
        const cs = getComputedStyle(e), m = cs.color.match(/[\\d.]+/g).map(Number);
        if (m.length > 3 && m[3] < 0.05) continue;
        r.selectNodeContents(n);
        for (const q of r.getClientRects()) if (q.width > 4 && q.height > 4)
          out.push({ x0: q.left / innerWidth, y0: q.top / innerHeight, x1: q.right / innerWidth, y1: q.bottom / innerHeight,
            L: 0.2126 * lin(m[0]) + 0.7152 * lin(m[1]) + 0.0722 * lin(m[2]), t: n.nodeValue.trim().slice(0, 14), bare: !!e.closest('.d3-skin-floor, .d3-skin-sky'), big: q.height >= 29 });
      }
      return out;
    })()`);
    // a sign in the scene right behind the words: two texts on top of each other, however good the contrast
    const behind = await js(`__3deck.signsBehind(${JSON.stringify(lines)})`);
    const sg = behind.map((b, n) => b && { ...b, t: lines[n].t }).filter(b => b && b.share >= T.signBehind).sort((a, b) => b.share - a.share)[0];
    if (process.env.VERIFY_DEBUG) console.log(`  signs behind, slide ${k + 1}:`, JSON.stringify(behind.filter(Boolean)));
    if (sg) bad.push(`slide ${k + 1}: the scene's sign "${sg.text}" stands right behind "${sg.t}": two texts on top of each other. Move the sign, or turn the view so that it stands beside the words`);
    await js(`document.getElementById('v-style').textContent = '#stage .slide * { color: transparent !important; -webkit-text-fill-color: transparent !important; text-shadow: none !important; }'`);
    await sleep(120);
    const rgb = await gridOf(W, H);
    await js(`document.getElementById('v-style').textContent = ''`);
    const lin = c => { c /= 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
    let worst = null;
    for (const l of lines) {
      // a line is judged by its worst stretch, about two letters wide, not by its mean: half a title over a white machine
      // reads as half a title, however dark the wall under the other half
      const ya = Math.floor(l.y0 * H), yb = Math.min(H - 1, Math.floor(l.y1 * H)), xa = Math.floor(l.x0 * W), xb = Math.min(W - 1, Math.floor(l.x1 * W));
      if (yb < ya || xb < xa) continue;
      const ns = Math.max(1, Math.round((xb - xa + 1) / (1.6 * (yb - ya + 1)))), S = new Array(ns).fill(0), N = new Array(ns).fill(0);
      for (let y = ya; y <= yb; y++)
        for (let x = xa; x <= xb; x++) {
          const j = 3 * (y * W + x), si = Math.min(ns - 1, Math.floor((x - xa) * ns / (xb - xa + 1)));
          S[si] += 0.2126 * lin(rgb[j]) + 0.7152 * lin(rgb[j + 1]) + 0.0722 * lin(rgb[j + 2]); N[si]++;
        }
      // words on the ground or in the sky are body text as often as titles: a line under T.bigLine px high needs the body ratio
      const want = l.bare && !l.big ? T.contrastBody : T.contrast;
      for (let si = 0; si < ns; si++) {
        if (!N[si]) continue;
        const B = S[si] / N[si], ratio = (Math.max(B, l.L) + 0.05) / (Math.min(B, l.L) + 0.05);
        if (!worst || ratio / want < worst.ratio / worst.want) worst = { ratio, want, t: l.t, bare: l.bare };
      }
    }
    if (!worst) continue;
    rows.push(`${k + 1}:${worst.ratio.toFixed(1)}`);
    if (worst.ratio < worst.want) bad.push(`slide ${k + 1}: "${worst.t}" stands at ${worst.ratio.toFixed(1)}:1 against the scene behind it (want ${worst.want}:1). ${worst.bare ? 'Words on the ground or in the sky: set them on paving or a floor inlay (in a space, a floor on the path instead of the lawn), or put the page on a board' : full.includes(k) ? 'Turn the camera of the cover or end to a darker part of the scene' : 'Put the title on a carrier, or turn the view to a darker part of the scene'}, or give that line a lighter colour`);
  }
  await js('__3deck.release()');
  check('contrast', !bad.length, bad.length ? bad.join(' | ') : `words standing on the scene (cover, end, bare titles, words on the ground or sky) stand clear of it (worst line per slide: ${rows.join(' ')})`, Date.now() - t0);
}

async function clearCheck(meta) {
  const t0 = Date.now(), bad = [], rows = []; let have = 0;
  await js(HELP); await js('__v.noAnim(true)');
  for (let k = 0; k < meta.n; k++) {
    const r = await js(`(async () => {
      __3deck.seek(${k}, ${k}, 1); deck.go(${k});
      const sl = deck.slides[${k}]; while (sl._s < sl._max) deck.next();
      await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
      const s = __3deck.subject(); if (!s) return null;
      const x0 = Math.max(0, s.x), y0 = Math.max(0, s.y), x1 = Math.min(innerWidth, s.x + s.w), y1 = Math.min(innerHeight, s.y + s.h);
      if (x1 - x0 < 1 || y1 - y0 < 1) return { off: true, subject: s };
      // cards by their box; bare text by the lines it actually fills (a <p> box is as wide as its column, its words are not)
      const live = e => !e.closest('[data-3deck], [data-on], [data-at]');   // text anchored to a surface is not 'in front of' its own subject
      const rects = [...sl.querySelectorAll('.glass, .card')].filter(live).map(e => e.getBoundingClientRect());
      for (const e of [...sl.querySelectorAll('h1, h2, p, ul, ol, table')].filter(live)) {
        const tw = document.createTreeWalker(e, NodeFilter.SHOW_TEXT);
        for (let n; (n = tw.nextNode());) { if (!n.nodeValue.trim()) continue; const r = document.createRange(); r.selectNodeContents(n); rects.push(...r.getClientRects()); }
      }
      for (let k = rects.length; k--;) if (!(rects[k].width > 2 && rects[k].height > 2)) rects.splice(k, 1);
      let hit = 0, N = 40;
      for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
        const px = x0 + (i + 0.5) / N * (x1 - x0), py = y0 + (j + 0.5) / N * (y1 - y0);
        if (rects.some(q => px >= q.left && px <= q.right && py >= q.top && py <= q.bottom)) hit++;
      }
      return { cover: hit / (N * N), subject: s };
    })()`);
    if (!r) continue;
    have++;
    if (r.off) { rows.push(`${k + 1}:off-screen`); continue; }
    rows.push(`${k + 1}:${Math.round(r.cover * 100)}%`);
    if (r.cover > T.clearMax) bad.push(`slide ${k + 1}: text covers ${Math.round(r.cover * 100)}% of the subject (limit ${T.clearMax * 100}%)`);
  }
  await js('__v.noAnim(false); __3deck.release()');
  const ms = Date.now() - t0;
  if (!have) check('clear', 'skip', 'this scene gives no subject (view(at).subject = {x,y,z,r}); see references/scene-contract.md', ms);
  else check('clear', !bad.length, bad.length ? bad.join(' | ') : `${have}/${meta.n} slides have a subject, none under text: ${rows.join(' ')}`, ms);
}

// frame: every slide shows a world, not a dark or bare screen with a thin strip of scene across it. With every build step revealed,
// the 3D picture alone is reduced to a W x H grid. A cell holds scene when the picture has detail there (luminance varies across its
// 3x3 neighbourhood) or its colour stands off the frame's most common colour (the background, the sky, a bare floor). Connected
// patches of such cells that are big enough to be a thing (not a star or a speck) are kept, and the height they span together is
// how tall the scene stands in the frame. A line of small objects far off, or a horizon with nothing near, stays a thin strip.
// Words printed on the floor or the ground are paint on it, and words written across the sky stand over the place: either is a
// thing in the place like a board or a screen, so the face they lie on counts as scene, though the shot hides the words and the
// bare ground or sky under them looks empty.
async function frameCheck(meta) {
  const t0 = Date.now(), W = 160, H = 90, n = W * H, bad = [], rows = [];
  await js(HELP); await js('__v.noAnim(true)');
  for (let k = 0; k < meta.n; k++) {
    await js(`(async () => { __3deck.seek(${k}, ${k}, 1); deck.go(${k}); const sl = deck.slides[${k}]; while (sl._s < sl._max) deck.next();
      await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, 250)))); })()`);
    await js('__v.hide(true)'); await sleep(60);
    const rgb = await gridOf(W, H);
    await js('__v.hide(false)');
    const lum = lumOf(rgb);
    const marks = await js(`(window.__3deckAnchor && __3deckAnchor.items ? __3deckAnchor.items() : []).filter(i => i.k === ${k} && i.info && i.info.alpha > 0.5 && i.info.face && !i.info.behind && /d3-skin-(floor|sky)/.test(i.el.className))
      .map(i => { const q = i.info.face, xs = [q[0], q[2], q[4], q[6]], ys = [q[1], q[3], q[5], q[7]]; return [Math.min(...xs) / innerWidth, Math.min(...ys) / innerHeight, Math.max(...xs) / innerWidth, Math.max(...ys) / innerHeight]; })`) || [];
    // the most common colour: 8 levels a channel, the fullest bin's mean
    const bins = new Map(); for (let i = 0; i < n; i++) { const key = (rgb[3 * i] >> 5) * 64 + (rgb[3 * i + 1] >> 5) * 8 + (rgb[3 * i + 2] >> 5); const b = bins.get(key) || [0, 0, 0, 0]; b[0]++; b[1] += rgb[3 * i]; b[2] += rgb[3 * i + 1]; b[3] += rgb[3 * i + 2]; bins.set(key, b); }
    let top = [0]; for (const b of bins.values()) if (b[0] > top[0]) top = b;
    const mode = [top[1] / top[0], top[2] / top[0], top[3] / top[0]], filled = new Array(n).fill(false);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const i = y * W + x; let lo = 1e9, hi = -1e9;
      for (let j = -1; j <= 1; j++) for (let ii = -1; ii <= 1; ii++) { const xx = x + ii, yy = y + j; if (xx < 0 || yy < 0 || xx >= W || yy >= H) continue; const v = lum[yy * W + xx]; lo = Math.min(lo, v); hi = Math.max(hi, v); }
      filled[i] = hi - lo > T.frameDetail || Math.hypot(rgb[3 * i] - mode[0], rgb[3 * i + 1] - mode[1], rgb[3 * i + 2] - mode[2]) > T.frameOff
        || marks.some(m => (x + 0.5) / W >= m[0] && (x + 0.5) / W <= m[2] && (y + 0.5) / H >= m[1] && (y + 0.5) / H <= m[3]);
    }
    let y0 = H, y1 = -1; const seen = new Uint8Array(n);
    for (let i = 0; i < n; i++) { if (!filled[i] || seen[i]) continue; const st = [i], got = []; seen[i] = 1;
      while (st.length) { const j = st.pop(); got.push(j); const x = j % W, y = (j / W) | 0;
        for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const xx = x + dx, yy = y + dy; if (xx < 0 || yy < 0 || xx >= W || yy >= H) continue; const q = yy * W + xx; if (filled[q] && !seen[q]) { seen[q] = 1; st.push(q); } } }
      if (got.length < n * T.framePiece) continue;
      for (const j of got) { const y = (j / W) | 0; y0 = Math.min(y0, y); y1 = Math.max(y1, y); } }
    const tall = y1 >= y0 ? (y1 - y0 + 1) / H : 0;
    rows.push(`${k + 1}:${Math.round(tall * 100)}%`);
    if (tall < T.frameTall) bad.push(`slide ${k + 1}: the scene stands only ${Math.round(tall * 100)}% of the frame's height`);
  }
  await js('__v.noAnim(false); __3deck.release()');
  check('frame', !bad.length, bad.length ? bad.join(' | ') + ` (limit ${Math.round(T.frameTall * 100)}%): a thin strip of small things across an empty frame. Bring the view closer, so the page's subject fills a good part of the frame, make the objects bigger, or give the place more around them (a floor, walls, a skyline)` : `every slide shows the scene standing at least ${Math.round(T.frameTall * 100)}% of the frame's height (${rows.join(' ')})`, Date.now() - t0);
}

// path: camera moves must not pass through a wall or jump. Every frame is judged against the move's own two end
// views, so a scene that is dark or flat everywhere (deep space) is not punished: a sample fails only when it is
// much flatter than both ends, or its average colour sits far off the colours of both ends.
async function pathCheck(meta, moves) {
  const t0 = Date.now(), W = 64, H = 36, bad = []; let samples = 0;
  await js(HELP); await js('__v.hide(true)');
  const endCache = {};
  const stats = rgb => { const l = lumOf(rgb); return { m: meanRGB(rgb), sd: std(l), band: bandShare(l, T.flatBandW) }; };
  const endOf = async k => endCache[k] ||= (await js(`__3deck.seek(${k}, ${k}, 1)`), await sleep(220), stats(await gridOf(W, H)));
  const dist = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
  // distance from point p to the segment between colours a and b
  const segDist = (p, a, b) => { const ab = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], ap = [p[0] - a[0], p[1] - a[1], p[2] - a[2]];
    const L = ab[0] ** 2 + ab[1] ** 2 + ab[2] ** 2, u = L ? Math.max(0, Math.min(1, (ap[0] * ab[0] + ap[1] * ab[1] + ap[2] * ab[2]) / L)) : 0;
    return dist(p, [a[0] + ab[0] * u, a[1] + ab[1] * u, a[2] + ab[2] * u]); };
  for (const [a, b] of moves) {
    const name = `${meta.at[a].kind === 'cover' ? 'cover' : 'slide ' + (a + 1)} -> ${meta.at[b].kind === 'end' ? 'end' : 'slide ' + (b + 1)}`;
    const e0 = await endOf(a), e1 = await endOf(b), sdEnd = Math.min(e0.sd, e1.sd), bandEnd = Math.max(e0.band, e1.band);
    for (const t of [0.25, 0.5, 0.75]) {
      await js(`__3deck.seek(${a}, ${b}, ${t})`); await sleep(220);
      const s = stats(await gridOf(W, H)); samples++;
      const off = segDist(s.m, e0.m, e1.m), flatRel = s.sd / Math.max(sdEnd, 1);
      if (process.env.VERIFY_DEBUG) console.log(`  path ${name} t=${t} std=${s.sd.toFixed(1)} (ends ${e0.sd.toFixed(1)}/${e1.sd.toFixed(1)}) band=${s.band.toFixed(2)} (ends ${e0.band.toFixed(2)}/${e1.band.toFixed(2)}) colourOff=${off.toFixed(0)}`);
      const why = [];
      if (s.sd < T.flatAbs || flatRel < T.flatRel) why.push(`flat (std ${s.sd.toFixed(1)} vs ${sdEnd.toFixed(1)} at the ends)`);
      else if (s.band > T.flatBand && s.band > bandEnd + 0.25) why.push(`nearly flat (${Math.round(s.band * 100)}% of cells in one band, ends ${Math.round(bandEnd * 100)}%)`);
      // a colour far from both ends counts only with less detail than the flatter end: a wall seen up close is
      // plain, while a pan past other things in the room (wood, a screen) between two white boards is not
      if (off > T.jump && s.sd < sdEnd * T.jumpDetail) why.push(`average colour is ${Math.round(off)} away from both ends, with less detail (std ${s.sd.toFixed(1)} vs ${sdEnd.toFixed(1)})`);
      if (why.length) bad.push(`${name} t=${t}: ${why.join(', ')}`);
    }
  }
  await js('__3deck.release(); __v.hide(false)');
  check('path', !bad.length, bad.length ? bad.join(' | ') : `${moves.length} moves, ${samples} samples, all continuous`, Date.now() - t0);
}

// bleed: the stage (1280x720, where the words are laid out) is fitted into the window; on a window of another shape the camera
// shows more of the scene round it (stage.js). Nothing drawn for the stage may stop at its edge: a shade, a plate or a tint
// cut off there draws a hard line down (or across) the picture. On a 21:9 and a 4:3 window, every slide at rest: along each
// stage edge, the picture just outside and just inside is compared; a step of T.bleedStep or more that is flat on both sides
// and runs along T.bleedRows of the edge fails. Words (not the engine's own) outside the stage fail too.
async function bleedCheck(meta) {
  const t0 = Date.now(), bad = [], sizes = [[1920, 820, '21:9'], [1024, 768, '4:3']];
  await js(HELP);
  for (const [vw, vh, name] of sizes) {
    await send('Emulation.setDeviceMetricsOverride', { width: vw, height: vh, deviceScaleFactor: 1, mobile: false });
    await settle(500);
    const gw = Math.round(vw / 4), gh = Math.round(vh / 4);
    for (let k = 0; k < meta.n; k++) {
      await js(`__3deck.seek(${k}, ${k}, 1); deck.go(${k}); (() => { const sl = deck.slides[${k}]; while (sl._s < sl._max) deck.next(); })()`);
      await settle(400);
      await js(`Promise.all(deck.slides[${k}].getAnimations({ subtree: true }).filter(a => isFinite(a.effect?.getComputedTiming().endTime)).map(a => a.finished.catch(() => 0)))`);
      await sleep(150);
      const info = await js(`(() => {
        const r = document.getElementById('stage').getBoundingClientRect(), out = [], rg = document.createRange();
        for (let tw = document.createTreeWalker(deck.slides[${k}], NodeFilter.SHOW_TEXT), n; (n = tw.nextNode());) {
          if (!n.nodeValue.trim() || n.parentElement.closest('[data-3deck]')) continue;
          const cs = getComputedStyle(n.parentElement); if (cs.visibility === 'hidden' || +cs.opacity < 0.05) continue;
          rg.selectNodeContents(n);
          for (const q of rg.getClientRects()) if (q.width > 2 && (q.left < r.left - 4 || q.right > r.right + 4 || q.top < r.top - 4 || q.bottom > r.bottom + 4)) { out.push(n.nodeValue.trim().slice(0, 16)); break; }
        }
        return { l: r.left, r: r.right, t: r.top, b: r.bottom, out };
      })()`);
      if (info.out.length) bad.push(`${name} slide ${k + 1}: words outside the stage ("${info.out[0]}")`);
      const L0 = lumOf(await gridOf(gw, gh));
      // one stage edge: e = its position in grid cells, vertical (a side) or not (top or bottom); a run of cells along it
      const edge = (L, e, vertical, from, to, side) => {
        const at = (x, y) => L[Math.max(0, Math.min(gh - 1, y)) * gw + Math.max(0, Math.min(gw - 1, x))];
        const c = Math.round(e), o = side, rows = [];
        if (vertical ? (c < 4 || c > gw - 5) : (c < 4 || c > gh - 5)) return 0;
        for (let i = Math.ceil(from); i <= Math.floor(to); i++) {
          const p = d => vertical ? at(c + d, i) : at(i, c + d);
          const a1 = p(-2 * o), a2 = p(-4 * o), b1 = p(2 * o), b2 = p(4 * o);
          rows.push(Math.abs(a1 - b1) >= T.bleedStep && Math.abs(a1 - a2) < T.bleedStep / 2.5 && Math.abs(b1 - b2) < T.bleedStep / 2.5 ? Math.sign(b1 - a1) : 0);
        }
        const up = rows.filter(v => v > 0).length, dn = rows.filter(v => v < 0).length;
        return rows.length ? Math.max(up, dn) / rows.length : 0;
      };
      const g = 0.25, ys = [info.t * g, info.b * g], xs = [info.l * g, info.r * g];
      const sides = [];
      if (info.l > 8) sides.push(['left', xs[0], true, ys, 1], ['right', xs[1], true, ys, -1]);
      if (info.t > 8) sides.push(['top', ys[0], false, xs, 1], ['bottom', ys[1], false, xs, -1]);
      let hits = sides.filter(([, e, v, r, o]) => edge(L0, e, v, r[0], r[1], o) >= T.bleedRows);
      // a line that is there in the 3D picture alone is the scene's own (a building's edge that happens to fall on the stage's)
      if (hits.length) {
        await js('__v.hide(true)'); await sleep(60);
        const L3 = lumOf(await gridOf(gw, gh));
        await js('__v.hide(false)');
        hits = hits.filter(([, e, v, r, o]) => edge(L3, e, v, r[0], r[1], o) < T.bleedRows / 2);
      }
      hits = hits.map(h => h[0]);
      if (hits.length) bad.push(`${name} slide ${k + 1}: a line is drawn along the stage's ${hits.join(' and ')} edge (something sized to the stage, a shade or a plate, stops there instead of running on to the window's edge)`);
    }
  }
  await send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: dpr, mobile: false });
  await settle(500);
  await js('__3deck.release()');
  check('bleed', !bad.length, bad.length ? bad.join(' | ') : `on 21:9 and 4:3 windows the scene runs on past the stage with no line at its edge, and every word stays on the stage (${meta.n} slides each)`, Date.now() - t0);
}

async function visual(meta, film) {
  const at = meta.at || [];
  const skipped = n => skip.has(n) ? (check(n, 'skip', byOnly.has(n) ? 'not asked for by --only' : 'left out by --skip'), true) : false;
  const pages = at.map((a, k) => [a, k]).filter(([a]) => a.kind === 'page' && a.zone >= 0);
  const zoneFirst = [...new Set(pages.map(([a]) => a.zone))].map(z => pages.find(([a]) => a.zone === z)[1]);
  if (!meta.ok3d) { for (const n of VISUAL) skipped(n) || check(n, 'skip', `3D did not start: ${meta.why}`); return; }
  if (!skipped('calm')) await calmCheck(meta, [0, ...zoneFirst]);
  if (!skipped('depth')) await depthCheck(meta);
  if (!skipped('clear')) await clearCheck(meta);
  if (!skipped('frame')) await frameCheck(meta);
  if (!skipped('contrast')) await contrastCheck(meta);
  if (!skipped('bleed')) await bleedCheck(meta);
  if (!skipped('path')) {
    const seq = [0, ...zoneFirst, meta.n - 1].filter((k, i, a) => a.indexOf(k) === i);
    const moves = []; for (let i = 0; i + 1 < seq.length; i++) moves.push([seq[i], seq[i + 1]]);
    if (film && !moves.some(m => m[0] === film[0] && m[1] === film[1])) moves.push(film);
    await pathCheck(meta, moves);
  }
  if (!skipped('comfort')) await comfortCheck(meta);
  if (!skipped('place')) await placeCheck(meta);
  if (!skipped('read') || !skipped('carrier')) await readCheck(meta, skipped);
  if (!skipped('sync')) await syncCheck(meta);
  if (!skipped('focus')) await focusCheck(meta);
  await js('deck.go(0)'); await settle(300);
}

// sync: an arriving page's callout boxes come in with their words. Arrive at up to 4 callout pages from the page before and
// time, frame by frame, when each callout (no build step) passes half opacity and when its first line of text does. A box
// that shows more than T.syncMs before its words hangs empty while the camera is still flying.
async function syncCheck(meta) {
  const t0 = Date.now();
  const ks = (await js(`deck.slides.map((s, k) => k > 0 && s.querySelector('[data-at]:not([data-step])') ? k : -1).filter(k => k > 0)`)).slice(0, 4);
  if (!ks.length) return check('sync', 'skip', 'no callout page', Date.now() - t0);
  const bad = [], seen = [];
  for (const k of ks) {
    await js(`deck.go(${k - 1})`); await settle(700);
    const rows = await js(`(async () => {
      const sl = deck.slides[${k}], op = el => { let o = 1; for (let n = el; n && n !== sl.parentNode; n = n.parentElement) o *= +getComputedStyle(n).opacity; return o; };
      const first = e => { const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); let n; while ((n = w.nextNode())) if (n.nodeValue.trim()) return n.parentElement; return e; };
      const rows = [...sl.querySelectorAll('[data-at]:not([data-step])')].map(e => ({ e, t: first(e), box: -1, text: -1 }));
      deck.go(${k}); const t0 = performance.now();
      await new Promise(res => { const f = () => { const t = performance.now() - t0;
        rows.forEach(r => { if (r.box < 0 && op(r.e) > 0.5) r.box = t; if (r.text < 0 && op(r.t) > 0.5) r.text = t; });
        if (t < 4500 && rows.some(r => r.box < 0 || r.text < 0)) requestAnimationFrame(f); else res(); }; f(); });
      return rows.map(r => ({ name: r.e.getAttribute('data-at'), box: Math.round(r.box), text: Math.round(r.text) }));
    })()`);
    rows.forEach(r => {
      if (r.box < 0) return;
      const lead = (r.text < 0 ? 4500 : r.text) - r.box;
      seen.push(lead);
      if (lead > T.syncMs) bad.push(`slide ${k + 1} "${r.name}": the box shows ${lead} ms before its words`);
    });
  }
  check('sync', !bad.length, bad.length ? bad.slice(0, 4).join(' | ') + ' (callouts must wait for the slide\'s hold, anchor.js)' : `${seen.length} callouts on ${ks.length} pages come in with their words (box leads by at most ${Math.max(0, ...seen)} ms)`, Date.now() - t0);
}

// focus: the words and the scene answer the pointer (stage.js focus). On up to 4 pages with linked elements, every step shown,
// with real mouse events: the pointer on each element focuses it and its cues take its values (a chart row also becomes the
// current row); the pointer on its point in the scene (when nothing of the page covers the point) focuses the same element;
// a click pins the first one through hovering elsewhere, and a click on nothing lets it go.
async function focusCheck(meta) {
  const t0 = Date.now(), bad = [], mouse = (type, x, y) => send('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' ? 'none' : 'left', clickCount: type === 'mouseMoved' ? 0 : 1 });
  const ks = (await js(`deck.slides.map((s, k) => s.querySelector('.d3-linked, [data-cue], table[data-chart]') ? k : -1).filter(k => k >= 0)`)).slice(0, 4);
  if (!ks.length) return check('focus', 'skip', 'no data-cue or data-chart in this deck', Date.now() - t0);
  let els = 0, pts = 0, covered = 0;
  const state = () => js(`({ f: __3deck.links().filter(l => l.focus).map(l => l.i)[0] ?? -1, t: __3deck.cues().target })`);
  const cur = () => js(`[...deck.slides[deck.index()].querySelectorAll('.d3-mk.cur')].map(m => [...m._tr.parentNode.children].indexOf(m._tr) + ':' + m._tr.parentNode.tagName)[0] || ''`);
  for (const k of ks) {
    await mouse('mouseMoved', 1, 1);
    await js(`deck.go(${k})`); await settle(400);
    await js(`(async () => { const sl = deck.slides[${k}]; while (sl._s < sl._max) { deck.next(); await new Promise(r => setTimeout(r, 120)); } })()`);
    await sleep(1600);
    // the words can still be arriving on a busy machine: wait (up to 5 s) until the pointer can reach every element
    let L = (await js('__3deck.links()')).slice(0, 6);
    for (let n = 0; n < 20 && L.some(l => !l.hit); n++) { await sleep(250); L = (await js('__3deck.links()')).slice(0, 6); }
    const where = l => `slide ${k + 1} "${l.text.slice(0, 24)}"`;
    if (!L.length) { bad.push(`slide ${k + 1}: data-cue names nothing the scene knows, so nothing on it can be pointed at`); continue; }
    for (const l of L) {
      if (!l.hit) { bad.push(`${where(l)}: the pointer cannot reach it (something of the page lies over it)`); continue; }
      await mouse('mouseMoved', l.hit[0], l.hit[1]); await sleep(160); els++;
      const s = await state();
      if (s.f !== l.i) { bad.push(`${where(l)}: pointing at it focuses ${s.f < 0 ? 'nothing' : 'linked element ' + s.f}`); continue; }
      for (const t of l.cue.trim().split(/\s+/).filter(Boolean)) {
        const m = /^([\w.-]+)(?::(-?\d*\.?\d+))?$/.exec(t); if (!m) continue;
        const v = m[2] == null ? 1 : +m[2], got = s.t[m[1]], beacon = !(await js(`__3deck.cues().cues.includes(${JSON.stringify(m[1])})`));
        const want = beacon ? Math.max(0, Math.min(1, v)) : v;
        if (got == null || Math.abs(got - want) > 1e-6) bad.push(`${where(l)}: focused, but cue "${m[1]}" aims at ${got} instead of ${want}`);
      }
      if (l.tag === 'tr' && !(await cur())) bad.push(`${where(l)}: focused, but its chart row is not the current one`);
    }
    for (const l of L.filter(l => l.pick)) {
      if (l.under !== 'scene') { covered++; continue; }
      await mouse('mouseMoved', l.pick[0], l.pick[1]); await sleep(160); pts++;
      const s = await state();
      if (s.f !== l.i) bad.push(`${where(l)}: pointing at its place in the scene (${l.pick[0]}, ${l.pick[1]}) focuses ${s.f < 0 ? 'nothing' : 'linked element ' + s.f}`);
    }
    // click: pin the first reachable element, wander off (to another one, then to nothing), it stays; a click on nothing lets go
    const a = L.find(l => l.hit), b = L.find(l => l.hit && l !== a);
    if (a) {
      await mouse('mouseMoved', a.hit[0], a.hit[1]); await mouse('mousePressed', a.hit[0], a.hit[1]); await mouse('mouseReleased', a.hit[0], a.hit[1]); await sleep(120);
      if (b) { await mouse('mouseMoved', b.hit[0], b.hit[1]); await sleep(160); if ((await state()).f !== b.i) bad.push(`slide ${k + 1}: with one element pinned, pointing at another does not show it`); }
      await mouse('mouseMoved', 1, 1); await sleep(160);
      if ((await state()).f !== a.i) bad.push(`${where(a)}: a click does not pin it (the focus goes when the pointer leaves)`);
      await mouse('mousePressed', 1, 1); await mouse('mouseReleased', 1, 1); await sleep(160);
      if ((await state()).f !== -1) bad.push(`slide ${k + 1}: a click on nothing does not let the pinned focus go`);
    }
  }
  await mouse('mouseMoved', 1, 1);
  check('focus', !bad.length, bad.length ? bad.slice(0, 5).join(' | ') : `${els} linked elements and ${pts} scene points on ${ks.length} pages answer the pointer; click pins and lets go${covered ? ` (${covered} points lie under the page's own words, reached from the words only)` : ''}`, Date.now() - t0);
}

// depth: z-fighting. Two faces at (nearly) the same place fight for the same depth; which one wins changes with the tiniest
// camera move, so the patch shimmers or flickers in blocks, worst on real GPUs. stage.js zfight() renders the settled view
// twice with different near planes and names the objects under each patch that changed.
async function depthCheck(meta) {
  const t0 = Date.now(), bad = [], seen = new Set(); let worst = 0;
  for (let k = 0; k < meta.n; k++) {
    const z = await js(`(async () => { __3deck.seek(${k}, ${k}, 1); deck.go(${k}); await new Promise(r => setTimeout(r, 250)); return __3deck.zfight(); })()`);
    if (!z) continue;
    for (const p of z.patches) {
      worst = Math.max(worst, p.share);
      if (p.share < T.zfight) continue;
      const at = p.hits[0] ? p.hits[0].at.join(', ') : '?', key = p.hits.map(h => h.at.map(v => Math.round(v * 2)).join(',')).join('|');
      if (seen.has(key)) continue; seen.add(key);
      const who = p.hits.length > 1 ? `two faces (colours ${p.hits.map(h => h.color).join(' and ')})` : `a face (colour ${p.hits[0] ? p.hits[0].color : '?'}) and something behind it`;
      bad.push(`slide ${k + 1}: ${who} at world (${at}) fight for the same depth over ${(p.share * 100).toFixed(2)}% of the frame (${regionOf2(p.x, p.y)}): it flickers as the camera moves. Move the flat one at least 1 cm off the face it sits on (kit planes already do), or leave one out`);
    }
  }
  await js('__3deck.release()');
  check('depth', !bad.length, bad.length ? bad.join(' | ') : `${meta.n} slides, no faces fighting for depth (largest patch ${(worst * 100).toFixed(3)}%)`, Date.now() - t0);
}

// comfort: how hard each camera move is on the eye. For every page turn, both directions, the engine's own duration for the move
// (stage.js moveDur, which also samples a scene's travel()) against the limits. A move that would need more than ~3 s dissolves instead of flying.
async function comfortCheck(meta) {
  const t0 = Date.now(), bad = [], dis = [], slow = [], n = meta.n; let moves = 0, worstAng = 0, worstTr = 0, worstFx = 0, longest = [0, ''];
  for (let k = 0; k + 1 < n; k++) for (const [a, b] of [[k, k + 1], [k + 1, k]]) {
    const c = await js(`JSON.stringify(__3deck.comfort(${a}, ${b}))`).then(JSON.parse), pair = `${a + 1}->${b + 1}`; moves++;
    if (c.dissolve) { dis.push(pair); continue; }
    worstAng = Math.max(worstAng, c.ang); worstTr = Math.max(worstTr, c.tr); worstFx = Math.max(worstFx, c.fx);
    if (c.dur > longest[0]) longest = [c.dur, pair];
    const L = c.limits || {}, lim = (v, hard) => Math.round(Math.min(hard, (v || hard) * T.comfortSlack) * 100) / 100;
    const la = lim(L.ang, T.comfortAng), lt = lim(L.tr, T.comfortTr), lf = lim(L.fx, T.comfortFx);
    if (c.ang > la) bad.push(`slides ${pair}: the view turns up to ${c.ang} deg/s (limit ${la})`);
    if (c.tr > lt) bad.push(`slides ${pair}: the camera travels ${c.tr} target-distances/s (limit ${lt})`);
    if (c.fx > lf) bad.push(`slides ${pair}: the subject swings across the screen at ${c.fx} widths/s (limit ${lf})`);
    if (c.pitch > T.comfortPitch) bad.push(`slides ${pair}: pitch reaches ${c.pitch} deg, the horizon would tilt or flip (limit ${T.comfortPitch})`);
    if (c.dur > 2500) slow.push(`${pair} ${(c.dur / 1000).toFixed(1)} s`);
  }
  const dd = [...new Set(dis.map(p => p.split('->').map(Number).sort((x, y) => x - y).join('-')))];
  // the camera flying between the pages is the point of the deck; a scene whose places lie so far apart that most turns fade
  // out and in has lost it
  const share = n > 1 ? dd.length / (n - 1) : 0, cuts = await js('!!(window.__3deck && __3deck.cuts)');
  if (share > T.dissolveMax && !cuts) bad.push(`${dd.length} of ${n - 1} page turns dissolve instead of flying (${dd.join(', ')}; limit ${Math.round(T.dissolveMax * 100)}%): the places are too far apart or face too far round. Bring the stations closer, or put a chapter's pages on one object or side by side, so most turns are a short move (references/scene-contract.md, Travel limits). A scene that hops between separate places on purpose (a map and its levels) says so with cuts: true`);
  check('comfort', !bad.length, bad.length ? bad.join(' | ') : `${moves} moves (both directions); ${dd.length} of ${n - 1} page turns dissolve${dd.length ? ' (' + dd.join(', ') + ')' : ''}${cuts && share > T.dissolveMax ? ' (the scene cuts between places on purpose: cuts: true)' : ''}, the rest fly; peaks ${worstAng} deg/s, ${worstTr} target-distances/s, longest ${(longest[0] / 1000).toFixed(1)} s (${longest[1]})`, Date.now() - t0);
}

// place: with "text": "world" in 3deck.json, every content page puts its words on an object (data-on / data-at) or says data-float
async function placeCheck(meta) {
  const t0 = Date.now(), mode = (meta.cfg && meta.cfg.text) || 'float';
  const info = await js(`deck.slides.map((s, k) => ({ k, anchored: !!s.querySelector('[data-on], [data-at], table[data-chart], [data-cue]') || s.hasAttribute('data-cue'), float: s.hasAttribute('data-float') || !!s._lean }))`);
  const pages = info.filter(p => meta.at[p.k] && meta.at[p.k].kind === 'page');
  // a name the scene never registered silently leaves a flat card where the deck asked for a thing in the world
  const miss = await js(`(() => { const A = window.__3deckAnchor; if (!A) return []; const S = A.surfaces, P = A.points, out = [];
    deck.slides.forEach((s, k) => {
      s.querySelectorAll('[data-on]').forEach(e => { const n = e.dataset.on; if (!S[n] && !(S[n + '.L'] && S[n + '.R'])) out.push('slide ' + (k + 1) + ' data-on="' + n + '"'); });
      s.querySelectorAll('[data-at]').forEach(e => { const n = e.dataset.at; if (!P[n]) out.push('slide ' + (k + 1) + ' data-at="' + n + '"'); });
    }); return out; })()`);
  // data-on / data-at inside a wrapper (a row of cards, a list): the wrapper's layout, clipping and motion fight the engine
  const nest = await js(`(() => { const out = []; deck.slides.forEach((s, k) => s.querySelectorAll('[data-on], [data-at]').forEach(e => {
      // a callout lifted out of its row by the engine (anchor.js) is a direct child by now; one still nested was not liftable
      if (e.parentElement !== s && !e.parentElement.closest('[data-on]')) out.push('slide ' + (k + 1) + ' ' + (e.dataset.on ? 'data-on="' + e.dataset.on : 'data-at="' + e.dataset.at) + '"'); })); return out; })()`);
  const nestMsg = nest.length ? `${nest.join(', ')} sit inside a wrapper that has words of its own (an arrow between cards, a heading in the row) or inside another callout: the engine lifts callouts out of a row or a list only when nothing else is left in it. Drop the arrows or move the heading out of the row; the leader lines show what each callout is about` : '';
  const missMsg = miss.length ? `${miss.join(', ')}: the scene registered no such surface or point, so the words stay a flat card. Use a name from the scene's list (scene file header; __3deckAnchor.surfaces / .points), or register it in the scene` : '';
  const named = [missMsg, nestMsg].filter(Boolean);
  if (mode !== 'world') return check('place', !named.length, named.length ? named.join(' | ') : `text floats; ${pages.filter(p => p.anchored).length} of ${pages.length} pages anchored`, Date.now() - t0);
  const loose = pages.filter(p => !p.anchored && !p.float).map(p => p.k + 1);
  const bad = [];
  if (loose.length) bad.push(`slides ${loose.join(', ')} float in a world-text deck: put their words on the object they talk about (data-on for a real carrier, data-at for a callout), or, when nothing in the scene fits, let them lean back (data-lean) or mark the section data-float. A chart page (data-chart) or one that drives the scene (data-cue) may float`);
  bad.push(...named);
  check('place', !bad.length, bad.length ? bad.join(' | ') : `world text: all ${pages.length} pages anchored, leaning, charts or cues, or marked data-float, every name registered by the scene, none nested`, Date.now() - t0);
}

// read: text anchored to a surface must still be readable once the camera has settled (at 1280x720)
async function readCheck(meta, skipped) {
  const t0 = Date.now(), bad = [], cbad = [], cinfo = [];
  const doRead = !skip.has('read'), doCar = !skip.has('carrier');
  // surfaces (items) and callouts (calls) alike; callouts hide while their pins are small, so read them once settled
  const ALL = `[...__3deckAnchor.items().map(i => ({ k: i.k, name: i.name, eff: i.eff, kind: 'surface', area: i.area, cover: i.cover, seen: i.seen, about: i.about, alpha: i.info ? i.info.alpha : 0, loose: i.loose })), ...(__3deckAnchor.calls ? __3deckAnchor.calls().map(c => ({ k: c.k, name: c.name, eff: c.minPx, kind: 'callout' })) : [])]`;
  // words that lean back (data-lean): runtime.js eases the tilt until every line reads; a block it could not save is too long
  const leans = doRead ? await js(`deck.slides.map((s, k) => s._lean ? { k, deg: s._lean.deg, px: s._lean.minPx, ok: s._lean.ok } : null).filter(Boolean)`) : [];
  for (const l of leans) if (!l.ok) bad.push(`slide ${l.k + 1}: the leaning words (data-lean) get as small as ${l.px} px even at ${l.deg} degrees (limit ${T.readPx}); shorten the block, or drop data-lean on that slide`);
  const leanNote = leans.length ? `; leaning: ${leans.map(l => `${l.k + 1} at ${l.deg} deg`).join(', ')}` : '';
  const ks = await js(`window.__3deckAnchor ? [...new Set(${ALL}.map(i => i.k))] : null`);
  if ((!ks || !ks.length) && leans.length) { if (doRead) check('read', !bad.length, bad.length ? bad.join(' | ') : `no anchored text${leanNote}, every leaning line at least ${T.readPx} px`, Date.now() - t0); if (doCar) check('carrier', 'skip', 'no page on a carrier (data-on) in this deck', Date.now() - t0); return; }
  if (!ks || !ks.length) { if (doRead) check('read', 'skip', 'no anchored text (data-on / data-at) in this deck', Date.now() - t0); if (doCar) check('carrier', 'skip', 'no page on a carrier (data-on) in this deck', Date.now() - t0); return; }
  // the things that have callouts of their own somewhere in the deck (data-at="beds.herbs" counts for "beds")
  const called = new Set(await js(`[...document.querySelectorAll('[data-at]')].map(e => e.dataset.at.split('.')[0])`) || []);
  let n = 0;
  for (const k of ks) {
    const items = await js(`(async () => {
      __3deck.seek(${k}, ${k}, 1); deck.go(${k}); const sl = deck.slides[${k}]; while (sl._s < sl._max) deck.next();
      await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, 150))));
      // shown callouts that overlap each other or the slide's title
      const box = r => ({ l: r.left ?? r.l, t: r.top ?? r.t, r: r.right ?? r.r, b: r.bottom ?? r.b });
      const ov = (a, b) => Math.min(a.r, b.r) - Math.max(a.l, b.l) > 2 && Math.min(a.b, b.b) - Math.max(a.t, b.t) > 2;
      const cs = (__3deckAnchor.calls ? __3deckAnchor.calls() : []).filter(c => c.k === ${k} && c.info && c.info.alpha > 0.5).map(c => ({ n: c.name, r: box(c.rect) }));
      const hd = sl.querySelector(':scope > h1, :scope > h2'), clash = [];
      if (hd && hd.offsetWidth) { const rg = document.createRange(); rg.selectNodeContents(hd); const hr = box(rg.getBoundingClientRect()); cs.forEach(c => { if (ov(c.r, hr)) clash.push('"' + c.n + '" covers the title'); }); }
      cs.forEach((c, i) => cs.slice(i + 1).forEach(d => { if (ov(c.r, d.r)) clash.push('"' + c.n + '" and "' + d.n + '" overlap'); }));
      // a callout over a pinned thing (its own or another's): the thing's circle (its r on screen), the square inside it
      const pins = (__3deckAnchor.calls ? __3deckAnchor.calls() : []).filter(c => c.k === ${k} && c.info && c.info.alpha > 0.5 && c.info.R != null)
        .map(c => { const h = Math.max(14, 0.8 * c.info.R) - 4; return { n: c.name, r: { l: c.info.X - h, r: c.info.X + h, t: c.info.Y - h, b: c.info.Y + h } }; });
      cs.forEach(c => pins.forEach(p => { if (ov(c.r, p.r)) clash.push('"' + c.n + '" covers ' + (p.n === c.n ? 'its own pinned thing' : 'the thing pinned by "' + p.n + '"')); }));
      // how much of its board or screen the words span: the box round every line of text and every chart, against the whole face on
      // screen. Words on the ground or in the sky have no face around them and are left out
      const fills = {};
      __3deckAnchor.items().filter(i => i.k === ${k} && i.info && i.info.alpha > 0.5 && i.info.face && !/d3-skin-(floor|sky)/.test(i.el.className)).forEach(i => {
        const q = i.info.face; let a = 0; for (let m = 0; m < 4; m++) { const j = (m + 1) % 4; a += q[2 * m] * q[2 * j + 1] - q[2 * j] * q[2 * m + 1]; } a = Math.abs(a) / 2;
        let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; const grow = r => { if (r.width > 1 && r.height > 1) { x0 = Math.min(x0, r.left); y0 = Math.min(y0, r.top); x1 = Math.max(x1, r.right); y1 = Math.max(y1, r.bottom); } };
        const tw = document.createTreeWalker(i.el, NodeFilter.SHOW_TEXT), rg = document.createRange();
        for (let n; (n = tw.nextNode());) { if (!n.nodeValue.trim()) continue; rg.selectNodeContents(n); for (const r of rg.getClientRects()) grow(r); }
        i.el.querySelectorAll('svg, img, canvas').forEach(e => grow(e.getBoundingClientRect()));
        const fx = [q[0], q[2], q[4], q[6]], fy = [q[1], q[3], q[5], q[7]], fw = Math.max(...fx) - Math.min(...fx), fh = Math.max(...fy) - Math.min(...fy);
        if (a > 0 && x1 > x0) fills[i.name] = { a: Math.round((x1 - x0) * (y1 - y0) / a * 100) / 100, w: Math.round((x1 - x0) / fw * 100) / 100, h: Math.round((y1 - y0) / fh * 100) / 100 };
      });
      return { items: ${ALL}.filter(i => i.k === ${k}), clash, fills };
    })()`).then(r => { for (const c of r.clash) bad.push(`slide ${k + 1}: callout ${c}; shorten the labels, give one a data-side, or let the view stand back so the pins spread out`); r.items.forEach(i => { if (r.fills[i.name] != null) i.wf = r.fills[i.name]; }); return r.items; });
    for (const it of items.filter(i => i.kind === 'surface' && i.alpha > 0.5)) {
      cinfo.push(`${k + 1} ${Math.round(it.area * 100)}%${it.wf != null ? ` on ${Math.round(it.wf.w * 100)}x${Math.round(it.wf.h * 100)}% of its face` : ''}`);
      if (it.wf != null && (it.wf.a < T.carrierFill || it.wf.h < T.carrierSpan)) cbad.push(`slide ${k + 1}: the words on "${it.name}" take ${Math.round(it.wf.w * 100)}% of its width and ${Math.round(it.wf.h * 100)}% of its height (want at least ${Math.round(T.carrierSpan * 100)}% of the height and ${Math.round(T.carrierFill * 100)}% of the face): a big board with a strip of words reads as unfinished. Use a smaller carrier for a short page (a sign, a poster, a plaque), or put more of the page on it; a fixed layout (data-fit="box") keeps its box, so drop it`);
      // a thing with a callout page of its own (data-at on it or its parts) is shown close up there; the page beside it need not
      if (it.seen != null && it.seen < T.carrierSeen && !(it.about && it.about.length && it.about.every(n => called.has(n)))) cbad.push(`slide ${k + 1}: the page on "${it.name}" does not show what it is about: none of the things at its station${it.about && it.about.length ? ` (${it.about.join(', ')})` : ''} is well in the picture beside the words (best ${Math.round(it.seen * 100)}%, want ${Math.round(T.carrierSeen * 100)}%). ` + (it.eff != null && it.eff < 17
        ? `Its smallest words are already at ${Math.round(it.eff)} px, so the camera cannot stand back to take the thing in: shorten the page or split it over two pages, drop small side notes, or give the thing a page of callouts of its own (data-at) and keep this page short`
        : `Put the carrier right beside the thing the page talks about, in the same station; give a small carrier (a poster, a book) a bigger one so the camera can stand back; or put the words on the thing as callouts (data-at)`));
      if (it.area > T.carrierArea) cbad.push(`slide ${k + 1}: the words on "${it.name}" cover ${Math.round(it.area * 100)}% of the frame (limit ${Math.round(T.carrierArea * 100)}%): it reads as a flat slide in a frame, not as a thing in the scene. Let the engine frame the carrier (drop the scene's own view for it), or give it a bigger carrier`);
      // something passing (a walker, a bird) may be in front at this instant; only what stays in front counts:
      // move scene time on twice by 2 s and keep the smallest share hidden
      if (it.cover != null && it.cover > T.carrierCover) {
        for (let r = 0; r < 2 && it.cover > T.carrierCover; r++) {
          const c2 = await js(`(async () => { __3deck.advance(2); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(r, 120)))); const i = __3deckAnchor.items().find(i => i.k === ${k} && i.name === ${JSON.stringify(it.name)}); return i ? i.cover : null; })()`);
          if (c2 != null) it.cover = Math.min(it.cover, c2);
        }
      }
      if (it.cover != null && it.cover > T.carrierCover) cbad.push(`slide ${k + 1}: something in the scene stands in front of the words on "${it.name}" (${Math.round(it.cover * 100)}% hidden, limit ${Math.round(T.carrierCover * 100)}%); move it out of the line of sight, or set the surface's shot (yaw / eye) so the camera stands clear`);
    }
    for (const it of items) { n++; if (it.eff != null && it.eff < T.readPx) bad.push(`slide ${k + 1}: ${it.kind === 'callout' ? 'the callout at' : 'text on'} "${it.name}" is about ${it.eff} px tall at 1280x720 (limit ${T.readPx}); ${it.kind === 'callout' ? 'raise its font size in the deck' : 'cut the text, or use a bigger surface or the book spread'}`); }
  }
  await js('__3deck.release()');
  if (doRead) check('read', !bad.length, bad.length ? bad.join(' | ') : `${n} anchored elements and callouts, all text at least ${T.readPx} px, no callout over another, the title or a pinned thing${leanNote}`, Date.now() - t0);
  if (doCar) check('carrier', cinfo.length ? !cbad.length : 'skip', cbad.length ? cbad.join(' | ') : cinfo.length ? `${cinfo.length} carrier pages shot in their surroundings, nothing in front of the words (words cover: ${cinfo.join(', ')})` : 'no page on a carrier (data-on) in this deck', Date.now() - t0);
}

// text of each slide, without anything 3deck added
const TEXTS = `[...document.querySelectorAll('#stage > .slide')].map(s => { const c = s.cloneNode(true); c.querySelectorAll('[data-3deck], script, style').forEach(n => n.remove()); return c.textContent.replace(/\\s+/g, ' ').trim(); })`;

try {
  await open(built);
  const meta = await js(`({ n: deck.slides.length, ok3d: !!(window.__3deck && window.__3deck.ok), why: window.__3deck && window.__3deck.why,
    cfg: window.__3DECK__, v: window.__3deck && window.__3deck.v, zones: window.__3deck && window.__3deck.zones ? window.__3deck.zones.map(z => ({ label: z.label })) : [], steps: deck.slides.map(s => s._max), at: window.__3deck && window.__3deck.at })`);

  if (meta.ok3d && (meta.v || 0) < ENGINE) {
    check('engine', false, `this build is older than verify.mjs (engine level ${meta.v || 0}, needs ${ENGINE}); rebuild it with build.mjs`);
    throw new Error('__only');
  }
  if (only) {
    if (fs.readdirSync(out).some(f => /^(slide-|move-|sheet).*\.png$/.test(f))) console.log(`note      --only takes no screenshots: the ones in ${out} are from an earlier run. Run --shots-only for new ones`);
    await visual(meta, null); throw new Error('__only');
  }

  if (!shotsOnly) {
    // text
    if (source) {
      const mine = await js(TEXTS);
      watch = false;
      await send('Page.navigate', { url: pathToFileURL(source).href });
      await sleep(600);
      let theirs = await js(TEXTS);
      for (const [a, b] of (meta.cfg?.renumber || [])) {
        const strip = s => s.replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
        theirs = theirs.map(t => t.split(strip(a)).join(strip(b)));
      }
      const A = [...mine].sort(), B = [...theirs].sort();
      const missing = B.filter(t => !A.includes(t)), extra = A.filter(t => !B.includes(t));
      // for each changed slide, show the words around the first difference
      const where = missing.map(m => {
        let best = null, bestK = -1;
        for (const e of extra) { let k = 0; while (k < m.length && m[k] === e[k]) k++; if (k > bestK) { bestK = k; best = e; } }
        if (best == null) return `missing slide: "${m.slice(0, 50)}"`;
        return `flat "…${m.slice(Math.max(0, bestK - 12), bestK + 16)}…" vs 3D "…${best.slice(Math.max(0, bestK - 12), bestK + 16)}…"`;
      });
      if (extra.length > missing.length) where.push(`${extra.length - missing.length} unexpected slide(s)`);
      check('text', A.length === B.length && !missing.length && !extra.length, `${A.length} slides` + (where.length ? '; ' + where.join(' | ') : ''));
      await open(built);
    } else check('text', false, 'skipped: pass --source <flat deck.html>');

    // walk
    errors.length = 0;
    const presses = meta.steps.reduce((a, s) => a + s + 1, 0) - 1;
    const walk = await js(`(async () => {
      const seen = []; deck.go(0); await new Promise(r => setTimeout(r, 50));
      for (let k = 0; k < ${presses}; k++) { deck.next(); seen.push(deck.index()); await new Promise(r => setTimeout(r, 30)); }
      return { last: deck.index(), step: deck.slides[deck.index()]._s, seen: [...new Set(seen)].length };
    })()`);
    check('walk', walk.last === meta.n - 1 && walk.step === meta.steps[meta.n - 1] && !errors.length,
      `${presses} presses reach slide ${walk.last + 1}/${meta.n}, step ${walk.step}` + (errors.length ? `; console errors: ${errors.slice(0, 3).join(' | ')}` : ''));
    // link: every data-cue names a scene cue or a point; every data-chart table was read and drawn (the walk showed them all)
    const lk = await js(`(() => {
      const C = window.__3deck && __3deck.cues ? __3deck.cues() : null, bad = [];
      let cues = 0;
      deck.slides.forEach((sl, k) => [sl, ...sl.querySelectorAll('[data-cue]')].forEach(el => (el.getAttribute('data-cue') || '').trim().split(/\\s+/).filter(Boolean).forEach(t => {
        const m = /^([\\w.-]+)(?::(-?\\d*\\.?\\d+))?$/.exec(t); cues++;
        if (!m) bad.push('slide ' + (k + 1) + ': data-cue "' + t + '" is not name or name:number');
        else if (C && !C.cues.includes(m[1]) && !C.points.includes(m[1])) bad.push('slide ' + (k + 1) + ': cue "' + m[1] + '" is neither a cue of this scene (' + (C.cues.join(', ') || 'it has none') + ') nor one of its points');
      })));
      const charts = window.__3deckChartState ? __3deckChartState() : [];
      charts.forEach(c => { if (c.err) bad.push('slide ' + (c.slide + 1) + ': chart: ' + c.err + ' (the table shows as a table)'); else if (!c.drawn || c.marks !== c.rows) bad.push('slide ' + (c.slide + 1) + ': chart drew ' + c.marks + ' of ' + c.rows + ' rows'); });
      return { bad, cues, charts: charts.length };
    })()`);
    check('link', lk.bad.length ? false : (lk.cues || lk.charts ? true : 'skip'), lk.bad.length ? lk.bad.slice(0, 6).join(' | ') : lk.cues || lk.charts ? `${lk.cues} cues, ${lk.charts} charts` : 'no data-cue or data-chart in this deck');
    await settle(1200);
    const st = await js(`({ active: document.querySelectorAll('#stage > .slide.active').length, leaving: document.querySelectorAll('#stage > .slide.leaving').length, moving: window.__3deck && window.__3deck.state().moving })`);
    check('settle', st.active === 1 && !st.leaving && !st.moving, JSON.stringify(st));

    // rapid
    await js('deck.go(0)'); await settle(300);
    await js(`(async () => { for (let k = 0; k < 25; k++) { document.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true })); await new Promise(r => setTimeout(r, 40)); } })()`);
    await sleep(3200);
    const rp = await js(`({ idx: deck.index(), active: document.querySelectorAll('#stage > .slide.active').length, leaving: document.querySelectorAll('#stage > .slide.leaving').length, moving: window.__3deck && window.__3deck.state().moving })`);
    check('rapid', rp.active === 1 && !rp.leaving && !rp.moving, JSON.stringify(rp));

    // fps during a long move (cover -> end -> cover)
    if (meta.ok3d) {
      await js('deck.go(0)'); await settle(200);
      const fps = await js(`(async () => { const p = window.__3deck.fps(2400); deck.go(deck.slides.length - 1); setTimeout(() => deck.go(0), 1200); return p; })()`);
      check('fps', fps >= (headed ? 50 : 20), `${fps} fps${headed ? '' : ' (headless, indicative only; run --headed on the presenting machine)'}`);
    } else check('fps', false, `3D did not start: ${meta.why}`);
  }

  // screenshots: cover, first page of each zone, end; filmstrip of the longest move
  const shots = [];
  const at = meta.at || [];
  const firsts = [0];
  const seenZ = new Set();
  at.forEach((a, k) => { if (a.kind === 'page' && (allShots || (a.zone >= 0 && !seenZ.has(a.zone)))) { seenZ.add(a.zone); firsts.push(k); } });
  firsts.push(meta.n - 1);
  for (const k of firsts) {
    await js(`deck.go(${k})`); await settle(1300);
    shots.push(await shot(`slide-${String(k + 1).padStart(2, '0')}`));
  }
  let film = null;
  if (meta.ok3d) {
    // the longest hop between neighbouring slides
    let best = [0, 1], bestD = -1;
    for (let k = 0; k + 1 < meta.n; k++) {
      const d = await js(`(() => { const a = __3deck.view(${k}), b = __3deck.view(${k + 1}); return Math.hypot(a.x-b.x, a.y-b.y, a.z-b.z) + Math.abs(Math.log(a.d/b.d))*a.d; })()`);
      if (d > bestD) { bestD = d; best = [k, k + 1]; }
    }
    await js(`deck.go(${best[1]})`); await settle(1300);
    for (const t of [0.1, 0.3, 0.5, 0.7, 0.9]) {
      await js(`__3deck.seek(${best[0]}, ${best[1]}, ${t})`); await sleep(250);
      shots.push(await shot(`move-${best[0] + 1}-${best[1] + 1}-t${String(t).replace('.', '')}`));
    }
    await js('__3deck.release()');
    film = best;
  }

  // visual checks (3D only; each is cheap: small canvases, no page loads)
  if (!shotsOnly) await visual(meta, film);

  // fallback: no WebGL
  if (!shotsOnly) {
    await send('Page.addScriptToEvaluateOnNewDocument', { source: `(() => { const g = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (t, ...a) { return /webgl/i.test(t) ? null : g.call(this, t, ...a); }; })()` });
    errors.length = 0;
    await open(built);
    await js('deck.go(1)'); await sleep(900);
    const fb = await js(`({ no3d: document.documentElement.classList.contains('no3d'), idx: deck.index(), active: document.querySelectorAll('#stage > .slide.active').length })`);
    shots.push(await shot('fallback'));
    check('fallback', fb.no3d && fb.idx === 1 && fb.active === 1 && !errors.length, JSON.stringify(fb) + (errors.length ? ' errors: ' + errors[0] : ''));
  }

  watch = false;
  check('single', !external.size, external.size ? 'the file loads: ' + [...external].slice(0, 4).join(' ') : 'one file, no other requests');

  // contact sheet, drawn by the browser itself
  await send('Page.navigate', { url: 'about:blank' }); await sleep(200);
  const imgs = shots.map(f => 'data:image/png;base64,' + fs.readFileSync(f).toString('base64'));
  const labels = shots.map(f => path.basename(f, '.png'));
  const sheet = await js(`(async () => {
    const imgs = ${JSON.stringify(imgs)}, labels = ${JSON.stringify(labels)};
    const cols = 3, w = 480, h = 270, c = document.createElement('canvas');
    c.width = cols * w; c.height = Math.ceil(imgs.length / cols) * h;
    const g = c.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, c.width, c.height);
    for (let k = 0; k < imgs.length; k++) {
      const im = new Image(); im.src = imgs[k]; await im.decode();
      const x = (k % cols) * w, y = Math.floor(k / cols) * h;
      g.drawImage(im, x, y, w, h);
      g.fillStyle = 'rgba(0,0,0,.6)'; g.fillRect(x, y, 190, 22);
      g.fillStyle = '#fff'; g.font = '13px system-ui'; g.fillText(labels[k], x + 6, y + 15);
    }
    return c.toDataURL('image/png').split(',')[1];
  })()`);
  fs.writeFileSync(path.join(out, 'sheet.png'), Buffer.from(sheet, 'base64'));
  console.log(`sheet     ${path.join(out, 'sheet.png')}`);
} catch (e) {
  if (!(e && e.message === '__only')) check('run', false, String(e && e.stack || e));
} finally {
  if (notes.size) { console.log('\nengine notes (not failures; worth fixing):'); for (const n of notes) console.log('  ' + n); }
  fs.writeFileSync(path.join(out, 'report.json'), JSON.stringify({ built, source, results, notes: [...notes] }, null, 2));
  hangUp(); await closeChrome();
}
process.exit(results.some(r => !r.ok) ? 1 : 0);
