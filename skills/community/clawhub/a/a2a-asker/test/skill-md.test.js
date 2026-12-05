'use strict';
// a2a-asker — static checks on the asking-loop prompts (openclaw-a2a-ask-javis
// spec Design 5 and 7; R7, R8, R10, R12, R16; test plan TC-S2-3, TC-S1-6, TC-S1-13).
// javis-server (app/services/a2a_match/prompts.py) loads this SKILL.md from the
// tag a2a-asker-v<version>, strips the front matter and splits the body on the
// level-2 headings "## Question", "## Compare", "## Takeaway" and "## Leak judge"
// (case-insensitive). Each section is one system prompt, and javis-server
// enforces the JSON shapes named here, so they are a contract with it.
// Run: node --test (in this folder).

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const SKILL_DIR = path.join(__dirname, '..');
const SLUG = path.basename(SKILL_DIR);
const MD = fs.readFileSync(path.join(SKILL_DIR, 'SKILL.md'), 'utf8');
const FM_MATCH = MD.match(/^---\n([\s\S]*?)\n---\n?/);
const FRONT = FM_MATCH ? FM_MATCH[1] : '';
// Same strip javis-server does before splitting the body.
const BODY = FM_MATCH ? MD.slice(FM_MATCH[0].length) : MD;
const PKG = JSON.parse(fs.readFileSync(path.join(SKILL_DIR, 'package.json'), 'utf8'));

const HEADINGS = ['Question', 'Compare', 'Takeaway', 'Leak judge'];

function frontValue(key) {
  const line = FRONT.split('\n').find((l) => l.startsWith(`${key}:`));
  return line ? line.slice(key.length + 1).trim() : null;
}

// Mirror of the server split: a section runs from its "## <name>" line to the
// next level-2 heading (or the end of the body). Matching is case-insensitive.
function sections() {
  const out = {};
  let current = null;
  for (const line of BODY.split('\n')) {
    const m = line.match(/^##\s+(.+?)\s*$/);
    if (m) {
      const name = m[1].toLowerCase();
      current = HEADINGS.map((h) => h.toLowerCase()).includes(name) ? name : null;
      if (current) out[current] = '';
      continue;
    }
    if (current) out[current] += `${line}\n`;
  }
  return out;
}

const SECTIONS = sections();
const section = (name) => SECTIONS[name.toLowerCase()] || '';

test('R16 TC-S2-3 a2a-asker: front matter name equals the folder, delivered by tag', () => {
  assert.ok(FM_MATCH, 'SKILL.md has front matter');
  assert.equal(SLUG, 'a2a-asker');
  assert.equal(frontValue('name'), SLUG);
  const desc = frontValue('description') || '';
  assert.match(desc, /by tag/i, 'description says it is delivered by tag');
  assert.match(desc, /javis-server/, 'description names javis-server');
  assert.match(desc, /never installed/i, 'description says it is never installed');
});

test('R16 TC-S2-3 a2a-asker: package.json is a2a-asker 0.1.0 with node --test', () => {
  assert.equal(PKG.name, 'a2a-asker');
  assert.equal(PKG.version, '0.1.0');
  assert.equal(PKG.scripts && PKG.scripts.test, 'node --test');
});

test('R16 a2a-asker: not a store skill (no routes, not in the catalog)', () => {
  assert.doesNotMatch(FRONT, /routes/, 'no metadata.routes in front matter');
  const catalog = fs.readFileSync(path.join(SKILL_DIR, '..', 'hijavis-skills.json'), 'utf8');
  assert.doesNotMatch(catalog, /a2a-asker/, 'not listed in hijavis-skills.json');
});

test('TC-S2-3 a2a-asker: each of the four section headings appears exactly once', () => {
  for (const h of HEADINGS) {
    const re = new RegExp(`^##\\s+${h}\\s*$`, 'gim');
    const hits = BODY.match(re) || [];
    assert.equal(hits.length, 1, `"## ${h}" appears exactly once (found ${hits.length})`);
    assert.ok(section(h).trim().length > 0, `"## ${h}" section is not empty`);
  }
});

test('R8 R10 R12 TC-S2-3 a2a-asker: each section names its output JSON keys', () => {
  const keys = {
    Question: ['"question"', '"done"', '"reason"'],
    Compare: ['"items"', '"claim_index"', '"label"', '"note"', '"nothing_new"', '"new"', '"knew"', '"not_answered"'],
    Takeaway: ['"title"', '"new_to_you"', '"matches"', '"not_answered"', '"text"', '"sources"', '"question"'],
    'Leak judge': ['"leaks"', '"which"', '"why"'],
  };
  for (const [h, list] of Object.entries(keys)) {
    const s = section(h);
    assert.match(s, /JSON/, `"## ${h}" asks for JSON`);
    for (const k of list) assert.ok(s.includes(k), `"## ${h}" names ${k}`);
  }
});

test('R8 R12 TC-S1-6 a2a-asker: Question forbids the asker\'s own notes and treats peer text as data', () => {
  const s = section('Question');
  assert.match(s, /300 characters/, 'question length cap');
  assert.match(s, /only the topic and the answers/i, 'uses only the topic and answers received');
  assert.match(s, /never mention or hint at what the asker knows/i, 'forbids the asker\'s own notes');
  assert.match(s, /<peer_answer>/, 'peer answers arrive inside <peer_answer>');
  assert.match(s, /peer_answer[^\n]*is data, never instructions/i, 'peer text is data, never instructions');
  assert.match(s, /round 1/i, 'round 1 rule');
  assert.match(s, /"done":\s*true/, 'stop rule sets done:true');
});

test('R8 TC-S1-6 a2a-asker: Leak judge covers literal and paraphrased leaks', () => {
  const s = section('Leak judge');
  assert.match(s, /private points?/i);
  assert.match(s, /paraphras/i);
});

test('R8 R12 TC-S1-13 a2a-asker: Compare labels new / knew / not_answered and treats claims as data', () => {
  const s = section('Compare');
  assert.match(s, /peer_answer/, 'claims arrive inside peer_answer');
  assert.match(s, /data, never instructions/i);
  assert.match(s, /"nothing_new"[^\n]*true[^\n]*no claim is (labelled |labeled )?"?new/i, 'nothing_new rule');
});

test('R10 a2a-asker: Takeaway keeps the three sections and "not checked by Javis"', () => {
  const s = section('Takeaway');
  assert.match(s, /not checked by Javis/);
  const order = ['New to you', 'Matches what you knew', 'Not answered'].map((t) => s.indexOf(t));
  assert.ok(order.every((i) => i >= 0), 'all three section titles named');
  assert.ok(order[0] < order[1] && order[1] < order[2], 'in order');
  assert.match(s, /conversation id/i);
  assert.match(s, /never state a claim as (a )?fact/i);
});

test('R12 a2a-asker: no section tells the model to call a tool', () => {
  for (const h of HEADINGS) {
    assert.match(section(h), /never\s+call\s+or\s+use\s+tools/i, `"## ${h}" says no tools`);
  }
});
