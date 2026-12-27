#!/usr/bin/env node
const USAGE = `Build a 3D deck: the flat deck + the 3deck engine + a scene -> one self-contained HTML file.

The result is always a single file that plays offline: stylesheets, scripts, images, fonts and
videos are inlined; anything loaded from the network or missing on disk stops the build.

usage:
  node build.mjs <3deck.json>                 build every variant, each to its "out" (default build/<name>.html,
                                              relative to 3deck.json)
  node build.mjs <3deck.json> --only tower    build one variant
  node build.mjs <3deck.json> --names         list the names a "space" offers (for data-on / data-at), then stop
  node build.mjs --check <file.html> [...]    check that built files load nothing from outside

The flat deck's words are never edited here. The only text changes allowed are the exact \`renumber\`
pairs in the config (chapter numbers that follow a new order), each matching exactly as many times as stated.
See references/config.md for the config format.
Needs Node.js 22+; no packages.`;
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { readText, isFile, get, truthy, isObj, repr, dumps, tokens, closeMatches } from './common.mjs';
import { lint } from './lint.mjs';

const SKILL = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ENGINE = path.join(SKILL, 'assets', 'engine');
const VENDOR = path.join(SKILL, 'assets', 'vendor');
const SCENES = path.join(SKILL, 'assets', 'scenes');

const die = msg => { process.stderr.write(`build: ${msg}\n`); process.exit(1); };
// literal replacement (a JS replacement string would read "$&" and "$'" in the inserted code as patterns)
const replaceOnce = (s, a, b) => { const i = s.indexOf(a); return i < 0 ? s : s.slice(0, i) + b + s.slice(i + a.length); };
const replaceAll = (s, a, b) => s.split(a).join(b);
const count = (s, a) => s.split(a).length - 1;

// The top-level <section class="slide"> elements inside #stage, as [start, end] character spans.
const slideSpans = text => {
  let depth = 0, inStage = null, div = 0, start = null;
  const spans = [];
  for (const t of tokens(text)) {
    if (t.type === 'start') {
      if (t.tag === 'div') { div++; if (t.attrs.id === 'stage') inStage = div; }
      if (t.tag === 'section' && inStage) {
        if (depth === 0 && (t.attrs.class || '').split(/\s+/).includes('slide')) start = t.pos;
        depth++;
      }
    } else if (t.type === 'end') {
      if (t.tag === 'section' && inStage) {
        depth--;
        if (depth === 0 && start !== null) { spans.push([start, text.indexOf('>', t.pos) + 1]); start = null; }
      }
      if (t.tag === 'div') { if (inStage === div) inStage = null; div--; }
    }
  }
  return spans;
};

