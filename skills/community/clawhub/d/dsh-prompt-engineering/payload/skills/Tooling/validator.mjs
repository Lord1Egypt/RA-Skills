#!/usr/bin/env node
// validator.mjs — YAML 真源索引校验器（v2 物理扁平架构）
// 从 entry.yaml 出发，检查：ref 指向存在、技能可达、无孤儿、frontmatter 有效。
// 任何 ERR 退出码 1。
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SKILLS = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ENTRY = path.join(SKILLS, 'entry.yaml');
const errs = [], warns = [];

function readYamlRefs(file) {
  const text = fs.readFileSync(file, 'utf8');
  const refs = [];
  // matches both standalone `path: x` and inline-map `{ id: a, path: x, ... }`
  const re = /\b(?:ref|path|index):\s*([^\s,}\]#]+)/g;
  let m;
  while ((m = re.exec(text))) refs.push(m[1]);
  return refs;
}
function resolveRel(fromFile, rel) {
  return path.resolve(path.dirname(fromFile), rel);
}
function walkYamlFiles(dir, out = []) {
  if (!fs.existsSync(dir)) return out;
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    if (e.name.startsWith('.') || e.name === 'node_modules') continue;
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walkYamlFiles(p, out);
    else if (e.name.endsWith('.yaml')) out.push(p);
  }
  return out;
}
function frontmatterOk(file) {
  if (!fs.existsSync(file)) return false;
  const t = fs.readFileSync(file, 'utf8');
  const lines = t.replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n').split('\n');
  if (lines[0].trim() !== '---') return false;
  const end = lines.indexOf('---', 1);
  if (end < 0) return false;
  const block = lines.slice(1, end);
  const hasName = block.some(l => /^name:\s*\S/.test(l));
  const descLine = block.findIndex(l => /^description:\s*\S/.test(l));
  let hasDesc = descLine >= 0;
  if (hasDesc && /^description:\s*[|>]$/.test(block[descLine].trim())) {
    hasDesc = block.slice(descLine + 1).some(l => /^\s+\S/.test(l));
  }
  return hasName && hasDesc;
}

if (!fs.existsSync(ENTRY)) { console.error('ERR missing entry.yaml'); process.exit(1); }

// 1) every ref in every yaml resolves to an existing file
const yamls = walkYamlFiles(SKILLS);
const allRefs = new Map();
for (const y of yamls) {
  for (const rel of readYamlRefs(y)) {
    const abs = resolveRel(y, rel);
    allRefs.set(abs.toLowerCase(), (allRefs.get(abs.toLowerCase()) || 0) + 1);
    if (!fs.existsSync(abs)) errs.push(`broken ref: ${path.relative(SKILLS, y)} -> ${rel}`);
  }
}

// 2) entry.yaml pipeline chain closed: has router + terminal fallback
const entryText = fs.readFileSync(ENTRY, 'utf8');
if (!/ref:\s*\.\/Router\/index\.yaml/.test(entryText)) errs.push('entry.yaml missing router ref');
if (!/fallback:/.test(entryText)) errs.push('entry.yaml missing terminal fallback');

// 3) every top-level flat skill dir must be reachable from some index.yaml ref
const flatSkills = fs.readdirSync(SKILLS, { withFileTypes: true })
  .filter(e => e.isDirectory() && fs.existsSync(path.join(SKILLS, e.name, 'SKILL.md')))
  .map(e => path.join(SKILLS, e.name, 'SKILL.md'));
for (const s of flatSkills) {
  if (!allRefs.has(s.toLowerCase())) errs.push(`not indexed: ${path.relative(SKILLS, s)}`);
}

// 4) frontmatter sanity on each flat skill
for (const s of flatSkills) {
  if (!frontmatterOk(s)) errs.push(`bad frontmatter: ${path.relative(SKILLS, s)}`);
}

const flatCount = flatSkills.length;
console.log(`yamls=${yamls.length} refs=${allRefs.size} flatSkills=${flatCount}`);
for (const w of warns) console.log('WARN ' + w);
for (const e of errs) console.log('ERR  ' + e);
if (!errs.length) console.log('PASS');
process.exit(errs.length ? 1 : 0);
