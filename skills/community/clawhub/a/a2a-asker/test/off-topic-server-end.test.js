'use strict';
// a2a-asker 0.2.2 — off_topic is ended by javis-server, never claimed
// (a2a-two-way-followups S5, fix4 round 2; R16; TC-S2-2 on parent TC-S2-6,
// TC-S2-7). javis-server numbers turns itself and ends the talk after the
// second refusal turn in a row; an end claim with off_topic before that is
// answered status running with refuse_with_turn. So "## Two-way talk" must
// refuse each off-topic question with a turn of its own and never claim
// off_topic itself.
// Run: node --test (in this folder).

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const SKILL_DIR = path.join(__dirname, '..');
const read = (...p) => fs.readFileSync(path.join(SKILL_DIR, ...p), 'utf8');
const flat = (s) => s.replace(/\n\s*\/\/ ?/g, ' ').replace(/\s+/g, ' ');

const MD = read('SKILL.md');
const README = read('README.md');
const TALK_JS = read('scripts', 'talk.js');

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

function part(title) {
  const s = section('Two-way talk');
  const i = s.indexOf('### ' + title);
  assert.ok(i >= 0, '### ' + title + ' exists');
  const rest = s.slice(i + 4);
  const j = rest.search(/^### /m);
  return j < 0 ? rest : rest.slice(0, j);
}

const TALK = flat(section('Two-way talk'));
const STOP = flat(part('Stop rules'));

// Turn-id round 2 (H1): the refuse_with_turn rule is said once, in
// javis-server's send rules (talk_prompt.py SEND_RULES), which sit in the same
// AGENTS.md; Two-way talk points there instead of repeating it (openclaw's
// 20,000-character AGENTS.md limit). Those pins read talk_prompt.py when
// javis-server is checked out next to ClawSkills or named by JAVIS_SERVER_DIR.
const SERVER_DIR = process.env.JAVIS_SERVER_DIR
  || path.join(SKILL_DIR, '..', '..', 'javis-server');
const TALK_PROMPT_PY = path.join(SERVER_DIR, 'app', 'services', 'a2a_match', 'talk_prompt.py');
const HAVE_SERVER = fs.existsSync(TALK_PROMPT_PY);
const SKIP = HAVE_SERVER ? false : 'javis-server not checked out next to ClawSkills';
const PROMPT = HAVE_SERVER
  ? flat(fs.readFileSync(TALK_PROMPT_PY, 'utf8').replace(/"\s*\n\s*"/g, '').replace(/\\n/g, ' ').replace(/\\"/g, '"'))
  : '';

// The claimable list: "its reason code as `reason` (one of ...)".
function claimable() {
  const m = STOP.match(/its reason code as `reason` \(one of ([^)]*)\)/);
  assert.ok(m, 'Stop rules name the claimable reason list');
  return (m[1].match(/`([a-z_<>]+)`/g) || []).map((c) => c.slice(1, -1));
}

test('TC-S2-2 R16 a2a-asker 0.2.2: the claimable reason list never holds off_topic', () => {
  assert.deepEqual(claimable(),
    ['both_stopped_learning', 'nothing_left_to_ask', 'nothing_left_to_give']);
});

test('TC-S2-2 R16 a2a-asker 0.2.2: the off_topic table row counts on javis-server, which ends it itself', () => {
  const row = part('Stop rules').split('\n').find((l) => /^\| *two off-topic questions in a row/i.test(l));
  assert.ok(row, 'table row for two off-topic questions in a row');
  assert.match(row, /\| *javis-server/i, 'counts on javis-server');
  assert.ok(row.includes('`off_topic`'), 'keeps the reason code');
  assert.match(flat(row), /javis-server ends the talk itself after the second refusal turn in a row/i);
  assert.match(STOP, /(?:off-topic|`off_topic`)[^.]*not yours to report[^.]*\. javis-server ends those[^.]*itself/i,
    'off_topic is in the not-yours-to-report sentence');
});

test('TC-S2-2 R16 a2a-asker 0.2.2: each off-topic question gets its own refusal turn, reported off_topic true', () => {
  assert.ok(TALK.includes('"I only talk about <topic> here."'), 'refusal line kept');
  assert.match(TALK, /never call `?end`? with `off_topic`/i, 'never claims off_topic');
  assert.match(TALK, /refuse each off-topic question with a turn of your own/i);
  assert.match(TALK, /report it with `off_topic` true/i);
  assert.match(TALK, /javis-server ends the (?:talk|conversation) (?:itself )?after the second refusal/i);
  assert.doesNotMatch(TALK, /claim the end[^.]*`off_topic`/i);
});

test('TC-S2-2 R16 a2a-asker 0.2.2: Two-way talk points to the send rules for refuse_with_turn', () => {
  const shared = flat(part('Off-topic questions (both sides)'));
  assert.match(shared, /never call `end` with `off_topic` \(send rules\)/i);
  // Never a second, different refuse_with_turn rule in the section.
  assert.doesNotMatch(TALK, /refuse_with_turn[^.]*(?:claim|call `?end`?)[^.]*off_topic/i);
});

test('TC-S2-2 R16 a2a-asker 0.2.2: an end answered running names refuse_with_turn both ways (send rules)', { skip: SKIP }, () => {
  assert.match(PROMPT, /refuse_with_turn true[^.]*send and report that refusal/i);
  assert.match(PROMPT, /answers false, no refusal is owed: send none/i);
});

test('TC-S2-2 R16 a2a-asker 0.2.2: README says javis-server ends off_topic itself; talk.js still mirrors the server', () => {
  const r = flat(README);
  assert.ok(r.includes('current version `0.2.2`, tag `a2a-asker-v0.2.2`'));
  assert.match(r, /javis-server ends `off_topic` itself/i);
  // END_REASONS mirrors javis-server CONTAINER_END_REASONS, which still accept off_topic.
  assert.match(TALK_JS, /END_REASONS[\s\S]{0,400}off_topic/);
});

test('TC-S2-2 R16 a2a-asker 0.2.2: a refusal sent already is only reported, never sent twice', { skip: SKIP }, () => {
  // fix4 repair round 1 (review finding 9): javis-server cannot see a refusal
  // that went out before its report, so the rules say to only report it.
  // H1: said once, in the send rules.
  assert.match(PROMPT, /refuse_with_turn true[^.]*\(if you sent it already, only report it\)/i);
});

test('TC-S2-2 R16 a2a-asker 0.2.2: the off-topic rules hold for the driver too', () => {
  // fix4 repair round 3 (review finding 6): the driver answers the replier's
  // questions as well, so the refusal rules are shared, not replier-only.
  const shared = flat(part('Off-topic questions (both sides)'));
  assert.match(shared, /driver and the replying side alike/i);
  assert.ok(shared.includes('"I only talk about <topic> here."'), 'refusal line in the shared rules');
  assert.match(shared, /refuse each off-topic question with a turn of your own/i);
  assert.match(shared, /report it with `off_topic` true/i);
  assert.match(shared, /never call `end` with `off_topic`/i);
  // H1: the refuse_with_turn part is in the send rules (tests above).
  assert.match(shared, /`re` naming the refused question's id/i);
  const loop = part('Driver loop');
  const step2 = flat(loop.slice(loop.indexOf('2. Send a turn'), loop.indexOf('\n3. ')));
  assert.match(step2, /`off_topic` for the replier's question, the turn is only the refusal line/i);
  assert.match(step2, /Off-topic questions/);
  assert.match(flat(part('Replying side')), /`off_topic`, the turn is only the refusal line \(Off-topic questions/i);
});
