// Turns a composition (one HTML file) into pictures and video files.
import { readFileSync, mkdtempSync, rmSync, mkdirSync, writeFileSync, existsSync } from 'node:fs';
import { tmpdir, cpus } from 'node:os';
import path from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { Browser } from './chrome.mjs';
import { frameEncoder, concat, muxAudio, toGif, tile } from './ffmpeg.mjs';

const RUNTIME = readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), 'runtime.js'), 'utf8');

export function compositionUrl(file) {
  if (/^https?:\/\//.test(file)) return file;
  const abs = path.resolve(file);
  if (!existsSync(abs)) throw new Error(`File not found: ${file}`);
  return pathToFileURL(abs).href;
}

function readSize(file) { // width/height from <html data-width data-height>, before the page opens
  if (/^https?:/.test(file)) return { width: 1920, height: 1080 };
  const head = readFileSync(file, 'utf8').slice(0, 4000);
  const tag = (head.match(/<html\b[^>]*>/i) || [''])[0];
  const w = Number((tag.match(/data-width\s*=\s*["']?(\d+)/i) || [])[1]) || 1920;
  const h = Number((tag.match(/data-height\s*=\s*["']?(\d+)/i) || [])[1]) || 1080;
  return { width: w, height: h };
}

export async function openComposition(browser, file, { scale = 1, transparent = false } = {}) {
  const size = readSize(file);
  const page = await browser.newPage(size);
  await page.open(compositionUrl(file), { ...size, runtime: RUNTIME, transparent });
  const info = await page.eval('window.fc.__ready()');
  if (info.width !== size.width || info.height !== size.height || scale !== 1) {
    await page.send('Emulation.setDeviceMetricsOverride', { width: info.width, height: info.height, deviceScaleFactor: scale, mobile: false });
  }
  return { page, info };
}

const log = (quiet, ...a) => { if (!quiet) process.stderr.write(a.join(' ')); };

export async function render(file, opts = {}) {
  const out = path.resolve(opts.out || 'out/video.mp4');
  const ext = path.extname(out).slice(1).toLowerCase() || 'mp4';
  const kind = ext === 'gif' ? 'gif' : ext === 'webm' ? 'webm' : ext === 'mov' ? 'mov' : ext === 'png' || opts.frames ? 'png' : 'mp4';
  const alpha = !!opts.transparent && (kind === 'webm' || kind === 'mov' || kind === 'png');
  if (opts.transparent && !alpha) throw new Error('Transparent output needs .webm, .mov or a PNG frame folder (--frames).');
  mkdirSync(path.dirname(out), { recursive: true });
  const work = mkdtempSync(path.join(tmpdir(), 'framecraft-render-'));
  const browser = await Browser.launch({ executable: opts.chrome });
  const started = Date.now();
  try {
    const first = await openComposition(browser, file, { scale: opts.scale || 1, transparent: alpha });
    const info = first.info;
    const fps = Number(opts.fps) || info.fps;
    const total = Math.max(1, Math.round(info.duration * fps));
    const from = Math.max(0, Math.round((opts.from != null ? opts.from : 0) * fps));
    const to = Math.min(total, opts.to != null ? Math.round(opts.to * fps) : total);
    const count = to - from;
    if (count <= 0) throw new Error('Nothing to render: --from is after --to or the end.');
    const workers = Math.max(1, Math.min(Number(opts.workers) || Math.min(4, Math.max(1, cpus().length - 1)), Math.ceil(count / (fps * 2))));
    const imgFormat = alpha || kind === 'png' || opts.png ? 'png' : 'jpeg';
    log(opts.quiet, `framecraft: ${path.basename(file)} → ${path.relative(process.cwd(), out) || out}: ${info.width}x${info.height} @ ${fps} fps, ${(count / fps).toFixed(2)} s, ${count} frames, ${workers} worker${workers > 1 ? 's' : ''}\n`);

    const pages = [first.page];
    for (let i = 1; i < workers; i++) pages.push((await openComposition(browser, file, { scale: opts.scale || 1, transparent: alpha })).page);
    const per = Math.ceil(count / workers);
    let done = 0;
    const segKind = kind === 'gif' ? 'mp4' : kind;
    const segExt = segKind === 'png' ? '' : segKind;
    const parts = [];
    const progress = () => {
      if (opts.quiet) return;
      const pct = Math.floor((done / count) * 100);
      process.stderr.write(`\r  rendering ${String(pct).padStart(3)}%  (${done}/${count})`);
    };
    await Promise.all(pages.map(async (page, w) => {
      const a = from + w * per, b = Math.min(to, a + per);
      if (a >= b) return;
      let enc = null;
      if (segKind === 'png') mkdirSync(out.replace(/\.png$/i, ''), { recursive: true });
      else {
        const seg = path.join(work, `part-${String(w).padStart(3, '0')}.${segExt}`);
        parts[w] = seg;
        enc = frameEncoder({ fps, out: seg, kind: segKind, alpha, crf: opts.crf });
      }
      for (let f = a; f < b; f++) {
        await page.eval(`window.fc.__seek(${(f / fps).toFixed(6)})`);
        const img = await page.screenshot({ format: imgFormat, quality: Number(opts.quality) || 95 });
        if (enc) await enc.write(img);
        else writeFileSync(path.join(out.replace(/\.png$/i, ''), `frame-${String(f).padStart(5, '0')}.png`), img);
        done++;
        if (done % 5 === 0 || done === count) progress();
      }
      if (enc) await enc.end();
    }));
    if (!opts.quiet) process.stderr.write('\n');
    const logs = (await Promise.all(pages.map((p) => p.logs))).flat();
    if (segKind === 'png') return { out: out.replace(/\.png$/i, ''), info, frames: count, logs, seconds: (Date.now() - started) / 1000 };

    const media = (await first.page.eval('window.fc.__media()')).filter((m) => m.src);
    const joined = path.join(work, `joined.${segExt}`);
    const segs = parts.filter(Boolean);
    if (segs.length === 1) writeFileSync(joined, readFileSync(segs[0])); else await concat(segs, joined, path.join(work, 'parts.txt'));
    const span = count / fps;
    const shifted = media.map((m) => ({ ...m, start: m.start - from / fps, end: m.end != null ? m.end - from / fps : null }))
      .map((m) => (m.start < 0 ? { ...m, trim: m.trim - m.start, start: 0 } : m))
      .filter((m) => (m.end == null || m.end > 0) && m.start < span);
    let final = joined;
    if (shifted.length && kind !== 'gif' && !opts.mute) {
      const withAudio = path.join(work, `final.${segExt}`);
      if (await muxAudio(joined, shifted, span, withAudio, segKind)) final = withAudio;
    }
    if (kind === 'gif') await toGif(final, out, { fps: Math.min(fps, Number(opts.gifFps) || 15), width: Number(opts.gifWidth) || Math.min(info.width, 720) });
    else writeFileSync(out, readFileSync(final));
    return { out, info: { ...info, fps }, frames: count, audio: kind === 'gif' || opts.mute ? 0 : shifted.length, logs, seconds: (Date.now() - started) / 1000 };
  } finally {
    await browser.close();
    rmSync(work, { recursive: true, force: true });
  }
}

export async function stills(file, times, outFor, opts = {}) {
  const browser = await Browser.launch({ executable: opts.chrome });
  try {
    const { page, info } = await openComposition(browser, file, { scale: opts.scale || 1, transparent: !!opts.transparent });
    const written = [];
    for (const t of times) {
      await page.eval(`window.fc.__seek(${Number(t).toFixed(6)})`);
      const p = outFor(t);
      mkdirSync(path.dirname(path.resolve(p)), { recursive: true });
      writeFileSync(p, await page.screenshot({ format: 'png' }));
      written.push(p);
    }
    return { info, written, logs: page.logs };
  } finally { await browser.close(); }
}

export async function sheet(file, out, { count = 12, cols = 4, scale = 0.25, chrome } = {}) {
  const work = mkdtempSync(path.join(tmpdir(), 'framecraft-sheet-'));
  try {
    const probe = await Browser.launch({ executable: chrome });
    let duration;
    try { duration = (await openComposition(probe, file)).info.duration; } finally { await probe.close(); }
    const times = Array.from({ length: count }, (_, i) => +(((i + 0.5) / count) * duration).toFixed(3));
    const r = await stills(file, times, (t) => path.join(work, `s-${String(Math.round(t * 1000)).padStart(7, '0')}.png`), { scale, chrome });
    mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
    await tile(r.written, out, cols);
    return { out, times, info: r.info };
  } finally { rmSync(work, { recursive: true, force: true }); }
}

// Samples the video for `framecraft check`: what is on screen, and whether frames change.
export async function sample(file, { step = 0.5, chrome } = {}) {
  const browser = await Browser.launch({ executable: chrome });
  try {
    const { page, info } = await openComposition(browser, file, { scale: 0.25 });
    const samples = [];
    for (let t = 0; t < info.duration; t += step) {
      await page.eval(`window.fc.__seek(${t.toFixed(4)})`);
      const seen = await page.eval('window.fc.__inspect()');
      const img = await page.screenshot({ format: 'jpeg', quality: 60 });
      samples.push({ t: +t.toFixed(3), seen, img });
    }
    return { info, samples, logs: page.logs, version: browser.version };
  } finally { await browser.close(); }
}
