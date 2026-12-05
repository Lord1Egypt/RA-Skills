#!/usr/bin/env node
/**
 * verify-deck.mjs (v15 — Causal Hero Continuity, 1u=1m Scale, Multi-Family Transitions, Real-Time Dynamic QA, Live rAF & Audio Energy Audit)
 *
 * Modes:
 * 1) Static HTML audit & script syntax check (zero dependencies):
 *    node verify-deck.mjs /abs/path/to/deck.html
 * 2) Built-in zero-dependency real-browser Dailies (auto local HTTP server + Chromium CDP):
 *    node verify-deck.mjs /abs/path/to/deck.html --browser [--out-dir /tmp]
 * 3) Emit portable standard Playwright ESM script:
 *    node verify-deck.mjs /abs/path/to/deck.html --emit-playwright > /tmp/dailies.mjs && node /tmp/dailies.mjs
 */

import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import http from 'node:http';
import { spawn, execFileSync } from 'node:child_process';

const args = process.argv.slice(2);
if (args.length === 0 || args[0].startsWith('--')) {
  console.error('Usage: node verify-deck.mjs <html-path-or-url> [--browser | --emit-playwright] [--out-dir <dir>]');
  process.exit(2);
}

const target = args[0];
const runBrowser = args.includes('--browser');
const emitPlaywright = args.includes('--emit-playwright') || args.includes('--emit-browser-check');
const outDirIdx = args.indexOf('--out-dir');
const outDir = outDirIdx !== -1 && args[outDirIdx + 1] ? path.resolve(args[outDirIdx + 1]) : os.tmpdir();

/* ---------------- Shared Browser-Side Evaluation & Report Builder ---------------- */
const BROWSER_FN_COLLECT_META = `(() => {
  const d = window.__deck;
  const scenes = d.scenes || [];
  const info = typeof d.info === 'function' ? d.info() : {};
  const beatCounts = scenes.map((s) => Array.isArray(s.beats) ? s.beats.length : (typeof s.beats === 'number' ? s.beats : 1));
  const singleBeatScenes = beatCounts.filter((n) => n <= 1).length;
  let totalSec = 0;
  for (const s of scenes) {
    if (!Array.isArray(s.beats)) continue;
    for (const b of s.beats) {
      if (b && typeof b === 'object') {
        totalSec += (Number(b.delay) || 0) + (Number(b.dur) || 0) + (b.hold !== undefined ? Number(b.hold) : 3.0);
      }
    }
  }
  return {
    totalScenes: scenes.length,
    beatCounts,
    totalBeats: beatCounts.reduce((a, b) => a + b, 0),
    singleBeatScenes,
    singleBeatSceneRatio: scenes.length ? +(singleBeatScenes / scenes.length).toFixed(3) : 1,
    totalChoreographedSec: +totalSec.toFixed(1),
    supportsIntraBeatSeek: scenes.some((s) => Array.isArray(s.beats) && s.beats[0] && typeof s.beats[0] === 'object'),
    hasSnapshots: !!info.hasSnapshots || !!d.snapshots,
    hasPointerHook: !!info.hasPointerHook || scenes.some((s) => typeof s.pointer === 'function'),
    hasEventCue: !!info.hasEventCue,
    neighborHotPark: !!info.neighborHotPark,
    hasPhraseScore: !!info.hasPhraseScore,
    homographyPortal: !!info.homographyPortal,
    defaultMuted: typeof info.defaultMuted === 'boolean' ? info.defaultMuted : !!d.muted
  };
})()`;

const BROWSER_FN_INSPECT_CHROME = `(() => {
  const vw = window.innerWidth, vh = window.innerHeight;
  const offenders = [];
  for (const el of document.querySelectorAll('body *')) {
    const tag = el.tagName.toLowerCase();
    if (['script', 'style', 'canvas', 'noscript'].includes(tag)) continue;
    if (el.id === 'wrap' || el.id === 'ui' || el.id === 'cap' || el.id === 'in3d' || el.closest('#in3d') || el.closest('#cap')) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity || '1') <= 0.05) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) continue;
    const isChromeTag = ['header', 'footer', 'nav', 'button'].includes(tag);
    const isEdgeBar = r.width > 260 && r.height <= 64 && (r.bottom >= vh - 96 || r.top <= 96);
    const isVisibleReadout = (r.bottom >= vh - 80 || r.top <= 80) && (el.innerText || '').trim().length > 0 && el.children.length === 0;
    if (isChromeTag || isEdgeBar || isVisibleReadout) {
      offenders.push(tag + (el.className ? '.' + String(el.className).trim().split(/\\s+/)[0] : '') + '[' + Math.round(r.width) + 'x' + Math.round(r.height) + ']');
    }
  }
  return offenders.slice(0, 6);
})()`;

const BROWSER_FN_SAMPLE_FRAME = `(({ scIdx, subIdx, frac }) => {
  const d = window.__deck;
  d.test.seek(scIdx, subIdx, frac);
  d.test.draw(0.0);
  const cv = document.getElementById('stage') || document.querySelector('canvas');
  const off = document.createElement('canvas');
  off.width = 64; off.height = 36;
  const c2d = off.getContext('2d');
  c2d.drawImage(cv, 0, 0, 64, 36);
  const px = c2d.getImageData(0, 0, 64, 36).data;
  let sumLum = 0;
  const sample = [];
  for (let i = 0; i < px.length; i += 4) {
    const lum = (0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2]) / 255;
    sumLum += lum;
    sample.push(lum);
  }
  const sorted = [...sample].sort((a, b) => a - b);
  const p05Lum = +sorted[Math.floor(sorted.length * 0.05)].toFixed(4);
  const p95Lum = +sorted[Math.floor(sorted.length * 0.95)].toFixed(4);
  const info = typeof d.info === 'function' ? d.info() : {};
  const domCapsOn = Array.from(document.querySelectorAll('#cap .cap-item.on')).map(el => el.textContent.trim()).length;
  const capsOn = typeof info.capsOn === 'number' ? info.capsOn : domCapsOn;
  return { avgLum: +(sumLum / (64 * 36)).toFixed(4), p05Lum, p95Lum, sample, capsOn };
})`;

const BROWSER_FN_SAMPLE_TRANS = `(({ from, to, t = 0.5, reverse = false }) => {
  const d = window.__deck;
  d.test.trans(from, to, t, reverse);
  d.test.draw(0.0);
  const info = typeof d.info === 'function' ? d.info() : {};
  const cv = document.getElementById('stage') || document.querySelector('canvas');
  const off = document.createElement('canvas');
  off.width = 64; off.height = 36;
  const c2d = off.getContext('2d');
  c2d.drawImage(cv, 0, 0, 64, 36);
  const px = c2d.getImageData(0, 0, 64, 36).data;
  let sum = 0;
  const sample = [];
  for (let k = 0; k < px.length; k += 4) {
    const lum = (0.2126 * px[k] + 0.7152 * px[k + 1] + 0.0722 * px[k + 2]) / 255;
    sum += lum;
    sample.push(lum);
  }
  let botVertDiff = 0, rMin = 1, rMax = 0;
  for (let x = 0; x < 64; x++) {
    const l33 = sample[33 * 64 + x], l34 = sample[34 * 64 + x], l35 = sample[35 * 64 + x];
    botVertDiff += Math.abs(l34 - l33) + Math.abs(l35 - l34);
    if (l35 < rMin) rMin = l35;
    if (l35 > rMax) rMax = l35;
  }
  botVertDiff /= 128;
  const edgeSmear = (rMax - rMin) > 0.08 && botVertDiff < 0.0025;
  return { avgLum: +(sum / (64 * 36)).toFixed(4), capsOn: info.capsOn ?? null, sample, edgeSmear };
})`;

