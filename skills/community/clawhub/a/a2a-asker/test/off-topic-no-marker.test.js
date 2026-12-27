'use strict';
// a2a-asker — refusing a question that came with no marker line
// (a2a-two-way-followups S5 fix4, turn-id round 2, phase 5 repair 2,
// finding 4; R16, TC-S2-2; parent TC-S2-7 steps 2 and 3).
// A probe inject is raw text with no "[turn <id>]" line, so it has no id to
// name after `re`. The off-topic rule says to leave `re` out then, so the
// refusal's marker line is "[turn <id>]" and javis-server reads it (and
// takes it off the stored refusal line). javis-server also keeps the id of
// a marker whose `re` slot holds "none" or a UUID (turn_ids._RE_SLOT).
// Run: node --test (in this folder).

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const BODY = fs.readFileSync(path.join(__dirname, '..', 'SKILL.md'), 'utf8');
const flat = (s) => s.replace(/\s+/g, ' ').trim();

function offTopic() {
  const i = BODY.indexOf('### Off-topic questions (both sides)');
  assert.ok(i >= 0, 'the off-topic subsection exists');
  const start = BODY.indexOf('\n', i) + 1;
  const j = BODY.slice(start).search(/^#{1,3} /m);
  return flat(j < 0 ? BODY.slice(start) : BODY.slice(start, start + j));
}

test('TC-S2-2 R16 a2a-asker: a refused question with no marker gets no `re`', () => {
  const t = offTopic();
  assert.match(t, /`re` naming the refused question's id \(none if unmarked\)/);
});

test('TC-S2-2 R16 a2a-asker: the no-marker rule keeps the refusal line rule', () => {
  const t = offTopic();
  assert.match(t, /the turn is only "I only talk about <topic> here\." after its marker line/);
});
