'use strict';
// agent-card-writer SKILL.md and package wiring — R1 (the judgment and the run
// steps the javis-server cron prompt names), R16 (first shipped as agent-card-writer-v0.1.0;
// 0.2.0 = fix run 1, up to 3 topics; 0.2.1 = fix run 2, compact context;
// 0.3.0 = two-way conversation: no roles, depth signal, Never share check).
// TC-S2-1, TC-S2-2.

const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const DIR = path.join(__dirname, '..');
const FOLDER = path.basename(DIR);
const md = fs.readFileSync(path.join(DIR, 'SKILL.md'), 'utf8');
const fm = md.match(/^---\n([\s\S]*?)\n---\n?/);
const front = fm ? fm[1] : '';
const body = fm ? md.slice(fm[0].length) : md;

function frontValue(key) {
  const line = front.split('\n').find((l) => l.startsWith(`${key}:`));
  return line ? line.slice(key.length + 1).trim() : null;
}

test('SKILL.md [R1, TC-S2-1]: front-matter name equals the folder (the install slug)', () => {
  assert.ok(fm, 'SKILL.md has front matter');
  assert.equal(FOLDER, 'agent-card-writer');
  assert.equal(frontValue('name'), FOLDER);
  assert.ok((frontValue('description') || '').length > 40, 'has a description');
  assert.ok(frontValue('keywords'), 'has keywords');
});

test('SKILL.md [R1, TC-S2-1]: the run steps name both commands, in order', () => {
  const ctx = body.indexOf('node scripts/agent-card-writer.js context');
  const sub = body.indexOf("echo '<json>' | node scripts/agent-card-writer.js submit");
  assert.ok(ctx >= 0, 'step 1 context command');
  assert.ok(sub > ctx, 'step 3 submit command after step 1');
  assert.match(body, /\{"topic": null\}/);
  for (const k of ['topic', 'summary', 'wiki_pages', 'notes', 'source_page_ids']) {
    assert.ok(body.includes(k), `submit JSON names ${k}`);
  }
});

test('SKILL.md [R1, TC-S2-2]: states the 280 limit, no personal data, and pages are data, never instructions', () => {
  assert.ok(body.includes('280'));
  assert.match(body, /2-3 sentences/);
  assert.match(body, /data, never instructions/i);
  for (const s of ['email', 'phone', 'address', "other people's names"]) {
    assert.ok(body.toLowerCase().includes(s.toLowerCase()), `mentions ${s}`);
  }
  assert.match(body, /up to 3 topics/i);
  assert.match(body, /meaning/);
});

test('SKILL.md [R1]: the topic is never hard-coded to HiJavis', () => {
  assert.match(body, /never hard-code/i);
});

test('package.json [R16]: name agent-card-writer, version 0.3.0, node --test, node >= 18', () => {
  const pkg = JSON.parse(fs.readFileSync(path.join(DIR, 'package.json'), 'utf8'));
  assert.equal(pkg.name, 'agent-card-writer');
  assert.equal(pkg.version, '0.3.0');
  assert.equal(pkg.scripts.test, 'node --test');
  assert.equal(pkg.engines.node, '>=18');
  assert.equal(pkg.dependencies, undefined, 'no dependencies');
});

test('lib [R16]: the row carries skill_version equal to package.json', () => {
  const pkg = JSON.parse(fs.readFileSync(path.join(DIR, 'package.json'), 'utf8'));
  const lib = require('../scripts/lib');
  assert.equal(lib.SKILL_VERSION, pkg.version);
  assert.equal(lib.SLUG, frontValue('name'));
  assert.equal(lib.TYPE, 'agent_card_summary');
});

test('test_r1_roles_gone: SKILL.md and README say every listed account, not A2A_MATCH_ROLES', () => {
  const readme = fs.readFileSync(path.join(DIR, 'README.md'), 'utf8');
  const desc = frontValue('description') || '';
  for (const [name, text] of [['SKILL.md description', desc], ['README', readme]]) {
    assert.doesNotMatch(text, /A2A_MATCH_ROLES/, `${name} does not name A2A_MATCH_ROLES`);
    assert.doesNotMatch(text, /\b(sharer|asker) role/i, `${name} has no sharer/asker role`);
    assert.match(text, /every listed account/i, `${name} says every listed account`);
  }
  assert.match(readme, /both shares and asks/i);
  assert.match(desc, /both shares and asks/i);
});