function lumaDiff(a, b) {
  let s = 0;
  for (let i = 0; i < a.length; i++) s += Math.abs(a[i] - b[i]);
  return +(s / a.length).toFixed(4);
}

const BROWSER_DYNAMIC_INIT_SCRIPT = `(() => {
  window.__dynAudit = { analysers: [] };
  const origConnect = AudioNode.prototype.connect;
  AudioNode.prototype.connect = function(dest, ...rest) {
    try {
      if (dest && this.context && dest === this.context.destination) {
        if (!this.context.__auditTap) {
          const an = this.context.createAnalyser();
          an.fftSize = 1024;
          origConnect.call(an, this.context.destination);
          this.context.__auditTap = an;
          window.__dynAudit.analysers.push(an);
        }
        return origConnect.call(this, this.context.__auditTap, ...rest);
      }
    } catch {}
    return origConnect.call(this, dest, ...rest);
  };
  window.__sampleAudio = () => window.__dynAudit.analysers.map(an => {
    const buf = new Float32Array(an.fftSize);
    an.getFloatTimeDomainData(buf);
    let sum = 0, peak = 0;
    for (let i = 0; i < buf.length; i++) { const v = Math.abs(buf[i]); sum += v * v; if (v > peak) peak = v; }
    return { rms: +Math.sqrt(sum / buf.length).toFixed(5), peak: +peak.toFixed(5), state: an.context.state };
  });
  window.__measureRaf = (ms = 650) => new Promise(resolve => {
    const dts = []; let last = performance.now(), start = last;
    function step(now) {
      dts.push(now - last); last = now;
      if (now - start >= ms) {
        dts.sort((a, b) => a - b);
        const avg = dts.reduce((a, b) => a + b, 0) / Math.max(dts.length, 1);
        resolve({
          frames: dts.length,
          fps: avg > 0 ? +(1000 / avg).toFixed(1) : 0,
          avgMs: +avg.toFixed(2),
          p95Ms: +(dts[Math.floor(dts.length * 0.95)] || 0).toFixed(2),
          maxMs: +(dts[dts.length - 1] || 0).toFixed(2)
        });
      } else requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  });
})();`;

function finalizeDailiesReport({ targetUrl, meta, chromeOffenders, intraBeatDelta, perf, glErr, transShots, shots, dynamic, runtimeErrors }) {
  const warnings = [];
  if (chromeOffenders && chromeOffenders.length) {
    warnings.push('VISIBLE_CHROME_VIOLATION: ' + chromeOffenders.join(', '));
  }
  if (meta.defaultMuted === true) {
    warnings.push('DEFAULT_MUTED_AUDIO_RISK: audio defaults to muted=true at startup on a zero-chrome stage.');
  }
  if (glErr && glErr !== 0) warnings.push('WEBGL_ERROR_DETECTED: code=' + glErr);
  if (meta.totalScenes >= 4 && meta.singleBeatSceneRatio > 0.5) {
    warnings.push('STATIC_SEQUENCE_RISK: singleBeatSceneRatio=' + meta.singleBeatSceneRatio);
  }
  if (intraBeatDelta !== null && intraBeatDelta < 0.008) {
    warnings.push('FROZEN_INTRA_BEAT_RISK: ch0-b0 (0.15->0.85) delta=' + intraBeatDelta);
  }

  let allFrames = 0, lowContrastWashFrames = 0;
  let minChAvg = Infinity, maxChAvg = -Infinity, maxChP05 = 0;
  for (const s of shots) {
    let maxDelta = 0, minDelta = Infinity, chLumSum = 0, chP05Sum = 0;
    let hasDelta = false;
    for (const f of s.frames) {
      allFrames++;
      chLumSum += f.avgLum;
      chP05Sum += f.p05Lum;
      if (f.p05Lum > 0.25 && (f.p95Lum - f.p05Lum) < 0.22) lowContrastWashFrames++;
      if (f.avgLum < 0.02) warnings.push('BLACK_FRAME_RISK: ' + f.tag + ' avgLum=' + f.avgLum);
      if (f.motionDeltaFromPrev !== undefined) {
        hasDelta = true;
        maxDelta = Math.max(maxDelta, f.motionDeltaFromPrev);
        minDelta = Math.min(minDelta, f.motionDeltaFromPrev);
        if (f.motionDeltaFromPrev < 0.002) {
          warnings.push('STATIC_BEAT_RISK: ' + f.tag + ' motionDelta=' + f.motionDeltaFromPrev);
        }
      }
    }
    const chAvg = s.frames.length ? chLumSum / s.frames.length : 0;
    const chP05 = s.frames.length ? chP05Sum / s.frames.length : 0;
    minChAvg = Math.min(minChAvg, chAvg);
    maxChAvg = Math.max(maxChAvg, chAvg);
    maxChP05 = Math.max(maxChP05, chP05);
    if (meta.totalScenes >= 4 && s.beats >= 2 && hasDelta && maxDelta < 0.04) {
      warnings.push('WEAK_MOTION_RISK: ch' + s.chapter + ' maxDelta=' + maxDelta.toFixed(4) + ' minDelta=' + minDelta.toFixed(4));
    }
  }

  if (allFrames > 0 && (lowContrastWashFrames / allFrames) >= 0.5) {
    warnings.push('LOW_CONTRAST_WASH_RISK: washedFrames=' + lowContrastWashFrames + '/' + allFrames);
  }
  if (shots.length >= 5 && maxChP05 < 0.11 && (maxChAvg - minChAvg) < 0.16) {
    warnings.push('MONOTONOUS_ENVIRONMENT_RISK: all ' + shots.length + ' chapters share identical dark void climate (maxP05=' + maxChP05.toFixed(3) + ', avgSpread=' + (maxChAvg - minChAvg).toFixed(3) + ')');
  }
  for (const tr of transShots) {
    if (tr.avgLum > 0.85) {
      warnings.push('TRANSITION_BLOWOUT_RISK: matchcut ' + tr.from + '->' + tr.to + ' avgLum=' + tr.avgLum);
    }
    if (typeof tr.capsOn === 'number' && tr.capsOn > 1) {
      warnings.push('TRANSITION_DOUBLE_CAPTION_RISK: matchcut ' + tr.from + '->' + tr.to + ' capsOn=' + tr.capsOn);
    }
    if (Array.isArray(tr.stepDeltas) && tr.stepDeltas[0] < 0.004 && tr.stepDeltas[1] < 0.004) {
      warnings.push('FROZEN_TRANSITION_RISK: matchcut ' + tr.from + '->' + tr.to + ' deltas=' + tr.stepDeltas.join(','));
    }
    if (tr.edgeSmear) {
      warnings.push('TRANSITION_EDGE_SMEAR_RISK: matchcut ' + tr.from + '->' + tr.to + ' detected clamped vertical edge smear along bottom rows');
    }
  }
  if (dynamic) {
    if (dynamic.liveRaf && (dynamic.liveRaf.frames < 3 || dynamic.liveRaf.maxMs > 400)) {
      warnings.push('SEVERE_LIVE_STALL_RISK: liveRaf frames=' + dynamic.liveRaf.frames + ' maxMs=' + dynamic.liveRaf.maxMs);
    }
    if (dynamic.liveAudio) {
      if (dynamic.liveAudio.maxPeak > 0.98) {
        warnings.push('AUDIO_CLIPPING_RISK: maxPeak=' + dynamic.liveAudio.maxPeak);
      }
      if (meta.defaultMuted === false && dynamic.liveAudio.state === 'running' && dynamic.liveAudio.maxRms === 0) {
        warnings.push('SILENT_AFTER_GESTURE_RISK: AudioContext running after click but live RMS remained 0.');
      }
    }
    if (dynamic.drawerEscOk === false) {
      warnings.push('DRAWER_ESCAPE_BROKEN: Overview drawer remained open after Escape key.');
    }
  }
  if (runtimeErrors.length) warnings.push('RUNTIME_CONSOLE_ERRORS');

  return {
    targetUrl,
    meta,
    chromeOffenders,
    intraBeatDelta,
    perf,
    dynamic: dynamic || null,
    transShots,
    shots,
    errors: runtimeErrors,
    warnings,
    mandatoryChecklistReminder: [
      '1. Causal Hero Motif, Living Motion & Real-World Scale (1u=1m): single physical spine across acts, no disposable props, active motion inside worlds (no dead museum dioramas), no Corridor Syndrome or Bare-Box props, macro via camera proximity, no ceiling/wall clipping',
      '2. Zero Persistent Chrome, Tone-Native Telemetry & CJK Kinsoku: responsive aspect typography, topic-native optional #in3d pins (no clinical decimals in poetic essays), darkInk, Tap-vs-Drag (<8px tap advances)',
      '3. v15 Element-Anchored 3D Continuity (ZERO 2D Wipes, Fog-Teleportation or Pacing Bloat): tight 3.5-7.5s beats, shared-world one-take morph, motif occluder-pass, match-cut, whip-cut, earned portal-push/pull (<=40%, <60% ceiling), rare atmosphere-pass (<=1, never consecutive), inward-safe UVs, 5-frame filmstrip QA',
      '4. Default-Unmuted 3-Act Score, Zero Ghost Foley & Synced Silence: muted=false + audio.setScene({ bpm, phrases }, { delayMs }) + contact-locked foley + chapter-synced silence + live RMS [0.015, 0.14]',
      '5. LookDev Seam, Macro Shadow & UV Hygiene: tight macro shadow frustum (no blocky stairs), forward-reading text/calendar UVs (no mirror flips), no spherical atan mipmap seams, front-face culled shadows, optical exposure adaptation',
      '6. Drawer Hygiene, Wall-Clock DPR & Neighbor-Hot Park: Escape closes drawers, jump() triggers enter(), real frameMs governor',
      '7. Smooth Real-Time Performance: live rAF cadence + zero WebGL or console errors'
    ]
  };
}

