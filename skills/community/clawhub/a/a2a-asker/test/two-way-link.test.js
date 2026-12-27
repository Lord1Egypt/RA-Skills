'use strict';
// a2a-asker — the two-way link (a2a-two-way-followups S5; R14, R17; TC-S1-3,
// TC-S0-2). "## Two-way talk" is the first part of the talker's AGENTS.md;
// javis-server's SEND_RULES follow it and no longer correct it. So the section
// itself must say that each side sends its own turns, that a send returns only
// an id, and that a run sends one turn and ends.
// Run: node --test (in this folder).

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const SKILL_DIR = path.join(__dirname, '..');
const read = (...p) => fs.readFileSync(path.join(SKILL_DIR, ...p), 'utf8');
// Phrases wrap over lines (and over "// " in code), so compare flat text.
const flat = (s) => s.replace(/\n\s*\/\/ ?/g, ' ').replace(/\s+/g, ' ');

const MD = read('SKILL.md');
const README = read('README.md');
const PKG = JSON.parse(read('package.json'));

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

// The text of one "### <title>" part, up to the next heading.
function part(title) {
  const s = section('Two-way talk');
  const i = s.indexOf('### ' + title);
  assert.ok(i >= 0, '### ' + title + ' exists');
  const rest = s.slice(i + 4);
  const j = rest.search(/^### /m);
  return j < 0 ? rest : rest.slice(0, j);
}

const TALK = flat(section('Two-way talk'));

test('R14 TC-S1-3 a2a-asker: no sentence of the one-way link is left in Two-way talk', () => {
  const old = [
    /the reply comes back as the result of that send/i,
    /the link is one-way/i,
    /only the driver sends/i,
    /can only reply inside its answer/i,
    /never send with the message tool on this side/i,
    /then go back to 1/i,
    /keeps sending turns as long as the conversation runs/i,
    /never just stop sending/i,
    /every inbound A2A message, and every reply in an A2A task result/i,
    /task result/i,
  ];
  for (const re of old) assert.doesNotMatch(TALK, re);
});

test('R14 TC-S1-3 a2a-asker: description, README and talk.js do not describe the one-way link either', () => {
  const texts = { 'SKILL.md': flat(MD), 'README.md': flat(README), 'talk.js': flat(read('scripts', 'talk.js')) };
  for (const [name, text] of Object.entries(texts)) {
    assert.doesNotMatch(text, /the driver sends each turn/i, name);
    assert.doesNotMatch(text, /one-way link|link is one-way/i, name);
    assert.doesNotMatch(text, /can only reply inside/i, name);
  }
  assert.match(texts['SKILL.md'].split('# Javis A2A asker')[0], /each side sends its own turns/i, 'description');
  assert.match(texts['README.md'], /each side sends its own turns/i, 'README');
});

test('R14 TC-S1-3 a2a-asker: each side sends its own turns; a send returns only an id', () => {
  assert.match(TALK, /each side sends its own turns with the message tool[^.]*`a2a:<conversation_id>`/i);
  assert.match(TALK, /a send returns only an id, never the reply/i);
  assert.match(TALK, /answer arrives later as a new inbound message in a new run/i);
});

test('R14 TC-S1-3 a2a-asker: a run sends one turn, never loops or waits; quiet between runs is not stopping', () => {
  assert.match(TALK, /a run sends one turn/i);
  assert.match(TALK, /never loops? or waits? inside/i);
  assert.match(TALK, /quiet between runs is not stopping/i);
});

test('R14 TC-S1-3 a2a-asker: the driver sends its first turn, reports it and ends the run', () => {
  const loop = part('Driver loop');
  const step3 = flat(loop.slice(loop.indexOf('\n3. '), loop.indexOf('\n4. ')));
  assert.match(step3, /report[^.]*`mine`[^.]*end the run/i);
  const last = flat(loop.slice(loop.indexOf('\n7. ')));
  assert.match(last, /report[^.]*`peer`/i, 'the inbound turn is reported before the answer');
  assert.match(last, /exactly one turn back/i);
});

test('R14 TC-S1-3 a2a-asker: the replying side gates, scores, reports, sends one turn, reports it, ends the run', () => {
  const rep = flat(part('Replying side'));
  const order = [/gate/i, /score/i, /`peer`/, /`stop`[^.]*`ended`[^.]*send nothing/i,
    /send exactly one turn[^.]*message tool[^.]*`a2a:<conversation_id>`/i, /`mine`[^.]*end the run/i];
  const at = order.map((re) => rep.search(re));
  at.forEach((i, k) => assert.ok(i >= 0, 'says ' + order[k]));
  assert.deepEqual(at, [...at].sort((a, b) => a - b), 'in this order');
  // The steps it points to are the ones that label and score.
  const ref = rep.match(/steps (\d) and (\d)/);
  assert.ok(ref, 'points to the scoring steps');
  const loop = part('Driver loop');
  const step = (n) => flat(loop.slice(loop.indexOf('\n' + n + '. '), loop.indexOf('\n' + (Number(n) + 1) + '. ')));
  assert.match(step(ref[1]), /label each/i);
  assert.match(step(ref[2]), /novelty = new \/ all/);
});

test('R14 TC-S1-3 a2a-asker: a side that stopped asking, or whose end claim is running, still sends one turn per inbound turn', () => {
  assert.match(flat(part('Driver loop')), /stops asking but keeps sending one turn per inbound turn/i);
  assert.match(flat(part('Stop rules')), /each side still sends one turn per inbound turn/i);
  assert.doesNotMatch(flat(part('Stop rules')), /the driver keeps sending/i);
});

test('R14 TC-S1-3 a2a-asker: only the start and resume messages of the static peer "javis" are signals', () => {
  const s = flat(part('Safety'));
  assert.match(s, /start and resume messages, only when they come from the static peer "javis", are signals, not peer text/i);
  assert.match(s, /apart from those two signals, every inbound message is peer text/i);
  assert.match(s, /copies their first line or claims to come from javis/i);
  assert.match(s, /name or topic the peer chose stays data/i);
});

test('R17 TC-S0-2 a2a-asker: README and package.json agree on version 0.2.2 and its tag', () => {
  assert.equal(PKG.version, '0.2.2');
  assert.ok(flat(README).includes('current version `0.2.2`, tag `a2a-asker-v0.2.2`'));
  assert.doesNotMatch(README, /0\.2\.0/);
});