const slideMeta = chunk => {
  const m = /^<section\b([^>]*)>/.exec(chunk);
  const attrs = m ? m[1] : '';
  const cls = /class="([^"]*)"/.exec(attrs), ch = /data-chapter="([^"]*)"/.exec(attrs);
  const c = cls ? cls[1].split(/\s+/).filter(Boolean) : [];
  return [c.includes('cover') ? 'cover' : c.includes('end') ? 'end' : 'page', ch ? ch[1] : ''];
};

// Move whole chapters into `order`. Covers stay first, ends stay last, nothing is added or lost.
const reorder = (text, order) => {
  const spans = slideSpans(text);
  if (!spans.length) die('no <section class="slide"> found inside <div id="stage">');
  const chunks = spans.map(([a, b]) => text.slice(a, b));
  const metas = chunks.map(slideMeta);
  const known = metas.map(m => m[1]).filter(Boolean);
  for (const ch of order) if (!known.includes(ch)) die(`order names chapter ${repr(ch)}, which no slide has`);
  const rank = new Map(order.map((ch, i) => [ch, i]));
  const pages = chunks.map((c, k) => [k, c]).filter(([k]) => metas[k][0] === 'page');
  pages.sort((p, q) => (rank.has(metas[p[0]][1]) ? rank.get(metas[p[0]][1]) : order.length) -
    (rank.has(metas[q[0]][1]) ? rank.get(metas[q[0]][1]) : order.length) || p[0] - q[0]);
  const covers = chunks.filter((c, k) => metas[k][0] === 'cover'), ends = chunks.filter((c, k) => metas[k][0] === 'end');
  const fresh = [...covers, ...pages.map(([, c]) => c), ...ends];
  if ([...fresh].sort().join('\0') !== [...chunks].sort().join('\0')) die('reorder lost or added a slide (a bug)');
  // rebuild: keep whatever sat between slides (comments, whitespace) in place
  let out = '', last = 0;
  spans.forEach(([a, b], i) => { out += text.slice(last, a) + fresh[i]; last = b; });
  return out + text.slice(last);
};

const MIME = {
  '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif', '.webp': 'image/webp',
  '.avif': 'image/avif', '.svg': 'image/svg+xml', '.ico': 'image/vnd.microsoft.icon', '.bmp': 'image/bmp',
  '.woff': 'font/woff', '.woff2': 'font/woff2', '.ttf': 'font/ttf', '.otf': 'font/otf',
  '.mp4': 'video/mp4', '.webm': 'video/webm', '.ogv': 'video/ogg', '.mov': 'video/quicktime',
  '.mp3': 'audio/mpeg', '.wav': 'audio/x-wav', '.ogg': 'audio/ogg', '.m4a': 'audio/mp4',
  '.css': 'text/css', '.js': 'application/javascript', '.json': 'application/json', '.vtt': 'text/vtt',
  '.txt': 'text/plain', '.html': 'text/html', '.pdf': 'application/pdf',
};

// A local file as a data: URI. null for references that are not files (data:, #fragment, mailto:).
const dataUri = (ref, base, where) => {
  if (/^(data:|#|mailto:|javascript:)/.test(ref) || !ref.trim()) return null;
  if (/^(https?:)?\/\//.test(ref))
    die(`${where} loads ${repr(ref)} from the network; the result must be one offline file. ` +
      'Save it next to the deck and point to the local copy, or remove it');
  const p = path.resolve(base, ref.split('#')[0].split('?')[0]);
  if (!isFile(p)) die(`${where} refers to ${repr(ref)}, which does not exist (${p})`);
  const mime = MIME[path.extname(p).toLowerCase()] || 'application/octet-stream';
  return `data:${mime};base64,` + fs.readFileSync(p).toString('base64');
};

// url(...) inside CSS -> data URIs; @import is refused (inline the imported file instead)
const inlineCss = (css, base, where) => {
  if (/@import\b/.test(css)) die(`${where} uses @import; paste the imported CSS in instead`);
  return css.replace(/url\((['"]?)([^'")]+)\1\)/g, (m0, q, ref) => {
    const u = dataUri(ref.trim(), base, where);
    return u ? `url(${q}${u}${q})` : m0;
  });
};

// Make the deck self-contained: stylesheets become <style>, and every local src/href/url() a data URI.
const inlineAssets = (text, base) => {
  text = text.replace(/<link\b[^>]*>/g, tag => {
    const relM = /\brel="([^"]*)"/.exec(tag), href = /\bhref="([^"]*)"/.exec(tag);
    if (!href) return tag;
    const rel = (relM ? relM[1] : '').toLowerCase().split(/\s+/).filter(Boolean);
    if (rel.includes('stylesheet')) {
      const ref = href[1];
      dataUri(ref, base, 'a <link rel=stylesheet>');   // refuses network and missing files
      const cssFile = path.resolve(base, ref);
      return '<style>' + inlineCss(readText(cssFile), path.dirname(cssFile), ref) + '</style>';
    }
    if (rel.length && rel.every(r => ['preconnect', 'dns-prefetch', 'preload', 'prefetch', 'modulepreload'].includes(r)))
      return '';   // hints for network loading mean nothing in an offline file
    const u = dataUri(href[1], base, `<link rel=${rel.join(' ')}>`);
    return u ? replaceAll(tag, href[0], `href="${u}"`) : tag;
  });
  text = text.replace(/<(img|script|source|video|audio|iframe|embed|track|input)\b[^>]*?\b(src|poster)="([^"]+)"[^>]*>/g,
    (m0, el, attr, val) => {
      const u = dataUri(val, base, `<${el}> ${attr}=`);
      return u ? replaceAll(m0, `${attr}="${val}"`, `${attr}="${u}"`) : m0;
    });
  text = text.replace(/(<style\b[^>]*>)([\s\S]*?)(<\/style>)/g, (m0, a, css, b) => a + inlineCss(css, base, 'a <style> block') + b);
  text = text.replace(/(\bstyle=")([^"]*)(")/g, (m0, a, css, b) => a + inlineCss(css, base, 'a style attribute') + b);
  if (/\bsrcset=/.test(text)) die('srcset is not supported; use a single src');
  return text;
};

// The built file must not load anything: scan the HTML (script bodies left out) for external references.
export const checkSingleFile = (text, who = die) => {
  for (const m of text.matchAll(/<script\b([^>]*)>/g)) {
    const src = /\bsrc="([^"]*)"/.exec(m[1]);
    if (src && !src[1].startsWith('data:')) return who(`the result still loads a script from ${repr(src[1])}`);
  }
  // canonical and alternate links name a page's address and its other languages for search engines; they load nothing
  const htmlOnly = text.replace(/(<script\b[^>]*>)[\s\S]*?(<\/script>)/g, (m0, a, b) => a + b)
    .replace(/<link\b[^>]*\brel="(?:canonical|alternate)"[^>]*>/g, '');
  const bad = [];
  for (const m of htmlOnly.matchAll(/<(?!a\b)(\w+)\b[^>]*?\b(src|href|poster|data)="([^"]+)"/g))
    if (!/^(data:|#|mailto:|javascript:)/.test(m[3])) bad.push(`<${m[1]} ${m[2]}=${repr(m[3].slice(0, 80))}>`);
  for (const m of htmlOnly.matchAll(/url\((['"]?)([^'")]+)\1\)/g))
    if (!/^(data:|#)/.test(m[2].trim())) bad.push(`url(${m[2].slice(0, 80)})`);
  if (bad.length) return who('the result is not one self-contained file; it still refers to:\n  ' + bad.slice(0, 12).join('\n  '));
  return null;
};

// ---------- "scene": "space": a room built from a description (assets/engine/space.js, catalog space.json) ----------
// The engine ships in every deck, so its comments and indentation are dropped on the way in (the scene, the author's own code,
// is left as written). Line by line, which is safe for these files: no template literals and no line continuations, so a
// line that starts with // or opens a /* block is never inside a string. A block that closes before more code on the same
// line keeps that line whole.
export const slimJs = (src) => {
  const out = []; let block = false;
  for (const raw of src.split('\n')) {
    const t = raw.trim();
    if (block) { if (t.includes('*/')) { block = false; const rest = t.slice(t.indexOf('*/') + 2).trim(); if (rest) out.push(rest); } continue; }
    if (!t || t.startsWith('//')) continue;
    if (t.startsWith('/*')) { const e = t.indexOf('*/', 2); if (e < 0) { block = true; continue; } const rest = t.slice(e + 2).trim(); if (rest) out.push(rest); continue; }
    out.push(t);
  }
  return out.join('\n');
};
export const slimCss = (src) => src.replace(/\/\*[\s\S]*?\*\//g, '').split('\n').map(l => l.trim()).filter(Boolean).join('\n');
const engineJs = (f) => slimJs(readText(path.join(ENGINE, f)));
const CATALOG = JSON.parse(readText(path.join(ENGINE, 'space.json')));
const NAME_RE = /^[a-z][a-z0-9_-]*$/;
const keys = o => Object.keys(o).sort();
const isNum = v => typeof v === 'number';
const COLOR_RE = /^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$/;

// A thing's parts (item "thing", references/compose.md): a known type or a kit element, a face, at as [u, v] in 0-1, names
// used once. The engine places a part without "at" itself, clear of the others.
const thingCheck = (parts, meta, where, errs, warns) => {
  if (!Array.isArray(parts) || !parts.length) { errs.push(`${where}: parts must be a list like [{ "type": "screen" }, { "type": "panel" }] (references/compose.md)`); return; }
  if (parts.length > meta.max_parts) warns.push(`${where}: ${parts.length} parts; a thing reads best with ${meta.max_parts} or fewer: the few that say what it is`);
  const elements = kitElements(), names = new Set(), po = meta.part_options;
  parts.forEach((p, i) => {
    const at = `${where} part ${i + 1}`;
    if (!isObj(p)) { errs.push(`${at}: must be an object like { "type": "screen" }`); return; }
    const t = get(p, 'type'), k = get(p, 'kit');
    if (t !== undefined && k !== undefined) errs.push(`${at}: give "type" or "kit", not both`);
    else if (k !== undefined) {
      if (!elements.includes(k)) errs.push(`${at}: kit ${repr(k)} is not an element; elements are ${elements.join(', ')}`);
    } else if (!meta.part_types.includes(t)) {
      const hint = closeMatches(String(t), meta.part_types, 1, 0.5);
      errs.push(`${at}: type ${repr(t)} is not one of ${meta.part_types.join(', ')}` + (hint.length ? `; did you mean ${hint[0]}?` : '') + '; or make it from a kit element with "kit"');
    }
    for (const [key, val] of Object.entries(p)) {
      const kind = po[key];
      if (key === 'type' || key === 'kit') continue;
      if (kind === undefined) { if (k === undefined) warns.push(`${at}: option ${repr(key)} is not used (part options: ${Object.keys(po).join(', ')})`); continue; }
      if (kind === 'face') { if (!meta.faces.includes(val)) errs.push(`${at}: face must be one of ${meta.faces.join(', ')}, not ${repr(val)}`); }
      else if (kind === 'at') { if (!(Array.isArray(val) && val.length === 2 && val.every(v => isNum(v) && v >= 0 && v <= 1))) errs.push(`${at}: at must be [u, v], two numbers from 0 to 1 (u left to right as you face that side, v bottom to top), not ${repr(val)}; or leave it out and the part is placed for you`); }
      else if (kind === 'name') {
        if (typeof val !== 'string' || !NAME_RE.test(val)) errs.push(`${at}: name ${repr(val)} must be lowercase letters, digits, - or _, starting with a letter`);
        else if (val === 'plate') errs.push(`${at}: name "plate" is the nameplate's point; call the part something else`);
        else if (names.has(val)) errs.push(`${at}: name ${repr(val)} is used by another part`);
        else names.add(val);
      } else if (kind === 'number') { if (!isNum(val)) errs.push(`${at}: ${key} must be a number (metres)`); else if (['w', 'h', 'd', 'len'].includes(key) && !(val > 0 && val <= 4)) errs.push(`${at}: ${key} ${val} is out of range (metres, over 0 and at most 4)`); }
      else if (kind === 'bool') { if (typeof val !== 'boolean') errs.push(`${at}: ${key} must be true or false`); }
      else if (kind === 'color') { if (typeof val !== 'string' || !COLOR_RE.test(val)) errs.push(`${at}: ${key} must be a colour like "#2f6fa8", not ${repr(val)}`); }
      else if (Array.isArray(kind) && !kind.includes(val)) errs.push(`${at}: ${key} must be one of ${repr(kind)}, not ${repr(val)}`);
    }
  });
};

// Validate a "space" description; return [errors, warnings].
const spaceCheck = (space, nzones) => {
  const errs = [], warns = [];
  if (!isObj(space)) return [['"space" must be an object with "room", "light" and "stations"'], []];
  const room = get(space, 'room', 'meeting');
  if (!Object.prototype.hasOwnProperty.call(CATALOG.rooms, room)) errs.push(`room ${repr(get(space, 'room'))} is not one of ${repr(keys(CATALOG.rooms))}`);
  if (!Object.prototype.hasOwnProperty.call(CATALOG.light, get(space, 'light', 'night'))) errs.push(`light ${repr(get(space, 'light'))} is not one of ${repr(keys(CATALOG.light))}`);
  const sts = get(space, 'stations');
  if (!Array.isArray(sts) || !sts.length) return [errs.concat(['"stations" must be a list with one station per zone']), warns];
  if (sts.length !== nzones) errs.push(`${sts.length} stations for ${nzones} zones: give exactly one station per zone, in zone order`);
  const seen = {};
  const outdoor = (CATALOG.outdoor || []).includes(room);
  const swap = { display: 'sign', board: 'sign', poster: 'sign', book: 'sign', table: 'picnic', shelf: 'shed',
    desk: 'picnic', lounge: 'bench', notes: 'beds', kanban: 'beds', clock: 'lamp', window: 'tree',
    sign: 'board', picnic: 'table', bench: 'lounge', beds: 'notes', shed: 'shelf', tree: 'plant', flowers: 'plant' };
  sts.forEach((st, k) => {
    const items = isObj(st) ? get(st, 'items') : st;
    if (!Array.isArray(items) || !items.length) { errs.push(`station ${k}: needs "items", a list of one or more items`); return; }
    for (const it of items) {
      let where = `station ${k}`;
      if (!isObj(it) || !Object.prototype.hasOwnProperty.call(CATALOG.items, get(it, 'type'))) {
        errs.push(`${where}: unknown item ${repr(isObj(it) ? get(it, 'type') : it)}; items are ${repr(keys(CATALOG.items))}`);
        continue;
      }
      const t = it.type, meta = CATALOG.items[t];
      where += ` ${t}`;
      const fits = meta.where;
      if (truthy(fits) && fits !== (outdoor ? 'outdoor' : 'indoor')) {
        const alt = swap[t];
        errs.push(`${where}: a ${t} belongs ${fits}s, and ${repr(room)} is ${outdoor ? 'outdoors' : 'indoors'}` + (alt ? `; use ${repr(alt)} instead` : ''));
      }
      const rooms = meta.rooms;
      if (truthy(rooms) && !rooms.includes(room))
        errs.push(`${where}: a ${t} fits only in ${rooms.join(' or ')}, not ${repr(room)}` + (t === 'sky' ? "; put the words on the ground with a 'floor' instead" : ''));
      const name = get(it, 'name');
      if (name !== undefined && name !== null) {
        if (typeof name !== 'string' || !NAME_RE.test(name))
          errs.push(`${where}: name ${repr(name)} must be lowercase letters, digits, - or _, starting with a letter (no dots: parts get .<part>)`);
        else if (Object.prototype.hasOwnProperty.call(seen, name)) errs.push(`${where}: name ${repr(name)} is already used in station ${seen[name]}`);
        else seen[name] = k;
      }
      if (t === 'thing') {
        if (get(it, 'parts') === undefined) errs.push(`${where}: needs "parts", what it is made of: [{ "type": "screen" }, ...] (references/compose.md)`);
        for (const k of ['w', 'h', 'd']) if (isNum(get(it, k)) && !(it[k] >= 0.2 && it[k] <= 6)) errs.push(`${where}: ${k} ${it[k]} is out of range (metres, 0.2 to 6)`);
        if (isNum(get(it, 'h')) && it.h > 3.4 && !outdoor) warns.push(`${where}: h ${it.h} is taller than most rooms; check it clears the ceiling`);
      }
      for (const [key, val] of Object.entries(it)) {
        if (key === 'type' || key === 'name') continue;
        const kind = get(meta.options, key);
        if (kind === undefined || kind === null) {
          warns.push(`${where}: option ${repr(key)} is not used (options: ${Object.keys(meta.options).length ? repr(keys(meta.options)) : 'none'})`);
        } else if (Array.isArray(kind) && !kind.includes(val)) errs.push(`${where}: ${key} must be one of ${repr(kind)}, not ${repr(val)}`);
        else if (kind === 'bool' && typeof val !== 'boolean') errs.push(`${where}: ${key} must be true or false`);
        else if ((kind === 'int' || kind === 'number') && !isNum(val)) errs.push(`${where}: ${key} must be a number`);
        else if (kind === 'color' && (typeof val !== 'string' || !COLOR_RE.test(val))) errs.push(`${where}: ${key} must be a colour like "#d9dcdf", not ${repr(val)}`);
        else if (kind === 'text' && (typeof val !== 'string' || !val.trim())) errs.push(`${where}: ${key} must be a short text`);
        else if (kind === 'text' && [...val].length > 16) warns.push(`${where}: ${key} ${repr(val)} is long for a nameplate; a few words read best`);
        else if (kind === 'parts') thingCheck(val, meta, where, errs, warns);
        else if (kind === 'list') {
          if (!Array.isArray(val) || !val.every(v => typeof v === 'string')) { errs.push(`${where}: ${key} must be a list of names`); continue; }
          const lo = get(meta, 'min', 0), hi = get(meta, 'max', 6);
          if (!(lo <= val.length && val.length <= hi)) errs.push(`${where}: ${key} takes ${lo} to ${hi} names, not ${val.length}`);
          for (const v of val) {
            const vals = truthy(meta[key + '_values']) ? meta[key + '_values'] : (key === meta.list ? meta.values : null);
            if (truthy(vals) && !vals.includes(v)) errs.push(`${where}: ${key} ${repr(v)} is not one of ${repr(vals)}`);
            else if (key === meta.list && truthy(meta.free) && !NAME_RE.test(v)) errs.push(`${where}: ${key} ${repr(v)} must be lowercase letters, digits, - or _`);
          }
          if (key === meta.list && new Set(val).size !== val.length) errs.push(`${where}: ${key} repeats a name`);
        }
      }
    }
  });
  return [errs, warns];
};

// A note when three or more pages in a row sit on the same kind of carrier (six notice boards along one fence read as
// one slide repeated): mix kinds (a notice board, an A-frame, a post sign; a whiteboard, a screen, a poster) or give a
// page about a thing callouts on that thing (data-at).
const carrierRuns = (deckHtml, space) => {
  const kind = {};
  for (const st of get(space, 'stations') || []) {
    for (const it of (isObj(st) ? get(st, 'items') : st) || []) {
      if (isObj(it) && truthy(get(it, 'name'))) {
        const look = truthy(get(it, 'style')) ? it.style : truthy(get(it, 'glass')) ? 'glass' : truthy(get(it, 'stand')) ? 'mobile' : '';
        kind[it.name] = [look, get(it, 'type', '')].filter(truthy).join(' ');
      }
    }
  }
  const seq = [...deckHtml.matchAll(/data-on="([^"]+)"/g)].map(m => kind[m[1].split('.')[0]]);
  let run = 1;
  for (let i = 1; i <= seq.length; i++) {
    if (i < seq.length && seq[i] && seq[i] === seq[i - 1]) { run++; continue; }
    if (run >= 3)
      console.log(`build: note: ${run} pages in a row sit on a ${seq[i - 1] === undefined ? 'None' : seq[i - 1]}; they will look like one slide repeated. ` +
        'Mix the carriers (references/space.md, "Vary the carriers")');
    run = 1;
  }
};

// [[station, item, name, 'surface'|'point']] for every named item: what data-on / data-at may use.
const spaceNames = space => {
  const out = [];
  (get(space, 'stations') || []).forEach((st, k) => {
    const items = isObj(st) ? get(st, 'items') : st;
    for (const it of items || []) {
      if (!isObj(it) || !Object.prototype.hasOwnProperty.call(CATALOG.items, get(it, 'type')) || !truthy(get(it, 'name'))) continue;
      const t = it.type, n = it.name, meta = CATALOG.items[t];
      if (truthy(meta.carrier)) {
        out.push([k, t, n, 'surface']);
        if (meta.carrier === 'book') out.push([k, t, n + '.L', 'surface'], [k, t, n + '.R', 'surface']);
      }
      out.push([k, t, n, 'point']);
      const parts = [...(meta.parts || [])], thingParts = [];
      if (['table', 'picnic', 'bench', 'beds'].includes(t) && get(it, 'people', { table: 3, picnic: 2, bench: 1, beds: 0 }[t]) === 0) {
        const i = parts.indexOf('people');
        if (i >= 0) parts.splice(i, 1);
      }
      // "when": { part: [option, default] }, a part that is there only while that option is on (desk person, rack cart);
      // [option, default, value]: only while the option has that value (a server row's fans: face "back")
      for (const [p, [opt, def, val]] of Object.entries(meta.when || {})) { const v = get(it, opt, def); if (!(val === undefined ? truthy(v) : v === val) && parts.includes(p)) parts.splice(parts.indexOf(p), 1); }
      if (truthy(meta.list)) parts.push(...get(it, meta.list, get(meta, 'default', [])));
      // a thing: each named part, an unnamed part that is the only one of its kind (by its type or kit element), the plate
      if (t === 'thing' && Array.isArray(get(it, 'parts'))) {
        const ps = it.parts.filter(isObj), kindOf = p => get(p, 'kit', get(p, 'type')), count = {};
        ps.forEach(p => { if (!truthy(get(p, 'name')) && kindOf(p) !== 'wheels') count[kindOf(p)] = (count[kindOf(p)] || 0) + 1; });
        ps.forEach(p => { const pn = truthy(get(p, 'name')) ? p.name : count[kindOf(p)] === 1 ? kindOf(p) : null; if (pn) thingParts.push([pn, kindOf(p)]); });
        if (truthy(get(it, 'plate'))) thingParts.push(['plate', 'nameplate']);
      }
      for (const p of parts) out.push([k, t, `${n}.${p}`, 'point']);
      for (const [p, what] of thingParts) out.push([k, t, `${n}.${p}`, 'point', what]);
    }
  });
  return out;
};

// Check the deck's data-on / data-at against the space; return the sorted names that carry a page (data-on). A thing that only
// has callouts pinned to it (data-at) keeps its own picture: a display shows its dashboard, a board its sketch.
const spaceUsed = (text, space) => {
  const names = spaceNames(space);
  const surfaces = new Set(names.filter(x => x[3] === 'surface').map(x => x[2]));
  const points = new Set(names.filter(x => x[3] === 'point').map(x => x[2]));
  const errs = [], used = new Set();
  for (const [attr, pool] of [['data-on', surfaces], ['data-at', points]]) {
    const wants = [...new Set([...text.matchAll(new RegExp(attr + '="([^"]+)"', 'g'))].map(m => m[1]))].sort();
    for (const want of wants) {
      if (attr === 'data-on') used.add(want);
      if (pool.has(want)) continue;
      const hint = closeMatches(want, [...pool].sort(), 3, 0.5);
      let msg;
      if (attr === 'data-on' && points.has(want)) {
        const carriers = Object.entries(CATALOG.items).filter(([, m]) => truthy(m.carrier)).map(([t]) => t).sort().join(', ');
        msg = `${attr}="${want}": ${want} is not a carrier (only ${carriers} carry a page); pin callouts to it with data-at, or put the page on a carrier`;
      } else {
        msg = `${attr}="${want}" is not in the space` + (hint.length ? `; did you mean ${hint.join(', ')}?` : `; the space offers ${[...pool].sort().join(', ') || 'none'}`);
      }
      errs.push(msg);
    }
  }
  if (errs.length) die('the deck names things the space does not have (node scripts/build.mjs 3deck.json --names lists them):\n  ' + errs.join('\n  '));
  return [...used].sort();
};

// ---------- packs: elements and rooms a deck carries only when it uses them ----------
// kit-<name>.js adds kit elements (E.<element> = function ...); space-<name>.js adds rooms and items to the space builder,
// listed in space.json "packs" with the kit packs it builds with. A deck that uses none of them carries none of their bytes.
const KIT_PACKS = fs.readdirSync(ENGINE).filter(f => /^kit-[a-z]+\.js$/.test(f)).sort().map(f => {
  const src = readText(path.join(ENGINE, f));
  return { name: f.slice(4, -3), file: f, elements: [...src.matchAll(/\bE\.([A-Za-z]+) = function/g)].map(m => m[1]) };
});
// every kit element a part may be made from (kit.js and the packs), not the composed thing itself
const kitElements = () => [...readText(path.join(ENGINE, 'kit.js')).matchAll(/\bE\.([A-Za-z]+) = function/g)].map(m => m[1])
  .concat(...KIT_PACKS.map(kp => kp.elements)).filter(e => e !== 'thing');
const packsFor = (sceneRef, sceneSrc, space) => {
  const spacePacks = [], kitPacks = new Set();
  if (sceneRef === 'space' && isObj(space)) {
    const types = new Set();
    const els = new Set();
    for (const st of get(space, 'stations') || []) for (const it of (isObj(st) ? get(st, 'items') : st) || []) if (isObj(it)) {
      types.add(get(it, 'type'));
      if (Array.isArray(get(it, 'parts'))) it.parts.forEach(p => { if (isObj(p) && typeof p.kit === 'string') els.add(p.kit); });
    }
    // a thing's part made from a pack's element (kit: 'robot') brings that pack
    for (const kp of KIT_PACKS) if (kp.elements.some(e => els.has(e))) kitPacks.add(kp.name);
    for (const [name, pk] of Object.entries(CATALOG.packs || {})) {
      const uses = (pk.rooms || []).includes(get(space, 'room', 'meeting')) || [...types].some(t => get(get(CATALOG.items, t, {}), 'pack') === name);
      if (uses) { spacePacks.push(pk.file); (pk.kit || []).forEach(k => kitPacks.add(k)); }
    }
  } else {
    // a scene of its own: a pack comes along when the scene builds one of its elements by name, kit.build('conveyor', ...)
    // (also .parts and .instanced); a name held in a variable is not seen, and kit.build then stops on an unknown element
    for (const kp of KIT_PACKS) if (kp.elements.some(e => new RegExp(`\\.(build|parts|instanced)\\(\\s*['"]${e}['"]`).test(sceneSrc))) kitPacks.add(kp.name);
    // kit.compose(...) brings the compose pack; a part made from a pack's element (kit: 'robot') brings that pack too
    if (/\bkit\.compose\s*\(/.test(sceneSrc)) kitPacks.add('compose');
    if (kitPacks.has('compose')) for (const kp of KIT_PACKS) if (kp.elements.some(e => new RegExp(`\\bkit\\s*:\\s*['"]${e}['"]`).test(sceneSrc))) kitPacks.add(kp.name);
  }
  return { kit: KIT_PACKS.filter(kp => kitPacks.has(kp.name)).map(kp => kp.file), space: spacePacks };
};

const scenePath = (ref, cfgDir) => {
  if (ref === 'space') return path.join(ENGINE, 'space.js');
  const p = ref.startsWith('builtin:') ? path.join(SCENES, ref.split(':').slice(1).join(':') + '.js') : path.resolve(cfgDir, ref);
  if (!isFile(p)) die(`scene not found: ${ref} (${p})`);
  return p;
};

const build = (cfg, cfgDir, v) => {
  const source = get(v, 'source', get(cfg, 'source'));
  if (!truthy(source)) die(`variant ${repr(v.name)} has no source (set it on the variant or at the top level)`);
  const src = path.resolve(cfgDir, source);
  let text = readText(src);
  if (count(text, '<div id="stage"') !== 1) die('the deck needs exactly one <div id="stage"> (see references/deck-format.md)');

  const order = get(v, 'order', get(cfg, 'order'));
  if (truthy(order)) text = reorder(text, order);
  // [old, new] must match exactly once; [old, new, n] exactly n times (a footer repeated on every page of a chapter)
  for (const pair of get(v, 'renumber', get(cfg, 'renumber', []))) {
    const [old, fresh] = pair, want = pair.length > 2 ? pair[2] : 1;
    const n = count(text, old);
    if (n !== want) die(`renumber ${repr(old)} matches ${n} times, expected ${want}`);
    text = replaceAll(text, old, fresh);
  }

  if (truthy(get(v, 'strip_scripts', get(cfg, 'strip_scripts')))) text = text.replace(/<script\b[^>]*>[\s\S]*?<\/script>/g, '');
  else if (/<script\b/.test(text)) console.log('build: warning: the deck has its own <script>; if it also handles keys, the two runtimes will fight');

  text = inlineAssets(text, path.dirname(src));
  const look = Object.assign({}, get(cfg, 'look', {}), get(v, 'look', {}));
  const sceneRef = truthy(get(v, 'scene')) ? v.scene : get(cfg, 'scene');
  // a space is built to carry the pages, so its words go on its things unless the config says otherwise
  const runtimeCfg = {
    zones: get(v, 'zones', get(cfg, 'zones', [])), look, rail: get(v, 'rail', get(cfg, 'rail', true)),
    renumber: get(v, 'renumber', get(cfg, 'renumber', [])), variant: v.name,
    text: get(v, 'text', get(cfg, 'text', sceneRef === 'space' ? 'world' : 'float')),
  };
  if (sceneRef === 'space') carrierRuns(text, get(v, 'space', get(cfg, 'space')) || {});
  if (!['float', 'world'].includes(runtimeCfg.text)) die(`"text" must be "float" or "world", not ${repr(runtimeCfg.text)} (references/config.md)`);
  if (!truthy(sceneRef)) die('no scene chosen: set "scene" to "space" (a room built from a description, references/space.md) or "builtin:<name>" (references/metaphors.md); this is step 2 of the wizard');
  const tally = {};
  for (const m of text.matchAll(/data-on="([^"]+)"/g)) tally[m[1]] = (tally[m[1]] || 0) + 1;
  const dup = Object.keys(tally).filter(n => tally[n] > 1);
  if (dup.length) die('each carrier holds one page, but these names carry more than one: ' + dup.sort().join(', ') + '. Give each page its own carrier (references/deck-format.md, data-on)');
  if (sceneRef === 'space') {
    const space = get(v, 'space', get(cfg, 'space'));
    if (space === undefined || space === null) die('"scene": "space" needs a "space" description (references/space.md)');
    const [errs, warns] = spaceCheck(space, runtimeCfg.zones.length);
    for (const w of warns) console.log('build: space:', w);
    if (errs.length) die('the space description has problems (references/space.md):\n  ' + errs.join('\n  '));
    runtimeCfg.space = { ...space, used: spaceUsed(text, space) };
    // a nameplate shows words the slides already use (the deck's text is frozen; new words need the author's say)
    const plain = text.replace(/<script\b[\s\S]*?<\/script>|<style\b[\s\S]*?<\/style>/g, ' ').replace(/<[^>]+>/g, ' ');
    for (const st of get(space, 'stations') || []) for (const it of (isObj(st) ? get(st, 'items') : st) || [])
      if (isObj(it) && it.type === 'thing' && typeof it.plate === 'string' && it.plate.trim() && !plain.includes(it.plate.trim()))
        console.log(`build: space: thing ${repr(get(it, 'name', ''))}: plate ${repr(it.plate)} is not in the deck's words (a warning: the deck still builds); a nameplate repeats words the slides use (the thing's name as they write it, or a station or step name), or ask the author first`);
  }
  const sceneFile = scenePath(sceneRef, cfgDir);
  const [errors, warnings] = lint(sceneFile);
  for (const w of warnings) console.log('build: lint warning:', w);
  if (errors.length) die('the scene has problems that break on real GPUs or offline (references/pitfalls.md):\n  ' + errors.join('\n  '));
  const sceneSrc = readText(sceneFile);
  const packs = packsFor(sceneRef, sceneSrc, get(v, 'space', get(cfg, 'space')));
  const css = ['runtime.css', 'stage.css', 'anchor.css', 'chart.css'].map(f => slimCss(readText(path.join(ENGINE, f)))).join('');
  const vars = `:root{--d3-bg:${get(look, 'bg', '#04060A')};--d3-accent:${get(look, 'accent', '#4FD8FF')};--d3-accent2:${get(look, 'accent2', '#3BE0A0')};--d3-dim:${get(look, 'dim', '#8FA3B8')}}`;
  const theme = get(look, 'theme', 'dark');
  let js = [
    'window.__3DECK__ = ' + dumps(runtimeCfg) + ';',
    readText(path.join(VENDOR, 'three.min.js')),
    engineJs('chart.js'),     // before runtime.js: it wraps chart tables so the runtime sees one block
    engineJs('runtime.js'),
    engineJs('kit.js'),
    ...packs.kit.map(engineJs),
    sceneSrc,
    ...packs.space.map(engineJs),
    engineJs('anchor.js'),
    engineJs('stage.js'),
  ].join('\n');
  if (!text.includes('</head>') || !text.includes('</body>')) die('the deck needs </head> and </body>');
  text = replaceOnce(text, '</head>', `<style data-3deck>${vars}\n${css}</style>\n</head>`);
  if (!text.includes('data-theme=')) text = replaceOnce(text, '<html', `<html data-theme="${theme}"`);
  // a literal </script> inside a script would end it early
  js = replaceAll(js, '</script', '<\\/script');
  text = replaceOnce(text, '</body>', `<script data-3deck>\n${js}\n</script>\n</body>`);
  const suffix = get(v, 'title_suffix');
  if (truthy(suffix)) text = replaceOnce(text, '</title>', suffix + '</title>');

  checkSingleFile(text);
  const out = path.resolve(cfgDir, get(v, 'out', `build/${v.name}.html`));
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, text);
  const kb = fs.statSync(out).size / 1024;
  console.log(`${v.name}: ${out}  ${Math.round(kb).toLocaleString('en-US')} KB` + (kb > 8192 ? '  (large: over 8 MB, check images)' : ''));
  return out;
};

const main = () => {
  const args = process.argv.slice(2);
  if (!args.length || args[0] === '-h' || args[0] === '--help') { console.log(USAGE); process.exit(args.length ? 0 : 2); }
  if (args[0] === '--check') {
    for (const f of args.slice(1)) checkSingleFile(fs.readFileSync(f, 'utf8'), msg => die(`${f}: ${msg}`));
    return;
  }
  const cfgPath = path.resolve(args[0]);
  const cfg = JSON.parse(readText(cfgPath));
  const only = args.includes('--only') ? args[args.indexOf('--only') + 1] : null;
  const variants = truthy(get(cfg, 'variants')) ? cfg.variants : [{ name: get(cfg, 'name', 'deck'), out: get(cfg, 'out', 'build/deck-3d.html') }];
  const picked = variants.filter(v => !only || v.name === only);
  if (!picked.length) die(`no variant named ${repr(only)}; have ${repr(variants.map(v => v.name))}`);
  if (args.includes('--names')) {
    for (const v of picked) {
      const space = get(v, 'space', get(cfg, 'space'));
      if (space === undefined || space === null) die(`variant ${repr(v.name)} has no "space"; --names lists what a space offers`);
      const zones = get(v, 'zones', get(cfg, 'zones', []));
      console.log(`${v.name}:`);
      let last = null;
      for (const [k, t, n, kind, what] of spaceNames(space)) {
        if (k !== last) { console.log(`  station ${k} (${k < zones.length ? zones[k].label : '?'})`); last = k; }
        console.log(`    ${kind === 'surface' ? 'data-on' : 'data-at'}="${n}"   (${t}${what ? ': ' + what : ''})`);
      }
    }
    return;
  }
  for (const v of picked) build(cfg, path.dirname(cfgPath), v);
};

// run as a command, also when the skill folder is reached through a symlink (skills installers link it into each agent)
if (process.argv[1] && fs.realpathSync(process.argv[1]) === fs.realpathSync(fileURLToPath(import.meta.url))) main();