/* ---------------- Mode 3: Portable Standard Playwright Script Emitter ---------------- */
if (emitPlaywright) {
  const isHttp = /^https?:\/\//i.test(target);
  const absPath = isHttp ? '' : path.resolve(target);
  const script = `// Auto-generated v15 Portable Playwright Dailies Harness
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import { chromium } from 'playwright';

const outDir = ${JSON.stringify(outDir)};
fs.mkdirSync(outDir, { recursive: true });
let server = null;
let targetUrl = ${JSON.stringify(isHttp ? target : '')};

if (!targetUrl) {
  const filePath = ${JSON.stringify(absPath)};
  const rootDir = path.dirname(filePath);
  const mime = { '.html': 'text/html; charset=utf-8', '.js': 'application/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml' };
  server = http.createServer((req, res) => {
    const clean = decodeURIComponent((req.url || '/').split('?')[0]);
    const rel = clean === '/' ? path.basename(filePath) : clean.replace(/^\\/+/, '');
    const full = path.resolve(rootDir, rel);
    if (!full.startsWith(rootDir) || !fs.existsSync(full) || fs.statSync(full).isDirectory()) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, { 'Content-Type': mime[path.extname(full)] || 'application/octet-stream' });
    fs.createReadStream(full).pipe(res);
  });
  await new Promise((r) => server.listen(0, '127.0.0.1', r));
  targetUrl = 'http://127.0.0.1:' + server.address().port + '/' + encodeURIComponent(path.basename(filePath));
}

const browser = await chromium.launch({
  headless: true,
  args: ['--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader']
});
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
  const runtimeErrors = [];
  page.on('pageerror', (e) => runtimeErrors.push(e.message || String(e)));
  page.on('console', (m) => { if (m.type() === 'error') runtimeErrors.push(m.text()); });
  await page.addInitScript(${JSON.stringify(BROWSER_DYNAMIC_INIT_SCRIPT)});

  await page.goto(targetUrl, { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => window.ready === true && !!window.__deck && !!window.__deck.test, undefined, { timeout: 25000 });

  const meta = await page.evaluate(() => ${BROWSER_FN_COLLECT_META});
  const lumaDiff = (a, b) => +(a.reduce((s, v, i) => s + Math.abs(v - b[i]), 0) / a.length).toFixed(4);

  async function sampleShot(tag, scIdx, subIdx, frac = 0.72, savePng = true) {
    const shotPath = path.join(outDir, 'dailies-' + tag + '.png');
    const stats = await page.evaluate(${BROWSER_FN_SAMPLE_FRAME}, { scIdx, subIdx, frac });
    if (savePng) await page.screenshot({ path: shotPath });
    return { tag, shotPath, ...stats };
  }

  let intraBeatDelta = null;
  if (meta.supportsIntraBeatSeek) {
    const early = await sampleShot('ch0-b0-early', 0, 0, 0.15, false);
    const late = await sampleShot('ch0-b0-late', 0, 0, 0.85, false);
    intraBeatDelta = lumaDiff(early.sample, late.sample);
  }

  const shots = [];
  let chromeOffenders = [];
  for (let idx = 0; idx < meta.totalScenes; idx++) {
    const cnt = meta.beatCounts[idx] || 1;
    const frames = [];
    const pick = cnt >= 3
      ? (meta.totalScenes <= 10 ? [['b0', 0], ['bmid', Math.floor(cnt / 2)], ['blast', cnt - 1]] : [['b0', 0], ['blast', cnt - 1]])
      : (cnt === 2 ? [['b0', 0], ['blast', 1]] : [['b0', 0]]);
    let prevSample = null;
    for (const [lbl, bIdx] of pick) {
      const f = await sampleShot('ch' + idx + '-' + lbl, idx, bIdx);
      if (idx === 0 && lbl === 'b0') chromeOffenders = await page.evaluate(() => ${BROWSER_FN_INSPECT_CHROME});
      const item = { tag: f.tag, path: f.shotPath, avgLum: f.avgLum, p05Lum: f.p05Lum, p95Lum: f.p95Lum, capsOn: f.capsOn };
      if (prevSample) item.motionDeltaFromPrev = lumaDiff(prevSample, f.sample);
      prevSample = f.sample;
      frames.push(item);
    }
    shots.push({ chapter: idx, beats: cnt, frames });
  }

  const transShots = [];
  for (let i = 0; i < meta.totalScenes - 1; i++) {
    const tPath = path.join(outDir, 'dailies-matchcut-' + i + '-' + (i + 1) + '.png');
    const t25 = await page.evaluate(${BROWSER_FN_SAMPLE_TRANS}, { from: i, to: i + 1, t: 0.25, reverse: false });
    const t50 = await page.evaluate(${BROWSER_FN_SAMPLE_TRANS}, { from: i, to: i + 1, t: 0.50, reverse: false });
    await page.screenshot({ path: tPath });
    const t75 = await page.evaluate(${BROWSER_FN_SAMPLE_TRANS}, { from: i, to: i + 1, t: 0.75, reverse: false });
    transShots.push({ from: i, to: i + 1, reverse: false, path: tPath, avgLum: t50.avgLum, capsOn: t50.capsOn, edgeSmear: t50.edgeSmear, stepDeltas: [lumaDiff(t25.sample, t50.sample), lumaDiff(t50.sample, t75.sample)] });
  }
  if (meta.totalScenes >= 2) {
    const revPath = path.join(outDir, 'dailies-matchcut-rev-1-0.png');
    const revStats = await page.evaluate(${BROWSER_FN_SAMPLE_TRANS}, { from: 1, to: 0, t: 0.5, reverse: true });
    await page.screenshot({ path: revPath });
    transShots.push({ from: 1, to: 0, reverse: true, path: revPath, avgLum: revStats.avgLum, capsOn: revStats.capsOn });
  }

  const perf = await page.evaluate(() => window.__deck.test.perf(30));
  const glErr = await page.evaluate(() => { const gl = window.__deck?.ctx?.gfx?.gl; return (gl && typeof gl.getError === 'function') ? gl.getError() : 0; });

  // Dynamic Stage: Live rAF cadence, trusted-click WebAudio RMS, O->Escape drawer check, Portrait check
  await page.evaluate(() => { window.__deck.jump(0, 0, 0.25); });
  await page.mouse.click(640, 360);
  const rafP = page.evaluate(() => window.__measureRaf(650));
  const rmsSamples = [];
  for (let k = 0; k < 3; k++) {
    await page.waitForTimeout(210);
    rmsSamples.push(...(await page.evaluate(() => window.__sampleAudio())));
  }
  const liveRaf = await rafP;
  const liveAudio = {
    state: rmsSamples[0]?.state || 'none',
    maxRms: +Math.max(0, ...rmsSamples.map(s => s.rms)).toFixed(5),
    maxPeak: +Math.max(0, ...rmsSamples.map(s => s.peak)).toFixed(5)
  };
  await page.keyboard.press('o');
  await page.waitForTimeout(100);
  const overOpen = await page.evaluate(() => !!document.getElementById('over')?.classList.contains('on'));
  await page.keyboard.press('Escape');
  await page.waitForTimeout(100);
  const overStillOpen = await page.evaluate(() => !!document.getElementById('over')?.classList.contains('on'));
  const drawerEscOk = overOpen ? !overStillOpen : null;

  await page.setViewportSize({ width: 390, height: 844 });
  await page.evaluate(() => { window.__deck.test.resize(390, 844); window.__deck.test.seek(0, 0, 0.5); });
  const portraitPath = path.join(outDir, 'dailies-portrait-ch0.png');
  await page.screenshot({ path: portraitPath });
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.evaluate(() => { window.__deck.test.resize(1280, 720); });

  const dynamic = { liveRaf, liveAudio, drawerEscOk, portraitPath };
  const report = (${finalizeDailiesReport.toString()})({ targetUrl, meta, chromeOffenders, intraBeatDelta, perf, glErr, transShots, shots, dynamic, runtimeErrors });
  console.log(JSON.stringify(report, null, 2));
} finally {
  await browser.close();
  if (server) server.close();
}
`;
  process.stdout.write(script);
  process.exit(0);
}

