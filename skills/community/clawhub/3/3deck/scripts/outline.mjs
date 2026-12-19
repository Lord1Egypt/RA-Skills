#!/usr/bin/env node
const USAGE = `Read a flat deck: list its slides and chapters, draft a 3deck.json, or compare the text of two decks.

usage:
  node outline.mjs deck.html                  table of slides (kind, chapter, title, builds, characters)
  node outline.mjs deck.html --init out.json  also write a draft config: one zone per chapter, in order
  node outline.mjs a.html --diff b.html       compare the visible text of two decks (for imports)

Exit code 1 when the deck does not follow references/deck-format.md, or when --diff finds a difference.`;
import fs from 'node:fs';
import path from 'node:path';
import { readText, repr, tokens, unescape, SequenceMatcher } from './common.mjs';

const SKIP = new Set(['script', 'style', 'template', 'noscript']);
const ws = s => s.replace(/\s+/g, ' ').trim();
const chars = s => Array.from(s);

// Top-level <section class="slide"> inside #stage: attributes, visible text, title, builds; and all visible text.
const load = file => {
  let div = 0, stage = null, depth = 0, cur = null, skip = 0, head = null;
  const slides = [], all = [];
  for (const t of tokens(readText(file))) {
    if (t.type === 'start') {
      const a = t.attrs, tag = t.tag;
      if (SKIP.has(tag)) skip++;
      if (tag === 'div') { div++; if (a.id === 'stage') stage = div; }
      if (tag === 'section' && stage) {
        if (depth === 0 && (a.class || '').split(/\s+/).includes('slide')) {
          const cls = (a.class || '').split(/\s+/);
          cur = { kind: cls.includes('cover') ? 'cover' : cls.includes('end') ? 'end' : 'page',
            chapter: a['data-chapter'] || '', name: a['data-name'] || '', title: '', steps: 0, text: [] };
        }
        depth++;
      }
      if (cur) {
        if ('data-step' in a && /^\s*[+-]?\d+\s*$/.test(a['data-step'] || '0')) cur.steps = Math.max(cur.steps, parseInt(a['data-step'] || '0', 10));
        if ((tag === 'h1' || tag === 'h2') && !cur.title) head = tag;
      }
    } else if (t.type === 'end') {
      const tag = t.tag;
      if (SKIP.has(tag)) skip--;
      if (tag === head) head = null;
      if (tag === 'section' && stage) {
        depth--;
        if (depth === 0 && cur) { cur.text = ws(cur.text.join('')); slides.push(cur); cur = null; }
      }
      if (tag === 'div') { if (stage === div) stage = null; div--; }
    } else {
      if (skip) continue;
      const data = unescape(t.text);
      all.push(data);
      if (cur) { cur.text.push(data); if (head) cur.title += data; }
    }
  }
  return { slides, text: ws(all.join('')) };
};

const main = () => {
  const args = process.argv.slice(2);
  if (!args.length) { console.error(USAGE); process.exit(1); }
  const src = args[0];

  if (args.includes('--diff')) {
    const a = load(src).text, b = load(args[args.indexOf('--diff') + 1]).text;
    const A = chars(a), B = chars(b);
    if (a === b) { console.log(`same text (${A.length} characters)`); return; }
    console.log(`text differs (${A.length} vs ${B.length} characters):`);
    for (const [op, i1, i2, j1, j2] of new SequenceMatcher(A, B, false).opcodes()) {
      if (op !== 'equal')
        console.log(`  ${op.padEnd(7)} ${repr(A.slice(Math.max(0, i1 - 12), i2 + 12).join(''))}  ->  ${repr(B.slice(Math.max(0, j1 - 12), j2 + 12).join(''))}`);
    }
    process.exit(1);
  }

  const d = load(src);
  if (!d.slides.length) {
    console.log('no <section class="slide"> inside <div id="stage">: import the deck first (references/deck-format.md)');
    process.exit(1);
  }
  const problems = [];
  console.log('| # | kind | chapter | title | builds | chars |');
  console.log('| --- | --- | --- | --- | --- | --- |');
  d.slides.forEach((s, i) => {
    const k = i + 1;
    const title = (s.name || s.title || chars(s.text).slice(0, 18).join('')).trim();
    console.log(`| ${k} | ${s.kind} | ${s.chapter || '—'} | ${chars(title).slice(0, 28).join('')} | ${s.steps} | ${chars(s.text).length} |`);
    if (s.kind === 'page' && !s.chapter) problems.push(`slide ${k} has no data-chapter`);
  });
  const chapters = [];
  for (const s of d.slides) if (s.kind === 'page' && s.chapter && !chapters.includes(s.chapter)) chapters.push(s.chapter);
  // a chapter split into two runs usually means a missing or wrong data-chapter
  let runs = d.slides.filter(s => s.kind === 'page' && s.chapter).map(s => s.chapter);
  runs = runs.filter((c, k) => k === 0 || runs[k - 1] !== c);
  for (const c of chapters) {
    const n = runs.filter(x => x === c).length;
    if (n > 1) problems.push(`chapter ${repr(c)} appears in ${n} separate runs`);
  }
  console.log(`\n${d.slides.length} slides, ${chapters.length} chapters: ${chapters.join(' / ')}`);
  for (const p of problems) console.log('warning:', p);

  if (args.includes('--init')) {
    const out = args[args.indexOf('--init') + 1];
    // keep the source path relative when the config sits next to it
    const abs = path.resolve(src), rel = path.relative(path.dirname(path.resolve(out)), abs);
    const source = rel.startsWith('..') || path.isAbsolute(rel) ? abs : rel;
    const cfg = {
      source,
      zones: chapters.map(c => ({ label: c, chapters: [c] })),
      look: { bg: '#04060A', accent: '#4FD8FF', accent2: '#3BE0A0', frame: 0.72 },
      scene: '',   // chosen in step 2: "space" or "builtin:<name>"
      variants: [{ name: 'deck-3d', out: 'build/deck-3d.html' }],
      wizard: { step: 1 },
    };
    if (fs.existsSync(out)) { console.error(`${out} exists; not overwriting`); process.exit(1); }
    fs.writeFileSync(out, JSON.stringify(cfg, null, 2) + '\n');
    console.log(`wrote ${out}`);
  }
  if (problems.length) process.exit(1);
};

main();
