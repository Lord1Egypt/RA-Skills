'use strict';
// a2a-asker — review findings F137 (R7), F147. javis-server trims new_facts,
// repeat_facts and sources in a turn report to the first REPORT_LIST_MAX_ITEMS
// (20) items, cuts each item to REPORT_ITEM_MAX_CHARS (500) characters and
// drops non-string items (app/services/a2a_match/two_way.py
// _bound_report_lists); a non-list value is still refused. scripts/talk.js
// turnReport caps the lists first so the agent, not the server, chooses what
// is kept; SKILL.md "## Two-way talk" ### Limits states the same.

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const SKILL_DIR = path.join(__dirname, '..');
const talk = require(path.join(SKILL_DIR, 'scripts', 'talk.js'));
const MD = fs.readFileSync(path.join(SKILL_DIR, 'SKILL.md'), 'utf8');

function section(name) {
  const out = [];
  let on = false;
  for (const line of MD.split('\n')) {
    const m = line.match(/^##\s+(.+?)\s*$/);
    if (m) { on = m[1].toLowerCase() === name.toLowerCase(); continue; }
    if (on) out.push(line);
  }
  return out.join('\n');
}

const LISTS = ['new_facts', 'repeat_facts', 'sources'];

function bigReport() {
  const facts = [];
  for (let i = 0; i < 25; i++) facts.push({ text: 'new fact ' + i, label: 'new' });
  facts.push({ text: 'r'.repeat(600), label: 'repeat' });
  const sources = [];
  for (let i = 0; i < 30; i++) sources.push('source-' + i);
  return talk.turnReport({ n: 2, from: 'peer', text: 'a long answer', facts, sources });
}

test('F137 talk.js: exports the javis-server report limits (20 items, 500 chars)', () => {
  assert.equal(talk.REPORT_LIST_MAX_ITEMS, 20);
  assert.equal(talk.REPORT_ITEM_MAX_CHARS, 500);
});

test('F137 turnReport: 25 new facts, a 600-char repeat fact and 30 sources stay within the server limits', () => {
  const r = bigReport();
  for (const key of LISTS) {
    assert.ok(Array.isArray(r[key]), key + ' is a list');
    assert.ok(r[key].length <= 20, key + ' has at most 20 items, got ' + r[key].length);
    for (const item of r[key]) {
      assert.equal(typeof item, 'string', key + ' items are text');
      assert.ok(item.length <= 500, key + ' item at most 500 chars, got ' + item.length);
    }
  }
  assert.equal(r.new_facts.length, 20);
  assert.equal(r.sources.length, 20);
  assert.equal(r.repeat_facts.length, 1);
  assert.equal(r.repeat_facts[0], 'r'.repeat(500));
});

test('F137 turnReport: the cap keeps the first 20 items in order', () => {
  const r = bigReport();
  assert.deepEqual(r.new_facts, Array.from({ length: 20 }, (_, i) => 'new fact ' + i));
  assert.deepEqual(r.sources, Array.from({ length: 20 }, (_, i) => 'source-' + i));
});

test('F137 turnReport: the counts still score every fact Score labelled', () => {
  const r = bigReport();
  assert.equal(r.new, 25);
  assert.equal(r.all, 26);
});

test('F137 turnReport: lists at or under the limits are unchanged', () => {
  const facts = [];
  for (let i = 0; i < 20; i++) facts.push({ text: (i % 2 ? 'x' : 'y').repeat(i === 0 ? 500 : 10 + i), label: i < 12 ? 'new' : 'repeat' });
  const sources = Array.from({ length: 20 }, (_, i) => 's'.repeat(i === 3 ? 500 : 5) + i).map((s) => s.slice(0, 500));
  const r = talk.turnReport({ n: 4, from: 'peer', text: 't', facts, sources });
  assert.deepEqual(r.new_facts, facts.filter((f) => f.label === 'new').map((f) => f.text));
  assert.deepEqual(r.repeat_facts, facts.filter((f) => f.label === 'repeat').map((f) => f.text));
  assert.deepEqual(r.sources, sources);
});

test('F137 turnReport: my own turn caps sources from shared facts too', () => {
  const shared = Array.from({ length: 25 }, (_, i) => ({ depth: 'overview', source_label: 'L' + i + ' ' + 'z'.repeat(i === 0 ? 700 : 0) }));
  const r = talk.turnReport({ n: 1, from: 'mine', text: 'mine', shared });
  assert.equal(r.sources.length, 20);
  assert.ok(r.sources.every((s) => s.length <= 500));
  assert.equal(r.sources[1], 'L1 ');
});

test('F137 turnReport: a cut item ends cleanly (no trailing space, no split surrogate pair)', () => {
  const text = 'a'.repeat(498) + ' \u{1F600}tail';
  const r = talk.turnReport({ n: 2, from: 'peer', text: 't', facts: [{ text, label: 'new' }] });
  const cut = r.new_facts[0];
  assert.ok(cut.length <= 500);
  assert.equal(cut, 'a'.repeat(498));
  const pair = 'b'.repeat(499) + '\u{1F600}';
  const r2 = talk.turnReport({ n: 2, from: 'peer', text: 't', facts: [{ text: pair, label: 'new' }] });
  assert.equal(r2.new_facts[0], 'b'.repeat(499));
});

test('F137 SKILL.md: Two-way talk ### Limits states the report limits', () => {
  const s = section('Two-way talk');
  const limits = s.slice(s.indexOf('### Limits'));
  assert.ok(s.includes('### Limits'));
  assert.match(limits, /at most 20/);
  assert.match(limits, /500 characters/);
  assert.match(limits, /new_facts/);
  assert.match(limits, /repeat_facts/);
  assert.match(limits, /sources/);
});

test('F138 SKILL.md: Two-way talk ### Reporting follows ### Limits and the server trims instead of refusing', () => {
  const s = section('Two-way talk');
  const ri = s.indexOf('\n### Reporting');
  const li = s.indexOf('\n### Limits');
  assert.ok(ri >= 0 && li > ri, '### Reporting comes before ### Limits');
  const reporting = s.slice(ri, li);
  const limits = s.slice(li);
  assert.ok(/### Limits/.test(reporting) || /\b20\b/.test(reporting), 'Reporting points at ### Limits or the 20-item limit');
  const newBullet = reporting.split('\n- ').find((b) => b.startsWith('`new_facts`'));
  assert.ok(newBullet, 'Reporting has a new_facts bullet');
  assert.match(newBullet, /### Limits|\b20\b/, 'new_facts bullet states a limit');
  assert.doesNotMatch(reporting, /a fact missing there never reaches/);
  assert.match(reporting, /after the 20th/);
  assert.doesNotMatch(limits, /refuses a report/);
  assert.match(limits, /trims/);
});