/* ---------------- Mode 2: Built-In Zero-Dependency Chromium CDP Runner ---------------- */
function findChromiumExecutable() {
  const envPath = process.env.CHROME_PATH || process.env.CHROMIUM_PATH;
  if (envPath && fs.existsSync(envPath)) return envPath;

  const candidates = [
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser',
    '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
  ];
  for (const p of candidates) if (fs.existsSync(p)) return p;

  for (const cmd of ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge']) {
    try {
      const found = execFileSync('which', [cmd], { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim().split('\n')[0];
      if (found && fs.existsSync(found)) return found;
    } catch {}
  }

  for (const cacheDir of [path.join(os.homedir(), 'Library/Caches/ms-playwright'), path.join(os.homedir(), '.cache/ms-playwright')]) {
    if (!fs.existsSync(cacheDir)) continue;
    try {
      for (const entry of fs.readdirSync(cacheDir)) {
        if (!entry.startsWith('chromium')) continue;
        for (const sub of [
          path.join(cacheDir, entry, 'chrome-mac/Chromium.app/Contents/MacOS/Chromium'),
          path.join(cacheDir, entry, 'chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing'),
          path.join(cacheDir, entry, 'chrome-linux/chrome'),
          path.join(cacheDir, entry, 'chrome-headless-shell-linux64/chrome-headless-shell')
        ]) if (fs.existsSync(sub)) return sub;
      }
    } catch {}
  }
  return null;
}

class CdpClient {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.nextId = 1;
    this.pending = new Map();
    this.listeners = new Map();
    this.ready = new Promise((resolve, reject) => {
      this.ws.addEventListener('open', resolve, { once: true });
      this.ws.addEventListener('error', (e) => reject(new Error('CDP WebSocket error: ' + (e.message || e.type))), { once: true });
    });
    this.ws.addEventListener('message', (ev) => {
      const msg = JSON.parse(typeof ev.data === 'string' ? ev.data : Buffer.from(ev.data).toString('utf8'));
      if (msg.id) {
        const p = this.pending.get(msg.id);
        if (p) {
          this.pending.delete(msg.id);
          if (msg.error) p.reject(new Error(`CDP ${msg.error.code}: ${msg.error.message}`));
          else p.resolve(msg.result);
        }
      } else if (msg.method) {
        const list = this.listeners.get(msg.method);
        if (list) for (const fn of list) fn(msg.params);
      }
    });
  }
  on(method, fn) { if (!this.listeners.has(method)) this.listeners.set(method, []); this.listeners.get(method).push(fn); }
  async send(method, params = {}) {
    await this.ready;
    const id = this.nextId++;
    return new Promise((resolve, reject) => { this.pending.set(id, { resolve, reject }); this.ws.send(JSON.stringify({ id, method, params })); });
  }
  async evalJson(expr) {
    const r = await this.send('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text || 'Page evaluation failed');
    return r.result ? r.result.value : undefined;
  }
  close() { try { this.ws.close(); } catch {} }
}

async function runBuiltInBrowserAudit() {
  if (typeof globalThis.WebSocket !== 'function') {
    console.error('Built-in --browser mode requires Node.js 22+ with global WebSocket, or use --emit-playwright.');
    process.exit(2);
  }
  const chromeBin = findChromiumExecutable();
  if (!chromeBin) {
    console.error('No Chrome/Chromium binary found. Set CHROME_PATH=/path/to/chrome or use --emit-playwright.');
    process.exit(2);
  }

  fs.mkdirSync(outDir, { recursive: true });
  const isHttp = /^https?:\/\//i.test(target);
  let server = null, targetUrl = target;

  if (!isHttp) {
    const absFile = path.resolve(target);
    if (!fs.existsSync(absFile)) { console.error('File not found:', absFile); process.exit(1); }
    const rootDir = path.dirname(absFile);
    const mime = { '.html': 'text/html; charset=utf-8', '.js': 'application/javascript', '.css': 'text/css', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml' };
    server = http.createServer((req, res) => {
      const clean = decodeURIComponent((req.url || '/').split('?')[0]);
      const rel = clean === '/' ? path.basename(absFile) : clean.replace(/^\/+/, '');
      const full = path.resolve(rootDir, rel);
      if (!full.startsWith(rootDir) || !fs.existsSync(full) || fs.statSync(full).isDirectory()) { res.writeHead(404); res.end(); return; }
      res.writeHead(200, { 'Content-Type': mime[path.extname(full)] || 'application/octet-stream' });
      fs.createReadStream(full).pipe(res);
    });
    await new Promise((r) => server.listen(0, '127.0.0.1', r));
    targetUrl = `http://127.0.0.1:${server.address().port}/${encodeURIComponent(path.basename(absFile))}`;
  }

  const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'deck-cdp-'));
  const proc = spawn(chromeBin, [
    '--headless=new', '--remote-debugging-port=0', `--user-data-dir=${userDataDir}`,
    '--no-first-run', '--no-default-browser-check', '--disable-background-networking',
    '--window-size=1280,720', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', 'about:blank'
  ], { stdio: ['ignore', 'ignore', 'pipe'] });
  let cdp = null;

  try {
    const wsBrowserUrl = await new Promise((resolve, reject) => {
      let buf = '';
      const timer = setTimeout(() => reject(new Error('Timed out waiting for Chrome DevTools endpoint')), 12000);
      proc.stderr.on('data', (chunk) => {
        buf += chunk.toString('utf8');
        const m = buf.match(/DevTools listening on (ws:\/\/[^\s]+)/);
        if (m) { clearTimeout(timer); resolve(m[1]); }
      });
      proc.once('exit', (code) => { clearTimeout(timer); reject(new Error(`Chrome exited early with code ${code}: ${buf.slice(-400)}`)); });
    });

    const httpBase = wsBrowserUrl.replace(/^ws:/, 'http:').replace(/\/devtools\/browser\/.*$/, '');
    let pageWsUrl = null;
    for (let attempt = 0; attempt < 10 && !pageWsUrl; attempt++) {
      const list = await fetch(`${httpBase}/json/list`).then((r) => r.json()).catch(() => []);
      const pg = list.find((t) => t.type === 'page' && t.webSocketDebuggerUrl);
      if (pg) pageWsUrl = pg.webSocketDebuggerUrl; else await new Promise((r) => setTimeout(r, 100));
    }
    if (!pageWsUrl) throw new Error('Could not locate a DevTools page target.');

    cdp = new CdpClient(pageWsUrl);
    await cdp.send('Page.enable'); await cdp.send('Runtime.enable'); await cdp.send('Log.enable');
    await cdp.send('Page.addScriptToEvaluateOnNewDocument', { source: BROWSER_DYNAMIC_INIT_SCRIPT });

    const runtimeErrors = [];
    cdp.on('Runtime.exceptionThrown', (p) => runtimeErrors.push(p.exceptionDetails.exception?.description || p.exceptionDetails.text || 'Uncaught exception'));
    cdp.on('Runtime.consoleAPICalled', (p) => { if (p.type === 'error') runtimeErrors.push((p.args || []).map((a) => a.value ?? a.description ?? '').join(' ')); });

    await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false });
    await cdp.send('Page.navigate', { url: targetUrl });

    const deadline = Date.now() + 25000;
    let ready = false;
    while (Date.now() < deadline) {
      ready = await cdp.evalJson('Boolean(window.ready === true && window.__deck && window.__deck.test)').catch(() => false);
      if (ready) break;
      await new Promise((r) => setTimeout(r, 120));
    }
    if (!ready) throw new Error('Timed out waiting for window.ready === true && window.__deck.test');

    const meta = await cdp.evalJson(BROWSER_FN_COLLECT_META);

    async function sampleShot(tag, scIdx, subIdx, frac = 0.72, savePng = true) {
      const shotPath = path.join(outDir, `dailies-${tag}.png`);
      const stats = await cdp.evalJson(`(${BROWSER_FN_SAMPLE_FRAME})(${JSON.stringify({ scIdx, subIdx, frac })})`);
      if (savePng) {
        const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' });
        fs.writeFileSync(shotPath, Buffer.from(data, 'base64'));
      }
      return { tag, shotPath, ...stats };
    }

    let intraBeatDelta = null;
    if (meta.supportsIntraBeatSeek) {
      const early = await sampleShot('ch0-b0-early', 0, 0, 0.15, false);
      const late = await sampleShot('ch0-b0-late', 0, 0, 0.85, false);
      intraBeatDelta = lumaDiff(early.sample, late.sample);
    }

    const shots = [];
    let chromeOffenders = [];
    for (let idx = 0; idx < meta.totalScenes; idx++) {
      const cnt = meta.beatCounts[idx] || 1;
      const pick = cnt >= 3
        ? (meta.totalScenes <= 10 ? [['b0', 0], ['bmid', Math.floor(cnt / 2)], ['blast', cnt - 1]] : [['b0', 0], ['blast', cnt - 1]])
        : (cnt === 2 ? [['b0', 0], ['blast', 1]] : [['b0', 0]]);
      const frames = [];
      let prevSample = null;
      for (const [lbl, bIdx] of pick) {
        const f = await sampleShot(`ch${idx}-${lbl}`, idx, bIdx);
        if (idx === 0 && lbl === 'b0') chromeOffenders = await cdp.evalJson(BROWSER_FN_INSPECT_CHROME);
        const item = { tag: f.tag, path: f.shotPath, avgLum: f.avgLum, p05Lum: f.p05Lum, p95Lum: f.p95Lum, capsOn: f.capsOn };
        if (prevSample) item.motionDeltaFromPrev = lumaDiff(prevSample, f.sample);
        prevSample = f.sample;
        frames.push(item);
      }
      shots.push({ chapter: idx, beats: cnt, frames });
    }

    const transShots = [];
    for (let i = 0; i < meta.totalScenes - 1; i++) {
      const tPath = path.join(outDir, `dailies-matchcut-${i}-${i + 1}.png`);
      const t25 = await cdp.evalJson(`(${BROWSER_FN_SAMPLE_TRANS})(${JSON.stringify({ from: i, to: i + 1, t: 0.25, reverse: false })})`);
      const t50 = await cdp.evalJson(`(${BROWSER_FN_SAMPLE_TRANS})(${JSON.stringify({ from: i, to: i + 1, t: 0.50, reverse: false })})`);
      const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' });
      fs.writeFileSync(tPath, Buffer.from(data, 'base64'));
      const t75 = await cdp.evalJson(`(${BROWSER_FN_SAMPLE_TRANS})(${JSON.stringify({ from: i, to: i + 1, t: 0.75, reverse: false })})`);
      transShots.push({ from: i, to: i + 1, reverse: false, path: tPath, avgLum: t50.avgLum, capsOn: t50.capsOn, edgeSmear: t50.edgeSmear, stepDeltas: [lumaDiff(t25.sample, t50.sample), lumaDiff(t50.sample, t75.sample)] });
    }
    if (meta.totalScenes >= 2) {
      const revPath = path.join(outDir, 'dailies-matchcut-rev-1-0.png');
      const revStats = await cdp.evalJson(`(${BROWSER_FN_SAMPLE_TRANS})(${JSON.stringify({ from: 1, to: 0, t: 0.5, reverse: true })})`);
      const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' });
      fs.writeFileSync(revPath, Buffer.from(data, 'base64'));
      transShots.push({ from: 1, to: 0, reverse: true, path: revPath, avgLum: revStats.avgLum, capsOn: revStats.capsOn });
    }

    const perf = await cdp.evalJson('window.__deck.test.perf(30)');
    const glErr = await cdp.evalJson('(() => { const gl = window.__deck?.ctx?.gfx?.gl; return (gl && typeof gl.getError === "function") ? gl.getError() : 0; })()');

    // Dynamic Stage: Live rAF cadence, trusted-click WebAudio RMS, O->Escape drawer check, Portrait viewport
    await cdp.evalJson('(() => { window.__deck.jump(0, 0, 0.25); return true; })()');
    await cdp.send('Input.dispatchMouseEvent', { type: 'mousePressed', x: 640, y: 360, button: 'left', clickCount: 1 });
    await cdp.send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: 640, y: 360, button: 'left', clickCount: 1 });
    const rafP = cdp.evalJson('window.__measureRaf(650)');
    const rmsSamples = [];
    for (let k = 0; k < 3; k++) {
      await new Promise((r) => setTimeout(r, 210));
      rmsSamples.push(...(await cdp.evalJson('window.__sampleAudio()')));
    }
    const liveRaf = await rafP;
    const liveAudio = {
      state: rmsSamples[0]?.state || 'none',
      maxRms: +Math.max(0, ...rmsSamples.map(s => s.rms)).toFixed(5),
      maxPeak: +Math.max(0, ...rmsSamples.map(s => s.peak)).toFixed(5)
    };
    await cdp.send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'o', code: 'KeyO', windowsVirtualKeyCode: 79 });
    await cdp.send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'o', code: 'KeyO', windowsVirtualKeyCode: 79 });
    await new Promise((r) => setTimeout(r, 100));
    const overOpen = await cdp.evalJson('Boolean(document.getElementById("over")?.classList.contains("on"))');
    await cdp.send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
    await cdp.send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
    await new Promise((r) => setTimeout(r, 100));
    const overStillOpen = await cdp.evalJson('Boolean(document.getElementById("over")?.classList.contains("on"))');
    const drawerEscOk = overOpen ? !overStillOpen : null;

    await cdp.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
    await cdp.evalJson('(() => { window.__deck.test.resize(390, 844); window.__deck.test.seek(0, 0, 0.5); return true; })()');
    const portraitPath = path.join(outDir, 'dailies-portrait-ch0.png');
    const portraitPng = await cdp.send('Page.captureScreenshot', { format: 'png' });
    fs.writeFileSync(portraitPath, Buffer.from(portraitPng.data, 'base64'));
    await cdp.send('Emulation.setDeviceMetricsOverride', { width: 1280, height: 720, deviceScaleFactor: 1, mobile: false });
    await cdp.evalJson('(() => { window.__deck.test.resize(1280, 720); return true; })()');

    const dynamic = { liveRaf, liveAudio, drawerEscOk, portraitPath };
    const report = finalizeDailiesReport({ targetUrl, meta, chromeOffenders, intraBeatDelta, perf, glErr, transShots, shots, dynamic, runtimeErrors });
    console.log(JSON.stringify(report, null, 2));
  } finally {
    if (cdp) cdp.close();
    if (!proc.killed) {
      await new Promise((res) => {
        const t = setTimeout(() => { try { proc.kill('SIGKILL'); } catch {} res(); }, 1000);
        proc.once('exit', () => { clearTimeout(t); res(); });
        try { proc.kill('SIGTERM'); } catch { clearTimeout(t); res(); }
      });
    }
    if (server) server.close();
    try { fs.rmSync(userDataDir, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }); } catch {}
  }
}

