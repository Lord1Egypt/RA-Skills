#!/usr/bin/env node
// framecraft command line. Run `framecraft help` for the list of commands.
import { readFileSync, existsSync, mkdirSync, copyFileSync, readdirSync, statSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const here = path.dirname(fileURLToPath(import.meta.url));
const pkg = JSON.parse(readFileSync(path.join(here, '..', 'package.json'), 'utf8'));

function parseArgs(argv) {
  const pos = [], o = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const [k, v] = a.slice(2).split('=');
      const key = k.replace(/-([a-z])/g, (_, c) => c.toUpperCase());
      if (v !== undefined) o[key] = v;
      else if (argv[i + 1] != null && !argv[i + 1].startsWith('-')) o[key] = argv[++i];
      else o[key] = true;
    } else if (a === '-o') o.out = argv[++i];
    else if (a === '-t') o.time = argv[++i];
    else pos.push(a);
  }
  return { pos, o };
}

const HELP = `framecraft ${pkg.version}: one HTML file in, a frame-exact video out.

  framecraft init <folder>                 start a new video from the starter template
  framecraft check <video.html> [--json]   find problems (static + sampled frames) before rendering
  framecraft still <video.html> -t 2.5 -o frame.png [--scale 0.5]
  framecraft sheet <video.html> -o sheet.png [--count 12] [--cols 4]   contact sheet to review the whole video
  framecraft render <video.html> -o out/video.mp4 [options]
      --fps 30  --scale 0.5 (quick draft)  --from 2 --to 6  --workers 4  --crf 18
      -o x.webm | x.mov | x.gif | frames.png (PNG sequence)   --transparent (webm/mov/png)   --mute
  framecraft doctor                        check Node, ffmpeg and Chrome

Chrome, Chromium, Edge or Brave must be installed (or set FRAMECRAFT_CHROME); ffmpeg must be on PATH.
`;

