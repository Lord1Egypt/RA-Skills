#!/usr/bin/env node
// Static checks on a scene file, for mistakes that are cheap to spot in the code (references/pitfalls.md).
//
// usage: node lint.mjs <scene.js> [...]
// build.mjs runs it on the variant's scene. Errors stop the build; warnings are printed.
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';
import { readText } from './common.mjs';

const USAGE = 'usage: node lint.mjs <scene.js> [...]';

// The text of the first argument of a call whose "(" is at src[start].
const firstArg = (src, start) => {
  let depth = 0;
  for (let i = start; i < src.length; i++) {
    const c = src[i];
    if (c === '(') depth++;
    else if (c === ')') { depth--; if (depth === 0) return src.slice(start + 1, i); }
    else if (c === ',' && depth === 1) return src.slice(start + 1, i);
  }
  return src.slice(start + 1);
};

// the start of the line before the one holding pos (a "// lint: ..." mark may sit on either line)
const prevLineStart = (src, pos) => {
  const a = src.lastIndexOf('\n', pos - 1);
  const b = a <= 0 ? -1 : src.lastIndexOf('\n', a - 1);
  return b + 1;
};
const lineEnd = (src, pos) => { const e = src.indexOf('\n', pos); return e < 0 ? src.length - 1 : e; };
const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

export function lint(path) {
  const src = readText(path);
  const errors = [], warnings = [];
  const where = pos => `${path}:${src.slice(0, pos).split('\n').length}`;
  let m;

  // GLSL pow() with a base that can go negative: undefined, NaN on Apple GPUs
  for (const m of src.matchAll(/(?<![\w.])pow\(/g)) {
    if (src.slice(Math.max(0, m.index - 5), m.index) === 'Math.') continue;
    const base = firstArg(src, m.index + m[0].length - 1).trim();
    const guarded = /^(max|abs|clamp|length|exp|dot\(\s*\w+\s*,\s*\w+\s*\)\s*\*\s*0)/.test(base);
    if (base.includes('-') && !guarded)
      errors.push(`${where(m.index)}: pow(${base.slice(0, 40)}, ...) can get a negative base, which is undefined in GLSL ` +
        '(coloured NaN specks on Apple GPUs); square it with x*x or wrap the base in max(..., 0.0) / abs()');
  }

  // randomness must be reproducible
  for (const m of src.matchAll(/Math\.random\s*\(/g))
    errors.push(`${where(m.index)}: Math.random(); use api.rnd(seed) so every build draws the same picture`);

  // nothing may load at run time: the result is one offline file
  for (const m of src.matchAll(/\b(TextureLoader|GLTFLoader|FileLoader|ImageLoader|fetch\s*\(|XMLHttpRequest|import\s*\()/g))
    errors.push(`${where(m.index)}: ${m[1].replace(/^[( ]+|[( ]+$/g, '')} loads at run time; draw it on a canvas or embed it`);

  // a gradient that fades to transparent on a transparent canvas, used as a texture, speckles on real GPUs
  for (const m of src.matchAll(/addColorStop\([^)]*rgba\([^)]*,\s*0(\.0*)?\s*\)/g)) {
    if (src.slice(prevLineStart(src, m.index), lineEnd(src, m.index + m[0].length)).includes('lint: opaque')) continue;
    warnings.push(`${where(m.index)}: gradient stop fading to alpha 0; if this canvas becomes a transparent texture ` +
      '(halo, light pool, soft shadow), use api.radialTex(stops) instead; if the canvas is filled opaque ' +
      'underneath, mark the line with // lint: opaque');
  }

  // shader motion: the calm check can't see a whole surface sliding slowly back and forth, so catch fast clocks here
  const names = new Set();
  for (const u of src.matchAll(/uniform\s+float\s+([^;]+);/g)) u[1].split(',').forEach(n => names.add(n.trim()));
  const clocks = [...names].filter(n => /^(?:u?[Tt](ime)?|\w*[Tt]ime\w*)$/.test(n));
  if (clocks.length) {
    const alt = clocks.sort((a, b) => b.length - a.length).map(esc).join('|');
    const re = new RegExp(`(?<![\\w.])(?:(${alt})\\s*\\*\\s*([0-9]*\\.?[0-9]+)|([0-9]*\\.?[0-9]+)\\s*\\*\\s*(${alt}))(?![\\w.])`, 'g');
    while ((m = re.exec(src))) {
      const speed = parseFloat(m[2] || m[3]);
      if (speed <= 0.8) continue;
      if (src.slice(prevLineStart(src, m.index), lineEnd(src, m.index + m[0].length)).includes('lint: small')) continue;
      warnings.push(`${where(m.index)}: shader clock ${m[0].trim()} repeats every ${(6.283 / speed).toFixed(1)} s. Motion of large ` +
        'areas (sea, sky, ground, foliage, a whole object) must repeat slower than every 8 s (speed 0.8 or less) ' +
        'and move less than about 0.5 units, or the picture shakes (references/pitfalls.md). If this moves ' +
        'only small things (wings, sparks, rain streaks), mark the line with // lint: small');
    }
  }

  // brightness wobbled by hand: large additive areas make even a small fast wobble read as flicker
  for (const m of src.matchAll(/\.(opacity|intensity|emissiveIntensity)\s*[*+-]?=[^;\n]*Math\.(sin|cos)\(/g))
    warnings.push(`${where(m.index)}: ${m[1]} changed with Math.${m[2]} by hand; brightness that breathes ` +
      'goes through api.motion.pulse (amplitude 0.15 or less, period 3 s or more), or stays still');

  // real lights cost every material a shader variant and frame time
  const n = [...src.matchAll(/new THREE\.(PointLight|SpotLight)\b/g)].length;
  if (n > 8)
    warnings.push(`${path}: ${n} PointLight/SpotLight constructors; keep real lights within the kit's light budget ` +
      '(about 6) and fake the rest with halos and light pools');
  return [errors, warnings];
}

// run as a command, also when the skill folder is reached through a symlink (skills installers link it into each agent)
if (process.argv[1] && fs.realpathSync(process.argv[1]) === fs.realpathSync(fileURLToPath(import.meta.url))) {
  const files = process.argv.slice(2);
  if (!files.length) { console.error(USAGE); process.exit(1); }
  let bad = 0;
  for (const p of files) {
    const [errors, warnings] = lint(p);
    for (const w of warnings) console.log('lint: warning:', w);
    for (const e of errors) console.log('lint: error:', e);
    bad += errors.length;
  }
  process.exit(bad ? 1 : 0);
}