if (runBrowser) {
  runBuiltInBrowserAudit().catch((err) => { console.error('Browser Dailies error:', err.message); process.exit(1); });
} else {
  /* ---------------- Mode 1: Static Audit ---------------- */
  const filePath = path.resolve(target);
  if (!fs.existsSync(filePath)) { console.error('File not found:', filePath); process.exit(1); }
  const html = fs.readFileSync(filePath, 'utf8');

  const results = [];
  const warnings = [];
  function check(name, pass, detail = '') { results.push({ name, pass, detail }); }

  check('01.doctype_html', /<!doctype\s+html>/i.test(html));
  check('02.no_external_scripts', !/<script[^>]+src\s*=\s*["']https?:\/\//i.test(html) && !/<link[^>]+href\s*=\s*["']https?:\/\//i.test(html));
  check('03.canvas_stage', /<canvas[^>]+id\s*=\s*["']stage["']/i.test(html));
  check('04.ui_stage', /id\s*=\s*["']ui["']/i.test(html));
  check('05.idle_chrome_css', /body\.idle/.test(html));
  check('06.presenter_notes', /\.notes\b/.test(html));
  check('07.presenter_overview', /\.over\b/.test(html));
  check('08.presenter_help', /\.help\b/.test(html));
  check('09.toast_ui', /\.toast\b/.test(html));
  check('10.loader_overlay', /\.load\b/.test(html));
  check('11.webgl2_fallback_notice', /WebGL\s*2/i.test(html));
  check('12.pure_white_dither_guard', /0\.9985/.test(html));
  check('13.window_deck_api', /window\.__deck\s*=/.test(html));
  check('14.window_ready_flag', /window\.ready\s*=\s*true/.test(html));
  check('15.test_seek_hook', /\bseek\s*\(/.test(html));
  check('16.test_trans_hook', /\btrans\s*\(/.test(html));
  check('17.test_perf_hook', /\bperf\s*\(/.test(html));
  check('18.test_resize_draw_hooks', /\bresize\s*\(/.test(html) && /\bdraw\s*\(/.test(html));
  check('19.warmAll_and_park_lifecycle', /\bwarmAll\s*\(/.test(html) && /\bpark\s*\(/.test(html));

  const scripts = [...html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/gi)].map((m) => m[1]);
  const inlineCode = scripts.join('\n;\n');

  let syntaxOk = true, syntaxErr = '';
  if (inlineCode.trim().length > 0) {
    const tmpJs = path.join(os.tmpdir(), `verify-deck-${process.pid}.mjs`);
    fs.writeFileSync(tmpJs, inlineCode, 'utf8');
    try { execFileSync(process.execPath, ['--check', tmpJs], { stdio: 'pipe' }); }
    catch (err) { syntaxOk = false; syntaxErr = err.stderr ? String(err.stderr).slice(0, 500) : err.message; }
    finally { try { fs.unlinkSync(tmpJs); } catch {} }
  }
  check('20.js_syntax_check', syntaxOk, syntaxErr);

  const beatDurs = [];
  function extractBeatCounts(code) {
    const counts = [];
    const re = /\bbeats\s*:\s*(\[|\d+)/g;
    let m;
    while ((m = re.exec(code)) !== null) {
      if (m[1] !== '[') { counts.push(parseInt(m[1], 10) || 0); continue; }
      const startIdx = m.index + m[0].length - 1;
      let idx = startIdx, depth = 0, topCommas = 0, hasToken = false;
      for (; idx < code.length; idx++) {
        const ch = code[idx];
        if (depth === 1 && !/\s/.test(ch) && ch !== ']') hasToken = true;
        if (ch === '[' || ch === '{' || ch === '(') depth++;
        else if (ch === ']' || ch === '}' || ch === ')') { depth--; if (depth === 0) break; }
        else if (depth === 1 && ch === ',') topCommas++;
      }
      counts.push(hasToken ? topCommas + 1 : 0);
      const arrSlice = code.slice(startIdx, idx + 1);
      for (const dm of arrSlice.matchAll(/\bdur\s*:\s*([0-9]+(?:\.[0-9]+)?)/g)) {
        beatDurs.push(parseFloat(dm[1]));
      }
    }
    return counts;
  }
  const beatCounts = extractBeatCounts(inlineCode);

  if (beatCounts.length >= 4) {
    const singleCount = beatCounts.filter((c) => c <= 1).length;
    const maxBeats = Math.max(...beatCounts);
    if ((singleCount / beatCounts.length) > 0.5 || maxBeats < 3) {
      warnings.push(`STATIC_SEQUENCE_RISK: ${singleCount}/${beatCounts.length} chapters have <=1 beat (maxBeats=${maxBeats}).`);
    }
  }
  if (beatDurs.length >= 8) {
    const avgBeatDur = beatDurs.reduce((a, b) => a + b, 0) / beatDurs.length;
    const longBeats = beatDurs.filter((d) => d > 8.0).length;
    if ((longBeats / beatDurs.length) >= 0.40 || avgBeatDur > 7.4) {
      warnings.push(`PACING_BLOAT_RISK: ${longBeats}/${beatDurs.length} beats exceed 8.0s (avg=${avgBeatDur.toFixed(2)}s). Tighten beats to 3.5-7.5s unless continuous irreversible physical spectacle unfolds on screen.`);
    }
  }

  // v10 Sentinel 1: Player Chrome & Meta Copy Leak
  const htmlMarkupOnly = html.replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, '');
  const hasChromeTags = /<(?:header|footer)\b/i.test(htmlMarkupOnly);
  const hasChromeClasses = /class\s*=\s*["'][^"']*(?:\btimeline\b|\bprog-fill\b|\bshelf\b|\bnavbar\b|\btopbar\b)[^"']*["']/i.test(htmlMarkupOnly);
  const hasMetaUiWords = /(?:开始放映|进入放映|交互电影|交互演示)/.test(html);
  if (hasChromeTags || hasChromeClasses || hasMetaUiWords) {
    warnings.push(`PLAYER_CHROME_VIOLATION: Detected persistent player chrome (chromeTags=${hasChromeTags}, chromeClasses=${hasChromeClasses}, metaWords=${hasMetaUiWords}). Keep #ui pure zero-chrome.`);
  }

  // v10 Sentinel 2: Constant Sine-Wave Drone Audio (both oscillators AND looping sine-sum AudioBuffers)
  const authoredJs = scripts.length ? scripts[scripts.length - 1] : inlineCode;
  const oscMatches = authoredJs.match(/\bcreateOscillator\s*\(/g) || [];
  const stopMatches = authoredJs.match(/\.\s*stop\s*\(/g) || [];
  const hasEndlessOsc = oscMatches.length > stopMatches.length;
  const hasLoopSineBuf = /\bmake(?:Harmonic)?Loop\b[\s\S]{0,600}Math\.sin[\s\S]{0,1200}loop\s*=\s*(?:true|!0)/i.test(authoredJs);
  if (hasEndlessOsc || hasLoopSineBuf) {
    warnings.push(`CONSTANT_DRONE_AUDIO_RISK: createOscillator=${oscMatches.length}, .stop()=${stopMatches.length}, loopSineBuf=${hasLoopSineBuf}. Ban continuous buzzing drones; use Karplus-Strong pluck, marimba, finite swells with .stop(), or foley.`);
  }

  // v12 Sentinel: Default-Muted Silent Stage (match declaration only, not mute toggle assignments)
  if (/\b(?:let|var)\s+(?:[^;,\n]*,\s*)?muted\s*=\s*true\b/.test(authoredJs)) {
    warnings.push('DEFAULT_MUTED_AUDIO_RISK: audio initializes muted=true on a zero-chrome stage so 95% of viewers hear silence. Default muted=false and arm pendingScore for first-gesture unlock.');
  }

  // v12 Sentinel: Spherical atan() UV sampling a mipmapped texture without textureGrad (polar ±pi seam bug)
  if (/generateMipmap/.test(authoredJs) && /\batan\s*\([^)]+\)[\s\S]{0,240}\btexture\s*\(/.test(authoredJs) && !/\batan\s*\([^)]+\)[\s\S]{0,240}\btextureGrad\s*\(/.test(authoredJs) && !/(?:\btex2D\s*\([^)]*,\s*false\s*\)|\bmips\s*[:=]\s*false\b|\bgenerateMipmaps\s*=\s*false\b)/.test(authoredJs)) {
    warnings.push('SPHERE_ATAN_MIP_SEAM_RISK: Shader computes spherical atan() UV and samples a mipmapped texture via texture(), causing dark ±pi polar seam artifacts. Disable mipmaps (tex2D(..., false)) or use textureGrad.');
  }

  // v10 Sentinel 3: Recycled Parametric Sculpture Generator
  if (beatCounts.length >= 5) {
    const hasSharedShapesArr = /\b(?:const|let|var)\s+shapes\s*=\s*\[/.test(authoredJs);
    const hasLocusFactory = /\bvec3\s+locus\s*\(/.test(authoredJs);
    if (hasSharedShapesArr && hasLocusFactory) {
      warnings.push(`RECYCLED_SCULPTURE_FACTORY_RISK: ${beatCounts.length}-chapter deck reuses a shared parametric strip generator ('shapes' + 'locus()'). Build distinct recognizable physical worlds per chapter.`);
    }
  }

  const hasExpSnap = /s\s*=\s*mix\s*\(\s*s\s*,\s*sTarget/.test(inlineCode);
  const hasBeatDurations = /\bbeats\s*:\s*\[\s*\{[\s\S]*?\bdur\s*:/.test(inlineCode);
  if (hasExpSnap && !hasBeatDurations) {
    warnings.push('EXPONENTIAL_SNAP_RISK: Camera/progress uses `s = mix(s, sTarget, ...)` snap without real-second beat durations `{ dur, hold, delay }`.');
  }

  if (beatCounts.length >= 6) {
    const emptyParkCount = (inlineCode.match(/\bpark\s*\([^)]*\)\s*\{\s*\}/g) || []).length;
    const hasRealParkLogic = /\b(gfx\.park|deleteFramebuffer|deleteTexture|resizeFboRecord|\.dispose\s*\()/i.test(inlineCode);
    if (emptyParkCount >= 3 || !hasRealParkLogic) {
      warnings.push(`STUB_PARK_RISK: Deep ${beatCounts.length}-chapter deck lacks real GPU FBO/target parking (emptyPark=${emptyParkCount}).`);
    }
  }

  const allCutMatches = [...inlineCode.matchAll(/\b(?:cut|enterWith)\s*:\s*['"]([^'"]+)['"]/g)]
    .map((m) => m[1]).filter((c) => c && c !== 'null' && c !== 'none');
  // Exclude same-world 'one-take' continuations (zero cut) from cross-world cut repetition/streak budgets
  const cutMatches = allCutMatches.filter((c) => c !== 'one-take');
  if (cutMatches.length >= 4 && new Set(cutMatches).size <= 1) {
    warnings.push(`UNIFORM_TRANSITION_RISK: All ${cutMatches.length} cross-world chapter cuts repeat '${cutMatches[0]}'.`);
  }
  let streakLen = 1, maxStreak = cutMatches.length ? 1 : 0, streakType = '';
  for (let k = 1; k < cutMatches.length; k++) {
    if (cutMatches[k] === cutMatches[k - 1]) {
      streakLen++;
      if (streakLen > maxStreak) { maxStreak = streakLen; streakType = cutMatches[k]; }
    } else { streakLen = 1; }
  }
  if (cutMatches.length >= 5 && maxStreak >= 3) {
    warnings.push(`CONSECUTIVE_TRANSITION_STREAK: Detected ${maxStreak} consecutive '${streakType}' cuts in a row. Alternate genuine cross-world continuity cuts through Act II/III.`);
  }
  if (cutMatches.length >= 5) {
    const portalCount = cutMatches.filter((c) => /portal/i.test(c)).length;
    if ((portalCount / cutMatches.length) >= 0.60) {
      warnings.push(`PORTAL_CLICHE_OVERUSE_RISK: ${portalCount}/${cutMatches.length} cross-world cuts use rectangular portals (ceiling < 60%, target <= 40%). Use shared-world one-take, occluder-pass, match-cut, atmosphere-pass, or whip-cut.`);
    }
  }
  const atmoCount = cutMatches.filter((c) => /^atmosphere-pass$/i.test(c)).length;
  let hasConsecutiveAtmo = false;
  for (let k = 1; k < cutMatches.length; k++) {
    if (/^atmosphere-pass$/i.test(cutMatches[k]) && /^atmosphere-pass$/i.test(cutMatches[k - 1])) {
      hasConsecutiveAtmo = true;
      break;
    }
  }
  if (atmoCount >= 2 || hasConsecutiveAtmo) {
    warnings.push(`FOG_TELEPORT_OVERUSE_RISK: Detected ${atmoCount} 'atmosphere-pass' fog/veil cuts${hasConsecutiveAtmo ? ' (including consecutive fog-teleports)' : ''} (hard cap <= 1 per deck, never consecutive). Anchor cross-world transitions on a physical scene element (one-take morph, motif occluder-pass, aligned match-cut, or earned 4-corner portal) instead of erasing worlds in fog.`);
  }

  // v14 Sentinel 1: Fake 2D Screen-Space Curtain Wipes (replaces 2D wipe clichés)
  const fakeLegacyCuts = [...new Set(allCutMatches.filter((c) => ['occlusion-wipe', 'iris-bloom', 'fluid-wash', 'plane-fold'].includes(c)))];
  const fake2dCustom = [];
  const outwardClampCuts = [];
  const outwardUvRe = /\(\s*v?uv\s*-\s*(?:vec2\s*\(\s*0\.5|0\.5|\w+)\s*\)\s*\*\s*\(?\s*1\.\d|v?uv\s*\+\s*(?:parallax|\(\s*v?uv\s*-)|\+\s*parallax\b/i;
  const regRe = /registerTransition\s*\(\s*['"]([^'"]+)['"]\s*,\s*\{([\s\S]{0,2400}?)\}\s*\)/g;
  let rm;
  while ((rm = regRe.exec(authoredJs)) !== null) {
    const tName = rm[1], body = rm[2];
    const hasBoundaryWipe = /\bsmoothstep\s*\([^)]*(?:v?uv\.[xy]|length\s*\(\s*(?:v?uv|p)|front|axis|hinge)/i.test(body);
    const hasVolumetricPass = /\buPassColor\b|\bveil\b/i.test(body);
    const hasPortalH = /\buPortalInvH\b/.test(body);
    if (hasBoundaryWipe && !hasVolumetricPass && !hasPortalH) fake2dCustom.push(tName);
    if (outwardUvRe.test(body)) outwardClampCuts.push(tName);
  }
  if (fakeLegacyCuts.length || fake2dCustom.length) {
    warnings.push(`FAKE_2D_WIPE_RISK: Detected 2D screen-space curtain wipe(s) [${[...fakeLegacyCuts, ...fake2dCustom].join(', ')}]. Replace with one-take, occluder-pass, match-cut, atmosphere-pass, whip-cut, or earned 4-corner portal.`);
  }
  const builtInFsRe = /const\s+([A-Z0-9_]+_FS)\s*=\s*`[\s\S]{0,2000}?uTexA[\s\S]{0,2000}?uTexB[\s\S]{0,2000}?`;/g;
  let fm;
  while ((fm = builtInFsRe.exec(authoredJs)) !== null) {
    if (outwardUvRe.test(fm[0])) outwardClampCuts.push(fm[1]);
  }
  if (outwardClampCuts.length) {
    warnings.push(`TRANSITION_UV_OUTWARD_CLAMP_RISK: Transition shader(s) [${[...new Set(outwardClampCuts)].join(', ')}] scale UVs outward past [0,1] causing edge clamp barcode streaking. Scale inward toward 0.5/focal instead.`);
  }

  const posMatches = [...inlineCode.matchAll(/\bpos\s*:\s*['"]([^'"]+)['"]/g)].map((m) => m[1]);
  if (beatCounts.length >= 4 && posMatches.length >= 6) {
    const freq = {};
    for (const p of posMatches) freq[p] = (freq[p] || 0) + 1;
    const topEntry = Object.entries(freq).sort((a, b) => b[1] - a[1])[0];
    const allBottomCorners = posMatches.length >= 8 && posMatches.every((p) => p === 'left-low' || p === 'right-low');
    if ((topEntry && topEntry[1] / posMatches.length >= 0.85) || allBottomCorners) {
      warnings.push(`UNIFORM_CAPTION_LAYOUT_RISK: ${posMatches.length} captions lack centered/hero variety (top='${topEntry?.[0]}': ${topEntry?.[1]}/${posMatches.length}).`);
    }
  }

  const stdMatCount = (inlineCode.match(/\bMeshStandardMaterial\b/g) || []).length;
  const fbmNoiseCount = (inlineCode.match(/\b(fbm|vnoise|snoise|cnoise)\b/g) || []).length;
  const boxGeoCount = (inlineCode.match(/\bBoxGeometry\b/g) || []).length;
  const cylGeoCount = (inlineCode.match(/\bCylinderGeometry\b/g) || []).length;
  const sphereGeoCount = (inlineCode.match(/\bSphereGeometry\b/g) || []).length;
  const coneGeoCount = (inlineCode.match(/\bConeGeometry\b/g) || []).length;
  const primGeoCount = boxGeoCount + cylGeoCount + sphereGeoCount + coneGeoCount;

  if (stdMatCount >= 10 && fbmNoiseCount < 10) {
    warnings.push(`PLASTIC_PRIMITIVE_RISK: stdMatCount=${stdMatCount} with only fbm/noise=${fbmNoiseCount}.`);
  }
  if (primGeoCount >= 12 || ((coneGeoCount + sphereGeoCount) >= 4 && stdMatCount >= 4)) {
    warnings.push(`LOWPOLY_TOY_RISK: primitive geometries=${primGeoCount}.`);
  }

  const hasInstancedOrThree = primGeoCount > 0 || /\b(InstancedBufferGeometry|ShaderMaterial|drawElementsInstanced|drawArraysInstanced)\b/.test(inlineCode);
  const has3dRayCamera = /(map\w*\s*\(\s*vec3|lookAt\w*\s*\(|raymarch|march|normalize\s*\(\s*vec3\s*\(\s*uv|\bro\s*=|\brd\s*=)/i.test(inlineCode);
  if (!hasInstancedOrThree && !has3dRayCamera) {
    warnings.push('2D_WALLPAPER_RISK: No 3D meshes, instanced geometry, or 3D raymarching camera basis detected.');
  }

  let failed = 0;
  for (const r of results) { if (!r.pass) failed++; console.log(`${r.pass ? 'PASS' : 'FAIL'} ${r.name}${r.detail ? ' — ' + r.detail : ''}`); }
  for (const w of warnings) console.log(`WARN ${w}`);
  console.log(`SUMMARY: ${results.length - failed}/${results.length} passed, ${warnings.length} warnings (chaptersDetected=${beatCounts.length}, beats=[${beatCounts.join(',')}])`);
  process.exit(failed > 0 ? 1 : 0);
}
