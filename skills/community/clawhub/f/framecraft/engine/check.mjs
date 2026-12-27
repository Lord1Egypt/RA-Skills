// `framecraft check`: finds the mistakes that make a video look broken, before a full render.
// Static checks read the HTML file; live checks open it in Chrome and look at sampled frames.
import { readFileSync, existsSync } from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';

export const PRESETS = ['fade', 'rise', 'drop', 'slide-left', 'slide-right', 'pop', 'zoom', 'blur', 'focus', 'wipe', 'wipe-up', 'iris', 'flip', 'swing', 'stamp', 'draw'];
export const TRANSITIONS = ['fade', 'dip', 'push-left', 'push-right', 'push-up', 'push-down', 'slide-left', 'slide-right', 'slide-up', 'slide-down',
  'cover-left', 'cover-right', 'cover-up', 'cover-down', 'wipe-left', 'wipe-right', 'wipe-up', 'wipe-down', 'iris', 'zoom', 'blur',
  'whip-left', 'whip-right', 'whip-up', 'whip-down', 'cut', 'none'];

const attrs = (tag) => {
  const o = {};
  for (const m of tag.matchAll(/([\w:-]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g)) o[m[1].toLowerCase()] = m[2] ?? m[3] ?? m[4] ?? '';
  return o;
};

export function staticCheck(file) {
  const issues = [];
  const add = (level, code, msg) => issues.push({ level, code, msg });
  const html = readFileSync(file, 'utf8');
  const root = (html.match(/<html\b[^>]*>/i) || [null])[0];
  if (!root) { add('error', 'no-html-tag', 'No <html> tag: put the video settings on it, e.g. <html data-width="1920" data-height="1080" data-fps="30">.'); return issues; }
  const ra = attrs(root.slice(5, -1));
  for (const k of ['data-width', 'data-height']) {
    if (!(k in ra)) add('warn', 'size-missing', `<html> has no ${k}; using ${k === 'data-width' ? 1920 : 1080}.`);
    else if (Number(ra[k]) % 2) add('error', 'odd-size', `${k}="${ra[k]}" must be an even number for MP4.`);
  }
  if (ra['data-fps'] && ![24, 25, 30, 50, 60].includes(Number(ra['data-fps']))) add('info', 'odd-fps', `data-fps="${ra['data-fps']}" is unusual; 24, 25, 30 or 60 are safest.`);
  for (const m of html.matchAll(/<([a-z][\w-]*)\b([^>]*)>/gi)) {
    const a = attrs(m[2]);
    const where = `<${m[1]}${a.id ? ' id="' + a.id + '"' : a.class ? ' class="' + a.class + '"' : ''}>`;
    for (const k of ['data-in', 'data-out']) {
      if (a[k] == null) continue;
      const name = a[k].trim().split(/\s+/)[0];
      if (!PRESETS.includes(name)) add('error', 'unknown-preset', `${where} ${k}="${a[k]}": "${name}" is not a preset. Presets: ${PRESETS.join(', ')}.`);
    }
    if (a['data-transition'] != null) {
      const name = a['data-transition'].trim().split(/\s+/)[0];
      if (!TRANSITIONS.includes(name)) add('error', 'unknown-transition', `${where} data-transition="${a['data-transition']}": unknown. Use one of: ${TRANSITIONS.join(', ')}.`);
    }
    for (const k of ['src', 'href']) {
      const v = a[k];
      if (!v || /^(data:|#|https?:|mailto:)/.test(v) || m[1].toLowerCase() === 'a') continue;
      const p = path.resolve(path.dirname(file), decodeURI(v.split(/[?#]/)[0]));
      if (!existsSync(p)) add('error', 'missing-file', `${where} ${k}="${v}" does not exist.`);
    }
    if (/^(https?:)/.test(a.src || '') || (m[1].toLowerCase() === 'link' && /^https?:/.test(a.href || ''))) {
      add('info', 'network', `${where} loads ${a.src || a.href} from the internet; keep a local copy so renders work offline and never change.`);
    }
  }
  // scenes need a length
  for (const m of html.matchAll(/<([a-z][\w-]*)\b[^>]*\bdata-scenes\b[^>]*>/gi)) {
    const start = m.index + m[0].length;
    const tag = m[1];
    // walk direct children roughly: the first-level tags after the container opens
    let depth = 0; const kids = [];
    const re = /<(\/?)([a-z][\w-]*)\b([^>]*?)(\/?)>/gi; re.lastIndex = start;
    let t;
    while ((t = re.exec(html))) {
      const voidTag = /^(img|br|hr|input|meta|link|source|area|col|embed|wbr)$/i.test(t[2]) || t[4];
      if (t[1]) { if (depth === 0) break; depth--; continue; }
      if (depth === 0 && !/^(script|template|style)$/i.test(t[2])) kids.push(attrs(t[3]));
      if (!voidTag) depth++;
    }
    kids.forEach((k, n) => { if (k['data-dur'] == null) add('error', 'scene-no-dur', `Scene ${n + 1} in <${tag} data-scenes> has no data-dur (it would last 3 s).`); });
  }
  if (/\b(gsap|anime|framer-motion)\b/.test(html) && /<script[^>]+src=/.test(html)) add('info', 'other-lib', 'Another animation library is loaded. It works only if it uses requestAnimationFrame or timers (the clock is virtual); prefer fc.tween.');
  if (/\bsetTimeout\([^,]+,\s*\d{4,}\)/.test(html)) add('info', 'long-timer', 'A long setTimeout drives the timeline; data-start or fc.tween timings are easier to edit.');
  return issues;
}

export function liveCheck(run) {
  const issues = [];
  const add = (level, code, msg) => issues.push({ level, code, msg });
  const { info, samples, logs } = run;
  const minFont = Math.round(Math.min(info.width, info.height) / 30);
  const seen = new Set();
  const once = (key, level, code, msg) => { if (!seen.has(key)) { seen.add(key); add(level, code, msg); } };
  for (const l of logs) {
    if (l.type === 'error') once('log:' + l.text, 'error', 'page-error', `Page error: ${l.text}`);
    else if (/\[framecraft\]/.test(l.text)) once('log:' + l.text, 'warn', 'runtime', l.text.replace('[framecraft] ', ''));
  }
  for (const s of samples) {
    for (const o of s.seen.overflow) once('of:' + o.sel + o.text, 'error', 'off-frame', `At ${s.t}s "${o.text}" (${o.sel}) runs past the frame edge [${o.rect.map(Math.round).join(', ')}].`);
    for (const tx of s.seen.texts) if (tx.fontSize < minFont && tx.opacity > 0.5) once('small:' + tx.sel, 'warn', 'small-text', `At ${s.t}s "${tx.text}" (${tx.sel}) is ${tx.fontSize}px; under ${minFont}px is hard to read on a phone.`);
    for (const im of s.seen.images) once('img:' + im, 'error', 'broken-image', `Image ${im} did not load.`);
    const texts = s.seen.texts.filter((x) => x.opacity > 0.5 && !x.moving);  // scenes mid-transition overlap on purpose
    for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
      if (/^span\.fc-(char|word)$/.test(texts[i].sel) && texts[i].sel === texts[j].sel) continue;
      if (texts[i].text === texts[j].text) continue;   // the same words stacked on purpose: glow, colour bleed, shadow copies   // pieces of one split line, mid-entrance
      const a = texts[i].rect, b = texts[j].rect;
      const ix = Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])), iy = Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]));
      const small = Math.min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]));
      const k = 6; // px of slack: inline text boxes poke out of their parent by a few px
      const nested = (a[0] <= b[0] + k && a[1] <= b[1] + k && a[2] >= b[2] - k && a[3] >= b[3] - k) || (b[0] <= a[0] + k && b[1] <= a[1] + k && b[2] >= a[2] - k && b[3] >= a[3] - k);
      if (small > 0 && !nested && (ix * iy) / small > 0.25) once('ov:' + texts[i].sel + texts[j].sel, 'warn', 'text-overlap', `At ${s.t}s "${texts[i].text}" and "${texts[j].text}" overlap.`);
    }
  }
  // frozen stretches: identical sampled frames for a long time
  const hashes = samples.map((s) => createHash('md5').update(s.img).digest('hex'));
  let runStart = 0;
  for (let i = 1; i <= hashes.length; i++) {
    if (i < hashes.length && hashes[i] === hashes[i - 1]) continue;
    const len = (samples[i - 1].t - samples[runStart].t);
    if (len >= 2.5) add('warn', 'frozen', `Nothing moves from ${samples[runStart].t}s to ${samples[i - 1].t}s (${len.toFixed(1)} s). Add slow ambient motion (data-push, data-float, a drifting glow) or shorten the hold.`);
    runStart = i;
  }
  return issues;
}

export function printIssues(issues, json) {
  if (json) { process.stdout.write(JSON.stringify({ issues }, null, 2) + '\n'); return; }
  const icon = { error: '✖', warn: '⚠', info: 'ℹ' };
  if (!issues.length) { process.stdout.write('✓ no problems found\n'); return; }
  for (const i of issues) process.stdout.write(`${icon[i.level]} [${i.code}] ${i.msg}\n`);
  const e = issues.filter((i) => i.level === 'error').length, w = issues.filter((i) => i.level === 'warn').length;
  process.stdout.write(`\n${e} error${e === 1 ? '' : 's'}, ${w} warning${w === 1 ? '' : 's'}\n`);
}