async function main() {
  const [cmd, ...rest] = process.argv.slice(2);
  const { pos, o } = parseArgs(rest);
  if (!cmd || cmd === 'help' || cmd === '--help' || cmd === '-h') { process.stdout.write(HELP); return; }
  if (cmd === '--version' || cmd === 'version') { process.stdout.write(pkg.version + '\n'); return; }

  if (cmd === 'init') {
    const dir = pos[0] || 'my-video';
    const src = path.join(here, '..', 'templates', o.template || 'starter');
    if (!existsSync(src)) throw new Error(`No template "${o.template}".`);
    mkdirSync(dir, { recursive: true });
    for (const f of readdirSync(src)) {
      const dest = path.join(dir, f);
      if (existsSync(dest)) { process.stdout.write(`kept existing ${dest}\n`); continue; }
      if (statSync(path.join(src, f)).isFile()) copyFileSync(path.join(src, f), dest);
    }
    process.stdout.write(`Ready: ${path.join(dir, 'video.html')}\nNext: framecraft check ${path.join(dir, 'video.html')} && framecraft render ${path.join(dir, 'video.html')} -o ${path.join(dir, 'out', 'video.mp4')}\n`);
    return;
  }

  if (cmd === 'doctor') {
    const { findChrome, Browser } = await import('./chrome.mjs');
    const { ffmpegPath } = await import('./ffmpeg.mjs');
    const major = Number(process.versions.node.split('.')[0]);
    const line = (ok, msg) => process.stdout.write(`${ok ? '✓' : '✖'} ${msg}\n`);
    line(major >= 20, `Node ${process.versions.node}${major >= 20 ? '' : ' (needs 20 or newer)'}`);
    const ff = ffmpegPath();
    if (ff) { const v = spawnSync(ff, ['-version'], { encoding: 'utf8' }).stdout.split('\n')[0]; line(true, `${v} (${ff})`); }
    else line(false, 'ffmpeg not found: install it from https://ffmpeg.org/download.html or set FRAMECRAFT_FFMPEG');
    const c = findChrome();
    if (!c) line(false, 'No Chrome, Chromium, Edge or Brave found: install one or set FRAMECRAFT_CHROME');
    else {
      try { const b = await Browser.launch({ executable: c }); line(true, `${b.version} (${c})`); await b.close(); }
      catch (e) { line(false, `Found ${c} but it did not start: ${e.message.split('\n')[0]}`); }
    }
    line(true, `framecraft ${pkg.version}`);
    return;
  }

  const file = pos[0];
  if (!file) throw new Error(`Usage: framecraft ${cmd} <video.html> ...  (framecraft help)`);

  if (cmd === 'check') {
    const { staticCheck, liveCheck, printIssues } = await import('./check.mjs');
    let issues = staticCheck(file);
    if (!o.static) {
      try {
        const { sample } = await import('./render.mjs');
        const run = await sample(file, { step: Number(o.step) || 0.5, chrome: o.chrome });
        issues = issues.concat(liveCheck(run));
        if (!o.json) process.stdout.write(`checked ${run.samples.length} moments over ${run.info.duration.toFixed(2)} s (${run.info.width}x${run.info.height} @ ${run.info.fps} fps)\n`);
      } catch (e) {
        const noBrowser = /No Chrome|did not start|Browser exited|ENOENT/.test(e.message);
        issues.push(noBrowser
          ? { level: 'warn', code: 'no-browser', msg: `Only the file was checked, not its frames: ${e.message.split('\n')[0]}` }
          : { level: 'error', code: 'page-error', msg: `The page failed while opening or playing: ${e.message.split('\n')[0]}` });
      }
    }
    printIssues(issues, o.json);
    if (issues.some((i) => i.level === 'error')) process.exitCode = 1;
    return;
  }

  if (cmd === 'still') {
    const { stills } = await import('./render.mjs');
    const times = String(o.time ?? o.at ?? 0).split(',').map(Number);
    const out = o.out || 'still.png';
    const r = await stills(file, times, (t) => (times.length > 1 ? out.replace(/(\.png)?$/i, `-${t}s.png`) : out), { scale: Number(o.scale) || 1, chrome: o.chrome, transparent: !!o.transparent });
    for (const w of r.written) process.stdout.write(`${w}\n`);
    for (const l of r.logs.filter((x) => x.type === 'error' || /\[framecraft\]/.test(x.text))) process.stderr.write(`page: ${l.text}\n`);
    return;
  }

  if (cmd === 'sheet') {
    const { sheet } = await import('./render.mjs');
    const r = await sheet(file, o.out || 'sheet.png', { count: Number(o.count) || 12, cols: Number(o.cols) || 4, scale: Number(o.scale) || 0.25, chrome: o.chrome });
    process.stdout.write(`${r.out}\nframes at (left to right, top to bottom): ${r.times.map((t) => t + 's').join(', ')}\n`);
    return;
  }

  if (cmd === 'render') {
    const { render } = await import('./render.mjs');
    const r = await render(file, {
      out: o.out, fps: o.fps, scale: o.scale ? Number(o.scale) : 1, from: o.from != null ? Number(o.from) : undefined, to: o.to != null ? Number(o.to) : undefined,
      workers: o.workers, crf: o.crf, quality: o.quality, transparent: !!o.transparent, mute: !!o.mute, png: !!o.png, chrome: o.chrome,
      frames: !!o.frames, gifFps: o.gifFps, gifWidth: o.gifWidth, quiet: !!o.json,
    });
    const problems = r.logs.filter((x) => x.type === 'error' || /\[framecraft\]/.test(x.text));
    if (o.json) process.stdout.write(JSON.stringify({ out: r.out, frames: r.frames, seconds: r.seconds, audio: r.audio || 0, problems: problems.map((p) => p.text) }) + '\n');
    else {
      for (const l of problems) process.stderr.write(`page: ${l.text}\n`);
      process.stdout.write(`✓ ${r.out} (${r.frames} frames${r.audio ? `, ${r.audio} audio clip${r.audio > 1 ? 's' : ''}` : ''}, rendered in ${r.seconds.toFixed(1)} s)\n`);
    }
    return;
  }

  throw new Error(`Unknown command "${cmd}". Run framecraft help.`);
}

main().catch((e) => { process.stderr.write(`✖ ${e.message}\n`); process.exitCode = 1; });

