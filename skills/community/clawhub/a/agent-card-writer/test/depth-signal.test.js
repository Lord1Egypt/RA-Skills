'use strict';
// agent-card-writer 0.3.0 — the depth signal. R11, TC-S2-2: each topic may carry
// last_updated (YYYY-MM-DD, the newest updated date of the pages counted) next to
// wiki_pages, notes and source_page_ids; the row payload carries it so
// javis-server can publish pages:<n> / sources:<n> on the Agent Card skill entry.
// The compact context keeps each page's updated date.

const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const lib = require('../scripts/lib');

const DIR = path.join(__dirname, '..');
const NOW = new Date('2026-12-17T12:00:00.000Z');

const GOOD = {
  topic: 'HiJavis',
  summary: 'Knows HiJavis from building it: the iOS app, the server and the earbud flow. Ships releases often.',
  wiki_pages: 14,
  notes: 37,
  source_page_ids: ['hijavis', 'hijavis-ios-app'],
};

test('test_r11_tc_s2_2_last_updated_accepted_and_kept', () => {
  const v = lib.validateSubmission({ ...GOOD, last_updated: '2026-12-10' }, { now: NOW });
  assert.equal(v.last_updated, '2026-12-10');
  const today = lib.validateSubmission({ ...GOOD, last_updated: '2026-12-17' }, { now: NOW });
  assert.equal(today.last_updated, '2026-12-17');
  const subs = lib.validateSubmissions({ topics: [{ ...GOOD, last_updated: '2026-11-30' }] }, { now: NOW });
  assert.equal(subs[0].last_updated, '2026-11-30');
});

test('test_r11_tc_s2_2_last_updated_optional', () => {
  const v = lib.validateSubmission({ ...GOOD }, { now: NOW });
  assert.equal('last_updated' in v, false);
  const n = lib.validateSubmission({ ...GOOD, last_updated: null }, { now: NOW });
  assert.equal('last_updated' in n, false);
  const body = lib.buildBodyMany([{ ...v, rank: 1 }], { now: '2026-12-17T09:00:00.000Z' });
  assert.equal('last_updated' in body.items[0].payload, false);
});

test('test_r11_tc_s2_2_last_updated_rejected_when_malformed_or_future', () => {
  const bad = ['2026-13-01', '2026-02-30', '2026/12/01', '12-01-2026', '2026-12-1', '2026-12-01T10:00:00Z', '', 'yesterday', 20261201, true, {}];
  for (const b of bad) {
    assert.throws(() => lib.validateSubmission({ ...GOOD, last_updated: b }, { now: NOW }), /last_updated/, String(b));
  }
  assert.throws(() => lib.validateSubmission({ ...GOOD, last_updated: '2026-12-18' }, { now: NOW }), /last_updated.*future/);
  assert.throws(
    () => lib.validateSubmissions({ topics: [GOOD, { ...GOOD, topic: 'Obsidian', last_updated: 'nope' }] }, { now: NOW }),
    /topics\[1\]: last_updated/,
  );
});

test('test_r11_tc_s2_2_payload_carries_last_updated', () => {
  const subs = lib.validateSubmissions({ topics: [{ ...GOOD, last_updated: '2026-12-10' }] }, { now: NOW });
  const body = lib.buildBodyMany(subs, { now: '2026-12-17T09:00:00.000Z' });
  assert.deepEqual(body.items[0].payload, {
    topic: 'HiJavis',
    topic_slug: 'hijavis',
    summary: GOOD.summary,
    wiki_pages: 14,
    notes: 37,
    source_page_ids: ['hijavis', 'hijavis-ios-app'],
    last_updated: '2026-12-10',
    rank: 1,
    written_at: '2026-12-17T09:00:00.000Z',
    skill_version: '0.3.0',
  });
});

test('test_r11_tc_s2_2_compact_context_keeps_updated_date', () => {
  const out = lib.compactContext({
    enabled: true,
    pages: [
      { slug: 'a', title: 'A', summary: 's', source_count: 3, updated_at: '2026-11-01T22:15:00Z' },
      { slug: 'b', title: 'B', summary: 's', source_count: 2, updated_at: 'nope' },
      { slug: 'c', title: 'C', summary: 's', source_count: 1 },
    ],
  });
  assert.equal(out.pages[0].updated, '2026-11-01');
  assert.equal(out.pages[1].updated, null);
  assert.equal(out.pages[2].updated, null);
  assert.deepEqual(Object.keys(out.pages[0]).sort(), ['slug', 'source_count', 'summary', 'title', 'updated']);
});

test('test_r11_tc_s2_2_skill_md_describes_last_updated', () => {
  const md = fs.readFileSync(path.join(DIR, 'SKILL.md'), 'utf8');
  assert.match(md, /"last_updated": "\d{4}-\d{2}-\d{2}"/, 'submit example carries last_updated');
  assert.match(md, /last_updated.{0,200}newest/is);
  assert.match(md, /pages:<n>/);
  assert.match(md, /sources:<n>/);
  const readme = fs.readFileSync(path.join(DIR, 'README.md'), 'utf8');
  assert.match(readme, /last_updated/);
});
