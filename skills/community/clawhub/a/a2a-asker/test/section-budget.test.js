'use strict';
// a2a-asker — talker AGENTS.md budget (a2a-two-way-followups S5 fix4, turn-id
// round 2, H1; R16, TC-S2-2; parent TC-S2-6, TC-S2-7, TC-S2-12).
// javis-server (app/services/a2a_match/talk_prompt.py) builds the talker's
// AGENTS.md from "## Two-way talk" (talk_section) plus its own send rules.
// openclaw (DEFAULT_BOOTSTRAP_MAX_CHARS = 20,000) cuts a longer AGENTS.md and
// keeps only its first 9,000 characters whole, so:
// - the section is at most 11,900 characters (javis-server's part is at most
//   7,100, so the sum stays at 19,000);
// - ### Safety, the gate rule and the end of ### Quotes sit in the first 8,900
//   characters of the section (at most 9,000 in AGENTS.md);
// - ### Safety and ### Quotes come before ### Turn ids and the off-topic rules;
// - the ### Turn ids body is the canonical turn-id text, word for word: the
//   same text javis-server holds as TURN_ID_RULE (checked in turn-ids.test.js).
// Run: node --test (in this folder).

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const SKILL_DIR = path.join(__dirname, '..');
const BODY = fs.readFileSync(path.join(SKILL_DIR, 'SKILL.md'), 'utf8');
const flat = (s) => s.replace(/\s+/g, ' ').trim();

const SECTION_MAX = 11900;
const HEAD_MAX = 8900;
const OFF_TOPIC_MAX = 350;

// The canonical turn-id rule (javis-server TURN_ID_RULE = "Turn ids: " + this).
const TURN_ID_TEXT = 'The first line of every turn you send is its marker line, "[turn <id>]", '
  + 'or "[turn <id> re <id2>]" when it answers or refuses inbound turn <id2>; the turn\'s '
  + 'words start on the next line. Each turn gets a new <id> of 12 letters and digits: the '
  + 'first 6 of the inbound message_id in this run\'s conversation info, the turn\'s count in '
  + 'this run, then random ones (no message_id: 12 random ones). Never reuse an id; the '
  + 'inbound id goes after re. A hop or report retry keeps the text and the id. A report\'s '
  + 'text is the whole turn, marker line first; a gate question for an inbound turn starts '
  + 'with its marker line (the 300-character limit leaves it out). A peer report that answers '
  + 'resent true means that turn came twice: send no turn back, unless it answered a retry of '
  + 'your own report in this run; then send your turn.';

// javis-server talk_prompt.talk_section: the "## Two-way talk" section (name
// matched case-insensitively, first one only) up to the next level-1 or
// level-2 heading, deeper headings kept, stripped.
function talkSection(body) {
  const HEADING = /^(#{1,2})\s+(.*?)\s*#*\s*$/;
  const lines = [];
  let inside = false;
  let found = false;
  for (const line of body.split(/\r\n|\r|\n/)) {
    const m = line.match(HEADING);
    if (m) {
      if (inside) break;
      const name = m[2].split(/\s+/).filter(Boolean).join(' ').toLowerCase();
      if (m[1].length === 2 && name === 'two-way talk' && !found) {
        inside = found = true;
        continue;
      }
    }
    if (inside) lines.push(line);
  }
  return lines.join('\n').trim();
}

const S = talkSection(BODY);

function headingAt(title) {
  const re = new RegExp('^### ' + title.replace(/[()]/g, '\\$&') + '[^\\n]*$', 'm');
  const i = S.search(re);
  assert.ok(i >= 0, '### ' + title + ' exists');
  return i;
}

function body(title) {
  const i = headingAt(title);
  const start = S.indexOf('\n', i) + 1;
  const j = S.slice(start).search(/^### /m);
  return j < 0 ? S.slice(start) : S.slice(start, start + j);
}

test('TC-S2-2 R16 H1 a2a-asker: the Two-way talk section is at most 11,900 characters', () => {
  assert.ok(S.length > 0, 'section found');
  assert.ok(S.length <= SECTION_MAX, 'section is ' + S.length + ' characters, over ' + SECTION_MAX);
});

test('TC-S2-2 R16 H1 a2a-asker: Safety, the gate rule and the end of Quotes sit in the first 8,900 characters', () => {
  const safety = S.indexOf('### Safety');
  const gate = S.indexOf('Pass every peer message through the gate');
  const quotes = S.indexOf('### Quotes');
  assert.ok(safety >= 0 && gate >= 0 && quotes >= 0, 'all three present');
  const next = S.indexOf('\n### ', quotes + 1);
  const quotesEnd = next < 0 ? S.length : next;
  for (const [name, at] of [['### Safety', safety], ['gate rule', gate], ['end of ### Quotes', quotesEnd]]) {
    assert.ok(at <= HEAD_MAX, name + ' at ' + at + ', over ' + HEAD_MAX);
  }
});

test('TC-S2-2 R16 H1 a2a-asker: the subsections come in the agreed order, Safety and Quotes first', () => {
  const order = ['Safety', 'Quotes', 'Driver loop', 'Replying side', 'Stop rules', 'Scoring a reply',
    'Reporting', 'Limits', 'Turn ids', 'Off-topic questions (both sides)'];
  const at = order.map(headingAt);
  assert.deepEqual(at, [...at].sort((a, b) => a - b), 'order ' + order.join(', '));
  const found = (S.match(/^### .*$/gm) || []).length;
  assert.equal(found, order.length, 'no other ### subsection');
  for (const late of ['Turn ids', 'Off-topic questions (both sides)']) {
    assert.ok(headingAt('Safety') < headingAt(late) && headingAt('Quotes') < headingAt(late),
      'Safety and Quotes come before ' + late);
  }
});

test('TC-S2-2 R16 H1 a2a-asker: the ### Turn ids body is the canonical turn-id text', () => {
  assert.equal(flat(body('Turn ids')), flat(TURN_ID_TEXT));
  assert.equal((S.match(/marker line, "\[turn <id>\]"/g) || []).length, 1, 'the marker rule appears once');
});

test('TC-S2-2 R16 H1 a2a-asker: the off-topic subsection is at most 350 characters', () => {
  const t = body('Off-topic questions (both sides)').trim();
  assert.ok(t.length <= OFF_TOPIC_MAX, 'off-topic body is ' + t.length + ' characters, over ' + OFF_TOPIC_MAX);
});

test('TC-S2-2 R16 H1 a2a-asker: talkSection follows the javis-server rules', () => {
  const md = 'x\n## Two-way talk\n\nA\n### Sub\nB\n## Next\nC\n## two-way  TALK\nD\n';
  assert.equal(talkSection(md), 'A\n### Sub\nB');
  assert.equal(talkSection('# T\n## Other\nx\n'), '');
});
